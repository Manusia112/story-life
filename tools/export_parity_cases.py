"""Export parity cases from the Python build for the Godot spike.

Each case is "starting state + choice -> ending state" with the random elements pinned
(fixed root, fixed event), so the comparison is about rules, not about whether two
different RNG implementations happen to agree.
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from stories.cultivation.events import EVENT_POOL, event_available  # noqa: E402
from stories.cultivation.state import (  # noqa: E402
    CULTIVATION_REALMS,
    lifespan,
    new_character,
)
from stories.cultivation.rng import Rng  # noqa: E402

OUT = ROOT.parent / "godot_spike" / "data" / "parity_cases.json"


def base(seed="parity", background="Sect Disciple", quality="Palsu", element="Api"):
    c = new_character("Test", background, Rng(seed))
    c.root_quality = quality
    c.root_element = element
    return c


def snap(c):
    s = c.stats
    return {
        "age": c.age,
        "realm": c.realm,
        "stage": c.stage,
        "alive": s.health > 0 and s.sanity > 0,
        "stats": {
            "health": s.health,
            "max_health": s.max_health,
            "qi": s.qi,
            "max_qi": s.max_qi,
            "sanity": s.sanity,
            "strength": s.strength,
            "intelligence": s.intelligence,
            "charisma": s.charisma,
            "wealth": s.wealth,
        },
        "inventory": list(c.inventory),
    }


def event_by_id(event_id):
    for event in EVENT_POOL:
        if event["id"] == event_id:
            return event
    raise KeyError(event_id)


def apply_choice(c, event, key):
    from stories.cultivation.events import resolve_choice

    resolve_choice(c, event, key, Rng("parity-resolve"))


def meditation(c, times=1):
    gain = c.meditation_gain()
    for _ in range(times):
        c.stats.qi += gain
        c.stats.sanity = max(0, c.stats.sanity - 2)


def cases():
    out = []

    # --- lifespan table per realm (pure rule, no randomness)
    for realm in ["Fana", "Qi Refining", "Foundation Establishment", "Core Formation"]:
        c = base()
        c.realm = realm
        c.stage = 1
        out.append(
            {
                "name": "lifespan_%s" % realm.replace(" ", "_").lower(),
                "kind": "value",
                "probe": "lifespan",
                "input": {"realm": realm, "stage": 1},
                "expected": lifespan(c),
            }
        )

    # --- meditation gain per root grade
    for grade in ["Palsu", "Kuning", "Mistik", "Bumi", "Langit", "Chaos"]:
        c = base(quality=grade)
        out.append(
            {
                "name": "meditation_%s" % grade.lower(),
                "kind": "value",
                "probe": "meditation_gain",
                "input": {"root_quality": grade},
                "expected": c.meditation_gain(),
            }
        )

    # --- meditation applied 3 times
    c = base(quality="Kuning")
    meditation(c, 3)
    out.append(
        {
            "name": "meditate_thrice_kuning",
            "kind": "state",
            "steps": [{"action": "meditate"}] * 3,
            "input": {"root_quality": "Kuning"},
            "expected": snap(c),
        }
    )

    # --- ageing within and past lifespan
    c = base()
    c.age = 79
    from stories.cultivation.state import age_one_year, check_lifespan

    age_one_year(c)
    check_lifespan(c)
    out.append(
        {
            "name": "age_up_to_80_no_drain",
            "kind": "state",
            "steps": [{"action": "age_up"}],
            "input": {"age": 79},
            "expected": snap(c),
        }
    )

    c = base()
    c.age = 80
    age_one_year(c)
    check_lifespan(c)
    out.append(
        {
            "name": "age_up_to_81_drains",
            "kind": "state",
            "steps": [{"action": "age_up"}],
            "input": {"age": 80},
            "expected": snap(c),
        }
    )

    # --- choice effects (pinned events, no randomness)
    choice_cases = [
        ("arrogant_senior", "lawan"),
        ("arrogant_senior", "hindar"),
        ("rusty_sword", "ambil"),
        ("rusty_sword", "biarkan"),
        ("market_brawl", "bela"),
        ("market_brawl", "lewat"),
        ("karma_child", "tolong"),
        ("karma_child", "lewat"),
        ("medicine_garden", "petik"),
        ("medicine_garden", "amati"),
    ]
    for event_id, key in choice_cases:
        c = base()
        event = event_by_id(event_id)
        apply_choice(c, event, key)
        out.append(
            {
                "name": "choice_%s_%s" % (event_id, key),
                "kind": "state",
                "steps": [{"event": event_id, "choice": key}],
                "input": {},
                "expected": snap(c),
            }
        )

    # --- gating: which events are available
    gating = []
    for background in ["Sect Disciple", "Rogue Cultivator"]:
        for realm in ["Fana", "Core Formation"]:
            c = base(background=background)
            c.realm = realm
            available = sorted(e["id"] for e in EVENT_POOL if event_available(e, c))
            gating.append(
                {
                    "name": "gating_%s_%s" % (background.split()[0].lower(), realm.replace(" ", "_").lower()),
                    "kind": "list",
                    "probe": "available_events",
                    "input": {"background": background, "realm": realm},
                    "expected": available,
                }
            )

    return out + gating


def main():
    data = cases()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print("wrote %s with %d cases" % (OUT, len(data)))
    for entry in data:
        print("  %-42s %-6s" % (entry["name"], entry["kind"]))


if __name__ == "__main__":
    main()
