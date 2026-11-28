"""Engine-level save metadata.

The story modules own `player`/`world`/`history`. The engine owns `meta.active_story`
and the RNG cursor, because those must survive switching worlds without touching a
story's schema.

Every function takes the save module to use, so the core never imports a specific
story. Callers pass `stories.cultivation.save` today; a future story passes its own.
"""

import os
from pathlib import Path

from core import stories as story_registry


def read_engine_meta(payload):
    meta = (payload or {}).get("meta") or {}
    key = meta.get("active_story") or story_registry.DEFAULT_STORY
    return {"active_story": story_registry.resolve(key), "requested_story": key}


def write_engine_meta(payload, key):
    payload = dict(payload or {})
    meta = dict(payload.get("meta") or {})
    meta["active_story"] = story_registry.resolve(key)
    payload["meta"] = meta
    return payload


def blank_payload(key):
    return {
        "player": None,
        "world": {"year": 1, "location": None},
        "history": [],
        "meta": {"active_story": story_registry.resolve(key)},
    }


def active_story(save_path, save_module):
    payload = save_module.load_game(save_path)
    return read_engine_meta(payload)["active_story"]


def set_active_story(save_path, key, save_module):
    payload = save_module.load_game(save_path) or blank_payload(key)
    payload = write_engine_meta(payload, key)
    save_module.save_game(payload, save_path)
    return payload["meta"]["active_story"]


def save_path_from_env(default_path):
    return Path(os.environ.get("XIANXIA_SAVE") or default_path)
