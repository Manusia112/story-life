"""Tests for character state, spiritual root, lifespan and aging."""

import unittest

from xianxia.rng import Rng
from xianxia.state import (
    ELEMENTS,
    ROOT_QUALITIES,
    STATUS_ALIVE,
    STATUS_DEAD,
    STATUS_INSANE,
    age_one_year,
    lifespan,
    new_character,
    status_of,
)


class RngTests(unittest.TestCase):
    def test_same_seed_produces_same_sequence(self):
        a, b = Rng("seed"), Rng("seed")
        self.assertEqual([a.randint(1, 100) for _ in range(5)], [b.randint(1, 100) for _ in range(5)])

    def test_counter_advances_one_per_draw(self):
        r = Rng("seed")
        r.randint(1, 6)
        r.choice(["a", "b"])
        self.assertEqual(r.counter, 2)

    def test_state_roundtrips_through_dict(self):
        r = Rng("seed")
        r.randint(1, 6)
        restored = Rng.from_dict(r.to_dict())
        self.assertEqual(restored.randint(1, 6), r.randint(1, 6))


class CharacterCreationTests(unittest.TestCase):
    def test_new_character_keeps_background_and_valid_root(self):
        c = new_character("Wu Jing", "Sect Disciple", Rng("s1"))
        self.assertEqual(c.background, "Sect Disciple")
        self.assertIn(c.root_element, ELEMENTS)
        self.assertIn(c.root_quality, ROOT_QUALITIES)
        self.assertEqual(c.age, 16)

    def test_new_character_starts_alive_with_positive_vitals(self):
        c = new_character("Li Wei", "Rogue Cultivator", Rng("s2"))
        self.assertGreater(c.stats.health, 0)
        self.assertGreater(c.stats.sanity, 0)
        self.assertEqual(status_of(c), STATUS_ALIVE)

    def test_same_seed_generates_same_root(self):
        a = new_character("A", "Rogue Cultivator", Rng("seed"))
        b = new_character("B", "Rogue Cultivator", Rng("seed"))
        self.assertEqual((a.root_element, a.root_quality), (b.root_element, b.root_quality))

    def test_starting_location_depends_on_background(self):
        sect = new_character("A", "Sect Disciple", Rng("s1"))
        rogue = new_character("B", "Rogue Cultivator", Rng("s1"))
        self.assertEqual(sect.location, "Sekte Azure Cloud")
        self.assertEqual(rogue.location, "Desa Fajar")

    def test_chaos_root_is_rarer_than_pseudo_root(self):
        rng = Rng("rarity")
        grades = [new_character("x", "Sect Disciple", rng).root_quality for _ in range(4000)]
        self.assertLess(grades.count("Chaos"), grades.count("Pseudo"))

    def test_root_quality_orders_cultivation_speed(self):
        low = new_character("a", "Sect Disciple", Rng("s1"))
        low.root_quality = "Pseudo"
        high = new_character("b", "Sect Disciple", Rng("s1"))
        high.root_quality = "Chaos"
        self.assertGreater(high.cultivation_multiplier(), low.cultivation_multiplier())


class LifespanTests(unittest.TestCase):
    def test_mortal_lifespan_is_base_value(self):
        c = new_character("Wu Jing", "Sect Disciple", Rng("s1"))
        self.assertEqual(lifespan(c), 80)

    def test_qi_refining_fifth_layer_adds_twenty_years_per_layer(self):
        c = new_character("Wu Jing", "Sect Disciple", Rng("s1"))
        c.realm = "qi_refining"
        c.stage = 5
        self.assertEqual(lifespan(c), 80 + 5 * 20)

    def test_foundation_early_stage_stacks_previous_realm_bonus(self):
        c = new_character("Wu Jing", "Sect Disciple", Rng("s1"))
        c.realm = "foundation"
        c.stage = 1
        self.assertEqual(lifespan(c), 80 + 13 * 20 + 1 * 200)


class AgingTests(unittest.TestCase):
    def test_aging_within_lifespan_keeps_health_intact(self):
        c = new_character("Wu Jing", "Sect Disciple", Rng("s1"))
        before = c.stats.health
        age_one_year(c)
        self.assertEqual(c.age, 17)
        self.assertEqual(c.stats.health, before)

    def test_aging_past_lifespan_drains_health(self):
        c = new_character("Wu Jing", "Sect Disciple", Rng("s1"))
        c.age = lifespan(c)
        before = c.stats.health
        lines = age_one_year(c)
        self.assertLess(c.stats.health, before)
        self.assertTrue(any(l.startswith("[Sistem]") for l in lines))

    def test_drain_accelerates_the_further_past_lifespan(self):
        c = new_character("Wu Jing", "Sect Disciple", Rng("s1"))
        c.age = lifespan(c)
        age_one_year(c)
        after_first = c.stats.health
        for _ in range(10):
            age_one_year(c)
        self.assertLess(c.stats.health, after_first)

    def test_zero_health_means_dead(self):
        c = new_character("Wu Jing", "Sect Disciple", Rng("s1"))
        c.stats.health = 0
        self.assertEqual(status_of(c), STATUS_DEAD)

    def test_zero_sanity_means_insane(self):
        c = new_character("Wu Jing", "Sect Disciple", Rng("s1"))
        c.stats.sanity = 0
        self.assertEqual(status_of(c), STATUS_INSANE)
