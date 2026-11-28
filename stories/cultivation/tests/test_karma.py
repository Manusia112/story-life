"""Hidden karma: two counters the player never sees, plus the karma-triggered events."""

import unittest

from stories.cultivation import karma
from stories.cultivation.events import EVENT_POOL, event_available, pick_event, resolve_choice
from stories.cultivation.rng import Rng
from stories.cultivation.state import Character, new_character


def make(background="Sect Disciple", seed="s1"):
    return new_character("Wu Jing", background, Rng(seed))


class HiddenStatsTests(unittest.TestCase):
    def test_new_character_starts_with_both_karma_counters_at_zero(self):
        c = make()
        self.assertEqual(c.hidden_stats, {"karma_baik": 0, "karma_jahat": 0})

    def test_hidden_stats_are_saved_under_their_own_key(self):
        c = make()
        c.hidden_stats["karma_jahat"] = 3
        data = c.to_dict()
        self.assertIn("hidden_stats", data)
        self.assertEqual(data["hidden_stats"], {"karma_baik": 0, "karma_jahat": 3})

    def test_hidden_stats_are_not_part_of_the_player_contract(self):
        c = make()
        payload_keys = {"name", "gender", "age", "stats", "realm", "spiritual_root", "inventory", "flags"}
        data = c.to_dict()
        self.assertEqual(set(data) - {"hidden_stats"}, payload_keys)

    def test_hidden_stats_survive_a_round_trip(self):
        c = make()
        c.hidden_stats["karma_baik"] = 7
        restored = Character.from_dict(c.to_dict())
        self.assertEqual(restored.hidden_stats, {"karma_baik": 7, "karma_jahat": 0})

    def test_old_save_without_hidden_stats_loads_as_zero(self):
        c = make()
        data = c.to_dict()
        data.pop("hidden_stats")
        restored = Character.from_dict(data)
        self.assertEqual(restored.hidden_stats, {"karma_baik": 0, "karma_jahat": 0})


class KarmaCounterTests(unittest.TestCase):
    def test_good_action_increments_only_good_karma(self):
        c = make()
        karma.add_good(c, 1)
        self.assertEqual(c.hidden_stats["karma_baik"], 1)
        self.assertEqual(c.hidden_stats["karma_jahat"], 0)

    def test_evil_action_increments_only_evil_karma(self):
        c = make()
        karma.add_evil(c, 1)
        self.assertEqual(c.hidden_stats["karma_jahat"], 1)
        self.assertEqual(c.hidden_stats["karma_baik"], 0)

    def test_karma_has_no_upper_bound(self):
        c = make()
        karma.add_good(c, 500)
        self.assertEqual(c.hidden_stats["karma_baik"], 500)

    def test_unknown_karma_key_is_rejected(self):
        c = make()
        with self.assertRaises(KeyError):
            karma.add(c, "karma_netral", 1)

    def test_tier_reads_the_threshold(self):
        c = make()
        self.assertEqual(karma.tier(c, "karma_jahat"), 0)
        karma.add_evil(c, karma.THRESHOLD)
        self.assertEqual(karma.tier(c, "karma_jahat"), 1)


class MoralChoiceTests(unittest.TestCase):
    def test_every_karma_action_uses_a_known_moral_tag(self):
        for event in EVENT_POOL:
            for choice in event["choices"]:
                tag = choice.get("karma")
                if tag is None:
                    continue
                self.assertIn(tag, ("baik", "jahat"), event["id"])

    def test_a_moral_event_can_raise_good_karma_through_resolve(self):
        c = make()
        event = {
            "id": "t",
            "text": "x",
            "weight": 1,
            "image_prompt": "x",
            "choices": [{"key": "tolong", "label": "Tolong", "effects": {}, "karma": "baik"}],
        }
        resolve_choice(c, event, "tolong")
        self.assertEqual(c.hidden_stats["karma_baik"], 1)
        self.assertEqual(c.hidden_stats["karma_jahat"], 0)

    def test_a_moral_event_can_raise_evil_karma_through_resolve(self):
        c = make()
        event = {
            "id": "t",
            "text": "x",
            "weight": 1,
            "image_prompt": "x",
            "choices": [{"key": "rampok", "label": "Rampok", "effects": {}, "karma": "jahat"}],
        }
        resolve_choice(c, event, "rampok")
        self.assertEqual(c.hidden_stats["karma_jahat"], 1)
        self.assertEqual(c.hidden_stats["karma_baik"], 0)

    def test_karma_gain_is_reported_as_a_hidden_line_not_a_number(self):
        c = make()
        event = {
            "id": "t",
            "text": "x",
            "weight": 1,
            "image_prompt": "x",
            "choices": [{"key": "tolong", "label": "Tolong", "effects": {}, "karma": "baik"}],
        }
        lines = resolve_choice(c, event, "tolong")
        joined = " ".join(lines)
        self.assertNotIn("karma_baik", joined)
        self.assertTrue(any("berat" in line or "ringan" in line for line in lines))


