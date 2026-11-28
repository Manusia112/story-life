## The rule engine. Pure data + pure functions, no nodes, so it runs under
## `godot --headless --script` and is testable without a scene tree.
##
## Mirrors stories/cultivation/{state,events,game}.py for the subset the spike covers:
## stats, spiritual root, realms, lifespan, meditation, ageing, event gating and
## choice effects. Karma, inventory and the market are deliberately out of scope.
extends RefCounted

const MAX_HISTORY := 40

var characters: Dictionary = {}
var events: Array = []
var realms: Dictionary = {}
var tuning: Dictionary = {}
var rng


func load_data(base := "res://data") -> void:
	events = _read_json("%s/events.json" % base, [])
	realms = _read_json("%s/realms.json" % base, {})
	tuning = _read_json("%s/tuning.json" % base, {})


func _read_json(path: String, fallback):
	if not FileAccess.file_exists(path):
		push_warning("missing data file: %s" % path)
		return fallback
	var handle := FileAccess.open(path, FileAccess.READ)
	if handle == null:
		push_warning("cannot open %s" % path)
		return fallback
	var parsed = JSON.parse_string(handle.get_as_text())
	handle.close()
	if parsed == null:
		push_warning("invalid JSON in %s" % path)
		return fallback
	return parsed


# --- characters -----------------------------------------------------------

func new_character(name: String, background: String, seed_value: String, root_quality: String = "", root_element: String = "") -> Dictionary:
	rng = load("res://scripts/rng.gd").new(seed_value, 0)
	var quality := root_quality
	var element := root_element
	if quality == "":
		quality = _roll_root_quality()
	if element == "":
		element = rng.pick(["Api", "Air", "Kayu", "Logam", "Tanah", "Petir", "Angin", "Es"])
	var character := {
		"name": name,
		"background": background,
		"age": 16,
		"realm": "Fana",
		"stage": 1,
		"root_quality": quality,
		"root_element": element,
		"location": "Sekte Azure Cloud" if background == "Sect Disciple" else "Desa Fajar",
		"stats": {
			"health": 100, "max_health": 100,
			"qi": 0, "max_qi": 100,
			"sanity": 100,
			"strength": 10, "intelligence": 10, "charisma": 10,
			"wealth": 20,
		},
		"inventory": [],
		"flags": {},
		"hidden_stats": {"karma_baik": 0, "karma_jahat": 0},
		"alive": true,
		"death": "",
	}
	characters[character["name"]] = character
	return character


func _roll_root_quality() -> String:
	var weights = tuning.get("root_weights", {})
	var names: Array = []
	var values: Array = []
	for key in weights.keys():
		names.append(key)
		values.append(weights[key])
	if names.is_empty():
		return "Palsu"
	return str(rng.weighted(names, values))


func realm_data(character: Dictionary) -> Dictionary:
	var key := str(character.get("realm", "Fana"))
	if realms.has(key):
		return realms[key]
	return {"stages": 1, "qi_per_stage": 100, "lifespan_bonus": 0, "stage_style": "plain"}


func realm_label(character: Dictionary) -> String:
	var realm: Dictionary = realm_data(character)
	var style := str(realm.get("stage_style", "plain"))
	var stage := int(character.get("stage", 1))
	if style == "layer":
		return "%s Lapisan %d" % [character["realm"], stage]
	if style == "stage":
		var labels := {1: "Awal", 2: "Tengah", 3: "Akhir"}
		return "%s %s" % [character["realm"], labels.get(stage, "Awal")]
	return str(character["realm"])


func qi_per_stage(character: Dictionary) -> int:
	return int(realm_data(character).get("qi_per_stage", 100))


const REALM_ORDER := ["Fana", "Qi Refining", "Foundation Establishment", "Core Formation"]


func lifespan(character: Dictionary) -> int:
	var total := int(tuning.get("base_lifespan", 80))
	for realm_name in REALM_ORDER:
		total += int(realms.get(realm_name, {}).get("lifespan_bonus", 0))
		if realm_name == str(character["realm"]):
			break
	return total


func cultivation_multiplier(character: Dictionary) -> float:
	var table := {"Palsu": 0.6, "Kuning": 1.0, "Mistik": 1.6, "Bumi": 2.3, "Langit": 3.5, "Chaos": 5.5}
	return float(table.get(str(character["root_quality"]), 1.0))


func meditation_gain(character: Dictionary) -> int:
	var table: Dictionary = tuning.get("meditation_gain", {})
	return int(table.get(str(character["root_quality"]), 15))


# --- actions --------------------------------------------------------------

func meditate(character: Dictionary) -> Array:
	var gain := meditation_gain(character)
	var stats: Dictionary = character["stats"]
	stats["qi"] = int(stats["qi"]) + gain
	stats["sanity"] = max(0, int(stats["sanity"]) - int(tuning.get("meditation_sanity_cost", 2)))
	_check_death(character)
	return ["[Sistem] Kamu bermeditasi dalam kesunyian. +%d Qi (%s). -%d Sanity." % [gain, character["root_quality"], int(tuning.get("meditation_sanity_cost", 2))]]


