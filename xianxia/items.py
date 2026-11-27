"""Item catalog, inventory helpers, consumption and the market.

Inventories are stored as a flat list of item ids so the same item can appear twice and
the save file stays human-readable. Display names live in the catalog, never in the save.

Effects come in two flavours: `effects` (consumables, clamped by max values) and
`grants` (containers, resolved by the caller so loot can be rolled at open time).
"""

ITEMS = {
    "pil_pemulih": {
        "name": "Pil Pemulih",
        "kind": "consumable",
        "price": 20,
        "effects": {"health": 30},
        "describe": "+30 Health",
        "flavour": "Bubuk merah tua berbau besi. Menutup luka, tidak menghapus bekasnya.",
    },
    "pil_qi": {
        "name": "Pil Qi",
        "kind": "consumable",
        "price": 20,
        "effects": {"qi": 50},
        "describe": "+50 Qi",
        "flavour": "Bening seperti kaca, dingin di telapak tangan. Qi mengalir deras setelahnya.",
    },
    "pil_penenang": {
        "name": "Pil Penenang",
        "kind": "consumable",
        "price": 20,
        "effects": {"sanity": 20},
        "describe": "+20 Sanity",
        "flavour": "Berbau bunga yang sudah lama mati. Pikiran menjadi diam, mungkin terlalu diam.",
    },
    "pedang_berkarat": {
        "name": "Pedang Berkarat",
        "kind": "material",
        "price": 8,
        "effects": {},
        "describe": "benda mati",
        "flavour": "Karatnya setebal kulit jari. Sesuatu di dalamnya masih menunggu.",
    },
    "akar_jiwa_beku": {
        "name": "Akar Jiwa Beku",
        "kind": "material",
        "price": 45,
        "effects": {},
        "describe": "ramuan",
        "flavour": "Akar biru gelap yang tetap dingin meski diletakkan di atas bara.",
    },
    "pil_putih_sesepuh": {
        "name": "Pil Putih Sesepuh",
        "kind": "consumable",
        "price": 60,
        "effects": {"qi": 30, "health": 10, "sanity": 3},
        "describe": "+30 Qi, +10 Health, +3 Sanity",
        "flavour": "Pil pemberian sesepuh sekte. Rasanya seperti menelan cuaca pagi.",
    },
    "cincin_berpendar": {
        "name": "Cincin Berpendar",
        "kind": "material",
        "price": 70,
        "effects": {},
        "describe": "benda mati",
        "flavour": "Cincin dari jari orang mati. Berpendar pelan, seperti napas.",
    },
    "peti_kayu_tua": {
        "name": "Peti Kayu Tua",
        "kind": "container",
        "price": 0,
        "effects": {},
        "describe": "peti tersegel",
        "flavour": "Peti kayu yang dilakban mantra. Segelnya sudah retak.",
    },
}

MARKET = ["pil_pemulih", "pil_qi", "pil_penenang"]

LOOT_POOL = [
    "pil_pemulih",
    "pil_qi",
    "pil_penenang",
    "akar_jiwa_beku",
    "pedang_berkarat",
    "cincin_berpendar",
]

PILL_POOL = ["pil_pemulih", "pil_qi", "pil_penenang"]

LEGACY_ITEM_NAMES = {
    "Pil Pemulih": "pil_pemulih",
    "Pil Qi": "pil_qi",
    "Pil Penenang": "pil_penenang",
    "Pedang Berkarat": "pedang_berkarat",
    "Akar Jiwa Beku": "akar_jiwa_beku",
    "Pil Putih Sesepuh": "pil_putih_sesepuh",
    "Cincin Berpendar": "cincin_berpendar",
    "Peti Kayu Tua": "peti_kayu_tua",
}

STACKED_LIMIT = {"health", "qi", "sanity"}


def item_label(item_id):
    entry = ITEMS.get(item_id)
    return entry["name"] if entry else item_id.replace("_", " ").title()


