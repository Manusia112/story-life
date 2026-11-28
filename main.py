"""Story Life — CLI entry point for Termux.

Startup order: pick a world (Kultivasi / Fantasi / Cosmic Horror), then create or
resume a character inside that world. The chosen world is written to
`meta.active_story` in save.json, so a later launch resumes straight into it.
"""

import os
import sys
from pathlib import Path

from core import engine
from core import stories as story_registry
from stories.cultivation import ui
from stories.cultivation import save as story_save
from stories.cultivation.game import Game
from stories.cultivation.items import ITEMS, MARKET, count_items, item_label, market_stock
from stories.cultivation.rng import Rng
from stories.cultivation.save import build_payload, character_from_payload, load_game, save_game
from stories.cultivation.state import lifespan, new_character, qi_per_stage, status_of

SAVE_PATH = Path(os.environ.get("XIANXIA_SAVE") or (Path(__file__).resolve().parent / "save.json"))

MAIN_MENU = [
    ("1", "Meditasi", "kumpulkan Qi, sedikit kehilangan kewarasan"),
    ("2", "Aksi Bebas", "bekerja, belajar, mencari ramuan, latih tubuh"),
    ("3", "Umur+", "tambah satu tahun, dunia bergerak"),
    ("4", "Status", "lihat semua statistik dan ranah"),
    ("5", "Buka Tas", "konsumsi pil dari inventaris"),
    ("0", "Keluar", "simpan dan tinggalkan kehidupan ini"),
]

FREE_MENU = [
    ("1", "Bekerja", "+Batu Spiritual, -Health"),
    ("2", "Belajar", "+Intelligence"),
    ("3", "Mencari Ramuan", "event acak: rezeki atau luka"),
    ("4", "Latih Tubuh", "+Strength, -Health"),
    ("5", "Beli di Pasar", "beli pil dengan Batu Spiritual"),
    ("0", "Kembali", "ke menu utama"),
]

FREE_ACTIONS = {"1": "work", "2": "study", "3": "forage", "4": "train_body"}


def choose_world():
    """Opening screen. Returns the story key the player wants to enter."""
    ui.clear_screen()
    print()
    print(ui.separator(heavy=True))
    print(ui.paint("  STORY LIFE", ui.BOLD + ui.BRIGHT_CYAN))
    print(ui.paint("  Pilih Dunia", ui.DIM))
    print(ui.separator(heavy=True))

    entries = []
    for story in story_registry.all_stories():
        entries.append(story)

    for index, story in enumerate(entries, start=1):
        if story["status"] == "available":
            marker = ui.paint("[%d]" % index, ui.BRIGHT_CYAN)
            status = ui.paint("Tersedia", ui.BRIGHT_CYAN)
        else:
            marker = ui.paint("[%d]" % index, ui.DIM)
            status = ui.paint("Segera", ui.DIM)
        print("  %s %-16s %s" % (marker, story["name"], status))
        print("       %s" % ui.paint(story["tagline"], ui.DIM))
    print(ui.separator())

    answer = prompt("Dunia")
    if answer is None or not answer.isdigit():
        return story_registry.DEFAULT_STORY
    index = int(answer) - 1
    if not (0 <= index < len(entries)):
        return story_registry.DEFAULT_STORY
    chosen = entries[index]
    if chosen["status"] != "available":
        print()
        print("  %s %s belum dibuka. Untuk sekarang kau memasuki Kultivasi."
              % (ui.paint("[Sistem]", ui.BRIGHT_CYAN), chosen["name"]))
        return story_registry.DEFAULT_STORY
    return chosen["key"]


def prompt(label):
    print()
    print(ui.paint("  %s > " % label, ui.BRIGHT_CYAN), end="")
    try:
        return input().strip()
    except (EOFError, KeyboardInterrupt):
        return None