func age_up(character: Dictionary) -> Array:
	var lines: Array = []
	character["age"] = int(character["age"]) + 1
	lines.append("[Sistem] Umur +1. Sekarang %d tahun." % int(character["age"]))
	var limit := lifespan(character)
	if int(character["age"]) > limit:
		var excess := int(character["age"]) - limit
		var drain := 15 + excess * 5
		var stats: Dictionary = character["stats"]
		stats["health"] = max(0, int(stats["health"]) - drain)
		lines.append("[Sistem] Umurmu melewati batas ranah (%d). -%d Health." % [limit, drain])
	_check_death(character)
	return lines


func _check_death(character: Dictionary) -> void:
	var stats: Dictionary = character["stats"]
	if int(stats["health"]) <= 0:
		character["alive"] = false
		character["death"] = "health"
	elif int(stats["sanity"]) <= 0:
		character["alive"] = false
		character["death"] = "sanity"


# --- events ---------------------------------------------------------------

func event_available(event: Dictionary, character: Dictionary) -> bool:
	var requires: Dictionary = event.get("requires", {})
	if requires.is_empty():
		return true
	if requires.has("background") and str(requires["background"]) != str(character["background"]):
		return false
	if requires.has("min_realm"):
		var idx_current := REALM_ORDER.find(str(character["realm"]))
		var idx_needed := REALM_ORDER.find(str(requires["min_realm"]))
		if idx_current < idx_needed:
			return false
	# Karma gates exist in the Python build. The spike keeps the counters (so gating
	# matches) but does not yet surface them in the UI or trigger the karma roll.
	var hidden: Dictionary = character.get("hidden_stats", {})
	if requires.has("min_karma_baik"):
		if int(hidden.get("karma_baik", 0)) < int(requires["min_karma_baik"]):
			return false
	if requires.has("min_karma_jahat"):
		if int(hidden.get("karma_jahat", 0)) < int(requires["min_karma_jahat"]):
			return false
	return true


func available_events(character: Dictionary) -> Array:
	var pool: Array = []
	for event in events:
		if event_available(event, character):
			pool.append(event)
	return pool


func pick_event(character: Dictionary) -> Dictionary:
	var pool := available_events(character)
	if pool.is_empty():
		return {}
	var weights: Array = []
	for event in pool:
		weights.append(float(event.get("weight", 1)))
	return rng.weighted(pool, weights)


func resolve_choice(character: Dictionary, event: Dictionary, choice_key: String) -> Array:
	var choice := {}
	for candidate in event.get("choices", []):
		if str(candidate["key"]) == choice_key:
			choice = candidate
			break
	if choice.is_empty():
		return ["[Sistem] Pilihan tidak dikenal."]

	var lines: Array = []
	var stats: Dictionary = character["stats"]
	var effects: Dictionary = choice.get("effects", {})
	for key in effects.keys():
		var amount := int(effects[key])
		if key == "max_qi":
			stats["max_qi"] = max(1, int(stats["max_qi"]) + amount)
			continue
		if key == "max_health":
			stats["max_health"] = max(1, int(stats["max_health"]) + amount)
			continue
		if stats.has(key):
			stats[key] = max(0, int(stats[key]) + amount)

	var parts: Array = []
	for key in effects.keys():
		var amount := int(effects[key])
		if amount != 0:
			parts.append("%+d %s" % [amount, str(key).capitalize()])
	if not parts.is_empty():
		lines.append("[Sistem] " + ". ".join(parts) + ".")

	if choice.get("item", null) != null:
		character["inventory"].append(choice["item"])
		lines.append("[Sistem] Kau mendapatkan: %s." % str(choice["item"]))

	_check_death(character)
	if lines.is_empty():
		lines.append("[Sistem] Tidak ada yang berubah.")
	return lines


# --- persistence ----------------------------------------------------------

func to_payload(character: Dictionary, history: Array, world_year: int) -> Dictionary:
	return {
		"player": character,
		"world": {"year": world_year, "location": character.get("location", "")},
		"history": history,
		"meta": {"seed": rng.seed_text if rng != null else "", "rng_counter": rng.counter if rng != null else 0, "active_story": "cultivation"},
	}


func save_game(payload: Dictionary, path := "user://save.json") -> bool:
	var handle := FileAccess.open(path, FileAccess.WRITE)
	if handle == null:
		push_error("cannot write %s" % path)
		return false
	handle.store_string(JSON.stringify(payload, "  "))
	handle.close()
	return true


## A corrupt save must never crash the game: it returns an empty Dictionary and the
## caller starts a fresh life instead.
func load_game(path := "user://save.json") -> Dictionary:
	if not FileAccess.file_exists(path):
		return {}
	var handle := FileAccess.open(path, FileAccess.READ)
	if handle == null:
		return {}
	var text := handle.get_as_text()
	handle.close()
	var parsed = JSON.parse_string(text)
	if typeof(parsed) != TYPE_DICTIONARY:
		return {}
	if not parsed.has("player"):
		return {}
	return parsed
