"""Character model: statistics, spiritual root, cultivation realms, time and aging.

Realm ladder follows A Record of a Mortal's Journey: Qi Refining has 13 layers, and
Foundation / Core Formation each have awal-tengah-akhir. Lifespan bonuses stack, so
outliving mortals is a consequence of climbing, not a separate stat.
"""

from dataclasses import dataclass, field

STATUS_ALIVE = "alive"
STATUS_DEAD = "dead"
STATUS_INSANE = "insane"

BASE_LIFESPAN = 80

ELEMENTS = ["Api", "Air", "Kayu", "Logam", "Tanah", "Petir", "Angin", "Es"]

ROOT_QUALITIES = ["Palsu", "Kuning", "Mistik", "Bumi", "Langit", "Chaos"]

ROOT_WEIGHTS = {
    "Palsu": 40.0,
    "Kuning": 28.0,
    "Mistik": 18.0,
    "Bumi": 9.0,
    "Langit": 4.4,
    "Chaos": 0.6,
}

# Qi gained per meditation, keyed by talent. The gap between Palsu and Chaos is the
# whole point of the root system: a Chaos root climbs in months what Palsu needs years for.
MEDITATION_GAIN = {
    "Palsu": 5,
    "Kuning": 15,
    "Mistik": 25,
    "Bumi": 35,
    "Langit": 50,
    "Chaos": 70,
}

ROOT_CULTIVATION = {
    "Palsu": 0.6,
    "Kuning": 1.0,
    "Mistik": 1.6,
    "Bumi": 2.3,
    "Langit": 3.5,
    "Chaos": 5.5,
}

CULTIVATION_REALMS = {
    "Fana": {
        "stages": 1,
        "qi_per_stage": 100,
        "lifespan_bonus": 0,
        "stage_style": "plain",
    },
    "Qi Refining": {
        "stages": 13,
        "qi_per_stage": 100,
        "lifespan_bonus": 20,
        "stage_style": "layer",
    },
    "Foundation Establishment": {
        "stages": 3,
        "qi_per_stage": 1000,
        "lifespan_bonus": 200,
        "stage_style": "stage",
    },
    "Core Formation": {
        "stages": 3,
        "qi_per_stage": 5000,
        "lifespan_bonus": 500,
        "stage_style": "stage",
    },
}

REALM_ORDER = ["Fana", "Qi Refining", "Foundation Establishment", "Core Formation"]

STAGE_LABELS = {1: "Awal", 2: "Tengah", 3: "Akhir"}

LEGACY_REALM_NAMES = {
    "mortal": "Fana",
    "qi_refining": "Qi Refining",
    "foundation": "Foundation Establishment",
    "core_formation": "Core Formation",
    "nascent_soul": "Nascent Soul",
}

LEGACY_ROOT_NAMES = {"Pseudo": "Palsu"}

START_LOCATIONS = {
    "Sect Disciple": "Sekte Azure Cloud",
    "Rogue Cultivator": "Desa Fajar",
}

DRAIN_BASE = 15
DRAIN_PER_EXTRA_YEAR = 5


@dataclass
class Stats:
    health: int = 100
    max_health: int = 100
    qi: int = 0
    max_qi: int = 100
    sanity: int = 100
    strength: int = 10
    intelligence: int = 10
    charisma: int = 10
    wealth: int = 20

    def to_dict(self):
        return {
            "health": self.health,
            "max_health": self.max_health,
            "qi": self.qi,
            "max_qi": self.max_qi,
            "sanity": self.sanity,
            "strength": self.strength,
            "intelligence": self.intelligence,
            "charisma": self.charisma,
            "wealth": self.wealth,
        }

    @classmethod
    def from_dict(cls, data):
        stats = cls()
        for key, value in (data or {}).items():
            if hasattr(stats, key):
                setattr(stats, key, value)
        return stats