class KarmaEventPoolTests(unittest.TestCase):
    def test_pool_has_a_good_karma_event(self):
        ids = {e["id"] for e in EVENT_POOL}
        self.assertIn("beggar_child", ids)

    def test_pool_has_an_evil_karma_event(self):
        ids = {e["id"] for e in EVENT_POOL}
        self.assertIn("merchant_robbery", ids)

    def test_pool_has_vengeance_and_blessing_events(self):
        ids = {e["id"] for e in EVENT_POOL}
        self.assertIn("vengeful_enemy", ids)
        self.assertIn("heavenly_blessing", ids)

    def test_vengeance_needs_five_evil_karma(self):
        c = make()
        event = [e for e in EVENT_POOL if e["id"] == "vengeful_enemy"][0]
        karma.add_evil(c, 4)
        self.assertFalse(event_available(event, c))
        karma.add_evil(c, 1)
        self.assertTrue(event_available(event, c))

    def test_blessing_needs_five_good_karma(self):
        c = make()
        event = [e for e in EVENT_POOL if e["id"] == "heavenly_blessing"][0]
        karma.add_good(c, 4)
        self.assertFalse(event_available(event, c))
        karma.add_good(c, 1)
        self.assertTrue(event_available(event, c))

    def test_karma_events_never_appear_with_clean_karma(self):
        c = make()
        rng = Rng("clean")
        picked = {pick_event(rng, c)["id"] for _ in range(400)}
        self.assertNotIn("vengeful_enemy", picked)
        self.assertNotIn("heavenly_blessing", picked)

    def test_karma_modifier_adds_the_event_on_top_of_the_pool(self):
        c = make()
        karma.add_evil(c, karma.THRESHOLD)
        chosen = []
        for seed in range(60):
            chosen.append(karma.karma_event(Rng("k%d" % seed), c))
        hits = [e for e in chosen if e is not None]
        self.assertTrue(hits)
        self.assertTrue(all(e["id"] == "vengeful_enemy" for e in hits))

    def test_clean_karma_accepts_the_trigger_too(self):
        c = make()
        c.hidden_stats["karma_jahat"] = 10
        rng = Rng("force")
        self.assertIsNotNone(karma.karma_event(rng, c, force=True))

    def test_blessing_grants_qi_or_an_item(self):
        c = make()
        event = [e for e in EVENT_POOL if e["id"] == "heavenly_blessing"][0]
        before = c.stats.max_qi
        item_before = len(c.inventory)
        for choice in event["choices"]:
            if choice.get("grants"):
                resolve_choice(c, event, choice["key"], Rng("bless"))
                break
        self.assertTrue(c.stats.max_qi > before or len(c.inventory) > item_before)

    def test_vengeance_hurts_health_or_qi(self):
        c = make()
        event = [e for e in EVENT_POOL if e["id"] == "vengeful_enemy"][0]
        before_health = c.stats.health
        before_qi = c.stats.qi
        resolve_choice(c, event, event["choices"][0]["key"], Rng("venge"))
        self.assertTrue(c.stats.health < before_health or c.stats.qi < before_qi)


if __name__ == "__main__":
    unittest.main()
