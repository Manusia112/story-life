"""Local web server: JSON API over the existing Game, plus static files.

One session per server, guarded by a lock, because `http.server` handles requests on
threads and the game state is not thread safe. Static files come from `web/`, event art
from `assets/images/`.

The API deliberately never exposes `hidden_stats`: karma is the one thing the player
must not be able to read out of the page source.
"""

import hashlib
import json
import mimetypes
import os
import posixpath
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlparse

from stories.cultivation.events import EVENT_POOL
from stories.cultivation.game import Game
from stories.cultivation.items import ITEMS, count_items, item_label, market_stock
from stories.cultivation.rng import Rng
from stories.cultivation.save import build_payload, character_from_payload, load_game, save_game
from stories.cultivation.state import lifespan, new_character, qi_per_stage, status_of

ROOT = Path(__file__).resolve().parents[2]          # story-life/
WEB_DIR = ROOT / "web"                              # engine-owned UI shell
ASSETS_DIR = Path(__file__).resolve().parent / "assets" / "images"   # story-owned art

FREE_ACTIONS = [
    {"key": "work", "label": "Bekerja", "hint": "+Batu Spiritual, -Health"},
    {"key": "study", "label": "Belajar", "hint": "+Intelligence"},
    {"key": "forage", "label": "Mencari Ramuan", "hint": "event acak"},
    {"key": "train_body", "label": "Latih Tubuh", "hint": "+Strength, -Health"},
]

BACKGROUND_CHOICES = [
    {"key": "Sect Disciple", "label": "Murid Sekte Azure Cloud"},
    {"key": "Rogue Cultivator", "label": "Gelandang Desa Fajar"},
]


class Session:
    """Holds the live Game plus the path of the save file it writes to."""

    def __init__(self, save_path):
        self.save_path = Path(save_path)
        self.game = None
        self.lock = threading.RLock()
        self._stamp = None

    def _file_stamp(self):
        """Content hash, not mtime: mtime_ns granularity is unreliable on some Android
        filesystems and two quick writes of the same size can share a timestamp."""
        try:
            return hashlib.sha256(self.save_path.read_bytes()).hexdigest()
        except OSError:
            return None

    def load(self):
        stamp = self._file_stamp()
        # save.json can be edited by the CLI build or by a save-sync tool while the
        # server runs, so re-read whenever the file changed underneath us.
        if self.game is not None and stamp == self._stamp:
            return self.game
        payload = load_game(self.save_path)
        if not payload or "player" not in payload:
            self.game = None
            self._stamp = stamp
            return None
        character = character_from_payload(payload)
        meta = payload.get("meta") or {}
        rng = Rng(meta.get("seed", character.name), meta.get("rng_counter", 0))
        world_year = (payload.get("world") or {}).get("year", 1)
        self.game = Game(character, rng, self.save_path, payload.get("history") or [], world_year)
        self._stamp = stamp
        return self.game

    def reload(self):
        """Drop the in-memory game so the next request re-reads save.json."""
        self.game = None
        self._stamp = None
        return self.load()

    def start(self, name, background):
        seed = "%s:%s" % (name, os.urandom(4).hex())
        rng = Rng(seed)
        character = new_character(name, background, rng)
        self.game = Game(character, rng, self.save_path)
        self.persist()
        return self.game

    def persist(self):
        if self.game is None:
            return
        payload = build_payload(self.game.character, self.game.history, self.game.world_year)
        payload["meta"] = {"seed": self.game.rng.seed, "rng_counter": self.game.rng.counter}
        save_game(payload, self.save_path)
        # Our own write must not look like an external change on the next request.
        self._stamp = self._file_stamp()


def image_state(image_id):
    """Whether the art exists yet, plus the URL the UI should try."""
    candidates = [
        ASSETS_DIR / "events" / ("%s.png" % image_id),
        ASSETS_DIR / "events" / ("%s.jpg" % image_id),
    ]
    for path in candidates:
        if path.exists():
            return True, "/media/events/" + path.name
    return False, "/media/events/%s.png" % image_id


