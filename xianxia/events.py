"""Weighted random events with player choices.

Story text is prose; consequences come back as one `[Sistem]` line with real numbers.
Events can be gated on background or realm so the pool reads as a world state rather
than a slot machine.
"""

from xianxia.items import add_item, item_label, normalize, random_loot_item
from xianxia.state import REALM_ORDER, STATUS_ALIVE, status_of

EVENT_POOL = [
    {
        "id": "rusty_sword",
        "text": (
            "Di antara akar-akar tua, sebilah pedang berkarat tertanam seperti nisan. Karatnya tebal, "
            "tapi kau merasakan sesuatu berdenyut di bawahnya — pelan, sabar, seperti jantung yang "
            "menunggu pemilik berikutnya. Hutan tiba-tiba terasa lebih sepi."
        ),
        "weight": 12,
        "choices": [
            {
                "key": "ambil",
                "label": "Ambil pedang itu",
                "effects": {"strength": 2, "sanity": -3},
                "item": "pedang_berkarat",
            },
            {"key": "biarkan", "label": "Biarkan, hormati yang mati", "effects": {"sanity": 1}},
        ],
    },
    {
        "id": "arrogant_senior",
        "text": (
            "Seorang senior sekte berjubah putih menghadangmu di jalan batu. 'Kau ini siapa sampai berani "
            "melintas tanpa menunduk?' Ucapannya datar, tapi qi di sekitarnya berdesir seperti air "
            "mendidih. Orang-orang di sekitar mulai memperlambat langkah."
        ),
        "weight": 10,
        "choices": [
            {"key": "lawan", "label": "Lawan dia", "effects": {"health": -10, "strength": 5}},
            {"key": "hindar", "label": "Menunduk dan menghindar", "effects": {"charisma": -5, "sanity": -2}},
        ],
    },
    {
        "id": "medicine_garden",
        "text": (
            "Di balik bebatuan berlumut, sepetak taman tua masih hidup: akar biru gelap melingkar seperti "
            "ular tidur, daunnya berkilau seperti kaca. Bau manisnya membuat meridianmu bergetar. Tapi "
            "tanah di sekitarnya berwarna terlalu hitam, dan tidak ada satu pun serangga yang berani mendekat."
        ),
        "weight": 14,
        "choices": [
            {
                "key": "petik",
                "label": "Petik ramuannya",
                "effects": {"qi": 20, "health": -5},
                "item": "akar_jiwa_beku",
            },
            {"key": "amati", "label": "Amati dari jauh, catat polanya", "effects": {"intelligence": 3}},
        ],
    },
    {
        "id": "star_fall",
        "text": (
            "Meteor jatuh di lembah sebelah, meninggalkan luka berwarna ungu di langit. Bau logam menyengat "
            "sampai ke sini. Besok akan ada seratus kultivator berebut kepingan bintang itu, dan sebagian "
            "dari mereka tidak akan pulang."
        ),
        "weight": 8,
        "choices": [
            {
                "key": "kejar",
                "label": "Berlari ke lokasi jatuh",
                "effects": {"health": -12, "qi": 25, "strength": 3},
            },
            {"key": "menjauh", "label": "Menjauh dari kerumunan itu", "effects": {"sanity": 4}},
        ],
    },
    {
        "id": "ghost_bride",
        "text": (
            "Di tepi sungai berdiri seorang perempuan berjubah pengantin, kerudungnya basah kuyup padahal "
            "hujan sudah berhenti sejak subuh. Ia tersenyum dan bertanya apakah kau sedang sendirian. "
            "Air di belakangnya tidak memantulkan apa pun."
        ),
        "weight": 7,
        "choices": [
            {
                "key": "jawab",
                "label": "Jawab dengan tenang",
                "effects": {"sanity": -12, "charisma": 3, "qi": 8},
            },
            {"key": "lari", "label": "Berlari tanpa menoleh", "effects": {"health": -4, "sanity": 2}},
        ],
    },
    {
        "id": "karma_child",
        "text": (
            "Seorang anak terjatuh ke sumur kering. Tidak ada yang menolong; semua orang sibuk menghitung "
            "untung masing-masing. Tali di pinggir sumur berderit seperti akan putus, dan kau tahu kau "
            "bisa mati di dasar sana."
        ),
        "weight": 11,
        "choices": [
            {
                "key": "tolong",
                "label": "Turun menolongnya",
                "effects": {"health": -8, "sanity": 6, "charisma": 4},
            },
            {"key": "lewat", "label": "Pura-pura tidak melihat", "effects": {"sanity": -6, "intelligence": 1}},
        ],
    },
    {
        "id": "sect_patrol",
        "text": (
            "Lentera-lentera sekte bergerak di antara pepohonan. Seorang pengawas berhenti di depanmu, "
            "menyorot wajahmu lama sekali, lalu bertanya apakah kau sudah membayar jatah bulan ini. "
            "Di belakangnya, dua murid lain mencatat sesuatu di papan kayu."
        ),
        "weight": 13,
        "requires": {"background": "Sect Disciple"},
        "choices": [
            {"key": "bayar", "label": "Bayar jatahnya", "effects": {"wealth": -15, "sanity": 2}},
            {"key": "bohong", "label": "Berbohong soal upeti", "effects": {"sanity": -5, "charisma": 2}},
        ],
    },
    {
        "id": "elder_gift",
        "text": (
            "Seorang sesepuh sekte melewatimu di koridor, berhenti, lalu menaruh sebuah botol porselen "
            "kecil di tanganmu tanpa berkata apa pun. Di dalamnya, satu pil putih susu berputar pelan "
            "mengikuti napasmu."
        ),
        "weight": 6,
        "requires": {"background": "Sect Disciple"},
        "choices": [
            {
                "key": "telan",
                "label": "Telan pil itu sekarang",
                "effects": {"qi": 30, "health": 10, "sanity": 3},
                "item": "pil_putih_sesepuh",
            },
            {
                "key": "simpan",
                "label": "Simpan untuk nanti",
                "effects": {"sanity": 2},
                "item": "pil_putih_sesepuh",
            },
        ],
    },
    {
        "id": "rogue_hunter",
        "text": (
            "Seorang pemburu gelandang menawarkan hasil buruannya: kelinci aneh bermata tiga, masih hangat. "
            "'Setengah harga,' katanya, 'asal kau tidak tanya dari mana asalnya.' Bau darahnya membuat "
            "perutmu mual dan tenggorokanmu kering."
        ),
        "weight": 9,
        "requires": {"background": "Rogue Cultivator"},
        "choices": [
            {
                "key": "beli",
                "label": "Beli dan makan",
                "effects": {"wealth": -10, "health": 15, "sanity": -4},
            },
            {"key": "tolak", "label": "Tolak dengan sopan", "effects": {"sanity": 1}},
        ],
    },
    {
        "id": "market_brawl",
        "text": (
            "Di pasar batu, seorang kultivator berjubah merah menampar pedagang tua hingga tersungkur. "
            "Kerumunan menunduk, pura-pura buta. Kau bisa lewat, atau kau bisa membuat pilihan yang mahal."
        ),
        "weight": 10,
        "choices": [
            {
                "key": "bela",
                "label": "Bela pedagang itu",
                "effects": {"health": -14, "charisma": 5, "sanity": 3},
            },
            {"key": "lewat", "label": "Lewat begitu saja", "effects": {"sanity": -4, "wealth": 5}},
        ],
    },
    {
        "id": "dao_whisper",
        "text": (
            "Saat bermeditasi, kau mendengar sesuatu di antara detak jantungmu sendiri: satu nada rendah "
            "yang tidak berasal dari dunia ini. Untuk sesaat, kau memahami mengapa sungai memilih mengalir "
            "ke bawah, dan pemahaman itu membuatmu takut."
        ),
        "weight": 9,
        "choices": [
            {
                "key": "dalami",
                "label": "Kejar pemahaman itu",
                "effects": {"intelligence": 4, "qi": 15, "sanity": -10},
            },
            {"key": "lepaskan", "label": "Lepaskan dan kembalikan napas", "effects": {"sanity": 5}},
        ],
    },
    {
        "id": "corpse_loot",
        "text": (
            "Mayat itu masih hangat. Jubahnya compang-camping, tapi cincin di jarinya berpendar samar. "
            "Di dunia kultivasi, menghormati orang mati adalah kemewahan yang tidak semua orang mampu bayar."
        ),
        "weight": 10,
        "choices": [
            {
                "key": "ambil",
                "label": "Ambil cincinnya",
                "effects": {"wealth": 25, "sanity": -8},
                "item": "cincin_berpendar",
            },
            {"key": "kubur", "label": "Kuburkan dia dengan layak", "effects": {"sanity": 5, "charisma": 2}},
        ],
    },
    {
        "id": "duel_challenge",
        "text": (
            "Seorang pemuda berjubah hijau menghadang jalanmu dan melempar kain ke tanah. 'Kau yang "
            "disebut-sebut itu?' Ia tidak menunggu jawaban. Pedangnya sudah setengah tercabut."
        ),
        "weight": 9,
        "choices": [
            {"key": "terima", "label": "Terima tantangannya", "effects": {"health": -18, "strength": 4, "charisma": 2}},
            {"key": "maaf", "label": "Minta maaf dan mundur", "effects": {"charisma": -4, "sanity": -3}},
        ],
    },
    {
        "id": "sealed_chest",
        "text": (
            "Di bawah batu besar, sebuah peti kayu terkubur setengah. Lakban mantra di permukaannya "
            "sudah retak dan mengelupas, tapi masih terasa hangat saat kau sentuh. Sesuatu di dalamnya "
            "bergerak setiap kali kau menarik napas."
        ),
        "weight": 11,
        "choices": [
            {
                "key": "buka",
                "label": "Buka petinya",
                "effects": {"sanity": -3},
                "grants": "loot",
            },
            {"key": "tinggal", "label": "Tinggalkan, terlalu berisiko", "effects": {"sanity": 2}},
        ],
    },
    {
        "id": "merchant_pill",
        "text": (
            "Seorang pedagang tua membuka kotak kayunya sedikit: tiga pil tersusun rapi di atas kain "
            "merah. 'Harga pas,' katanya tanpa menoleh, 'tidak ada tawar-menawar di jalan seperti ini.' "
            "Kuda di belakangnya sudah gelisah sejak tadi."
        ),
        "weight": 12,
        "choices": [
            {
                "key": "beli",
                "label": "Beli satu pil (20 Batu Spiritual)",
                "effects": {"wealth": -20},
                "grants": "pill",
                "requires_wealth": 20,
            },
            {"key": "lewat", "label": "Lewati pedagang itu", "effects": {}},
        ],
    },
    {
        "id": "false_dawn",
        "text": (
            "Langit terang dua kali hari ini. Matahari pertama adalah matahari; yang kedua adalah sesuatu "
            "yang sangat besar dan sangat jauh, membuka matanya perlahan di balik awan. Kemudian keduanya "
            "menghilang, dan burung-burung tidak kembali berbunyi."
        ),
        "weight": 3,
        "requires": {"min_realm": "Core Formation"},
        "choices": [
            {
                "key": "tatap",
                "label": "Tatap balik",
                "effects": {"sanity": -25, "intelligence": 6, "qi": 40},
            },
            {"key": "tutup", "label": "Tutup mata, jaga napas", "effects": {"sanity": -6, "qi": 10}},
        ],
    },
]

