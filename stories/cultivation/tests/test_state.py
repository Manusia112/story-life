"""Tests for character state: statistics, spiritual root, realms, lifespan, aging."""

import unittest

from stories.cultivation.rng import Rng
from stories.cultivation.state import (
    BASE_LIFESPAN,
    CULTIVATION_REALMS,
    ELEMENTS,
    REALM_ORDER,
    ROOT_QUALITIES,
    STATUS_ALIVE,
    STATUS_DEAD,
    STATUS_INSANE,
    age_one_year,
    check_lifespan,
    lifespan,
    new_character,
    qi_per_stage,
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


class RealmDictionaryTests(unittest.TestCase):
    def test_realm_order_matches_the_spec(self):
        self.assertEqual(
            REALM_ORDER,
            ["Fana", "Qi Refining", "Foundation Establishment", "Core Formation"],
        )

    def test_qi_refining_has_thirteen_layers_of_one_hundred_qi(self):
        realm = CULTIVATION_REALMS["Qi Refining"]
        self.assertEqual(realm["stages"], 13)
        self.assertEqual(realm["qi_per_stage"], 100)
        self.assertEqual(realm["lifespan_bonus"], 20)

    def test_foundation_has_three_stages_of_one_thousand_qi(self):
        realm = CULTIVATION_REALMS["Foundation Establishment"]
        self.assertEqual(realm["stages"], 3)
        self.assertEqual(realm["qi_per_stage"], 1000)
        self.assertEqual(realm["lifespan_bonus"], 200)

    def test_core_formation_has_three_stages_of_five_thousand_qi(self):
        realm = CULTIVATION_REALMS["Core Formation"]
        self.assertEqual(realm["stages"], 3)
        self.assertEqual(realm["qi_per_stage"], 5000)
        self.assertEqual(realm["lifespan_bonus"], 500)

    def test_qi_per_stage_helper_follows_current_realm(self):
        c = new_character("Wu Jing", "Sect Disciple", Rng("s1"))
        self.assertEqual(qi_per_stage(c), 100)
        c.realm = "Foundation Establishment"
        self.assertEqual(qi_per_stage(c), 1000)
        c.realm = "Core Formation"
        self.assertEqual(qi_per_stage(c), 5000)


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
        self.assertLess(grades.count("Chaos"), grades.count("Palsu"))

    def test_root_quality_orders_cultivation_speed(self):
        low = new_character("a", "Sect Disciple", Rng("s1"))
        low.root_quality = "Palsu"
        high = new_character("b", "Sect Disciple", Rng("s1"))
        high.root_quality = "Chaos"
        self.assertGreater(high.cultivation_multiplier(), low.cultivation_multiplier())


class RealmLabelTests(unittest.TestCase):
    def test_mortal_label(self):
        c = new_character("Wu Jing", "Sect Disciple", Rng("s1"))
        self.assertEqual(c.realm_label(), "Fana")

    def test_qi_refining_uses_layer_wording(self):
        c = new_character("Wu Jing", "Sect Disciple", Rng("s1"))
        c.realm = "Qi Refining"
        c.stage = 7
        self.assertEqual(c.realm_label(), "Qi Refining Lapisan 7")

    def test_foundation_uses_awal_tengah_akhir_wording(self):
        c = new_character("Wu Jing", "Sect Disciple", Rng("s1"))
        c.realm = "Foundation Establishment"
        c.stage = 2
        self.assertEqual(c.realm_label(), "Foundation Establishment Tengah")


class LifespanTests(unittest.TestCase):
    def test_mortal_lifespan_is_base_value(self):
        c = new_character("Wu Jing", "Sect Disciple", Rng("s1"))
        self.assertEqual(lifespan(c), BASE_LIFESPAN)

    def test_qi_refining_adds_twenty_years_once_regardless_of_layer(self):
        c = new_character("Wu Jing", "Sect Disciple", Rng("s1"))
        c.realm = "Qi Refining"
        for stage in (1, 7, 13):
            c.stage = stage
            self.assertEqual(lifespan(c), BASE_LIFESPAN + 20)

    def test_foundation_stacks_previous_realm_bonus(self):
        c = new_character("Wu Jing", "Sect Disciple", Rng("s1"))
        c.realm = "Foundation Establishment"
        c.stage = 1
        self.assertEqual(lifespan(c), BASE_LIFESPAN + 20 + 200)

    def test_core_formation_stacks_both_previous_bonuses(self):
        c = new_character("Wu Jing", "Sect Disciple", Rng("s1"))
        c.realm = "Core Formation"
        c.stage = 3
        self.assertEqual(lifespan(c), BASE_LIFESPAN + 20 + 200 + 500)


class CheckLifespanTests(unittest.TestCase):
    def test_within_limit_costs_nothing(self):
        c = new_character("Wu Jing", "Sect Disciple", Rng("s1"))
        before = c.stats.health
        self.assertEqual(check_lifespan(c), [])
        self.assertEqual(c.stats.health, before)

    def test_past_limit_drains_health_drastically(self):
        c = new_character("Wu Jing", "Sect Disciple", Rng("s1"))
        c.age = lifespan(c) + 1
        before = c.stats.health
        lines = check_lifespan(c)
        self.assertGreaterEqual(before - c.stats.health, 15)
        self.assertTrue(lines)
        self.assertTrue(lines[0].startswith("[Sistem]"))

    def test_drain_grows_as_the_character_outlives_the_limit_further(self):
        c = new_character("Wu Jing", "Sect Disciple", Rng("s1"))
        c.age = lifespan(c) + 1
        check_lifespan(c)
        first_year_health = c.stats.health
        c.age += 10
        check_lifespan(c)
        self.assertLess(c.stats.health, first_year_health)

    def test_health_never_goes_below_zero(self):
        c = new_character("Wu Jing", "Sect Disciple", Rng("s1"))
        c.age = lifespan(c) + 200
        check_lifespan(c)
        self.assertEqual(c.stats.health, 0)


class AgingTests(unittest.TestCase):
    def test_aging_increments_age_only(self):
        c = new_character("Wu Jing", "Sect Disciple", Rng("s1"))
        before = c.stats.health
        age_one_year(c)
        self.assertEqual(c.age, 17)
        self.assertEqual(c.stats.health, before)

    def test_zero_health_means_dead(self):
        c = new_character("Wu Jing", "Sect Disciple", Rng("s1"))
        c.stats.health = 0
        self.assertEqual(status_of(c), STATUS_DEAD)

    def test_zero_sanity_means_insane(self):
        c = new_character("Wu Jing", "Sect Disciple", Rng("s1"))
        c.stats.sanity = 0
        self.assertEqual(status_of(c), STATUS_INSANE)
