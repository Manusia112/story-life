"""Tests for the on-disk save contract: player / world / history."""

import json
import tempfile
import unittest
import unittest.mock
from pathlib import Path

from stories.cultivation.rng import Rng
from stories.cultivation.save import build_payload, load_game, save_game
from stories.cultivation.state import new_character

PLAYER_KEYS = {
    "name",
    "gender",
    "age",
    "stats",
    "realm",
    "spiritual_root",
    "inventory",
    "flags",
    "hidden_stats",
}
STATS_KEYS = {
    "health",
    "max_health",
    "qi",
    "max_qi",
    "sanity",
    "strength",
    "intelligence",
    "charisma",
    "wealth",
}


class PayloadShapeTests(unittest.TestCase):
    def setUp(self):
        self.character = new_character("Wu Jing", "Sect Disciple", Rng("seed"))
        self.payload = build_payload(self.character, [], 1)

    def test_payload_has_player_world_and_history(self):
        self.assertEqual(set(self.payload), {"player", "world", "history"})

    def test_player_block_matches_contract(self):
        player = self.payload["player"]
        self.assertEqual(set(player), PLAYER_KEYS)
        self.assertEqual(set(player["stats"]), STATS_KEYS)
        self.assertEqual(set(player["realm"]), {"name", "stage"})
        self.assertEqual(set(player["spiritual_root"]), {"element", "grade"})

    def test_world_block_has_year_and_location(self):
        self.assertEqual(set(self.payload["world"]), {"year", "location"})
        self.assertEqual(self.payload["world"]["location"], "Sekte Azure Cloud")
        self.assertIsInstance(self.payload["world"]["year"], int)

    def test_payload_is_json_serializable(self):
        json.dumps(self.payload)


class SaveFileTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "save.json"

    def tearDown(self):
        self.tmp.cleanup()

    def test_save_then_load_returns_same_payload(self):
        payload = {"player": {"name": "Wu Jing", "age": 17}, "world": {"year": 1}, "history": []}
        save_game(payload, self.path)
        self.assertEqual(load_game(self.path), payload)

    def test_saved_file_is_valid_utf8_json(self):
        save_game({"player": {"name": "李维"}, "world": {}, "history": []}, self.path)
        json.loads(self.path.read_text(encoding="utf-8"))

    def test_second_save_overwrites_first(self):
        save_game({"player": {"age": 1}}, self.path)
        save_game({"player": {"age": 2}}, self.path)
        self.assertEqual(load_game(self.path), {"player": {"age": 2}})

    def test_missing_file_loads_as_none(self):
        self.assertIsNone(load_game(self.path))

    def test_corrupt_file_loads_as_none(self):
        self.path.write_text("{not json", encoding="utf-8")
        self.assertIsNone(load_game(self.path))

    def test_failed_write_leaves_previous_save_intact(self):
        save_game({"player": {"age": 1}}, self.path)
        with unittest.mock.patch("stories.cultivation.save.json.dump", side_effect=OSError("disk full")):
            with self.assertRaises(OSError):
                save_game({"player": {"age": 2}}, self.path)
        self.assertEqual(load_game(self.path), {"player": {"age": 1}})

    def test_no_temporary_file_left_behind(self):
        save_game({"player": {}}, self.path)
        leftovers = sorted(p.name for p in Path(self.tmp.name).iterdir() if p.name != "save.json")
        self.assertEqual(leftovers, [])
