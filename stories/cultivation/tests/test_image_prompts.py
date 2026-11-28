"""Tests for the image prompt metadata attached to every event."""

import unittest
from pathlib import Path

from stories.cultivation.events import EVENT_POOL

STORY_ROOT = Path(__file__).resolve().parent.parent

STYLE_TOKENS = ("chinese ink painting", "xianxia")


class ImagePromptTests(unittest.TestCase):
    def test_every_event_has_an_image_prompt(self):
        for event in EVENT_POOL:
            self.assertIn("image_prompt", event, event["id"])

    def test_every_prompt_is_english_and_long_enough(self):
        for event in EVENT_POOL:
            prompt = event["image_prompt"]
            self.assertGreaterEqual(len(prompt), 80, event["id"])
            self.assertTrue(prompt.isascii(), event["id"])

    def test_every_prompt_carries_the_style_tokens(self):
        for event in EVENT_POOL:
            prompt = event["image_prompt"].lower()
            for token in STYLE_TOKENS:
                self.assertIn(token, prompt, event["id"])

    def test_prompts_are_unique(self):
        prompts = [event["image_prompt"] for event in EVENT_POOL]
        self.assertEqual(len(prompts), len(set(prompts)))

    def test_events_have_a_stable_image_filename_suggestion(self):
        for event in EVENT_POOL:
            self.assertIn("image_id", event, event["id"])
            self.assertEqual(event["image_id"], event["id"])


class AssetFolderTests(unittest.TestCase):
    def test_event_image_folder_exists(self):
        self.assertTrue((STORY_ROOT / "assets" / "images" / "events").is_dir())

    def test_background_image_folder_exists(self):
        self.assertTrue((STORY_ROOT / "assets" / "images" / "backgrounds").is_dir())

    def test_folders_are_tracked_by_git(self):
        for relative in ("assets/images/events/.gitkeep", "assets/images/backgrounds/.gitkeep"):
            self.assertTrue((STORY_ROOT / relative).exists(), relative)

    def test_event_prompt_file_is_generated_for_the_art_pipeline(self):
        path = STORY_ROOT / "assets" / "images" / "events" / "prompts.json"
        self.assertTrue(path.exists())
        import json

        data = json.loads(path.read_text(encoding="utf-8"))
        ids = {event["id"] for event in EVENT_POOL}
        self.assertEqual(set(data), ids)
        for key, entry in data.items():
            self.assertIn("prompt", entry, key)
            self.assertIn("file", entry, key)
            self.assertTrue(entry["file"].endswith(".png"), key)


if __name__ == "__main__":
    unittest.main()
