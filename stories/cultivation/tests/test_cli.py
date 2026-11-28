"""End-to-end CLI test: drive main.py exactly as a player would, real stdin/stdout."""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[3]           # story-life/


class CliTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.save = Path(self.tmp.name) / "save.json"

    def tearDown(self):
        self.tmp.cleanup()

    def run_cli(self, stdin_text, *args):
        env = dict(os.environ, XIANXIA_SAVE=str(self.save))
        return subprocess.run(
            [sys.executable, "main.py"] + list(args),
            input=stdin_text,
            capture_output=True,
            text=True,
            cwd=str(PROJECT),
            env=env,
            timeout=60,
        )

    def payload(self):
        return json.loads(self.save.read_text(encoding="utf-8"))

    def seed_inventory(self, items, health=None, wealth=None):
        data = self.payload()
        data["player"]["inventory"] = list(items)
        if health is not None:
            data["player"]["stats"]["health"] = health
        if wealth is not None:
            data["player"]["stats"]["wealth"] = wealth
        self.save.write_text(json.dumps(data), encoding="utf-8")

    def set_age(self, age):
        data = self.payload()
        data["player"]["age"] = age
        self.save.write_text(json.dumps(data), encoding="utf-8")

    def test_new_game_creates_save_and_exits_cleanly(self):
        result = self.run_cli("1\nWu Jing\n1\n0\n", "--new")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(self.save.exists())
        data = self.payload()
        self.assertEqual(data["player"]["name"], "Wu Jing")
        self.assertEqual(data["world"]["location"], "Sekte Azure Cloud")

    def test_main_menu_lists_the_five_specified_options(self):
        result = self.run_cli("1\nWu Jing\n1\n0\n", "--new")
        for label in ("Meditasi", "Aksi Bebas", "Umur+", "Status", "Buka Tas", "Keluar"):
            self.assertIn(label, result.stdout)

    def test_bag_screen_lists_owned_items_and_pill_effects(self):
        self.run_cli("1\nWu Jing\n1\n0\n", "--new")
        self.seed_inventory(["pil_pemulih", "pil_qi"])
        result = self.run_cli("5\n0\n0\n")
        self.assertIn("Pil Pemulih", result.stdout)
        self.assertIn("Pil Qi", result.stdout)
        self.assertIn("+30 Health", result.stdout)
    def test_bag_screen_reports_an_empty_bag(self):
        self.run_cli("1\nWu Jing\n1\n0\n", "--new")
        result = self.run_cli("5\n0\n0\n")
        self.assertIn("kosong", result.stdout.lower())

    def test_consuming_a_pill_from_the_bag_changes_stats_and_save(self):
        self.run_cli("1\nWu Jing\n1\n0\n", "--new")
        self.seed_inventory(["pil_qi"], health=50)
        result = self.run_cli("5\n1\n\n0\n")
        data = self.payload()
        self.assertEqual(data["player"]["stats"]["qi"], 50)
        self.assertEqual(data["player"]["inventory"], [])
        self.assertIn("[Sistem]", result.stdout)

    def test_market_purchase_through_the_free_action_menu(self):
        self.run_cli("1\nWu Jing\n1\n0\n", "--new")
        wealth_before = self.payload()["player"]["stats"]["wealth"]
        result = self.run_cli("2\n5\n2\n1\n0\n0\n")
        data = self.payload()
        self.assertEqual(data["player"]["stats"]["wealth"], wealth_before - 20)
        self.assertEqual(data["player"]["inventory"], ["pil_qi"])
        self.assertIn("[Pasar]", result.stdout)

    def test_market_refuses_a_purchase_without_wealth(self):
        self.run_cli("1\nWu Jing\n1\n0\n", "--new")
        self.seed_inventory([], wealth=5)
        result = self.run_cli("2\n5\n1\n0\n0\n")
        self.assertEqual(self.payload()["player"]["inventory"], [])
        self.assertIn("tidak cukup", result.stdout)

    def test_sect_stipend_notice_appears_when_aging_to_a_tenth_year(self):
        self.run_cli("1\nWu Jing\n1\n0\n", "--new")
        self.set_age(29)
        result = self.run_cli("3\n1\n0\n")
        self.assertIn("[Sekte]", result.stdout)
        self.assertIn("Pil", result.stdout)
        inventory = self.payload()["player"]["inventory"]
        self.assertTrue(any(entry.startswith("pil_") for entry in inventory))

    def test_status_option_shows_realm_lifespan_and_stats(self):
        result = self.run_cli("1\nWu Jing\n1\n4\n\n0\n", "--new")
        self.assertIn("Qi Refining", result.stdout)
        self.assertIn("Lifespan", result.stdout)
        self.assertIn("Health", result.stdout)

    def test_meditation_raises_qi_and_costs_sanity(self):
        self.run_cli("1\nWu Jing\n1\n1\n0\n", "--new")
        data = self.payload()
        self.assertGreater(data["player"]["stats"]["qi"], 0)
        self.assertLess(data["player"]["stats"]["sanity"], 100)

    def test_age_up_advances_age_and_shows_an_event(self):
        result = self.run_cli("1\nWu Jing\n1\n3\n1\n0\n", "--new")
        self.assertIn("[Event]", result.stdout)
        self.assertIn("17 tahun", result.stdout)
        self.assertEqual(self.payload()["player"]["age"], 17)

    def test_free_action_work_earns_wealth_through_the_submenu(self):
        before = None
        self.run_cli("1\nWu Jing\n1\n0\n", "--new")
        before = self.payload()["player"]["stats"]["wealth"]

        self.run_cli("2\n1\n1\n0\n")
        data = self.payload()
        self.assertGreater(data["player"]["stats"]["wealth"], before)
        self.assertLess(data["player"]["stats"]["health"], 100)

    def test_free_action_study_raises_intelligence(self):
        self.run_cli("1\nWu Jing\n1\n0\n", "--new")
        before = self.payload()["player"]["stats"]["intelligence"]
        self.run_cli("2\n2\n1\n0\n")
        self.assertGreater(self.payload()["player"]["stats"]["intelligence"], before)

    def test_foraging_can_put_an_item_in_the_inventory(self):
        stream = "1\nWu Jing\n1\n" + "2\n3\n1\n" * 25 + "0\n"
        result = self.run_cli(stream, "--new")
        self.assertIn("[Event]", result.stdout)
        self.assertTrue(self.payload()["player"]["inventory"])

    def test_event_choice_is_applied_to_the_save(self):
        self.run_cli("1\nWu Jing\n1\n0\n", "--new")
        before = self.payload()["player"]["stats"]
        self.run_cli("2\n3\n1\n0\n")
        after = self.payload()["player"]["stats"]
        self.assertNotEqual(before, after)

    def test_rogue_background_starts_in_desa_fajar(self):
        self.run_cli("1\nLi Wei\n2\n0\n", "--new")
        data = self.payload()
        self.assertEqual(data["world"]["location"], "Desa Fajar")
        self.assertEqual(data["player"]["flags"]["background"], "Rogue Cultivator")

    def test_death_ends_the_run_without_crashing(self):
        self.run_cli("1\nWu Jing\n1\n0\n", "--new")
        data = self.payload()
        data["player"]["stats"]["health"] = 0
        self.save.write_text(json.dumps(data), encoding="utf-8")

        result = self.run_cli("0\n")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("main.py --new", result.stdout)