def header(character):
    print()
    print(ui.separator(heavy=True))
    print(
        "  %s %s %d tahun %s %s"
        % (
            ui.paint(character.name, ui.BOLD + ui.BRIGHT_CYAN),
            ui.paint(ui.DOT, ui.DIM),
            character.age,
            ui.paint(ui.DOT, ui.DIM),
            ui.paint(character.realm_label(), ui.BRIGHT_YELLOW),
        )
    )
    print(
        "  Root %s %s %s %s"
        % (
            ui.paint(character.root_quality, ui.BRIGHT_YELLOW),
            ui.paint(character.root_element, ui.BRIGHT_YELLOW),
            ui.paint(ui.DOT, ui.DIM),
            ui.paint(character.location, ui.DIM),
        )
    )
    print(ui.separator(heavy=True))
    ui.print_lines(ui.stats_lines(character))
    limit = lifespan(character)
    over = character.age > limit
    print(
        "  %s %d tahun %s butuh %d Qi/lapis%s"
        % (
            ui.paint("Lifespan", ui.DIM),
            limit,
            ui.paint(ui.DOT, ui.DIM),
            qi_per_stage(character),
            "  " + ui.paint("UMUR TERLAMPAUI", ui.BRIGHT_RED) if over else "",
        )
    )
    if character.inventory:
        print("  %s %s" % (ui.paint("Tas", ui.DIM), inventory_summary(character)))
    print(ui.separator())


def inventory_summary(character):
    if not character.inventory:
        return "(kosong)"
    counts = count_items(character.inventory)
    parts = []
    for item_id, amount in sorted(counts.items(), key=lambda pair: item_label(pair[0])):
        parts.append(item_label(item_id) if amount == 1 else "%s x%d" % (item_label(item_id), amount))
    return ", ".join(parts)


def open_bag(game):
    while True:
        character = game.character
        ui.clear_screen()
        header(character)
        print()
        print(ui.separator(heavy=True))
        print(ui.paint("  TAS / INVENTARIS", ui.BOLD + ui.BRIGHT_CYAN))
        print(ui.separator(heavy=True))

        if not character.inventory:
            print("  Tasmu kosong. Beli pil di pasar atau cari ramuan di lereng bukit.")
            print(ui.separator())
            input("  Tekan Enter untuk kembali. ")
            return

        grouped = []
        for item_id, amount in sorted(count_items(character.inventory).items()):
            grouped.append(item_id)

        for index, item_id in enumerate(grouped, start=1):
            entry = ITEMS.get(item_id, {})
            amount = character.inventory.count(item_id)
            consumable = entry.get("kind") == "consumable"
            label = "%s%s" % (item_label(item_id), " x%d" % amount if amount > 1 else "")
            effect = entry.get("describe", "benda mati") if consumable else ui.paint("tidak bisa dikonsumsi", ui.DIM)
            mark = ui.paint("[%d]" % index, ui.BRIGHT_CYAN) if consumable else ui.paint("[-]", ui.DIM)
            print("  %s %-22s %s" % (mark, label, effect))

        print("  %s Kembali" % ui.paint("[0]", ui.BRIGHT_CYAN))
        print(ui.separator())

        answer = prompt("Item")
        if answer is None or answer == "0":
            return
        if not answer.isdigit() or not (1 <= int(answer) <= len(grouped)):
            continue

        item_id = grouped[int(answer) - 1]
        if ITEMS.get(item_id, {}).get("kind") != "consumable":
            print()
            print("  %s Benda itu tidak bisa dikonsumsi." % ui.paint("[Sistem]", ui.BRIGHT_CYAN))
            input("  Tekan Enter. ")
            continue

        show_log(game.do_action("consume:" + item_id))
        offer_breakthrough(game)
        input("  Tekan Enter. ")
        if status_of(character) != "alive":
            return


def open_market(game):
    stock = market_stock()
    while True:
        ui.clear_screen()
        header(game.character)
        print()
        print(ui.separator(heavy=True))
        print(ui.paint("  PASAR BATU SPIRITUAL", ui.BOLD + ui.BRIGHT_CYAN))
        print(ui.separator(heavy=True))
        for index, item_id in enumerate(stock, start=1):
            entry = ITEMS[item_id]
            print(
                "  %s %-14s %3d Batu   %s"
                % (ui.paint("[%d]" % index, ui.BRIGHT_CYAN), entry["name"], entry["price"], entry["describe"])
            )
        print("  %s Kembali" % ui.paint("[0]", ui.BRIGHT_CYAN))
        print(ui.separator())

        answer = prompt("Beli")
        if answer is None or answer == "0":
            return
        if not answer.isdigit() or not (1 <= int(answer) <= len(stock)):
            continue

        show_log(game.do_action("buy:" + stock[int(answer) - 1]))
        input("  Tekan Enter. ")
        if status_of(game.character) != "alive":
            return