CLAMPED_AT_ZERO = {"health", "qi", "sanity", "strength", "intelligence", "charisma", "wealth"}

REALM_INDEX = {name: index for index, name in enumerate(REALM_ORDER)}


def event_available(event, character):
    requires = event.get("requires") or {}
    background = requires.get("background")
    if background and character.background != background:
        return False
    min_realm = requires.get("min_realm")
    if min_realm and REALM_INDEX.get(character.realm, 0) < REALM_INDEX.get(min_realm, 0):
        return False
    return True


def available_events(character):
    return [event for event in EVENT_POOL if event_available(event, character)]


def pick_event(rng, character):
    pool = available_events(character)
    if not pool:
        raise RuntimeError("no event is available for this character")
    return rng.weighted(pool, [event["weight"] for event in pool])


def _apply_effects(character, effects):
    deltas = {}
    for key, amount in effects.items():
        updated = getattr(character.stats, key) + amount
        if key in CLAMPED_AT_ZERO:
            updated = max(0, updated)
        setattr(character.stats, key, updated)
        deltas[key] = amount

    stats = character.stats
    if stats.health > stats.max_health:
        stats.max_health = stats.health
    if stats.qi > stats.max_qi:
        stats.max_qi = stats.qi
    return deltas


def apply_event(character, event, effects=None):
    return _apply_effects(character, effects if effects is not None else event.get("effects", {}))


