"""Story registry: the list of worlds this engine can load.

A story module lives in `stories/<key>/` and exposes the same four seams:
`state.new_character`, `game.Game`, `save.build_payload/character_from_payload`,
and (optionally) the UI pieces in `ui`/`web`. Anything a story does not implement
is reported as unavailable rather than crashing the launcher.
"""

import importlib

CULTIVATION = "cultivation"

STORIES = [
    {
        "key": "cultivation",
        "name": "Kultivasi",
        "tagline": "Qi, ranah, dan langit yang tidak peduli.",
        "status": "available",
        "module": "stories.cultivation",
        "locale": "Sekte Azure Cloud, Desa Fajar",
    },
    {
        "key": "fantasy",
        "name": "Fantasi",
        "tagline": "Kerajaan, sihir, dan perang yang belum usai.",
        "status": "soon",
        "module": None,
        "locale": None,
    },
    {
        "key": "cosmic_horror",
        "name": "Cosmic Horror",
        "tagline": "Sesuatu di luar sana sedang menghitung.",
        "status": "soon",
        "module": None,
        "locale": None,
    },
]

DEFAULT_STORY = CULTIVATION


def all_stories():
    return list(STORIES)


def available_stories():
    return [story for story in STORIES if story["status"] == "available"]


def get(key):
    for story in STORIES:
        if story["key"] == key:
            return story
    raise KeyError(key)


def is_available(key):
    try:
        return get(key)["status"] == "available"
    except KeyError:
        return False


def load_module(key):
    """Import the story package, or None when the story is not implemented yet.

    Submodules are imported so callers can reach `module.game.Game` without knowing
    which files a story happens to have.
    """
    story = get(key)
    if not story["module"]:
        return None
    package = importlib.import_module(story["module"])
    for submodule in ("state", "events", "items", "game", "save", "rng", "ui"):
        try:
            importlib.import_module("%s.%s" % (story["module"], submodule))
        except ModuleNotFoundError:
            continue
    return package


def resolve(key):
    """Key that should actually be played: requested if available, else the default."""
    return key if is_available(key) else DEFAULT_STORY
