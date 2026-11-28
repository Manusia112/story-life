"""Tests for the item catalog, inventory helpers, consumption and the market."""

import unittest

from stories.cultivation import items
from stories.cultivation.items import (
    ITEMS,
    add_item,
    buy_item,
    consume_item,
    count_items,
    item_label,
    market_stock,
)
from stories.cultivation.rng import Rng
from stories.cultivation.state import Character, Stats, new_character


def make(background="Sect Disciple", seed="s1"):
    return new_character("Wu Jing", background, Rng(seed))


class CatalogTests(unittest.TestCase):
    def test_three_basic_pills_exist(self):
        self.assertEqual(
            [item_label(i) for i in ("pil_pemulih", "pil_qi", "pil_penenang")],
            ["Pil Pemulih", "Pil Qi", "Pil Penenang"],
        )

    def test_pill_effects_match_the_spec(self):
        self.assertEqual(ITEMS["pil_pemulih"]["effects"], {"health": 30})
        self.assertEqual(ITEMS["pil_qi"]["effects"], {"qi": 50})
        self.assertEqual(ITEMS["pil_penenang"]["effects"], {"sanity": 20})

    def test_basic_pills_cost_twenty_wealth(self):
        for key in ("pil_pemulih", "pil_qi", "pil_penenang"):
            self.assertEqual(ITEMS[key]["price"], 20)

    def test_every_catalog_item_declares_name_kind_and_price(self):
        for key, entry in ITEMS.items():
            self.assertTrue(entry["name"], key)
            self.assertIn(entry["kind"], ("consumable", "material", "container"), key)
            self.assertGreaterEqual(entry["price"], 0, key)

    def test_market_stock_is_the_three_basic_pills(self):
        self.assertEqual(market_stock(), ["pil_pemulih", "pil_qi", "pil_penenang"])

    def test_legacy_display_names_map_to_ids(self):
        self.assertEqual(items.LEGACY_ITEM_NAMES["Pedang Berkarat"], "pedang_berkarat")
        self.assertEqual(items.LEGACY_ITEM_NAMES["Pil Qi"], "pil_qi")


class InventoryHelperTests(unittest.TestCase):
    def test_new_character_starts_with_an_empty_bag(self):
        self.assertEqual(make().inventory, [])

    def test_add_item_appends_one_entry(self):
        c = make()
        add_item(c, "pil_qi")
        self.assertEqual(c.inventory, ["pil_qi"])

    def test_add_item_twice_keeps_two_entries(self):
        c = make()
        add_item(c, "pil_qi")
        add_item(c, "pil_qi")
        self.assertEqual(c.inventory, ["pil_qi", "pil_qi"])

    def test_count_items_groups_duplicates(self):
        c = make()
        add_item(c, "pil_qi")
        add_item(c, "pil_qi")
        add_item(c, "pil_pemulih")
        self.assertEqual(count_items(c.inventory), {"pil_qi": 2, "pil_pemulih": 1})


