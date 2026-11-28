"""Tests for the local web server: API endpoints, static files, image fallback."""

import json
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path

from stories.cultivation.web import create_server

STORY_ROOT = Path(__file__).resolve().parent.parent      # stories/cultivation/
PROJECT = STORY_ROOT.parents[1]                          # story-life/


class WebTestCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.save = Path(self.tmp.name) / "save.json"
        self.server = create_server(save_path=self.save, host="127.0.0.1", port=0)
        self.base = "http://127.0.0.1:%d" % self.server.server_address[1]
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=5)
        self.tmp.cleanup()

    def request(self, path, payload=None, method=None, raw=False):
        url = self.base + path
        data = None
        headers = {}
        if payload is not None:
            data = json.dumps(payload).encode("utf-8")
            headers["Content-Type"] = "application/json"
        req = urllib.request.Request(url, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=10) as response:
                body = response.read()
                if raw:
                    return response.status, body, response.headers
                return response.status, json.loads(body.decode("utf-8")), response.headers
        except urllib.error.HTTPError as error:
            body = error.read()
            if raw:
                return error.code, body, error.headers
            try:
                return error.code, json.loads(body.decode("utf-8")), error.headers
            except json.JSONDecodeError:
                return error.code, {"raw": body.decode("utf-8", "replace")}, error.headers

    def new_game(self, name="Wu Jing", background="Sect Disciple"):
        status, body, _ = self.request(
            "/api/new", {"name": name, "background": background}, method="POST"
        )
        self.assertEqual(status, 200, body)
        return body


class StaticFileTests(WebTestCase):
    def test_index_is_served_as_html(self):
        status, body, headers = self.request("/", raw=True)
        self.assertEqual(status, 200)
        self.assertIn("text/html", headers["Content-Type"])
        self.assertIn(b"<html", body.lower())

    def test_index_declares_a_mobile_viewport(self):
        _, body, _ = self.request("/", raw=True)
        self.assertIn(b"viewport", body)
        self.assertIn(b"width=device-width", body)

    def test_index_loads_the_two_google_fonts(self):
        _, body, _ = self.request("/", raw=True)
        text = body.decode("utf-8")
        self.assertIn("Merriweather", text)
        self.assertIn("Inter", text)

    def test_index_has_the_four_main_buttons(self):
        _, body, _ = self.request("/", raw=True)
        text = body.decode("utf-8")
        for label in ("Meditasi", "Aksi Bebas", "Umur+", "Buka Tas"):
            self.assertIn(label, text)

    def test_css_is_served_with_the_right_content_type(self):
        status, body, headers = self.request("/static/style.css", raw=True)
        self.assertEqual(status, 200)
        self.assertIn("text/css", headers["Content-Type"])
        self.assertIn(b"flex", body)

    def test_javascript_is_served_with_the_right_content_type(self):
        status, body, headers = self.request("/static/app.js", raw=True)
        self.assertEqual(status, 200)
        self.assertIn("javascript", headers["Content-Type"])

    def test_unknown_path_returns_404(self):
        status, _, _ = self.request("/tidak-ada", raw=True)
        self.assertEqual(status, 404)

    def test_directory_traversal_is_refused(self):
        status, _, _ = self.request("/static/../../save.json", raw=True)
        self.assertIn(status, (400, 403, 404))


class StateApiTests(WebTestCase):
    def test_state_before_a_game_exists_asks_for_setup(self):
        status, body, _ = self.request("/api/state")
        self.assertEqual(status, 200)
        self.assertTrue(body["needs_setup"])

    def test_new_game_creates_the_save_file(self):
        self.new_game()
        self.assertTrue(self.save.exists())
        data = json.loads(self.save.read_text(encoding="utf-8"))
        self.assertEqual(data["player"]["name"], "Wu Jing")

    def test_state_exposes_the_five_header_numbers(self):
        self.new_game()
        _, body, _ = self.request("/api/state")
        stats = body["player"]["stats"]
        for key in ("health", "qi", "sanity", "wealth"):
            self.assertIn(key, stats)
        self.assertIn("age", body["player"])

    def test_state_never_leaks_hidden_karma(self):
        self.new_game()
        _, body, _ = self.request("/api/state")
        self.assertNotIn("karma", json.dumps(body).lower())
        self.assertNotIn("hidden_stats", json.dumps(body))

    def test_state_lists_the_market_and_the_bag(self):
        self.new_game()
        _, body, _ = self.request("/api/state")
        self.assertEqual(len(body["market"]), 3)
        self.assertEqual(body["player"]["inventory"], [])

    def test_state_reports_the_action_labels_for_the_ui(self):
        self.new_game()
        _, body, _ = self.request("/api/state")
        keys = {entry["key"] for entry in body["free_actions"]}
        self.assertEqual(keys, {"work", "study", "forage", "train_body"})

    def test_new_game_rejects_an_empty_name(self):
        status, body, _ = self.request("/api/new", {"name": "  "}, method="POST")
        self.assertEqual(status, 400)


