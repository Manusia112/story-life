"""Random event pool and effect application.

Two registers on purpose: `text` is the poetic story beat the player reads,
while the deltas are reported back as a single gamey `[Sistem]` line so the
player can see what changed without digging through prose.
"""

from xianxia.state import STATUS_ALIVE, status_of

EVENT_POOL = [
    {
        "id": "golden_light",
        "text": (
            "Angin malam membelai wajahmu. Di kejauhan, cahaya keemasan menyala di puncak gunung. "
            "Kamu merasakan desakan aneh untuk mendekatinya, seolah sesuatu di sana mengenali darahmu."
        ),
        "effects": {"qi": 8, "sanity": -2},
    },
    {
        "id": "old_beggar",
        "text": (
            "Seorang pengemis tua menahan langkahmu di jalan berbatu. Matanya buta, tapi ia menyebut "
            "namamu dengan tepat. 'Kau membawa tulang yang salah, anak muda,' bisiknya, lalu menekan "
            "sebuah batu spiritual hangat ke telapak tanganmu dan menghilang di tikungan."
        ),
        "effects": {"wealth": 12, "sanity": -3, "intelligence": 1},
    },
    {
        "id": "beast_howl",
        "text": (
            "Auman sesuatu yang bukan binatang mana pun merobek keheningan hutan. Pepohonan berhenti "
            "bergerak, seakan ikut menahan napas. Saat kau berlari, akar-akar mencoba meraih pergelangan kakimu."
        ),
        "effects": {"health": -12, "sanity": -6, "strength": 2},
    },
    {
        "id": "spirit_rain",
        "text": (
            "Hujan turun bukan sebagai air, melainkan butiran cahaya keperakan. Setiap tetes yang menyentuh "
            "kulitmu terasa seperti jarum dingin yang menyalakan meridian. Penduduk desa menyebutnya berkah; "
            "kau menyebutnya kesempatan."
        ),
        "effects": {"qi": 15, "health": 4},
    },
    {
        "id": "market_brawl",
        "text": (
            "Di pasar batu, seorang kultivator berjubah merah menampar pedagang tua hingga tersungkur. "
            "Kerumunan menunduk, pura-pura buta. Kau bisa lewat, atau kau bisa membuat pilihan yang mahal."
        ),
        "effects": {"health": -8, "charisma": 3, "sanity": 2},
    },
    {
        "id": "dao_whisper",
        "text": (
            "Saat bermeditasi, kau mendengar sesuatu di antara detak jantungmu sendiri: satu nada rendah "
            "yang tidak berasal dari dunia ini. Untuk sesaat, kau memahami mengapa sungai memilih mengalir "
            "ke bawah, dan pemahaman itu membuatmu takut."
        ),
        "effects": {"intelligence": 3, "qi": 6, "sanity": -5},
    },
    {
        "id": "corpse_loot",
        "text": (
            "Mayat itu masih hangat. Jubahnya compang-camping, tapi cincin di jarinya berpendar samar. "
            "Di dunia kultivasi, menghormati orang mati adalah kemewahan yang tak semua orang mampu bayar."
        ),
        "effects": {"wealth": 25, "sanity": -8},
    },
    {
        "id": "sect_patrol",
        "text": (
            "Lentera-lentera sekte bergerak di antara pepohonan. Seorang pengawas berhenti di depannya, "
            "menyorot wajahmu lama sekali, lalu bertanya apakah kau sudah membayar jatah bulan ini."
        ),
        "effects": {"wealth": -15, "sanity": -3, "charisma": 1},
    },
    {
        "id": "star_fall",
        "text": (
            "Meteor jatuh di lembah sebelah, meninggalkan garis luka berwarna ungu di langit. Bau logam "
            "menyengat sampai ke sini. Besok akan ada seratus kultivator berebut kepingan bintang itu, "
            "dan sebagian dari mereka tidak akan pulang."
        ),
        "effects": {"qi": 10, "strength": 2, "health": -5},
    },
    {
        "id": "quiet_night",
        "text": (
            "Tidak ada yang terjadi malam ini. Hanya api kecil, angin yang lembut, dan rasa syukur yang "
            "aneh di dadamu. Kau menghabiskan waktu lebih lama dari biasanya untuk sekadar bernapas."
        ),
        "effects": {"sanity": 8, "health": 3},
    },
    {
        "id": "ghost_bride",
        "text": (
            "Di tepi sungai berdiri seorang perempuan berjubah pengantin, kerudungnya basah kuyup padahal "
            "hujan sudah berhenti sejak subuh. Ia tersenyum dan bertanya apakah kau sedang sendirian."
        ),
        "effects": {"sanity": -14, "qi": 5, "charisma": 2},
    },
    {
        "id": "herb_find",
        "text": (
            "Di balik batu berlumut, sebuah akar berdaging warna biru gelap tumbuh melingkar seperti ular tidur. "
            "Kau mengenali bentuknya dari buku tua di perpustakaan sekte: Akar Jiwa Beku, umur tiga ratus tahun."
        ),
        "effects": {"wealth": 18, "intelligence": 2, "qi": 4},
    },
    {
        "id": "duel_challenge",
        "text": (
            "Seorang pemuda berjubah hijau menghadang jalanmu dan melempar kain ke tanah. 'Kau yang disebut-sebut "
            "itu?' Ia tidak menunggu jawaban. Pedangnya sudah setengah tercabut."
        ),
        "effects": {"health": -18, "strength": 4, "charisma": 2},
    },
    {
        "id": "elder_gift",
        "text": (
            "Seorang sesepuh sekte melewatimu di koridor, berhenti, lalu menaruh sebuah botol porselen kecil "
            "di tanganmu tanpa berkata apa pun. Di dalamnya, satu pil berwarna putih susu berputar pelan."
        ),
        "effects": {"qi": 20, "sanity": 4},
    },
    {
        "id": "karma_debt",
        "text": (
            "Kau melihat anak kecil terjatuh ke sumur kering. Tidak ada yang menolong, semua orang sibuk "
            "menghitung untung. Kau turun. Tali itu berderit seperti akan putus, dan kau tahu kau bisa mati di sini."
        ),
        "effects": {"health": -6, "sanity": 6, "charisma": 4},
    },
    {
        "id": "false_dawn",
        "text": (
            "Langit terang dua kali hari ini. Matahari pertama adalah matahari; yang kedua adalah sesuatu yang "
            "sangat besar dan sangat jauh, membuka matanya perlahan di balik awan. Kemudian keduanya menghilang."
        ),
        "effects": {"sanity": -20, "intelligence": 4, "qi": 12},
    },
]

CLAMPED_AT_ZERO = {"health", "qi", "sanity", "strength", "intelligence", "charisma", "wealth"}


def apply_event(character, event):
    deltas = {}
    for key, amount in event.get("effects", {}).items():
        current = getattr(character.stats, key)
        updated = current + amount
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


def format_deltas(deltas):
    parts = []
    for key, amount in deltas.items():
        if amount == 0:
            continue
        label = key.capitalize()
        parts.append("%+d %s" % (amount, label))
    if not parts:
        return ""
    return "[Sistem] " + ". ".join(parts) + "."


def pick_event(rng):
    return rng.choice(EVENT_POOL)


def is_dead(character):
    return status_of(character) != STATUS_ALIVE