def event_payload(event):
    if event is None:
        return None
    exists, url = image_state(event["id"])
    return {
        "id": event["id"],
        "text": event["text"],
        "image_url": url,
        "image_exists": exists,
        "choices": [{"key": c["key"], "label": c["label"]} for c in event["choices"]],
    }


def state_payload(session):
    game = session.game
    if game is None:
        return {
            "needs_setup": True,
            "backgrounds": BACKGROUND_CHOICES,
            "free_actions": FREE_ACTIONS,
            "market": _market(),
        }

    character = game.character
    stats = character.stats
    counts = count_items(character.inventory)
    inventory = [
        {
            "id": item_id,
            "label": item_label(item_id),
            "count": amount,
            "consumable": ITEMS.get(item_id, {}).get("kind") == "consumable",
            "effect": ITEMS.get(item_id, {}).get("describe", ""),
        }
        for item_id, amount in sorted(counts.items())
    ]
    return {
        "needs_setup": False,
        "player": {
            "name": character.name,
            "gender": character.gender,
            "age": character.age,
            "background": character.background,
            "location": character.location,
            "realm": character.realm_label(),
            "root": "%s %s" % (character.root_quality, character.root_element),
            "alive": status_of(character) == "alive",
            "status": status_of(character),
            "stats": {
                "health": stats.health,
                "max_health": stats.max_health,
                "qi": stats.qi,
                "max_qi": stats.max_qi,
                "sanity": stats.sanity,
                "strength": stats.strength,
                "intelligence": stats.intelligence,
                "charisma": stats.charisma,
                "wealth": stats.wealth,
            },
            "lifespan": lifespan(character),
            "qi_per_stage": qi_per_stage(character),
            "inventory": inventory,
        },
        "world_year": game.world_year,
        "log": game.history[-14:],
        "event": event_payload(game.pending_event),
        "breakthrough": game.pending_breakthrough(),
        "free_actions": FREE_ACTIONS,
        "market": _market(),
        "bag": inventory,
    }


def _market():
    stock = market_stock()
    return [
        {
            "id": item_id,
            "label": ITEMS[item_id]["name"],
            "price": ITEMS[item_id]["price"],
            "effect": ITEMS[item_id]["describe"],
        }
        for item_id in stock
    ]


def action_payload(session, log):
    session.persist()
    payload = state_payload(session)
    payload["log"] = list(log)
    payload["history"] = session.game.history[-14:]
    return payload


