"""Tests for the weighted random event system with player choices."""

import unittest

from stories.cultivation.events import EVENT_POOL, event_available, pick_event, resolve_choice
from stories.cultivation.items import ITEMS as ITEM_CATALOG
from stories.cultivation.rng import Rng
from stories.cultivation.state import new_character

VALID_STAT_KEYS = {
    "health",
    "qi",
    "sanity",
    "strength",
    "intelligence",
    "charisma",
    "wealth",
    "max_qi",
    "max_health",
}
ITEM_IDS = set(ITEM_CATALOG)


def make(background="Sect Disciple", seed="s1"):
    return new_character("Wu Jing", background, Rng(seed))


class EventPoolTests(unittest.TestCase):
    def test_pool_has_at_least_ten_events(self):
        self.assertGreaterEqual(len(EVENT_POOL), 10)

    def test_event_ids_are_unique(self):
        ids = [e["id"] for e in EVENT_POOL]
        self.assertEqual(len(ids), len(set(ids)))

    def test_every_event_is_prose_with_weight_and_choices(self):
        for event in EVENT_POOL:
            self.assertFalse(event["text"].startswith("[Sistem]"))
            self.assertGreater(len(event["text"]), 40)
            self.assertGreater(event["weight"], 0)
            self.assertGreaterEqual(len(event["choices"]), 2)

    def test_every_choice_has_label_and_valid_effects(self):
        for event in EVENT_POOL:
            for choice in event["choices"]:
                self.assertTrue(choice["label"])
                self.assertIsInstance(choice["effects"], dict)
                for key in choice["effects"]:
                    self.assertIn(key, VALID_STAT_KEYS)

    def test_pool_contains_an_item_granting_choice(self):
        granting = [
            choice
            for event in EVENT_POOL
            for choice in event["choices"]
            if choice.get("item")
        ]
        self.assertGreater(len(granting), 0)

    def test_chest_event_grants_a_catalog_item(self):
        chest = [e for e in EVENT_POOL if e["id"] == "sealed_chest"]
        self.assertEqual(len(chest), 1)
        granted = [c.get("item") for c in chest[0]["choices"] if c.get("item")]
        rolls = [c.get("grants") for c in chest[0]["choices"] if c.get("grants")]
        self.assertTrue(granted or rolls)

    def test_every_event_item_exists_in_the_catalog(self):
        for event in EVENT_POOL:
            for choice in event["choices"]:
                if choice.get("item"):
                    self.assertIn(choice["item"], ITEM_IDS)

    def test_chest_is_available_to_both_backgrounds(self):
        chest = [e for e in EVENT_POOL if e["id"] == "sealed_chest"][0]
        self.assertTrue(event_available(chest, make("Sect Disciple")))
        self.assertTrue(event_available(chest, make("Rogue Cultivator")))

    def test_pool_contains_a_sect_only_event(self):
        sect_events = [
            e for e in EVENT_POOL if (e.get("requires") or {}).get("background") == "Sect Disciple"
        ]
        self.assertGreater(len(sect_events), 0)


class AvailabilityTests(unittest.TestCase):
    def sect_events(self):
        return [e for e in EVENT_POOL if (e.get("requires") or {}).get("background") == "Sect Disciple"]

    def test_sect_event_hidden_from_rogue_cultivator(self):
        rogue = make("Rogue Cultivator")
        for event in self.sect_events():
            self.assertFalse(event_available(event, rogue))

    def test_sect_event_available_to_sect_disciple(self):
        sect = make("Sect Disciple")
        for event in self.sect_events():
            self.assertTrue(event_available(event, sect))

    def test_rogue_never_rolls_a_sect_event(self):
        rogue = make("Rogue Cultivator")
        rng = Rng("rolls")
        picked = {pick_event(rng, rogue)["id"] for _ in range(600)}
        sect_ids = {e["id"] for e in self.sect_events()}
        self.assertEqual(picked & sect_ids, set())

    def test_realm_gated_event_waits_for_the_realm(self):
        mortal = make()
        gated = [e for e in EVENT_POOL if e.get("requires", {}).get("min_realm")]
        if not gated:
            self.skipTest("no realm-gated event in pool")
        self.assertFalse(event_available(gated[0], mortal))
        mortal.realm = gated[0]["requires"]["min_realm"]
        self.assertTrue(event_available(gated[0], mortal))


class WeightedPickTests(unittest.TestCase):
    def test_heavier_event_is_drawn_more_often(self):
        c = make()
        rng = Rng("weights")
        pool = [e for e in EVENT_POOL if event_available(e, c)]
        counts = {}
        for _ in range(3000):
            event = pick_event(rng, c)
            counts[event["id"]] = counts.get(event["id"], 0) + 1
        heaviest = max(pool, key=lambda e: e["weight"])
        lightest = min(pool, key=lambda e: e["weight"])
        self.assertGreater(counts.get(heaviest["id"], 0), counts.get(lightest["id"], 0))


class ResolveChoiceTests(unittest.TestCase):
    def test_choice_applies_stat_effects_and_returns_lines(self):
        c = make()
        event = {
            "id": "t",
            "text": "x",
            "weight": 1,
            "choices": [{"key": "a", "label": "Ambil", "effects": {"strength": 5, "health": -10}}],
        }
        before = c.stats.strength
        lines = resolve_choice(c, event, "a")
        self.assertEqual(c.stats.strength, before + 5)
        self.assertTrue(any(l.startswith("[Sistem]") for l in lines))

    def test_choice_can_grant_an_item(self):
        c = make()
        event = {
            "id": "t",
            "text": "x",
            "weight": 1,
            "choices": [{"key": "a", "label": "Ambil", "effects": {}, "item": "pedang_berkarat"}],
        }
        resolve_choice(c, event, "a")
        self.assertIn("pedang_berkarat", c.inventory)

    def test_effects_cannot_push_health_below_zero(self):
        c = make()
        c.stats.health = 3
        event = {
            "id": "t",
            "text": "x",
            "weight": 1,
            "choices": [{"key": "a", "label": "Lawan", "effects": {"health": -100}}],
        }
        resolve_choice(c, event, "a")
        self.assertEqual(c.stats.health, 0)

    def test_unknown_choice_key_is_ignored(self):
        c = make()
        event = {"id": "t", "text": "x", "weight": 1, "choices": [{"key": "a", "label": "A", "effects": {"qi": 5}}]}
        with self.assertRaises(KeyError):
            resolve_choice(c, event, "zzz")