def item_entry(item_id):
    return ITEMS.get(item_id) or {"name": item_label(item_id), "kind": "material", "price": 0, "effects": {}}


def describe_item(item_id):
    entry = item_entry(item_id)
    return entry.get("describe") or "benda tak dikenal"


def is_consumable(item_id):
    return item_entry(item_id).get("kind") == "consumable"


def normalize(item_id):
    return LEGACY_ITEM_NAMES.get(item_id, item_id)


def add_item(character, item_id):
    character.inventory.append(item_id)
    return "[Sistem] Kau mendapatkan: %s." % item_label(item_id)


def remove_item(character, item_id):
    if item_id in character.inventory:
        character.inventory.remove(item_id)
        return True
    return False


def count_items(inventory):
    counts = {}
    for entry in inventory:
        counts[entry] = counts.get(entry, 0) + 1
    return counts


def stack_summary(inventory):
    counts = count_items(inventory)
    return sorted(counts.items(), key=lambda pair: (not is_consumable(pair[0]), item_label(pair[0])))


def _apply(character, effects):
    stats = character.stats
    reported = []
    for key, amount in effects.items():
        current = getattr(stats, key)
        updated = current + amount
        if key == "health" and amount > 0:
            updated = min(updated, stats.max_health)
        elif key == "qi" and amount > 0:
            updated = min(updated, max(stats.max_qi, current))
        elif key == "sanity":
            updated = min(updated, 100)
        updated = max(0, updated)
        setattr(stats, key, updated)
        actual = getattr(stats, key) - current
        if actual:
            reported.append("%+d %s" % (actual, key.capitalize()))
    return reported


def consume_item(character, item_id):
    entry = ITEMS.get(item_id)
    if entry is None:
        return ["[Sistem] Benda itu tidak ada di tasmu."]
    if item_id not in character.inventory:
        return ["[Sistem] Kau tidak punya %s; tidak ada di tas." % entry["name"]]
    if entry.get("kind") != "consumable":
        return ["[Sistem] %s tidak bisa dikonsumsi." % entry["name"]]

    character.inventory.remove(item_id)
    reported = _apply(character, entry.get("effects") or {})
    head = "[Sistem] %s ditelan." % entry["name"]
    if reported:
        head += " " + ". ".join(reported) + "."
    return [head, "[Sistem] %s tersisa %d." % (entry["name"], character.inventory.count(item_id))]


def buy_item(character, item_id):
    entry = ITEMS[item_id]
    price = entry.get("price", 0)
    if price <= 0:
        return ["[Sistem] %s tidak dijual di pasar." % entry["name"]]
    if character.stats.wealth < price:
        return [
            "[Sistem] Batu Spiritual tidak cukup (butuh %d, punya %d)." % (price, character.stats.wealth)
        ]
    character.stats.wealth -= price
    character.inventory.append(item_id)
    return ["[Pasar] %s dibeli seharga %d Batu Spiritual. Tersisa %d Batu Spiritual." % (
        entry["name"], price, character.stats.wealth
    )]


def random_loot_item(rng):
    return rng.weighted(LOOT_POOL, [weights_for(i) for i in LOOT_POOL])


def weights_for(item_id):
    return {"pil_pemulih": 20, "pil_qi": 20, "pil_penenang": 18, "akar_jiwa_beku": 14, "pedang_berkarat": 18, "cincin_berpendar": 10}.get(item_id, 5)


def random_pill(rng):
    return rng.choice(PILL_POOL)


def market_stock():
    return list(MARKET)


def sell_value(item_id):
    return max(1, item_entry(item_id).get("price", 0) // 2)


def market_lines(character):
    lines = []
    for index, item_id in enumerate(MARKET, start=1):
        entry = ITEMS[item_id]
        lines.append(
            (
                str(index),
                entry["name"],
                "%d Batu  %s" % (entry["price"], entry["describe"]),
                item_id,
            )
        )
    return lines
