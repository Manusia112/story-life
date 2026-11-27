"""End-to-end CLI test: run main.py as the player would, with real stdin/stdout."""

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

    def test_new_game_creates_save_and_exits_cleanly(self):
        result = self.run_cli("Wu Jing\n1\n1\n9\n", "--new")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(self.save.exists())
        payload = json.loads(self.save.read_text(encoding="utf-8"))
        self.assertEqual(payload["player"]["name"], "Wu Jing")
        self.assertEqual(payload["world"]["location"], "Sekte Azure Cloud")

    def test_second_run_resumes_the_same_character(self):
        self.run_cli("Wu Jing\n1\n8\n9\n", "--new")
        payload = json.loads(self.save.read_text(encoding="utf-8"))
        age_first = payload["player"]["age"]

        result = self.run_cli("9\n")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Wu Jing", result.stdout)
        self.assertIn("%d tahun" % age_first, result.stdout)

    def test_action_is_persisted_after_quit(self):
        self.run_cli("Wu Jing\n1\n1\n9\n", "--new")
        payload = json.loads(self.save.read_text(encoding="utf-8"))
        self.assertGreater(payload["player"]["stats"]["qi"], 0)
        self.assertTrue(payload["history"])

    def test_rogue_background_starts_in_desa_fajar(self):
        self.run_cli("Li Wei\n2\n9\n", "--new")
        payload = json.loads(self.save.read_text(encoding="utf-8"))
        self.assertEqual(payload["world"]["location"], "Desa Fajar")
        self.assertEqual(payload["player"]["flags"]["background"], "Rogue Cultivator")

    def test_death_ends_the_run_without_crashing(self):
        self.run_cli("Wu Jing\n1\n8\n9\n", "--new")
        payload = json.loads(self.save.read_text(encoding="utf-8"))
        payload["player"]["stats"]["health"] = 0
        self.save.write_text(json.dumps(payload), encoding="utf-8")

        result = self.run_cli("9\n")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Jalankan `python3 main.py --new`", result.stdout)
