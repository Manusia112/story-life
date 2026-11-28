"""Export event and background art prompts into assets/images/ for the art pipeline.

Run after editing `xianxia/image_prompts.py`:

    python3 tools/export_prompts.py

Writes `assets/images/events/prompts.json` and `assets/images/backgrounds/prompts.json`,
each entry holding the prompt and the filename the image should be saved as, so a later
UI can look up art by event id without guessing.
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from stories.cultivation.events import EVENT_POOL  # noqa: E402
from stories.cultivation.image_prompts import BACKGROUNDS, PROMPTS  # noqa: E402

NEGATIVE = (
    "photorealistic, 3d render, watermark, text, signature, extra limbs, "
    "low detail, blurry, modern objects, western fantasy armour"
)


def event_entries():
    entries = {}
    for event in EVENT_POOL:
        prompt = event.get("image_prompt") or PROMPTS.get(event["id"], "")
        entries[event["id"]] = {
            "prompt": prompt,
            "negative_prompt": NEGATIVE,
            "file": "assets/images/events/%s.png" % event["id"],
            "used_by": "event",
        }
    return entries


def background_entries():
    return {
        key: {
            "prompt": prompt,
            "negative_prompt": NEGATIVE,
            "file": "assets/images/backgrounds/%s.png" % key,
            "used_by": "background",
        }
        for key, prompt in BACKGROUNDS.items()
    }


def write(name, payload):
    target = ROOT / "assets" / "images" / name / "prompts.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("wrote %s (%d entries)" % (target.relative_to(ROOT), len(payload)))


def main():
    events_dir = ROOT / "assets" / "images" / "events"
    backgrounds_dir = ROOT / "assets" / "images" / "backgrounds"
    for folder in (events_dir, backgrounds_dir):
        folder.mkdir(parents=True, exist_ok=True)
        keep = folder / ".gitkeep"
        if not keep.exists():
            keep.write_text("", encoding="utf-8")
    write("events", event_entries())
    write("backgrounds", background_entries())
    return 0


if __name__ == "__main__":
    sys.exit(main())
