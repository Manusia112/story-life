"""Save/load for save.json with atomic replacement.

Autosave runs after every action, so a crash mid-write must never leave a truncated
save.json. We write to a sibling temp file, fsync, then os.replace().
"""

import json
import os
import tempfile
from pathlib import Path


def save_game(payload, path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    handle = tempfile.NamedTemporaryFile(
        "w",
        encoding="utf-8",
        dir=str(path.parent),
        prefix=path.name + ".",
        suffix=".tmp",
        delete=False,
    )
    try:
        with handle:
            json.dump(payload, handle, ensure_ascii=False, indent=2)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(handle.name, path)
    except BaseException:
        try:
            os.unlink(handle.name)
        except OSError:
            pass
        raise
    return path


def load_game(path):
    path = Path(path)
    if not path.exists():
        return None
    try:
        with path.open(encoding="utf-8") as handle:
            return json.load(handle)
    except (json.JSONDecodeError, UnicodeDecodeError, OSError):
        return None


def build_payload(character, history, world_year=1):
    return {
        "player": character.to_dict(),
        "world": {"year": world_year, "location": character.location},
        "history": list(history),
    }


def character_from_payload(payload):
    from stories.cultivation.state import Character

    world = payload.get("world") or {}
    return Character.from_dict(payload["player"], location=world.get("location"))
