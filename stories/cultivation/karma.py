"""Hidden karma in the Er Gen register: the heavens keep a ledger the player never reads.

Two counters, `karma_baik` and `karma_jahat`, live in `character.hidden_stats` and are
written to the save but never rendered. They only surface as consequences: once either
passes the threshold, the world starts answering — a blessing for the merciful, a blade
for the cruel.
"""

GOOD = "karma_baik"
EVIL = "karma_jahat"

THRESHOLD = 5
CHANCE = 20.0

KARMA_KEYS = (GOOD, EVIL)

GOOD_EVENT_ID = "heavenly_blessing"
EVIL_EVENT_ID = "vengeful_enemy"


def blank():
    return {GOOD: 0, EVIL: 0}


def normalize(raw):
    ledger = blank()
    for key in KARMA_KEYS:
        value = (raw or {}).get(key, 0)
        try:
            ledger[key] = int(value)
        except (TypeError, ValueError):
            ledger[key] = 0
    return ledger


def add(character, key, amount=1):
    if key not in KARMA_KEYS:
        raise KeyError(key)
    current = character.hidden_stats.get(key, 0)
    character.hidden_stats[key] = current + amount
    return character.hidden_stats[key]


def add_good(character, amount=1):
    return add(character, GOOD, amount)


def add_evil(character, amount=1):
    return add(character, EVIL, amount)


def tier(character, key):
    """0 = below the threshold, 1 = the heavens have noticed."""
    return 1 if character.hidden_stats.get(key, 0) >= THRESHOLD else 0


def is_marked(character):
    return tier(character, GOOD) or tier(character, EVIL)


def _events_by_id():
    from stories.cultivation.events import EVENT_POOL

    return {event["id"]: event for event in EVENT_POOL}


def eligible(character):
    """Karma events the character has earned, in a stable order."""
    pool = _events_by_id()
    found = []
    if tier(character, EVIL):
        found.append(pool[EVIL_EVENT_ID])
    if tier(character, GOOD):
        found.append(pool[GOOD_EVENT_ID])
    return found


def karma_event(rng, character, force=False):
    """Roll the karma modifier. Returns an event, or None for 'nothing happens'."""
    pool = eligible(character)
    if not pool:
        return None
    if not force and not rng.chance(CHANCE):
        return None
    return rng.choice(pool)


def apply_choice_karma(character, choice):
    """Apply a choice's `karma` tag, returning a hint line for the player.

    The line deliberately never names the counter: the player should feel the scale
    tilt, not read a number.
    """
    tag = choice.get("karma")
    if tag not in ("baik", "jahat"):
        return None
    if tag == "baik":
        add_good(character)
        return "[Sistem] Sesuatu di dadamu terasa lebih ringan, seolah beban yang tak kau sadari telah diangkat."
    add_evil(character)
    return "[Sistem] Sesuatu di dadamu terasa lebih berat. Malam ini tidurmu tidak akan tenang."