class ConsumeTests(unittest.TestCase):
    def setUp(self):
        self.c = make()
        self.c.stats.health = 40
        self.c.stats.qi = 0
        self.c.stats.sanity = 50

    def test_healing_pill_restores_thirty_health_and_leaves_the_bag(self):
        add_item(self.c, "pil_pemulih")
        lines = consume_item(self.c, "pil_pemulih")
        self.assertEqual(self.c.stats.health, 70)
        self.assertEqual(self.c.inventory, [])
        self.assertTrue(any(line.startswith("[Sistem]") for line in lines))

    def test_qi_pill_adds_fifty_qi(self):
        add_item(self.c, "pil_qi")
        consume_item(self.c, "pil_qi")
        self.assertEqual(self.c.stats.qi, 50)
        self.assertEqual(self.c.inventory, [])

    def test_calming_pill_restores_twenty_sanity(self):
        add_item(self.c, "pil_penenang")
        consume_item(self.c, "pil_penenang")
        self.assertEqual(self.c.stats.sanity, 70)

    def test_healing_is_capped_at_max_health(self):
        self.c.stats.health = 90
        self.c.stats.max_health = 100
        add_item(self.c, "pil_pemulih")
        consume_item(self.c, "pil_pemulih")
        self.assertEqual(self.c.stats.health, 100)

    def test_sanity_is_capped_at_one_hundred(self):
        self.c.stats.sanity = 95
        add_item(self.c, "pil_penenang")
        consume_item(self.c, "pil_penenang")
        self.assertEqual(self.c.stats.sanity, 100)

    def test_consuming_an_absent_item_changes_nothing(self):
        before = self.c.stats.to_dict()
        lines = consume_item(self.c, "pil_qi")
        self.assertEqual(self.c.stats.to_dict(), before)
        self.assertTrue(any("tidak ada" in line for line in lines))

    def test_material_cannot_be_consumed(self):
        add_item(self.c, "pedang_berkarat")
        before = self.c.stats.to_dict()
        lines = consume_item(self.c, "pedang_berkarat")
        self.assertEqual(self.c.stats.to_dict(), before)
        self.assertIn("pedang_berkarat", self.c.inventory)
        self.assertTrue(any("tidak bisa dikonsumsi" in line for line in lines))

    def test_consuming_one_of_two_leaves_the_other(self):
        add_item(self.c, "pil_qi")
        add_item(self.c, "pil_qi")
        consume_item(self.c, "pil_qi")
        self.assertEqual(self.c.inventory, ["pil_qi"])


class MarketTests(unittest.TestCase):
    def test_buying_costs_twenty_wealth_and_adds_the_item(self):
        c = make()
        c.stats.wealth = 50
        lines = buy_item(c, "pil_qi")
        self.assertEqual(c.stats.wealth, 30)
        self.assertEqual(c.inventory, ["pil_qi"])
        self.assertTrue(lines)

    def test_buying_without_enough_wealth_is_refused(self):
        c = make()
        c.stats.wealth = 19
        lines = buy_item(c, "pil_qi")
        self.assertEqual(c.stats.wealth, 19)
        self.assertEqual(c.inventory, [])
        self.assertTrue(any("tidak cukup" in line for line in lines))

    def test_buying_an_unknown_item_is_refused(self):
        c = make()
        c.stats.wealth = 100
        with self.assertRaises(KeyError):
            buy_item(c, "tidak_ada")


class LootTests(unittest.TestCase):
    def test_random_loot_only_returns_catalog_items(self):
        rng = Rng("loot")
        for _ in range(200):
            self.assertIn(items.random_loot_item(rng), ITEMS)

    def test_random_pill_only_returns_pills(self):
        rng = Rng("pills")
        for _ in range(200):
            self.assertIn(items.random_pill(rng), ("pil_pemulih", "pil_qi", "pil_penenang"))


class SaveRoundTripTests(unittest.TestCase):
    def test_inventory_survives_to_dict_and_back(self):
        c = make()
        add_item(c, "pil_qi")
        add_item(c, "pedang_berkarat")
        restored = Character.from_dict(c.to_dict())
        self.assertEqual(restored.inventory, ["pil_qi", "pedang_berkarat"])

    def test_legacy_display_name_inventory_is_migrated(self):
        c = make()
        data = c.to_dict()
        data["inventory"] = ["Pil Qi", "Pedang Berkarat"]
        restored = Character.from_dict(data)
        self.assertEqual(restored.inventory, ["pil_qi", "pedang_berkarat"])

    def test_unknown_inventory_entry_is_kept_as_is(self):
        c = make()
        data = c.to_dict()
        data["inventory"] = ["benda_ajaib"]
        restored = Character.from_dict(data)
        self.assertEqual(restored.inventory, ["benda_ajaib"])


class StatsIsolationTests(unittest.TestCase):
    def test_consuming_does_not_touch_max_stats(self):
        c = make()
        c.stats.health = 40
        before = Stats.from_dict(c.stats.to_dict())
        add_item(c, "pil_pemulih")
        consume_item(c, "pil_pemulih")
        self.assertEqual(c.stats.max_health, before.max_health)
        self.assertEqual(c.stats.max_qi, before.max_qi)
