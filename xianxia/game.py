"""Game loop: actions, autosave after every action, death and breakthrough."""

from xianxia.events import apply_event, format_deltas, pick_event
from xianxia.save import build_payload, save_game
from xianxia.state import (
    REALMS,
    REALM_ORDER,
    age_one_year,
    is_alive,
    lifespan,
    status_of,
)

EVENT_CHANCE = 22.0
MAX_HISTORY = 40

BREAKTHROUGH_QI = {
    "mortal": 30,
    "qi_refining": 40,
    "foundation": 400,
    "core_formation": 2000,
    "nascent_soul": 8000,
}


class Game:
    def __init__(self, character, rng, save_path, history=None, world_year=1):
        self.character = character
        self.rng = rng
        self.save_path = save_path
        self.history = list(history or [])
        self.world_year = world_year
        self.log = []

    def do_action(self, action):
        self.log = []
        if not is_alive(self.character):
            self.game_over = True
            return self._emit("[Sistem] Perjalanan berakhir. Tubuh ini tidak lagi bisa bergerak.")

        handlers = {
            "meditate": self._meditate,
            "train_body": self._train_body,
            "study": self._study,
            "socialize": self._socialize,
            "work": self._work,
            "age_up": self._age_up,
            "take_pill": self._take_pill,
            "breakthrough": self._breakthrough,
        }
        handler = handlers.get(action)
        if handler is None:
            return self._emit("[Sistem] Perintah '%s' tidak dikenal." % action)

        handler()
        self._maybe_event(action)
        self._check_end()
        self._autosave()
        return self.log

    def _emit(self, line):
        self.log.append(line)
        self.history.append(line)
        del self.history[:-MAX_HISTORY]
        return self.log

    def _autosave(self):
        payload = build_payload(self.character, self.history, self.world_year)
        save_game(payload, self.save_path)

    def _roll_gain(self, base):
        return max(1, int(base * self.character.cultivation_multiplier()))

    def _meditate(self):
        gain = self._roll_gain(self.rng.randint(8, 14))
        self.character.stats.qi += gain
        self.character.stats.health = max(0, self.character.stats.health - 2)
        self._emit("[Sistem] Kamu bermeditasi. +%d Qi. -2 Health." % gain)

    def _train_body(self):
        gain = self.rng.randint(1, 3)
        self.character.stats.strength += gain
        self.character.stats.health = max(0, self.character.stats.health - 4)
        self._emit("[Sistem] Kamu melatih tubuh hingga otot bergetar. +%d Strength. -4 Health." % gain)

    def _study(self):
        gain = self.rng.randint(1, 3)
        self.character.stats.intelligence += gain
        self._emit("[Sistem] Kamu membaca gulungan tua sampai matamu perih. +%d Intelligence." % gain)

    def _socialize(self):
        gain = self.rng.randint(1, 3)
        self.character.stats.charisma += gain
        self.character.stats.sanity = min(100, self.character.stats.sanity + 4)
        self._emit("[Sistem] Kamu berbincang dengan penduduk sekitar. +%d Charisma. +4 Sanity." % gain)

    def _work(self):
        pay = self.rng.randint(5, 12)
        self.character.stats.wealth += pay
        self.character.stats.health = max(0, self.character.stats.health - 3)
        self._emit("[Sistem] Kamu bekerja seharian sebagai buruh. +%d Batu Spiritual. -3 Health." % pay)

    def _take_pill(self):
        cost = 30
        if self.character.stats.wealth < cost:
            self._emit("[Sistem] Batu Spiritual tidak cukup (butuh %d, punya %d)." % (cost, self.character.stats.wealth))
            return
        self.character.stats.wealth -= cost
        self.character.stats.sanity = min(100, self.character.stats.sanity + 20)
        self.character.stats.health = min(self.character.stats.max_health, self.character.stats.health + 10)
        self._emit("[Sistem] Pil Penenang ditelan. -%d Batu Spiritual. +20 Sanity. +10 Health." % cost)

    def _age_up(self):
        self.world_year += 1
        lines = age_one_year(self.character, self.rng)
        self._emit("[Sistem] Umur bertambah. Sekarang %d tahun (%s)." % (self.character.age, self.character.realm_label()))
        for line in lines:
            self._emit(line)

    def _breakthrough(self):
        realm = self.character.realm
        need = BREAKTHROUGH_QI.get(realm, 40)
        if self.character.stats.qi < need:
            self._emit("[Sistem] Qi tidak cukup (butuh %d, punya %d)." % (need, self.character.stats.qi))
            return

        self.character.stats.qi -= need
        forced = self.character.flags.get("breakthrough_always")
        if forced is None:
            forced = self.rng.chance(self._breakthrough_chance())

        if forced:
            self._advance_stage()
            self._emit("[Sistem] Dinding ranah retak. Kau naik ke %s." % self.character.realm_label())
        else:
            loss = self.rng.randint(8, 16)
            self.character.stats.sanity = max(0, self.character.stats.sanity - loss)
            self.character.stats.health = max(0, self.character.stats.health - loss // 2)
            self._emit(
                "[Sistem] Qi mengamuk di meridian dan berbalik menghantam jiwamu. -%d Sanity. -%d Health. Kau gagal."
                % (loss, loss // 2)
            )

    def _breakthrough_chance(self):
        base = 45.0
        base += (self.character.cultivation_multiplier() - 1.0) * 12.0
        base += self.character.stats.intelligence * 0.3
        base -= max(0, self.character.age - lifespan(self.character)) * 2.0
        return max(5.0, min(92.0, base))

    def _advance_stage(self):
        realm = REALMS[self.character.realm]
        if self.character.stage < realm["stages"]:
            self.character.stage += 1
            return
        index = REALM_ORDER.index(self.character.realm)
        if index + 1 < len(REALM_ORDER):
            self.character.realm = REALM_ORDER[index + 1]
            self.character.stage = 1
        self.character.stats.max_qi = int(self.character.stats.max_qi * 1.5) + 50

    def _maybe_event(self, action):
        if action == "breakthrough":
            return
        if not self.rng.chance(EVENT_CHANCE):
            return
        event = pick_event(self.rng)
        self._emit("[Event] " + event["text"])
        deltas = apply_event(self.character, event)
        summary = format_deltas(deltas)
        if summary:
            self._emit(summary)

    def _check_end(self):
        status = status_of(self.character)
        if status == "dead":
            self.game_over = True
            self._emit("[Sistem] Health mencapai 0. Perjalanan berakhir di tahun ke-%d." % self.character.age)
        elif status == "insane":
            self.game_over = True
            self._emit("[Sistem] Sanity mencapai 0. Kau menatap sesuatu yang tak seharusnya kau lihat. Perjalanan berakhir.")

    game_over = False