def format_deltas(deltas):
    parts = []
    for key, amount in deltas.items():
        if amount == 0:
            continue
        parts.append("%+d %s" % (amount, key.capitalize()))
    if not parts:
        return ""
    return "[Sistem] " + ". ".join(parts) + "."


def find_choice(event, choice_key):
    for choice in event["choices"]:
        if choice["key"] == choice_key:
            return choice
    raise KeyError(choice_key)


def resolve_choice(character, event, choice_key, rng=None):
    choice = find_choice(event, choice_key)
    lines = []

    required = choice.get("requires_wealth") or 0
    if required and character.stats.wealth < required:
        return [
            "[Sistem] Batu Spiritual tidak cukup (butuh %d, punya %d). Transaksi batal."
            % (required, character.stats.wealth)
        ]

    deltas = _apply_effects(character, choice.get("effects") or {})
    summary = format_deltas(deltas)
    if summary:
        lines.append(summary)

    granted = choice.get("grants")
    if granted == "loot":
        pick = random_loot_item(rng) if rng is not None else "pil_qi"
        lines.append(add_item(character, pick))
    elif granted == "pill":
        pick = rng.choice(["pil_pemulih", "pil_qi", "pil_penenang"]) if rng is not None else "pil_qi"
        lines.append(add_item(character, pick))

    item = choice.get("item")
    if item:
        lines.append(add_item(character, normalize(item)))

    if not lines:
        lines.append("[Sistem] Tidak ada yang berubah.")
    return lines


def is_dead(character):
    return status_of(character) != STATUS_ALIVE