class Handler(BaseHTTPRequestHandler):
    server_version = "XianxiaLife/1.0"

    def log_message(self, fmt, *args):  # quieter than the default stderr spam
        if os.environ.get("XIANXIA_WEB_VERBOSE"):
            super().log_message(fmt, *args)

    # routing -------------------------------------------------------------
    def do_GET(self):
        path = urlparse(self.path).path
        if path in ("/", "/index.html"):
            return self._serve_file(WEB_DIR / "index.html")
        if path.startswith("/static/"):
            return self._serve_file(WEB_DIR / path[len("/static/"):])
        if path.startswith("/media/events/"):
            return self._serve_file(ASSETS_DIR / "events" / path[len("/media/events/"):])
        if path.startswith("/media/backgrounds/"):
            return self._serve_file(ASSETS_DIR / "backgrounds" / path[len("/media/backgrounds/"):])
        if path == "/media/prompts.json":
            manifest = ASSETS_DIR / "events" / "prompts.json"
            if manifest.exists():
                return self._serve_file(manifest)
            return self._json({entry["id"]: {"prompt": entry["image_prompt"]} for entry in EVENT_POOL})
        if path == "/api/state":
            with self.server.session.lock:
                self.server.session.load()
                return self._json(state_payload(self.server.session))
        return self._json({"error": "not found"}, status=404)

    def do_POST(self):
        path = urlparse(self.path).path
        try:
            body = self._read_json()
        except ValueError:
            return self._json({"error": "body bukan JSON"}, status=400)

        with self.server.session.lock:
            session = self.server.session
            if path == "/api/new":
                return self._new_game(session, body)
            game = session.load()
            if game is None:
                return self._json({"error": "belum ada permainan", "needs_setup": True}, status=409)
            if path == "/api/action":
                return self._action(session, game, body)
            if path == "/api/age-up":
                return self._action(session, game, {"action": "age_up"})
            if path == "/api/event":
                return self._event(session, game, body)
            if path == "/api/breakthrough":
                log = game.attempt_breakthrough()
                return self._json(action_payload(session, log))
            if path == "/api/bag/use":
                item = (body or {}).get("item", "")
                log = game.do_action("consume:" + item)
                return self._json(action_payload(session, log))
            if path == "/api/market/buy":
                item = (body or {}).get("item", "")
                log = game.do_action("buy:" + item)
                return self._json(action_payload(session, log))
        return self._json({"error": "not found"}, status=404)

    # handlers ------------------------------------------------------------
    def _new_game(self, session, body):
        name = (body or {}).get("name", "").strip()
        if not name:
            return self._json({"error": "nama tidak boleh kosong"}, status=400)
        background = (body or {}).get("background", "Sect Disciple")
        if background not in ("Sect Disciple", "Rogue Cultivator"):
            background = "Sect Disciple"
        game = session.start(name, background)
        payload = state_payload(session)
        payload["log"] = list(game.history)
        return self._json(payload)

    def _action(self, session, game, body):
        action = (body or {}).get("action", "")
        if action not in ("meditate", "work", "study", "forage", "train_body", "age_up"):
            return self._json({"error": "aksi tidak dikenal"}, status=400)
        log = game.do_action(action)
        return self._json(action_payload(session, log))

    def _event(self, session, game, body):
        if game.pending_event is None:
            return self._json({"error": "tidak ada event"}, status=400)
        key = (body or {}).get("choice", "")
        try:
            log = game.resolve_event(key)
        except KeyError:
            return self._json({"error": "pilihan tidak dikenal"}, status=400)
        return self._json(action_payload(session, log))

    # plumbing ------------------------------------------------------------
    def _read_json(self):
        length = int(self.headers.get("Content-Length") or 0)
        if not length:
            return {}
        raw = self.rfile.read(length)
        try:
            return json.loads(raw.decode("utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError):
            raise ValueError("bad json")

    def _json(self, payload, status=200):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _serve_file(self, path):
        path = Path(posixpath.normpath(str(path)))
        try:
            resolved = path.resolve()
        except OSError:
            return self._json({"error": "not found"}, status=404)

        allowed = (WEB_DIR.resolve(), ASSETS_DIR.resolve())
        if not any(str(resolved).startswith(str(root) + os.sep) or resolved == root for root in allowed):
            return self._json({"error": "forbidden"}, status=403)
        if not resolved.is_file():
            return self._json({"error": "not found"}, status=404)

        content_type, _ = mimetypes.guess_type(str(resolved))
        body = resolved.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", content_type or "application/octet-stream")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self.wfile.write(body)


class XianxiaServer(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, address, session):
        super().__init__(address, Handler)
        self.session = session


def create_server(save_path, host="127.0.0.1", port=8000):
    session = Session(save_path)
    session.load()
    return XianxiaServer((host, port), session)


def serve(save_path, host="0.0.0.0", port=8000, announce=True):
    server = create_server(save_path, host, port)
    if announce:
        print("Xianxia Life — versi web")
        print("  http://localhost:%d" % port)
        print("  Dari HP di jaringan yang sama: http://<ip-laptop-hp>:%d" % port)
        print("  Ctrl+C untuk berhenti.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServer dimatikan.")
    finally:
        server.server_close()
    return 0
