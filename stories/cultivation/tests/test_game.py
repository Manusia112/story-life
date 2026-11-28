"""Tests for the game loop: time, actions, breakthrough gate, autosave, death."""

import json
import tempfile
import unittest
from pathlib import Path

from stories.cultivation.game import Game
from stories.cultivation.rng import Rng
from stories.cultivation.state import STATUS_DEAD, lifespan, new_character, qi_per_stage, status_of


class GameTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "save.json"
        self.character = new_character("Wu Jing", "Sect Disciple", Rng("seed-1"))
        self.game = Game(self.character, Rng("seed-1"), self.path)

    def tearDown(self):
        self.tmp.cleanup()

    # meditation
    def test_meditation_gain_follows_spiritual_root(self):
        self.game.character.root_quality = "Palsu"
        before = self.game.character.stats.qi
        self.game.do_action("meditate")
        self.assertEqual(self.game.character.stats.qi - before, 5)

        self.game.character.root_quality = "Langit"
        before = self.game.character.stats.qi
        self.game.do_action("meditate")
        self.assertEqual(self.game.character.stats.qi - before, 50)

    def test_meditation_costs_a_little_sanity(self):
        before = self.game.character.stats.sanity
        lines = self.game.do_action("meditate")
        self.assertEqual(before - self.game.character.stats.sanity, 2)
        self.assertTrue(any("[Sistem]" in l for l in lines))

    # free actions
    def test_work_trades_health_for_wealth(self):
        hp, wealth = self.game.character.stats.health, self.game.character.stats.wealth
        self.game.do_action("work")
        self.assertGreater(self.game.character.stats.wealth, wealth)
        self.assertLess(self.game.character.stats.health, hp)

    def test_study_raises_intelligence(self):
        before = self.game.character.stats.intelligence
        self.game.do_action("study")
        self.assertGreater(self.game.character.stats.intelligence, before)

    def test_forage_always_triggers_an_event(self):
        self.game.do_action("forage")
        self.assertIsNotNone(self.game.pending_event)

    def test_train_body_raises_strength_without_a_cap(self):
        self.game.character.stats.health = 100000
        for _ in range(60):
            self.game.do_action("train_body")
        self.assertGreater(self.game.character.stats.strength, 100)

    # time
    def test_age_up_advances_age_and_world_year(self):
        year = self.game.world_year
        self.game.do_action("age_up")
        self.assertEqual(self.game.character.age, 17)
        self.assertEqual(self.game.world_year, year + 1)

    def test_age_up_always_triggers_an_event(self):
        self.game.do_action("age_up")
        self.assertIsNotNone(self.game.pending_event)

    def test_age_up_past_lifespan_drains_health_via_check_lifespan(self):
        self.game.character.age = lifespan(self.game.character) - 1
        self.game.do_action("age_up")
        self.assertEqual(self.game.character.stats.health, 100)
        self.game.do_action("age_up")
        self.assertLess(self.game.character.stats.health, 100)

    # breakthrough gate
    def test_no_breakthrough_offer_below_requirement(self):
        self.game.character.realm = "Qi Refining"
        self.game.character.stats.qi = qi_per_stage(self.game.character) - 1
        self.assertFalse(self.game.pending_breakthrough())

    def test_breakthrough_offered_once_qi_reaches_requirement(self):
        self.game.character.realm = "Qi Refining"
        self.game.character.stats.qi = qi_per_stage(self.game.character)
        self.assertTrue(self.game.pending_breakthrough())

    def test_successful_breakthrough_advances_layer_and_raises_ceilings(self):
        self.game.character.realm = "Qi Refining"
        self.game.character.stage = 1
        self.game.character.stats.qi = 300
        self.game.character.flags["breakthrough_always"] = True
        max_qi, max_hp = self.game.character.stats.max_qi, self.game.character.stats.max_health
        lines = self.game.attempt_breakthrough()
        self.assertEqual((self.game.character.realm, self.game.character.stage), ("Qi Refining", 2))
        self.assertGreater(self.game.character.stats.max_qi, max_qi)
        self.assertGreater(self.game.character.stats.max_health, max_hp)
        self.assertTrue(lines)

    def test_failed_breakthrough_halves_qi_and_costs_health_and_sanity(self):
        self.game.character.realm = "Qi Refining"
        self.game.character.stage = 1
        self.game.character.stats.qi = 300
        self.game.character.stats.health = 90
        self.game.character.stats.sanity = 90
        self.game.character.flags["breakthrough_never"] = True
        self.game.attempt_breakthrough()
        self.assertEqual(self.game.character.stage, 1)
        self.assertEqual(self.game.character.stats.qi, 150)
        self.assertLess(self.game.character.stats.health, 90)
        self.assertLess(self.game.character.stats.sanity, 90)

    def test_fana_promotes_into_qi_refining_layer_one(self):
        self.game.character.realm = "Fana"
        self.game.character.stage = 1
        self.game.character.stats.qi = 200
        self.game.character.flags["breakthrough_always"] = True
        self.game.attempt_breakthrough()
        self.assertEqual((self.game.character.realm, self.game.character.stage), ("Qi Refining", 1))

    def test_thirteenth_layer_promotes_to_foundation(self):
        self.game.character.realm = "Qi Refining"
        self.game.character.stage = 13
        self.game.character.stats.qi = 2000
        self.game.character.flags["breakthrough_always"] = True
        self.game.attempt_breakthrough()
        self.assertEqual(
            (self.game.character.realm, self.game.character.stage),
            ("Foundation Establishment", 1),
        )

    def test_core_formation_is_the_current_ceiling(self):
        self.game.character.realm = "Core Formation"
        self.game.character.stage = 3
        self.game.character.stats.qi = 99999
        self.game.character.flags["breakthrough_always"] = True
        self.game.attempt_breakthrough()
        self.assertEqual((self.game.character.realm, self.game.character.stage), ("Core Formation", 3))

    # persistence and endings
    def test_action_autosaves_to_disk(self):
        self.game.do_action("meditate")
        data = json.loads(self.path.read_text(encoding="utf-8"))
        self.assertEqual(data["player"]["stats"]["qi"], self.game.character.stats.qi)
        self.assertTrue(data["history"])

    def test_event_resolution_autosaves(self):
        self.game.do_action("forage")
        event = self.game.pending_event
        self.game.resolve_event(event["choices"][0]["key"])
        data = json.loads(self.path.read_text(encoding="utf-8"))
        self.assertEqual(data["player"]["stats"]["qi"], self.game.character.stats.qi)

    def test_event_resolution_does_not_replay_the_previous_action_log(self):
        self.game.do_action("forage")
        action_lines = list(self.game.log)
        event = self.game.pending_event
        resolved = self.game.resolve_event(event["choices"][0]["key"])
        for line in action_lines:
            self.assertNotIn(line, resolved)

    def test_unknown_action_is_rejected_without_stat_change(self):
        qi = self.game.character.stats.qi
        lines = self.game.do_action("ngawur")
        self.assertTrue(any("tidak dikenal" in l for l in lines))
        self.assertEqual(self.game.character.stats.qi, qi)

    def test_health_hitting_zero_ends_the_game(self):
        self.game.character.stats.health = 1
        self.game.character.root_quality = "Langit"
        self.game.do_action("forage")
        if self.game.pending_event:
            self.game.character.stats.health = 0
        self.game.do_action("work")
        self.assertEqual(status_of(self.game.character), STATUS_DEAD)

    def test_dead_character_cannot_act(self):
        self.game.character.stats.health = 0
        lines = self.game.do_action("meditate")
        self.assertTrue(any("Perjalanan berakhir" in l for l in lines))
        self.assertTrue(self.game.game_over)

    # inventory, market, sect stipend
    def test_consume_action_heals_and_removes_the_pill(self):
        self.game.character.stats.health = 40
        self.game.character.inventory = ["pil_pemulih"]
        self.game.do_action("consume:pil_pemulih")
        self.assertEqual(self.game.character.stats.health, 70)
        self.assertEqual(self.game.character.inventory, [])

    def test_consume_action_autosaves_the_new_inventory(self):
        self.game.character.inventory = ["pil_qi"]
        self.game.do_action("consume:pil_qi")
        data = json.loads(self.path.read_text(encoding="utf-8"))
        self.assertEqual(data["player"]["inventory"], [])

    def test_buy_action_spends_wealth_and_stocks_the_bag(self):
        self.game.character.stats.wealth = 60
        self.game.do_action("buy:pil_qi")
        self.assertEqual(self.game.character.stats.wealth, 40)
        self.assertEqual(self.game.character.inventory, ["pil_qi"])

    def test_buy_action_without_wealth_keeps_bag_empty(self):
        self.game.character.stats.wealth = 5
        lines = self.game.do_action("buy:pil_qi")
        self.assertEqual(self.game.character.inventory, [])
        self.assertTrue(any("tidak cukup" in l for l in lines))

    def test_buy_does_not_trigger_a_random_event(self):
        self.game.character.stats.wealth = 100
        for _ in range(30):
            self.game.do_action("buy:pil_qi")
        self.assertIsNone(self.game.pending_event)

    def test_sect_disciple_receives_a_qi_pill_every_ten_years(self):
        self.game.character.background = "Sect Disciple"
        self.game.character.age = 25
        lines = self.game.do_action("age_up")
        self.assertEqual(self.game.character.age, 26)
        self.assertNotIn("pil_qi", self.game.character.inventory)

        self.game.character.age = 29
        lines = self.game.do_action("age_up")
        self.assertEqual(self.game.character.age, 30)
        self.assertIn("pil_qi", self.game.character.inventory)
        self.assertTrue(any(line.startswith("[Sekte]") for line in lines))

    def test_stipend_arrives_on_every_tenth_year_not_just_the_thirtieth(self):
        self.game.character.background = "Sect Disciple"
        for age in (39, 49, 59):
            self.game.character.age = age
            self.game.do_action("age_up")
        self.assertEqual(len(self.game.character.inventory), 3)

    def test_stipend_gives_a_random_pill_from_the_qi_pool(self):
        self.game.character.background = "Sect Disciple"
        for age in (19, 29, 39, 49, 59, 69):
            self.game.character.age = age
            self.game.do_action("age_up")
        for entry in self.game.character.inventory:
            self.assertIn(entry, ("pil_pemulih", "pil_qi", "pil_penenang"))

    def test_rogue_cultivator_never_receives_a_stipend(self):
        self.game.character.background = "Rogue Cultivator"
        self.game.character.age = 29
        lines = self.game.do_action("age_up")
        self.assertEqual(self.game.character.inventory, [])
        self.assertFalse(any(line.startswith("[Sekte]") for line in lines))

    def test_rogue_survives_thirty_aged_years_without_a_stipend(self):
        self.game.character.background = "Rogue Cultivator"
        for _ in range(30):
            if self.game.game_over:
                break
            self.game.do_action("age_up")
        self.assertEqual(self.game.character.inventory, [])

    # hidden karma
    def test_karma_is_never_written_to_the_history_log(self):
        self.game.character.hidden_stats["karma_jahat"] = 20
        self.game.do_action("age_up")
        for line in self.game.history:
            self.assertNotIn("karma_jahat", line)
            self.assertNotIn("karma_baik", line)

    def test_karma_is_persisted_in_the_save_file(self):
        self.game.character.hidden_stats["karma_baik"] = 6
        self.game.do_action("meditate")
        data = json.loads(self.path.read_text(encoding="utf-8"))
        self.assertEqual(data["player"]["hidden_stats"]["karma_baik"], 6)

    def test_evil_karma_five_can_trigger_vengeance_on_age_up(self):
        self.game.character.hidden_stats["karma_jahat"] = 5
        triggered = False
        for _ in range(40):
            self.game.do_action("age_up")
            if self.game.pending_event and self.game.pending_event["id"] == "vengeful_enemy":
                triggered = True
                break
        self.assertTrue(triggered)

    def test_good_karma_five_can_trigger_blessing_on_age_up(self):
        self.game.character.hidden_stats["karma_baik"] = 5
        triggered = False
        for _ in range(40):
            self.game.do_action("age_up")
            if self.game.pending_event and self.game.pending_event["id"] == "heavenly_blessing":
                triggered = True
                break
        self.assertTrue(triggered)

    def test_clean_karma_never_triggers_either_karma_event(self):
        for _ in range(40):
            if self.game.game_over:
                break
            self.game.do_action("age_up")
            if self.game.pending_event:
                self.assertNotIn(
                    self.game.pending_event["id"], ("vengeful_enemy", "heavenly_blessing")
                )

    def test_moral_choice_updates_hidden_karma_and_saves(self):
        from stories.cultivation.events import EVENT_POOL

        moral_event = [
            e
            for e in EVENT_POOL
            if e["id"] == "beggar_child"
        ][0]
        self.game.pending_event = moral_event
        self.game.resolve_event("beri")
        data = json.loads(self.path.read_text(encoding="utf-8"))
        self.assertEqual(data["player"]["hidden_stats"]["karma_baik"], 1)
        self.assertEqual(data["player"]["hidden_stats"]["karma_jahat"], 0)
