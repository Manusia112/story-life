## All player-visible text in one place, so localisation is a data change, not a code hunt.
## `id` is the key; each locale maps id -> string.
extends RefCounted

const EN := {
	"app_title": "Story Life",
	"age": "Age",
	"health": "Health",
	"qi": "Qi",
	"sanity": "Sanity",
	"realm": "Realm",
	"unknown": "Unknown",
	"life_begins": "A new life begins.",
	"opening": "%s, %d years old, %s. The road ahead has no map.",
	"continue_label": "Continue",
	"what_do_you_do": "What do you do?",
	"dead_health": "This body has gone cold.",
	"dead_health_body": "%s lasted %d years.",
	"dead_sanity": "The mind has broken.",
	"dead_sanity_body": "%s ended not in death, but in laughter.",
	"new_life": "Begin another life",
	"save_ok": "Life saved.",
	"load_ok": "Life resumed.",
	"corrupt": "The old record was unreadable. A new life begins.",
	"no_choice": "Nothing changes.",
	"lifespan": "Lifespan",
	"stat_bar_hint": "",
}

const ID := {
	"app_title": "Story Life",
	"age": "Umur",
	"health": "Health",
	"qi": "Qi",
	"sanity": "Kewarasan",
	"realm": "Ranah",
	"unknown": "Tidak dikenal",
	"life_begins": "Kehidupan baru dimulai.",
	"opening": "%s, %d tahun, %s. Jalan di depan tidak punya peta.",
	"continue_label": "Lanjut",
	"what_do_you_do": "Apa yang kau lakukan?",
	"dead_health": "Tubuh ini telah dingin.",
	"dead_health_body": "%s bertahan hingga %d tahun.",
	"dead_sanity": "Kewarasan telah patah.",
	"dead_sanity_body": "%s berakhir bukan dengan kematian, melainkan dengan tawa.",
	"new_life": "Mulai kehidupan lain",
	"save_ok": "Kehidupan tersimpan.",
	"load_ok": "Kehidupan dilanjutkan.",
	"corrupt": "Catatan lama tidak terbaca. Kehidupan baru dimulai.",
	"no_choice": "Tidak ada yang berubah.",
	"lifespan": "Batas umur",
	"stat_bar_hint": "",
}

static var _locale := "id"
static var _tables := {"en": EN, "id": ID}


static func set_locale(code: String) -> void:
	_locale = code if _tables.has(code) else "id"


static func locale() -> String:
	return _locale


static func t(key: String) -> String:
	var table: Dictionary = _tables.get(_locale, ID)
	if table.has(key):
		return str(table[key])
	var fallback: Dictionary = _tables["id"]
	return str(fallback.get(key, key))
