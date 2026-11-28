"""Terminal presentation: colour, separators, wrapped prose, clear screen.

`rich` is used when it is installed; otherwise the module falls back to raw ANSI
escapes, so the game runs on a bare Termux Python before any pip install.
Set XIANXIA_NO_COLOR=1 to disable colour, XIANXIA_NO_CLEAR=1 to stop clearing.
"""

import os
import shutil
import textwrap

try:  # rich is optional
    from rich.console import Console

    _CONSOLE = Console(highlight=False)
except Exception:  # pragma: no cover - exercised only without rich
    _CONSOLE = None

RESET = "\033[0m"
BOLD = "\033[1m"
DIM = "\033[2m"

RED = "\033[31m"
GREEN = "\033[32m"
YELLOW = "\033[33m"
BLUE = "\033[34m"
MAGENTA = "\033[35m"
CYAN = "\033[36m"
WHITE = "\033[37m"
BRIGHT_RED = "\033[91m"
BRIGHT_YELLOW = "\033[93m"
BRIGHT_CYAN = "\033[96m"

RULE_HEAVY = "═"
RULE_LIGHT = "─"
DOT = "·"

MAX_WIDTH = 60


def colour_enabled():
    if os.environ.get("XIANXIA_NO_COLOR") or os.environ.get("NO_COLOR"):
        return False
    return True


def paint(text, colour):
    if not colour_enabled():
        return text
    return "%s%s%s" % (colour, text, RESET)


def width():
    return min(shutil.get_terminal_size((80, 24)).columns, MAX_WIDTH)


def clear_screen():
    if os.environ.get("XIANXIA_NO_CLEAR"):
        print()
        return
    print("\033[2J\033[H", end="", flush=True)


def separator(heavy=False):
    return paint((RULE_HEAVY if heavy else RULE_LIGHT) * width(), DIM)


def stat_bar(label, value, maximum, colour, filled=10):
    maximum = max(1, maximum)
    ratio = max(0.0, min(1.0, float(value) / float(maximum)))
    full = int(round(ratio * filled))
    bar = "█" * full + "░" * (filled - full)
    return "  %s %s %s/%s" % (paint(label.ljust(7), colour), paint(bar, colour), value, maximum)


def stats_lines(character):
    stats = character.stats
    lines = [
        stat_bar("Health", stats.health, stats.max_health, RED),
        stat_bar("Qi", stats.qi, stats.max_qi, BLUE),
        stat_bar("Sanity", stats.sanity, 100, MAGENTA),
    ]
    lines.append(
        "  %s %s   %s %s   %s %s   %s %s"
        % (
            paint("STR", YELLOW),
            stats.strength,
            paint("INT", CYAN),
            stats.intelligence,
            paint("CHA", GREEN),
            stats.charisma,
            paint("Batu", BRIGHT_YELLOW),
            stats.wealth,
        )
    )
    return lines


def wrap(text, indent="  "):
    body_width = max(20, width() - len(indent))
    return textwrap.wrap(text, width=body_width, initial_indent=indent, subsequent_indent=indent)


def print_lines(lines):
    for line in lines:
        print(line)


def print_prose(text):
    print()
    for line in wrap(text):
        print(paint(line, WHITE))
    print()


def print_notification(line):
    body = line.replace("[Sistem] ", "", 1)
    print()
    chunks = textwrap.wrap(body, width=max(20, width() - 4), initial_indent="  ", subsequent_indent="  ")
    for index, chunk in enumerate(chunks):
        if index == 0:
            print("%s %s" % (paint("[Sistem]", BOLD + BRIGHT_CYAN), chunk.strip()))
        else:
            print(chunk)
    print()


def print_event_banner():
    print()
    rule_text = RULE_LIGHT * max(0, width() - 12)
    print("  " + paint("[Event]", BOLD + BRIGHT_YELLOW) + " " + paint(rule_text, DIM))


def print_status_screen(character, lifespan_value, qi_need):
    print()
    print(separator(heavy=True))
    print(paint("  STATUS LENGKAP", BOLD + BRIGHT_CYAN))
    print(separator(heavy=True))
    print("  Nama       : %s (%s)" % (character.name, character.gender))
    print("  Latar      : %s" % character.background)
    print("  Lokasi     : %s" % character.location)
    print("  Umur       : %d tahun" % character.age)
    print("  Ranah      : %s" % character.realm_label())
    print(
        "  Root       : %s %s (pengali x%.1f)"
        % (character.root_quality, character.root_element, character.cultivation_multiplier())
    )
    print(separator())
    print("  Qi per lapis/tingkat : %d" % qi_need)
    print("  Lifespan ranah       : %d tahun" % lifespan_value)
    chain = " -> ".join(["Fana", "Qi Refining (13)", "Foundation Establishment (3)", "Core Formation (3)"])
    print("  Rantai ranah         : %s" % paint(chain, DIM))
    print(separator())
    print_lines(stats_lines(character))
    inventory = ", ".join(character.inventory) if character.inventory else "(kosong)"
    print("  Inventaris : %s" % inventory)
    print(separator())
