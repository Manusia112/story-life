"""Tests for the engine layer: story registry and world selector metadata."""

import json
import tempfile
import unittest
from pathlib import Path

from core import engine, stories
from stories.cultivation import save as cultivation_save


class RegistryTests(unittest.TestCase):
    def test_three_worlds_are_listed(self):
        keys = [story["key"] for story in stories.all_stories()]
        self.assertEqual(keys, ["cultivation", "fantasy", "cosmic_horror"])

    def test_only_cultivation_is_available_today(self):
        self.assertEqual([s["key"] for s in stories.available_stories()], ["cultivation"])

    def test_soon_worlds_have_no_module(self):
        for story in stories.all_stories():
            if story["status"] == "soon":
                self.assertIsNone(story["module"], story["key"])

    def test_get_returns_the_entry_and_raises_on_unknown(self):
        self.assertEqual(stories.get("cultivation")["name"], "Kultivasi")
        with self.assertRaises(KeyError):
            stories.get("tidak_ada")

    def test_resolve_falls_back_to_cultivation(self):
        self.assertEqual(stories.resolve("fantasy"), "cultivation")
        self.assertEqual(stories.resolve("cultivation"), "cultivation")
        self.assertEqual(stories.resolve("ngawur"), "cultivation")

    def test_load_module_imports_the_available_story(self):
        module = stories.load_module("cultivation")
        self.assertTrue(hasattr(module, "game"))

    def test_load_module_returns_none_for_a_soon_world(self):
        self.assertIsNone(stories.load_module("fantasy"))


class EngineMetaTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "save.json"

    def tearDown(self):
        self.tmp.cleanup()

    def test_missing_save_reports_the_default_story(self):
        self.assertEqual(engine.read_engine_meta(None)["active_story"], "cultivation")

    def test_active_story_is_written_into_meta(self):
        payload = engine.blank_payload("cultivation")
        payload = engine.write_engine_meta(payload, "cultivation")
        cultivation_save.save_game(payload, self.path)
        self.assertEqual(engine.active_story(self.path, cultivation_save), "cultivation")

    def test_choosing_a_soon_world_falls_back_without_losing_the_request(self):
        payload = engine.write_engine_meta(engine.blank_payload("cultivation"), "fantasy")
        self.assertEqual(payload["meta"]["active_story"], "cultivation")
        cult = payload["meta"]
        self.assertEqual(cult["active_story"], "cultivation")

    def test_set_active_story_creates_a_save_when_none_exists(self):
        chosen = engine.set_active_story(self.path, "cultivation", cultivation_save)
        self.assertEqual(chosen, "cultivation")
        self.assertTrue(self.path.exists())
        data = json.loads(self.path.read_text(encoding="utf-8"))
        self.assertEqual(data["meta"]["active_story"], "cultivation")

    def test_engine_meta_does_not_disturb_player_payload(self):
        from stories.cultivation.rng import Rng
        from stories.cultivation.save import build_payload
        from stories.cultivation.state import new_character

        character = new_character("Wu Jing", "Sect Disciple", Rng("seed"))
        payload = build_payload(character, ["[Sistem] halo"], 3)
        payload["meta"] = {"seed": "seed", "rng_counter": 4}
        payload = engine.write_engine_meta(payload, "cultivation")

        self.assertEqual(payload["player"]["name"], "Wu Jing")
        self.assertEqual(payload["world"]["year"], 3)
        self.assertEqual(payload["meta"]["seed"], "seed")
        self.assertEqual(payload["meta"]["rng_counter"], 4)
        self.assertEqual(payload["meta"]["active_story"], "cultivation")


if __name__ == "__main__":
    unittest.main()