@dataclass
class Character:
    name: str
    background: str
    gender: str = "Pria"
    age: int = 16
    location: str = "Sekte Azure Cloud"
    realm: str = "Fana"
    stage: int = 1
    root_element: str = "Api"
    root_quality: str = "Kuning"
    stats: Stats = field(default_factory=Stats)
    inventory: list = field(default_factory=list)
    flags: dict = field(default_factory=dict)
    hidden_stats: dict = field(default_factory=lambda: {"karma_baik": 0, "karma_jahat": 0})

    def cultivation_multiplier(self):
        return ROOT_CULTIVATION.get(self.root_quality, 1.0)

    def meditation_gain(self):
        return MEDITATION_GAIN.get(self.root_quality, 15)

    def realm_data(self):
        return CULTIVATION_REALMS.get(self.realm, CULTIVATION_REALMS["Fana"])

    def realm_label(self):
        realm = self.realm_data()
        style = realm["stage_style"]
        if style == "plain":
            return self.realm
        if style == "layer":
            return "%s Lapisan %d" % (self.realm, self.stage)
        return "%s %s" % (self.realm, STAGE_LABELS.get(self.stage, "Awal"))

    def to_dict(self):
        flags = dict(self.flags)
        flags["background"] = self.background
        return {
            "name": self.name,
            "gender": self.gender,
            "age": self.age,
            "stats": self.stats.to_dict(),
            "realm": {"name": self.realm, "stage": self.stage},
            "spiritual_root": {"element": self.root_element, "grade": self.root_quality},
            "inventory": list(self.inventory),
            "hidden_stats": dict(self.hidden_stats),
            "flags": flags,
        }

    @classmethod
    def from_dict(cls, data, location=None):
        realm = data.get("realm") or {}
        root = data.get("spiritual_root") or {}
        flags = dict(data.get("flags") or {})
        background = flags.pop("background", "Rogue Cultivator")
        realm_name = realm.get("name", "Fana")
        realm_name = LEGACY_REALM_NAMES.get(realm_name, realm_name)
        grade = root.get("grade", "Kuning")
        grade = LEGACY_ROOT_NAMES.get(grade, grade)
        return cls(
            name=data.get("name", "Tanpa Nama"),
            background=background,
            gender=data.get("gender", "Pria"),
            age=data.get("age", 16),
            location=location or START_LOCATIONS.get(background, "Desa Fajar"),
            realm=realm_name,
            stage=realm.get("stage", 1),
            root_element=root.get("element", "Api"),
            root_quality=grade,
            stats=Stats.from_dict(data.get("stats")),
            inventory=_migrate_inventory(data.get("inventory")),
            flags=flags,
            hidden_stats=_migrate_hidden(data.get("hidden_stats")),
        )


def _migrate_inventory(raw):
    """Old saves stored display names ("Pil Qi"); new ones store catalog ids."""
    from stories.cultivation.items import LEGACY_ITEM_NAMES

    entries = []
    for entry in raw or []:
        if not isinstance(entry, str):
            continue
        entries.append(LEGACY_ITEM_NAMES.get(entry, entry))
    return entries


def _migrate_hidden(raw):
    """Karma arrived in M4; older saves simply have none and start even."""
    ledger = {"karma_baik": 0, "karma_jahat": 0}
    for key in ledger:
        value = (raw or {}).get(key, 0)
        try:
            ledger[key] = int(value)
        except (TypeError, ValueError):
            ledger[key] = 0
    return ledger


def _roll_root(rng):
    grades = list(ROOT_WEIGHTS)
    weights = [ROOT_WEIGHTS[g] for g in grades]
    return rng.choice(ELEMENTS), rng.weighted(grades, weights)


def new_character(name, background, rng, gender="Pria"):
    element, grade = _roll_root(rng)
    return Character(
        name=name,
        background=background,
        gender=gender,
        age=16,
        location=START_LOCATIONS.get(background, "Desa Fajar"),
        realm="Fana",
        stage=1,
        root_element=element,
        root_quality=grade,
        stats=Stats(),
        inventory=[],
        flags={},
    )


def qi_per_stage(character):
    return character.realm_data()["qi_per_stage"]


def is_final_realm(character):
    realm = character.realm_data()
    return character.realm == REALM_ORDER[-1] and character.stage >= realm["stages"]


def lifespan(character):
    total = BASE_LIFESPAN
    for realm_name in REALM_ORDER:
        total += CULTIVATION_REALMS[realm_name]["lifespan_bonus"]
        if realm_name == character.realm:
            break
    return total


def check_lifespan(character):
    limit = lifespan(character)
    if character.age <= limit:
        return []

    excess = character.age - limit
    drain = DRAIN_BASE + excess * DRAIN_PER_EXTRA_YEAR
    character.stats.health = max(0, character.stats.health - drain)
    return [
        "[Sistem] Umurmu %d tahun, melewati batas ranah (%d). Tubuh membusuk dari dalam. -%d Health."
        % (character.age, limit, drain)
    ]


def age_one_year(character):
    character.age += 1
    return []


def status_of(character):
    if character.stats.health <= 0:
        return STATUS_DEAD
    if character.stats.sanity <= 0:
        return STATUS_INSANE
    return STATUS_ALIVE


def is_alive(character):
    return status_of(character) == STATUS_ALIVE
