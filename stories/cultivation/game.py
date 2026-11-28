"""Game loop: time, actions, the breakthrough gate, events and autosave.

An action never resolves an event on its own. `do_action` may leave a pending event on
`self.pending_event`; the caller shows the prose, the player picks, and
`resolve_event` applies it. That keeps the CLI free to render before it asks.
"""

from stories.cultivation import karma
from stories.cultivation.events import pick_event, resolve_choice
from stories.cultivation.items import buy_item, consume_item, item_label
from stories.cultivation.save import build_payload, save_game
from stories.cultivation.state import (
    REALM_ORDER,
    age_one_year,
    check_lifespan,
    is_alive,
    is_final_realm,
    qi_per_stage,
    status_of,
)

MEDITATION_SANITY_COST = 2
EVENT_ACTIONS = {"age_up", "forage"}
MAX_HISTORY = 60

STIPEND_INTERVAL = 10
STIPEND_BACKGROUND = "Sect Disciple"

BREAKTHROUGH_GAIN = {"max_qi": 1.5, "max_health": 20}
FAILED_BREAKTHROUGH_SANITY = 12
FAILED_BREAKTHROUGH_HEALTH = 8


class Game:
    def __init__(self, character, rng, save_path, history=None, world_year=1):
        self.character = character
        self.rng = rng
        self.save_path = save_path
        self.history = list(history or [])
        self.world_year = world_year
        self.log = []
        self.pending_event = None
        self.game_over = not is_alive(character)

    def do_action(self, action):
        self.log = []
        self.pending_event = None

        if not is_alive(self.character):
            self.game_over = True
            return self._emit("[Sistem] Perjalanan berakhir. Tubuh ini tidak lagi bisa bergerak.")

        handlers = {
            "meditate": self._meditate,
            "work": self._work,
            "study": self._study,
            "forage": self._forage,
            "train_body": self._train_body,
            "age_up": self._age_up,
        }

        if action.startswith("consume:"):
            for line in consume_item(self.character, action.split(":", 1)[1]):
                self._emit(line)
            self._check_end()
            self._autosave()
            return self.log

        if action.startswith("buy:"):
            for line in buy_item(self.character, action.split(":", 1)[1]):
                self._emit(line)
            self._check_end()
            self._autosave()
            return self.log

        handler = handlers.get(action)
        if handler is None:
            return self._emit("[Sistem] Perintah '%s' tidak dikenal." % action)

        handler()
        if action in EVENT_ACTIONS and not self.game_over:
            self._trigger_event()
        self._check_end()
        self._autosave()
        return self.log

    def resolve_event(self, choice_key):
        event = self.pending_event
        if event is None:
            return self._emit("[Sistem] Tidak ada event yang sedang berjalan.")
        self.log = []
        lines = resolve_choice(self.character, event, choice_key, self.rng)
        self.pending_event = None
        for line in lines:
            self._emit(line)
        self._check_end()
        self._autosave()
        return self.log

    def pending_breakthrough(self):
        if not is_alive(self.character) or is_final_realm(self.character):
            return False
        return self.character.stats.qi >= qi_per_stage(self.character)

    def attempt_breakthrough(self):
        self.log = []
        if not self.pending_breakthrough():
            need = qi_per_stage(self.character)
            return self._emit(
                "[Sistem] Qi belum cukup untuk breakthrough (butuh %d, punya %d)."
                % (need, self.character.stats.qi)
            )

        forced = self.character.flags.get("breakthrough_always")
        if forced is None:
            forced = self.rng.chance(self._breakthrough_chance())

        max_qi_before = self.character.stats.max_qi
        if forced:
            self._advance_stage()
            self._emit("[Sistem] Dinding ranah retak. Kau naik ke %s." % self.character.realm_label())
            self._emit(
                "[Sistem] Max Qi %d -> %d. Max Health %d -> %d."
                % (
                    max_qi_before,
                    self.character.stats.max_qi,
                    self.character.stats.max_health - BREAKTHROUGH_GAIN["max_health"],
                    self.character.stats.max_health,
                )
            )
        else:
            lost = self.character.stats.qi // 2
            self.character.stats.qi = lost
            self.character.stats.health = max(0, self.character.stats.health - FAILED_BREAKTHROUGH_HEALTH)
            self.character.stats.sanity = max(0, self.character.stats.sanity - FAILED_BREAKTHROUGH_SANITY)
            self._emit(
                "[Sistem] Kegagalan! Qi mengamuk lalu buyar. Qi -%d, Health -%d, Sanity -%d."
                % (lost, FAILED_BREAKTHROUGH_HEALTH, FAILED_BREAKTHROUGH_SANITY)
            )

        self._check_end()
        self._autosave()
        return self.log

    def _emit(self, line):
        self.log.append(line)
        self.history.append(line)
        del self.history[:-MAX_HISTORY]
        return self.log

    def _autosave(self):
        save_game(build_payload(self.character, self.history, self.world_year), self.save_path)

    def _meditate(self):
        gain = self.character.meditation_gain()
        self.character.stats.qi += gain
        self.character.stats.sanity = max(0, self.character.stats.sanity - MEDITATION_SANITY_COST)
        self._emit(
            "[Sistem] Kamu bermeditasi dalam kesunyian. +%d Qi (%s). -%d Sanity."
            % (gain, self.character.root_quality, MEDITATION_SANITY_COST)
        )

    def _work(self):
        pay = self.rng.randint(5, 12)
        cost = self.rng.randint(3, 6)
        self.character.stats.wealth += pay
        self.character.stats.health = max(0, self.character.stats.health - cost)
        self._emit("[Sistem] Bekerja seharian sebagai buruh. +%d Batu Spiritual. -%d Health." % (pay, cost))

    def _study(self):
        gain = self.rng.randint(1, 3)
        self.character.stats.intelligence += gain
        self.character.stats.sanity = max(0, self.character.stats.sanity - 1)
        self._emit("[Sistem] Kau membaca gulungan tua sampai matamu perih. +%d Intelligence." % gain)

    def _forage(self):
        self._emit("[Sistem] Kau menyusuri lereng bukit mencari ramuan liar.")

    def _train_body(self):
        gain = self.rng.randint(1, 3)
        self.character.stats.strength += gain
        self.character.stats.health = max(0, self.character.stats.health - 4)
        self._emit("[Sistem] Kau melatih tubuh sampai otot bergetar. +%d Strength. -4 Health." % gain)

    def _age_up(self):
        self.world_year += 1
        age_one_year(self.character)
        self._emit(
            "[Sistem] Umur +1. Sekarang %d tahun (%s)."
            % (self.character.age, self.character.realm_label())
        )
        for line in check_lifespan(self.character):
            self._emit(line)
        self._pay_sect_stipend()

    def _pay_sect_stipend(self):
        if self.character.background != STIPEND_BACKGROUND:
            return
        if self.character.age % STIPEND_INTERVAL:
            return
        pill = self.rng.choice(["pil_pemulih", "pil_qi", "pil_penenang"])
        self.character.inventory.append(pill)
        self._emit("[Sekte] Kamu menerima jatah bulanan: %s." % item_label(pill))

    def _trigger_event(self):
        event = karma.karma_event(self.rng, self.character) or pick_event(self.rng, self.character)
        self.pending_event = event
        self._emit("[Event] " + event["text"])

    def _breakthrough_chance(self):
        chance = 40.0 + self.character.stats.intelligence * 0.5
        chance += (self.character.cultivation_multiplier() - 1.0) * 10.0
        return max(10.0, min(90.0, chance))

    def _advance_stage(self):
        realm = self.character.realm_data()
        gain = BREAKTHROUGH_GAIN

        if self.character.stage < realm["stages"]:
            self.character.stage += 1
        else:
            index = REALM_ORDER.index(self.character.realm)
            if index + 1 < len(REALM_ORDER):
                self.character.realm = REALM_ORDER[index + 1]
                self.character.stage = 1

        stats = self.character.stats
        stats.max_qi = int(stats.max_qi * gain["max_qi"]) + 50
        stats.max_health += gain["max_health"]
        stats.health = min(stats.max_health, stats.health + gain["max_health"])
        stats.qi = 0

    def _check_end(self):
        status = status_of(self.character)
        if status == "dead":
            self.game_over = True
            self._emit(
                "[Sistem] Health mencapai 0. Perjalanan berakhir di usia %d tahun." % self.character.age
            )
        elif status == "insane":
            self.game_over = True
            self._emit(
                "[Sistem] Sanity mencapai 0. Kau menatap sesuatu yang tidak seharusnya kau lihat. Perjalanan berakhir."
            )
