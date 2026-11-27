"""Tests for the game loop: actions, autosave, death, breakthrough, and events."""

import json
import tempfile
import unittest
from pathlib import Path

from xianxia.game import Game
from xianxia.rng import Rng
from xianxia.state import STATUS_DEAD, lifespan, new_character, status_of


class GameTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "save.json"
        self.character = new_character("Wu Jing", "Sect Disciple", Rng("seed-1"))
        self.game = Game(self.character, Rng("seed-1"), self.path)

    def tearDown(self):
        self.tmp.cleanup()

    def test_meditation_gains_qi_and_costs_health(self):
        qi_before = self.game.character.stats.qi
        hp_before = self.game.character.stats.health
        lines = self.game.do_action("meditate")
        self.assertGreater(self.game.character.stats.qi, qi_before)
        self.assertLess(self.game.character.stats.health, hp_before)
        self.assertTrue(any(l.startswith("[Sistem]") for l in lines))

    def test_notification_line_quotes_the_actual_numbers(self):
        lines = self.game.do_action("meditate")
        gain = self.game.character.stats.qi
        self.assertIn("+%d Qi" % gain, " ".join(lines))

    def test_action_autosaves_to_disk(self):
        self.game.do_action("meditate")
        self.assertTrue(self.path.exists())
        data = json.loads(self.path.read_text(encoding="utf-8"))
        self.assertEqual(data["player"]["stats"]["qi"], self.game.character.stats.qi)

    def test_history_is_persisted_in_save(self):
        self.game.do_action("meditate")
        data = json.loads(self.path.read_text(encoding="utf-8"))
        self.assertTrue(data["history"])

    def test_strength_has_no_cap(self):
        self.game.character.stats.health = 100000
        for _ in range(60):
            self.game.do_action("train_body")
        self.assertGreater(self.game.character.stats.strength, 100)

    def test_age_up_advances_age_and_drains_health_past_lifespan(self):
        self.game.character.age = lifespan(self.game.character) - 1
        self.game.do_action("age_up")
        self.assertEqual(self.game.character.age, lifespan(self.game.character))
        self.assertEqual(self.game.character.stats.health, 100)

        self.game.do_action("age_up")
        self.assertLess(self.game.character.stats.health, 100)

    def test_age_up_advances_world_year(self):
        year_before = self.game.world_year
        self.game.do_action("age_up")
        self.assertEqual(self.game.world_year, year_before + 1)

    def test_unknown_action_is_rejected_without_stat_change(self):
        qi_before = self.game.character.stats.qi
        lines = self.game.do_action("ngawur")
        self.assertTrue(any("tidak dikenal" in l for l in lines))
        self.assertEqual(self.game.character.stats.qi, qi_before)

    def test_pill_requires_enough_spirit_stones(self):
        self.game.character.stats.wealth = 0
        lines = self.game.do_action("take_pill")
        self.assertTrue(any("Batu Spiritual tidak cukup" in l for l in lines))
        self.assertEqual(self.game.character.stats.health, 100)

    def test_pill_restores_sanity_and_spends_stones(self):
        self.game.character.stats.sanity = 40
        self.game.character.stats.wealth = 50
        self.game.do_action("take_pill")
        self.assertGreater(self.game.character.stats.sanity, 40)
        self.assertLess(self.game.character.stats.wealth, 50)

    def test_health_hitting_zero_ends_the_game(self):
        self.game.character.stats.health = 1
        lines = self.game.do_action("meditate")
        self.assertEqual(status_of(self.game.character), STATUS_DEAD)
        self.assertTrue(any("Perjalanan berakhir" in l for l in lines))

    def test_dead_character_cannot_act(self):
        self.game.character.stats.health = 0
        lines = self.game.do_action("meditate")
        self.assertTrue(any("Perjalanan berakhir" in l for l in lines))
        self.assertTrue(self.game.game_over)

    def test_random_events_fire_during_play(self):
        seen = []
        for _ in range(60):
            if not self.game.game_over:
                seen.extend(self.game.do_action("meditate"))
        events = [l for l in seen if l.startswith("[Event]")]
        self.assertGreater(len(events), 0)

    def test_breakthrough_advances_qi_refining_layer(self):
        self.game.character.realm = "qi_refining"
        self.game.character.stage = 1
        self.game.character.stats.qi = 500
        self.game.character.flags["breakthrough_always"] = True
        self.game.do_action("breakthrough")
        self.assertEqual((self.game.character.realm, self.game.character.stage), ("qi_refining", 2))

    def test_breakthrough_needs_qi(self):
        self.game.character.realm = "qi_refining"
        self.game.character.stage = 1
        self.game.character.stats.qi = 0
        lines = self.game.do_action("breakthrough")
        self.assertTrue(any("Qi tidak cukup" in l for l in lines))
        self.assertEqual(self.game.character.stage, 1)

    def test_failed_breakthrough_costs_sanity_and_keeps_stage(self):
        self.game.character.realm = "qi_refining"
        self.game.character.stage = 1
        self.game.character.stats.qi = 500
        self.game.character.stats.sanity = 90
        self.game.character.flags["breakthrough_never"] = True
        self.game.do_action("breakthrough")
        self.assertLess(self.game.character.stats.sanity, 90)
        self.assertEqual(self.game.character.stage, 1)

    def test_mortal_can_awaken_into_qi_refining(self):
        self.game.character.realm = "mortal"
        self.game.character.stage = 1
        self.game.character.stats.qi = 60
        self.game.character.flags["breakthrough_always"] = True
        self.game.do_action("breakthrough")
        self.assertEqual((self.game.character.realm, self.game.character.stage), ("qi_refining", 1))

    def test_thirteenth_layer_promotes_to_foundation(self):
        self.game.character.realm = "qi_refining"
        self.game.character.stage = 13
        self.game.character.stats.qi = 5000
        self.game.character.flags["breakthrough_always"] = True
        self.game.do_action("breakthrough")
        self.assertEqual((self.game.character.realm, self.game.character.stage), ("foundation", 1))