def show_menu(entries):
    print()
    for key, label, hint in entries:
        print("  %s %-15s %s" % (ui.paint("[%s]" % key, ui.BRIGHT_CYAN), label, ui.paint(hint, ui.DIM)))
    print()


def show_log(lines):
    for line in lines:
        if line.startswith("[Event]"):
            ui.print_event_banner()
            ui.print_prose(line[len("[Event] "):])
        elif line.startswith("[Sistem]"):
            ui.print_notification(line)
        else:
            print("  " + line)


def run_event(game):
    event = game.pending_event
    if event is None:
        return
    print()
    print(ui.paint("  Apa yang kau lakukan?", ui.BRIGHT_YELLOW))
    for index, choice in enumerate(event["choices"], start=1):
        print("  %s %s" % (ui.paint("[%d]" % index, ui.BRIGHT_CYAN), choice["label"]))
    answer = prompt("Pilihan") or "1"
    index = 0
    if answer.isdigit() and 1 <= int(answer) <= len(event["choices"]):
        index = int(answer) - 1
    show_log(game.resolve_event(event["choices"][index]["key"]))


def offer_breakthrough(game):
    if not game.pending_breakthrough():
        return
    print()
    print(ui.paint("  Qi-mu sudah memenuhi syarat untuk menembus ranah berikutnya.", ui.BRIGHT_YELLOW))
    answer = prompt("Coba breakthrough? [y/N]")
    if answer and answer.lower().startswith("y"):
        show_log(game.attempt_breakthrough())


def game_over_screen(character):
    print()
    print(ui.separator(heavy=True))
    if status_of(character) == "dead":
        print(ui.paint("  TUBUH INI TELAH DINGIN", ui.BRIGHT_RED))
        print()
        text = (
            "Nama %s akan terlupakan sebelum musim berganti. Kau bertahan hingga %d tahun, "
            "berhenti di %s." % (character.name, character.age, character.realm_label())
        )
    else:
        print(ui.paint("  KEWARASAN TELAH PATAH", ui.MAGENTA))
        print()
        text = (
            "Kau masih bernapas, tapi matamu menatap sesuatu yang tidak ada di ruangan ini. "
            "Di usia %d, %s berakhir bukan dengan kematian, melainkan dengan tawa."
            % (character.age, character.name)
        )
    for line in ui.wrap(text):
        print(line)
    print(ui.separator())
    print("  Mulai lagi: %s" % ui.paint("python3 main.py --new", ui.BRIGHT_CYAN))
    print()


def describe_new_character(character):
    print()
    print(ui.separator(heavy=True))
    print(ui.paint("  KEHIDUPAN BARU DIMULAI", ui.BRIGHT_CYAN))
    print(ui.separator(heavy=True))
    print("  Nama    : %s (%s)" % (character.name, character.gender))
    print("  Latar   : %s" % character.background)
    print("  Lokasi  : %s" % character.location)
    print("  Root    : %s %s" % (character.root_quality, character.root_element))
    print("  Ranah   : %s" % character.realm_label())
    print("  Meditasi: +%d Qi per sesi" % character.meditation_gain())
    if character.root_quality in ("Langit", "Chaos"):
        print()
        text = (
            "Sesuatu dalam darahmu berdenyut lebih keras dari yang seharusnya. Langit-langit "
            "kamar terasa terlalu rendah untuk tubuh seperti ini."
        )
        for line in ui.wrap(text):
            print(ui.paint(line, ui.BRIGHT_YELLOW))
    print()


