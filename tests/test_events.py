"""Tests for the random event pool and its effect application."""

import unittest

from xianxia.events import EVENT_POOL, apply_event
from xianxia.rng import Rng
from xianxia.state import new_character

VALID_STAT_KEYS = {"health", "qi", "sanity", "strength", "intelligence", "charisma", "wealth"}


class EventPoolTests(unittest.TestCase):
    def test_every_event_has_id_text_and_effects(self):
        for event in EVENT_POOL:
            self.assertIn("id", event)
            self.assertIn("text", event)
            self.assertIsInstance(event["effects"], dict)

    def test_effect_keys_are_valid_statistics(self):
        for event in EVENT_POOL:
            for key in event["effects"]:
                self.assertIn(key, VALID_STAT_KEYS)

    def test_event_ids_are_unique(self):
        ids = [e["id"] for e in EVENT_POOL]
        self.assertEqual(len(ids), len(set(ids)))

    def test_pool_has_both_light_and_dark_outcomes(self):
        positive = [e for e in EVENT_POOL if sum(e["effects"].values()) > 0]
        negative = [e for e in EVENT_POOL if sum(e["effects"].values()) < 0]
        self.assertGreater(len(positive), 0)
        self.assertGreater(len(negative), 0)

    def test_story_text_is_prose_not_a_system_log(self):
        for event in EVENT_POOL:
            self.assertFalse(event["text"].startswith("[Sistem]"))
            self.assertGreater(len(event["text"]), 40)


class ApplyEventTests(unittest.TestCase):
    def test_apply_event_changes_stats_and_returns_deltas(self):
        c = new_character("Wu Jing", "Sect Disciple", Rng("s1"))
        before = c.stats.qi
        deltas = apply_event(c, {"id": "t", "text": "x", "effects": {"qi": 5}})
        self.assertEqual(c.stats.qi, before + 5)
        self.assertEqual(deltas["qi"], 5)

    def test_apply_event_cannot_push_health_below_zero(self):
        c = new_character("Wu Jing", "Sect Disciple", Rng("s1"))
        c.stats.health = 2
        apply_event(c, {"id": "t", "text": "x", "effects": {"health": -50}})
        self.assertEqual(c.stats.health, 0)

    def test_apply_event_cannot_push_wealth_below_zero(self):
        c = new_character("Wu Jing", "Sect Disciple", Rng("s1"))
        c.stats.wealth = 5
        apply_event(c, {"id": "t", "text": "x", "effects": {"wealth": -50}})
        self.assertEqual(c.stats.wealth, 0)

    def test_apply_event_raises_max_health_when_health_exceeds_it(self):
        c = new_character("Wu Jing", "Sect Disciple", Rng("s1"))
        apply_event(c, {"id": "t", "text": "x", "effects": {"health": 500}})
        self.assertGreaterEqual(c.stats.max_health, c.stats.health)
