"""End-to-end CLI test: drive main.py exactly as a player would, real stdin/stdout."""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent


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

    def test_new_game_creates_save_and_exits_cleanly(self):
        result = self.run_cli("Wu Jing\n1\n0\n", "--new")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(self.save.exists())
        data = self.payload()
        self.assertEqual(data["player"]["name"], "Wu Jing")
        self.assertEqual(data["world"]["location"], "Sekte Azure Cloud")

    def test_main_menu_lists_the_five_specified_options(self):
        result = self.run_cli("Wu Jing\n1\n0\n", "--new")
        for label in ("Meditasi", "Aksi Bebas", "Umur+", "Status", "Keluar"):
            self.assertIn(label, result.stdout)

    def test_status_option_shows_realm_lifespan_and_stats(self):
        result = self.run_cli("Wu Jing\n1\n4\n0\n", "--new")
        self.assertIn("Qi Refining", result.stdout)
        self.assertIn("Lifespan", result.stdout)
        self.assertIn("Health", result.stdout)

    def test_meditation_raises_qi_and_costs_sanity(self):
        self.run_cli("Wu Jing\n1\n1\n0\n", "--new")
        data = self.payload()
        self.assertGreater(data["player"]["stats"]["qi"], 0)
        self.assertLess(data["player"]["stats"]["sanity"], 100)

    def test_age_up_advances_age_and_shows_an_event(self):
        result = self.run_cli("Wu Jing\n1\n3\n1\n0\n", "--new")
        self.assertIn("[Event]", result.stdout)
        self.assertIn("17 tahun", result.stdout)
        self.assertEqual(self.payload()["player"]["age"], 17)

    def test_free_action_work_earns_wealth_through_the_submenu(self):
        before = None
        self.run_cli("Wu Jing\n1\n0\n", "--new")
        before = self.payload()["player"]["stats"]["wealth"]

        self.run_cli("2\n1\n1\n0\n")
        data = self.payload()
        self.assertGreater(data["player"]["stats"]["wealth"], before)
        self.assertLess(data["player"]["stats"]["health"], 100)

    def test_free_action_study_raises_intelligence(self):
        self.run_cli("Wu Jing\n1\n0\n", "--new")
        before = self.payload()["player"]["stats"]["intelligence"]
        self.run_cli("2\n2\n1\n0\n")
        self.assertGreater(self.payload()["player"]["stats"]["intelligence"], before)

    def test_foraging_can_put_an_item_in_the_inventory(self):
        stream = "Wu Jing\n1\n" + "2\n3\n1\n" * 25 + "0\n"
        result = self.run_cli(stream, "--new")
        self.assertIn("[Event]", result.stdout)
        self.assertTrue(self.payload()["player"]["inventory"])

    def test_event_choice_is_applied_to_the_save(self):
        self.run_cli("Wu Jing\n1\n0\n", "--new")
        before = self.payload()["player"]["stats"]
        self.run_cli("2\n3\n1\n0\n")
        after = self.payload()["player"]["stats"]
        self.assertNotEqual(before, after)

    def test_rogue_background_starts_in_desa_fajar(self):
        self.run_cli("Li Wei\n2\n0\n", "--new")
        data = self.payload()
        self.assertEqual(data["world"]["location"], "Desa Fajar")
        self.assertEqual(data["player"]["flags"]["background"], "Rogue Cultivator")

    def test_death_ends_the_run_without_crashing(self):
        self.run_cli("Wu Jing\n1\n0\n", "--new")
        data = self.payload()
        data["player"]["stats"]["health"] = 0
        self.save.write_text(json.dumps(data), encoding="utf-8")

        result = self.run_cli("0\n")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("main.py --new", result.stdout)