class ActionApiTests(WebTestCase):
    def setUp(self):
        super().setUp()
        self.new_game()

    def test_meditation_raises_qi_and_returns_a_log(self):
        _, body, _ = self.request("/api/action", {"action": "meditate"}, method="POST")
        self.assertGreater(body["player"]["stats"]["qi"], 0)
        self.assertTrue(body["log"])

    def test_action_is_persisted_immediately(self):
        self.request("/api/action", {"action": "meditate"}, method="POST")
        data = json.loads(self.save.read_text(encoding="utf-8"))
        self.assertGreater(data["player"]["stats"]["qi"], 0)

    def test_unknown_action_is_a_bad_request(self):
        status, body, _ = self.request("/api/action", {"action": "terbang"}, method="POST")
        self.assertEqual(status, 400)

    def test_work_adds_wealth(self):
        before = self.request("/api/state")[1]["player"]["stats"]["wealth"]
        _, body, _ = self.request("/api/action", {"action": "work"}, method="POST")
        self.assertGreater(body["player"]["stats"]["wealth"], before)

    def test_age_up_advances_the_age_and_can_raise_an_event(self):
        _, body, _ = self.request("/api/age-up", {}, method="POST")
        self.assertEqual(body["player"]["age"], 17)

    def test_age_up_event_exposes_choices_and_an_image_url(self):
        body = None
        for _ in range(12):
            _, body, _ = self.request("/api/age-up", {}, method="POST")
            if body.get("event"):
                break
        self.assertIsNotNone(body.get("event"))
        self.assertGreaterEqual(len(body["event"]["choices"]), 2)
        self.assertTrue(body["event"]["image_url"].startswith("/media/events/"))
        self.assertIn("image_exists", body["event"])

    def test_event_choice_resolves_and_clears_the_event(self):
        body = None
        for _ in range(12):
            _, body, _ = self.request("/api/age-up", {}, method="POST")
            if body.get("event"):
                break
        key = body["event"]["choices"][0]["key"]
        _, after, _ = self.request("/api/event", {"choice": key}, method="POST")
        self.assertIsNone(after["event"])

    def test_resolving_without_an_event_is_a_bad_request(self):
        status, _, _ = self.request("/api/event", {"choice": "apa"}, method="POST")
        self.assertEqual(status, 400)

    def test_consuming_a_pill_through_the_api(self):
        data = json.loads(self.save.read_text(encoding="utf-8"))
        data["player"]["inventory"] = ["pil_qi"]
        self.save.write_text(json.dumps(data), encoding="utf-8")
        self.server.session.reload()

        _, body, _ = self.request("/api/bag/use", {"item": "pil_qi"}, method="POST")
        self.assertEqual(body["player"]["stats"]["qi"], 50)
        self.assertEqual(body["player"]["inventory"], [])

    def test_buying_a_pill_through_the_api(self):
        data = json.loads(self.save.read_text(encoding="utf-8"))
        data["player"]["stats"]["wealth"] = 60
        self.save.write_text(json.dumps(data), encoding="utf-8")
        self.server.session.reload()

        _, body, _ = self.request("/api/market/buy", {"item": "pil_qi"}, method="POST")
        self.assertEqual(body["player"]["stats"]["wealth"], 40)
        self.assertEqual([entry["id"] for entry in body["player"]["inventory"]], ["pil_qi"])

    def test_breakthrough_is_refused_without_enough_qi(self):
        status, body, _ = self.request("/api/breakthrough", {}, method="POST")
        self.assertEqual(status, 200)
        self.assertFalse(body["breakthrough"])

    def test_external_save_edit_is_picked_up(self):
        data = json.loads(self.save.read_text(encoding="utf-8"))
        data["player"]["stats"]["wealth"] = 333
        self.save.write_text(json.dumps(data), encoding="utf-8")

        _, body, _ = self.request("/api/state")
        self.assertEqual(body["player"]["stats"]["wealth"], 333)

    def test_server_own_write_does_not_trigger_a_stale_reload(self):
        _, first, _ = self.request("/api/action", {"action": "work"}, method="POST")
        _, second, _ = self.request("/api/state")
        self.assertEqual(first["player"]["stats"]["wealth"], second["player"]["stats"]["wealth"])


class MediaTests(WebTestCase):
    def test_missing_event_image_returns_404_so_the_ui_can_fall_back(self):
        status, _, _ = self.request("/media/events/tidak_ada.png", raw=True)
        self.assertEqual(status, 404)

    def test_prompt_manifest_is_reachable_for_the_ui(self):
        status, body, _ = self.request("/media/prompts.json")
        self.assertEqual(status, 200)
        self.assertIn("rusty_sword", body)


class PageScriptTests(unittest.TestCase):
    def test_app_js_implements_the_image_fallback(self):
        script = (PROJECT / "web" / "app.js").read_text(encoding="utf-8")
        self.assertIn("onerror", script)
        self.assertIn("/media/events/", script)

    def test_app_js_uses_the_api_endpoints(self):
        script = (PROJECT / "web" / "app.js").read_text(encoding="utf-8")
        for endpoint in ("/api/state", "/api/action", "/api/age-up", "/api/event"):
            self.assertIn(endpoint, script)

    def test_style_sets_the_three_stat_colours(self):
        css = (PROJECT / "web" / "style.css").read_text(encoding="utf-8")
        self.assertIn("--health", css)
        self.assertIn("--qi", css)
        self.assertIn("--sanity", css)

    def test_style_uses_flex_or_grid_and_big_touch_targets(self):
        css = (PROJECT / "web" / "style.css").read_text(encoding="utf-8")
        self.assertTrue("display: flex" in css or "display: grid" in css)
        self.assertIn("min-height", css)


if __name__ == "__main__":
    unittest.main()
