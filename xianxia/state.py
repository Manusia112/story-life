"""Character model: statistics, spiritual root, realms and aging.

Realm table follows A Record of a Mortal's Journey: Qi Refining has 13 layers, and
Foundation / Core Formation / Nascent Soul each have early-middle-late stages.
Lifespan bonuses stack realm to realm, exactly as the novel's cultivators outlive
mortals only by climbing.
"""

from dataclasses import dataclass, field

STATUS_ALIVE = "alive"
STATUS_DEAD = "dead"
STATUS_INSANE = "insane"

ELEMENTS = ["Api", "Air", "Kayu", "Logam", "Tanah", "Petir", "Angin", "Es"]

ROOT_QUALITIES = ["Pseudo", "Kuning", "Mistik", "Bumi", "Langit", "Chaos"]

ROOT_WEIGHTS = {
    "Pseudo": 40.0,
    "Kuning": 28.0,
    "Mistik": 18.0,
    "Bumi": 9.0,
    "Langit": 4.4,
    "Chaos": 0.6,
}

ROOT_CULTIVATION = {
    "Pseudo": 0.6,
    "Kuning": 1.0,
    "Mistik": 1.5,
    "Bumi": 2.2,
    "Langit": 3.2,
    "Chaos": 5.0,
}

BASE_LIFESPAN = 80

REALMS = {
    "mortal": {"name": "Fana", "label": "Fana", "stages": 1, "bonus_per_stage": 0},
    "qi_refining": {"name": "Qi Refining", "label": "Qi Refining", "stages": 13, "bonus_per_stage": 20},
    "foundation": {"name": "Foundation Establishment", "label": "Foundation", "stages": 3, "bonus_per_stage": 200},
    "core_formation": {"name": "Core Formation", "label": "Core Formation", "stages": 3, "bonus_per_stage": 500},
    "nascent_soul": {"name": "Nascent Soul", "label": "Nascent Soul", "stages": 3, "bonus_per_stage": 1000},
}

REALM_ORDER = ["mortal", "qi_refining", "foundation", "core_formation", "nascent_soul"]

STAGE_LABELS = {1: "Awal", 2: "Tengah", 3: "Akhir"}

START_LOCATIONS = {
    "Sect Disciple": "Sekte Azure Cloud",
    "Rogue Cultivator": "Desa Fajar",
}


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
    realm: str = "mortal"
    stage: int = 1
    root_element: str = "Api"
    root_quality: str = "Kuning"
    stats: Stats = field(default_factory=Stats)
    inventory: list = field(default_factory=list)
    flags: dict = field(default_factory=dict)

    def cultivation_multiplier(self):
        return ROOT_CULTIVATION.get(self.root_quality, 1.0)

    def realm_label(self):
        realm = REALMS.get(self.realm, REALMS["mortal"])
        if realm["stages"] == 1:
            return realm["label"]
        if realm["stages"] == 13:
            return "%s Lapisan %d" % (realm["label"], self.stage)
        return "%s %s" % (realm["label"], STAGE_LABELS.get(self.stage, "Awal"))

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
            "flags": flags,
        }

    @classmethod
    def from_dict(cls, data, location=None):
        realm = data.get("realm") or {}
        root = data.get("spiritual_root") or {}
        flags = dict(data.get("flags") or {})
        background = flags.pop("background", "Rogue Cultivator")
        return cls(
            name=data.get("name", "Tanpa Nama"),
            background=background,
            gender=data.get("gender", "Pria"),
            age=data.get("age", 16),
            location=location or START_LOCATIONS.get(background, "Desa Fajar"),
            realm=realm.get("name", "mortal"),
            stage=realm.get("stage", 1),
            root_element=root.get("element", "Api"),
            root_quality=root.get("grade", "Kuning"),
            stats=Stats.from_dict(data.get("stats")),
            inventory=list(data.get("inventory") or []),
            flags=flags,
        )


def _roll_root(rng):
    roll = rng.random() * 100.0
    cumulative = 0.0
    for grade in ROOT_QUALITIES:
        cumulative += ROOT_WEIGHTS[grade]
        if roll < cumulative:
            return rng.choice(ELEMENTS), grade
    return rng.choice(ELEMENTS), "Pseudo"


def new_character(name, background, rng, gender="Pria"):
    element, grade = _roll_root(rng)
    return Character(
        name=name,
        background=background,
        gender=gender,
        age=16,
        location=START_LOCATIONS.get(background, "Desa Fajar"),
        realm="mortal",
        stage=1,
        root_element=element,
        root_quality=grade,
        stats=Stats(),
        inventory=[],
        flags={},
    )


def lifespan(character):
    total = BASE_LIFESPAN
    for realm_key in REALM_ORDER:
        if realm_key == "mortal":
            if character.realm == "mortal":
                break
            continue
        realm = REALMS[realm_key]
        if character.realm == realm_key:
            total += character.stage * realm["bonus_per_stage"]
            break
        total += realm["stages"] * realm["bonus_per_stage"]
    return total


def age_one_year(character, rng=None):
    character.age += 1
    limit = lifespan(character)
    if character.age <= limit:
        return []

    excess = character.age - limit
    drain = 5 + excess * 2
    character.stats.health = max(0, character.stats.health - drain)
    return [
        "[Sistem] Tahun ke-%d. Tubuhmu menua melewati batas ranahmu. -%d Health." % (character.age, drain)
    ]


def status_of(character):
    if character.stats.health <= 0:
        return STATUS_DEAD
    if character.stats.sanity <= 0:
        return STATUS_INSANE
    return STATUS_ALIVE


def is_alive(character):
    return status_of(character) == STATUS_ALIVE