class WorldSelectorTests(CliTests):
    def test_opening_screen_lists_three_worlds(self):
        result = self.run_cli("1\nWu Jing\n1\n0\n", "--new")
        for label in ("Pilih Dunia", "Kultivasi", "Fantasi", "Cosmic Horror"):
            self.assertIn(label, result.stdout)
        self.assertIn("Tersedia", result.stdout)
        self.assertIn("Segera", result.stdout)

    def test_chosen_world_is_saved_as_active_story(self):
        self.run_cli("1\nWu Jing\n1\n0\n", "--new")
        self.assertEqual(self.payload()["meta"]["active_story"], "cultivation")

    def test_unavailable_world_falls_back_to_cultivation(self):
        result = self.run_cli("2\nWu Jing\n1\n0\n", "--new")
        self.assertIn("belum dibuka", result.stdout)
        self.assertEqual(self.payload()["meta"]["active_story"], "cultivation")

    def test_resuming_skips_the_world_selector(self):
        self.run_cli("1\nWu Jing\n1\n0\n", "--new")
        result = self.run_cli("0\n")
        self.assertNotIn("Pilih Dunia", result.stdout)
        self.assertIn("Wu Jing", result.stdout)

    def test_nonsense_world_input_defaults_to_cultivation(self):
        self.run_cli("99\nWu Jing\n1\n0\n", "--new")
        self.assertEqual(self.payload()["meta"]["active_story"], "cultivation")
