"""Xianxia Life Simulator — CLI entry point.

Text-only by design so it runs on Termux with the standard library alone.
Every action ends in an autosave, so quitting any time (even by killing the
process) loses at most the action in flight.
"""

import os
import sys
from pathlib import Path

from xianxia.game import Game
from xianxia.rng import Rng
from xianxia.save import build_payload, character_from_payload, load_game, save_game
from xianxia.state import STATUS_DEAD, STATUS_INSANE, lifespan, new_character, status_of

SAVE_PATH = Path(os.environ.get("XIANXIA_SAVE") or (Path(__file__).resolve().parent / "save.json"))

WIDTH = 62

MENU = """\
  1) Meditasi          (+Qi, -Health)
  2) Latih Tubuh       (+Strength, -Health)
  3) Baca Gulungan     (+Intelligence)
  4) Bersosialisasi    (+Charisma, +Sanity)
  5) Bekerja           (+Batu Spiritual, -Health)
  6) Telan Pil         (-30 Batu Spiritual, +Sanity, +Health)
  7) Coba Breakthrough (butuh Qi, berisiko)
  8) Umur +1 Tahun
  9) Simpan & Keluar
"""

ACTIONS = {
    "1": "meditate",
    "2": "train_body",
    "3": "study",
    "4": "socialize",
    "5": "work",
    "6": "take_pill",
    "7": "breakthrough",
    "8": "age_up",
}


def rule(char="─"):
    return char * WIDTH


def header(character):
    print()
    print(rule("═"))
    print("  %s  ·  %d tahun  ·  %s" % (character.name, character.age, character.realm_label()))
    print("  Root: %s %s (x%.1f kultivasi)" % (
        character.root_quality, character.root_element, character.cultivation_multiplier()
    ))
    print("  Lokasi: %s" % character.location)
    print(rule("═"))


def stats_block(character):
    s = character.stats
    limit = lifespan(character)
    print("  Health %-4d/%-4d  Qi %-5d/%-5d  Sanity %d" % (s.health, s.max_health, s.qi, s.max_qi, s.sanity))
    print("  STR %-4d INT %-4d CHA %-4d  Batu Spiritual %d" % (
        s.strength, s.intelligence, s.charisma, s.wealth
    ))
    print("  Lifespan ranah: %d tahun%s" % (limit, "" if character.age <= limit else "  (TERLAMPAUI)"))
    print()


def game_over_screen(character):
    header(character)
    stats_block(character)
    status = status_of(character)
    if status == STATUS_DEAD:
        print("  Tubuh itu telah dingin. Nama %s akan terlupakan sebelum musim berganti." % character.name)
        print("  Kau bertahan hingga %d tahun, di %s." % (character.age, character.realm_label()))
    elif status == STATUS_INSANE:
        print("  Kau masih bernapas, tapi matamu menatap sesuatu yang tidak ada di ruangan ini.")
        print("  Di usia %d, %s berakhir bukan dengan kematian, melainkan dengan tawa." % (
            character.age, character.name
        ))
    print()
    print(rule())
    print("  Jalankan `python3 main.py --new` untuk memulai kehidupan baru.")


def describe_character(character):
    print()
    print(rule("═"))
    print("  Kehidupan baru dimulai.")
    print(rule("═"))
    print("  Nama     : %s (%s)" % (character.name, character.gender))
    print("  Latar    : %s" % character.background)
    print("  Lokasi   : %s" % character.location)
    print("  Root     : %s %s" % (character.root_quality, character.root_element))
    print("  Ranah    : %s" % character.realm_label())
    if character.root_quality in ("Langit", "Chaos"):
        print()
        print("  Sesuatu dalam darahmu berdenyut lebih keras dari yang seharusnya.")
        print("  Langit-langit kamar terasa terlalu rendah untuk tubuh seperti ini.")
    print()


def create_new(save_path):
    name = input("  Nama karakter: ").strip() or "Tanpa Nama"
    print()
    print("  Pilih latar belakang:")
    print("   1) Murid Sekte Azure Cloud — teknik dasar, jatah pil, tapi terikat aturan")
    print("   2) Gelandang dari Desa Fajar — bebas, tanpa jaring pengaman")
    pick = input("  > ").strip()
    background = "Sect Disciple" if pick == "1" else "Rogue Cultivator"

    seed = "%s:%d" % (name, int.from_bytes(__import__("os").urandom(4), "big"))
    rng = Rng(seed)
    character = new_character(name, background, rng)
    describe_character(character)

    payload = build_payload(character, [], 1)
    payload["meta"] = {"seed": seed, "rng_counter": rng.counter}
    save_game(payload, save_path)
    return character, rng


def _payload_with_meta(game):
    payload = build_payload(game.character, game.history, game.world_year)
    payload["meta"] = {"seed": game.rng.seed, "rng_counter": game.rng.counter}
    return payload


def load_existing(save_path):
    payload = load_game(save_path)
    if not payload or "player" not in payload:
        return None
    character = character_from_payload(payload)
    meta = payload.get("meta") or {}
    rng = Rng(meta.get("seed", character.name), meta.get("rng_counter", 0))
    world_year = (payload.get("world") or {}).get("year", 1)
    return Game(character, rng, save_path, payload.get("history") or [], world_year)


def main(argv):
    if "--new" in argv and SAVE_PATH.exists():
        SAVE_PATH.unlink()

    game = None if "--new" in argv or not SAVE_PATH.exists() else load_existing(SAVE_PATH)
    if game is None:
        character, rng = create_new(SAVE_PATH)
        game = Game(character, rng, SAVE_PATH)

    while True:
        header(game.character)
        stats_block(game.character)

        if status_of(game.character) != "alive":
            game_over_screen(game.character)
            return 0

        print(MENU)
        try:
            choice = input("  > ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n  [Sistem] Permainan disimpan. Sampai jumpa.")
            save_game(_payload_with_meta(game), game.save_path)
            return 0

        if choice == "9":
            print("  [Sistem] Progres tersimpan di %s" % SAVE_PATH)
            return 0

        action = ACTIONS.get(choice)
        if action is None:
            print("  [Sistem] Pilihan tidak dikenal.")
            continue

        for line in game.do_action(action):
            print("  " + line)

        save_game(_payload_with_meta(game), game.save_path)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