def payload_with_meta(game):
    payload = build_payload(game.character, game.history, game.world_year)
    payload["meta"] = {"seed": game.rng.seed, "rng_counter": game.rng.counter}
    return engine.write_engine_meta(payload, story_registry.CULTIVATION)


def save_now(game):
    save_game(payload_with_meta(game), game.save_path)


def create_new(save_path):
    name = prompt("Nama karakter") or "Tanpa Nama"
    print()
    print("  Pilih latar belakang:")
    print(
        "   %s Murid Sekte Azure Cloud %s"
        % (ui.paint("[1]", ui.BRIGHT_CYAN), ui.paint("teknik dasar, terikat aturan", ui.DIM))
    )
    print(
        "   %s Gelandang Desa Fajar  %s"
        % (ui.paint("[2]", ui.BRIGHT_CYAN), ui.paint("bebas, tanpa jaring pengaman", ui.DIM))
    )
    pick = prompt("Pilihan")
    background = "Sect Disciple" if pick == "1" else "Rogue Cultivator"

    seed = "%s:%d" % (name, int.from_bytes(os.urandom(4), "big"))
    rng = Rng(seed)
    character = new_character(name, background, rng)
    describe_new_character(character)

    game = Game(character, rng, save_path)
    save_now(game)
    return game


def load_existing(save_path):
    payload = load_game(save_path)
    if not payload or "player" not in payload:
        return None
    character = character_from_payload(payload)
    meta = payload.get("meta") or {}
    rng = Rng(meta.get("seed", character.name), meta.get("rng_counter", 0))
    world_year = (payload.get("world") or {}).get("year", 1)
    return Game(character, rng, save_path, payload.get("history") or [], world_year)


def run_free_menu(game):
    while True:
        ui.clear_screen()
        header(game.character)
        print(ui.paint("  AKSI BEBAS", ui.BOLD + ui.BRIGHT_CYAN))
        show_menu(FREE_MENU)
        choice = prompt("Aksi")

        if choice is None or choice == "0":
            return
        if choice == "5":
            open_market(game)
            continue

        action = FREE_ACTIONS.get(choice)
        if action is None:
            print()
            print("  %s Pilihan tidak dikenal." % ui.paint("[Sistem]", ui.BRIGHT_CYAN))
            continue

        show_log(game.do_action(action))
        if game.pending_event:
            run_event(game)
        offer_breakthrough(game)
        if status_of(game.character) != "alive":
            return


def runs(save_path, force_new):
    if force_new and save_path.exists():
        save_path.unlink()

    existing = None if force_new else load_existing(save_path)
    if existing is not None:
        # A save exists: resume it in whichever world it was recorded under.
        chosen = engine.active_story(save_path, story_save)
    else:
        chosen = choose_world()

    engine.set_active_story(save_path, chosen, story_save)

    game = existing
    if game is None:
        game = create_new(save_path)

    while True:
        ui.clear_screen()
        header(game.character)

        if status_of(game.character) != "alive":
            game_over_screen(game.character)
            return 0

        show_menu(MAIN_MENU)
        choice = prompt("Menu")

        if choice is None or choice == "0":
            save_now(game)
            print()
            print("  %s Progres tersimpan di %s" % (ui.paint("[Sistem]", ui.BRIGHT_CYAN), game.save_path))
            return 0

        if choice == "4":
            ui.print_status_screen(game.character, lifespan(game.character), qi_per_stage(game.character))
            print("  Inventaris : %s" % inventory_summary(game.character))
            input("  Tekan Enter untuk kembali. ")
            continue

        if choice == "5":
            open_bag(game)
            continue

        if choice == "2":
            run_free_menu(game)
            continue

        action = {"1": "meditate", "3": "age_up"}.get(choice)
        if action is None:
            print()
            print("  %s Pilihan tidak dikenal." % ui.paint("[Sistem]", ui.BRIGHT_CYAN))
            continue

        show_log(game.do_action(action))
        if game.pending_event:
            run_event(game)
        offer_breakthrough(game)

        if status_of(game.character) != "alive":
            ui.clear_screen()
            game_over_screen(game.character)
            return 0


def main(argv):
    return runs(SAVE_PATH, "--new" in argv)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
