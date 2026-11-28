"""Tests for the image render script: URL building, file naming, failure isolation."""

import json
import tempfile
import unittest
from pathlib import Path

from tools.render_images import (
    POLLINATIONS_URL,
    build_url,
    load_prompts,
    render_all,
    render_one,
    target_path,
)


class UrlTests(unittest.TestCase):
    def test_url_encodes_the_prompt(self):
        url = build_url("a rusty sword, blue glow", seed=7)
        self.assertTrue(url.startswith(POLLINATIONS_URL))
        self.assertIn("a%20rusty%20sword", url)
        self.assertNotIn(" ", url)

    def test_url_carries_size_nologo_and_seed(self):
        url = build_url("x", seed=123, width=512, height=512)
        self.assertIn("width=512", url)
        self.assertIn("height=512", url)
        self.assertIn("nologo=true", url)
        self.assertIn("seed=123", url)

    def test_url_pins_a_model_for_reproducibility(self):
        url = build_url("x", seed=1)
        self.assertIn("model=", url)


class TargetPathTests(unittest.TestCase):
    def test_target_uses_the_image_id_and_png_suffix(self):
        root = Path("/tmp/assets")
        self.assertEqual(target_path(root, "rusty_sword"), root / "rusty_sword.png")

    def test_target_rejects_empty_id(self):
        with self.assertRaises(ValueError):
            target_path(Path("/tmp"), "")


class LoadPromptsTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "prompts.json"

    def tearDown(self):
        self.tmp.cleanup()

    def test_returns_id_and_prompt_pairs(self):
        self.path.write_text(
            json.dumps(
                {
                    "rusty_sword": {"prompt": "a sword", "file": "assets/images/events/rusty_sword.png"},
                    "sealed_chest": {"prompt": "a chest", "file": "assets/images/events/sealed_chest.png"},
                }
            ),
            encoding="utf-8",
        )
        entries = load_prompts(self.path)
        self.assertEqual([e["id"] for e in entries], ["rusty_sword", "sealed_chest"])

    def test_missing_file_raises_a_clear_error(self):
        with self.assertRaises(FileNotFoundError):
            load_prompts(Path(self.tmp.name) / "tidak_ada.json")

    def test_entry_without_prompt_is_skipped(self):
        self.path.write_text(json.dumps({"kosong": {"file": "x.png"}}), encoding="utf-8")
        self.assertEqual(load_prompts(self.path), [])


class RenderOneTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_success_writes_a_png_file(self):
        def fake_fetch(url, timeout):
            return _tiny_jpeg()

        result = render_one(root=self.root, image_id="demo", prompt="x", seed=1, fetch=fake_fetch)
        self.assertTrue(result["ok"])
        written = self.root / "demo.png"
        self.assertTrue(written.exists())
        self.assertEqual(written.read_bytes()[:8], b"\x89PNG\r\n\x1a\n")

    def test_existing_file_is_kept_unless_forced(self):
        written = self.root / "demo.png"
        written.write_bytes(b"previous")
        calls = []

        def fake_fetch(url, timeout):
            calls.append(url)
            return _tiny_jpeg()

        result = render_one(root=self.root, image_id="demo", prompt="x", seed=1, fetch=fake_fetch)
        self.assertTrue(result["skipped"])
        self.assertEqual(written.read_bytes(), b"previous")
        self.assertEqual(calls, [])

    def test_force_rewrites_the_file(self):
        (self.root / "demo.png").write_bytes(b"previous")
        render_one(
            root=self.root,
            image_id="demo",
            prompt="x",
            seed=1,
            force=True,
            fetch=lambda url, timeout: _tiny_jpeg(),
        )
        self.assertNotEqual((self.root / "demo.png").read_bytes(), b"previous")

    def test_network_error_is_reported_not_raised(self):
        def boom(url, timeout):
            raise OSError("connection reset")

        result = render_one(root=self.root, image_id="demo", prompt="x", seed=1, fetch=boom)
        self.assertFalse(result["ok"])
        self.assertIn("connection reset", result["error"])
        self.assertFalse((self.root / "demo.png").exists())

    def test_non_image_response_is_rejected(self):
        result = render_one(
            root=self.root,
            image_id="demo",
            prompt="x",
            seed=1,
            fetch=lambda url, timeout: b"<html>rate limited</html>",
        )
        self.assertFalse(result["ok"])
        self.assertFalse((self.root / "demo.png").exists())


class RenderAllTests(unittest.TestCase):
    def test_one_failure_does_not_stop_the_batch(self):
        entries = [
            {"id": "a", "prompt": "x"},
            {"id": "b", "prompt": "y"},
            {"id": "c", "prompt": "z"},
        ]
        seen = []

        def fake_fetch(url, timeout):
            if "/b" in url or "y" in url:
                raise OSError("boom")
            seen.append(url)
            return _tiny_jpeg()

        results = render_all(entries, root=Path(tempfile.mkdtemp()), delay=0, fetch=fake_fetch)
        self.assertEqual(len(results), 3)
        self.assertEqual([r["ok"] for r in results], [True, False, True])

    def test_limit_renders_only_the_first_n(self):
        entries = [{"id": "a", "prompt": "x"}, {"id": "b", "prompt": "y"}]
        root = Path(tempfile.mkdtemp())
        results = render_all(
            entries, root=root, delay=0, limit=1, fetch=lambda url, timeout: _tiny_jpeg()
        )
        self.assertEqual(len(results), 1)


def _tiny_jpeg():
    """A real 8x8 JPEG, so the script's image validation is genuinely exercised."""
    from io import BytesIO

    from PIL import Image

    buffer = BytesIO()
    Image.new("RGB", (8, 8), (20, 30, 40)).save(buffer, format="JPEG")
    return buffer.getvalue()


if __name__ == "__main__":
    unittest.main()
