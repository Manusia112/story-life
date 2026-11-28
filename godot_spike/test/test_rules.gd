## Headless rule-engine tests. Run with:
##   godot --headless --path godot_spike --script res://test/test_rules.gd
##
## Exits with code 0 on success and 1 on failure so CI can gate on it.
extends SceneTree

var failures: Array = []
var checks := 0


func _init() -> void:
	call_deferred("_run")


func _check(label: String, condition: bool, detail: String = "") -> void:
	checks += 1
	if not condition:
		failures.append("%s%s" % [label, (" -> " + detail) if detail != "" else ""])


func _run() -> void:
	var Rules = load("res://scripts/rules.gd")
	var rules = Rules.new()
	rules.load_data("res://data")

	_check("events loaded", rules.events.size() == 20, "got %d" % rules.events.size())
	_check("realms loaded", rules.realms.size() == 4, "got %d" % rules.realms.size())

	# character creation
	var c: Dictionary = rules.new_character("Wu Jing", "Sect Disciple", "seed-1", "Palsu", "Api")
	_check("age starts at 16", int(c["age"]) == 16, str(c["age"]))
	_check("realm starts at Fana", str(c["realm"]) == "Fana", str(c["realm"]))
	_check("location for sect", str(c["location"]) == "Sekte Azure Cloud", str(c["location"]))
	_check("alive at start", bool(c["alive"]))

	# meditation per root grade
	var gain_palsu: int = rules.meditation_gain(c)
	_check("Palsu meditation = 5", gain_palsu == 5, str(gain_palsu))
	c["root_quality"] = "Langit"
	_check("Langit meditation = 50", rules.meditation_gain(c) == 50, str(rules.meditation_gain(c)))
	c["root_quality"] = "Palsu"

	# meditation applies qi and sanity cost
	var before_qi := int(c["stats"]["qi"])
	var before_sanity := int(c["stats"]["sanity"])
	rules.meditate(c)
	_check("meditation +5 qi", int(c["stats"]["qi"]) == before_qi + 5, str(c["stats"]["qi"]))
	_check("meditation -2 sanity", int(c["stats"]["sanity"]) == before_sanity - 2, str(c["stats"]["sanity"]))

	# lifespan table
	_check("Fana lifespan 80", rules.lifespan(c) == 80, str(rules.lifespan(c)))
	c["realm"] = "Qi Refining"
	_check("Qi Refining lifespan 100", rules.lifespan(c) == 100, str(rules.lifespan(c)))
	c["realm"] = "Foundation Establishment"
	_check("Foundation lifespan 300", rules.lifespan(c) == 300, str(rules.lifespan(c)))
	c["realm"] = "Core Formation"
	_check("Core Formation lifespan 800", rules.lifespan(c) == 800, str(rules.lifespan(c)))
	c["realm"] = "Fana"

	# ageing past lifespan drains health
	var old: Dictionary = rules.new_character("Old", "Rogue Cultivator", "seed-2", "Palsu", "Api")
	old["age"] = 79
	rules.age_up(old)
	_check("age 80 keeps health", int(old["stats"]["health"]) == 100, str(old["stats"]["health"]))
	old["age"] = 80
	rules.age_up(old)
	_check("age 81 drains health", int(old["stats"]["health"]) < 100, str(old["stats"]["health"]))

	# death at zero health
	var dying: Dictionary = rules.new_character("Dying", "Sect Disciple", "seed-3", "Palsu", "Api")
	dying["stats"]["health"] = 1
	rules.meditate(dying)
	_check("health 1 is not yet dead", bool(dying["alive"]))

	# gating by background
	var rogue: Dictionary = rules.new_character("Rogue", "Rogue Cultivator", "seed-4", "Palsu", "Api")
	var sect_only: Array = []
	for event in rules.events:
		if str(event.get("requires", {}).get("background", "")) == "Sect Disciple":
			sect_only.append(event)
	_check("pool has sect-only events", sect_only.size() > 0, str(sect_only.size()))
	for event in sect_only:
		_check("rogue cannot roll %s" % event["id"], not rules.event_available(event, rogue))

	# gating by realm
	var gated: Array = []
	for event in rules.events:
		if event.get("requires", {}).has("min_realm"):
			gated.append(event)
	for event in gated:
		_check("mortal blocked from %s" % event["id"], not rules.event_available(event, c))

	# choice effects
	var event: Dictionary = {}
	for candidate in rules.events:
		if candidate["id"] == "arrogant_senior":
			event = candidate
	var fighter: Dictionary = rules.new_character("Fighter", "Sect Disciple", "seed-5", "Palsu", "Api")
	var hp_before := int(fighter["stats"]["health"])
	var str_before := int(fighter["stats"]["strength"])
	rules.resolve_choice(fighter, event, "lawan")
	_check("lawan costs 10 health", int(fighter["stats"]["health"]) == hp_before - 10, str(fighter["stats"]["health"]))
	_check("lawan gives 5 strength", int(fighter["stats"]["strength"]) == str_before + 5, str(fighter["stats"]["strength"]))

	# max_qi effect clamps rather than crashes
	var blessed: Dictionary = rules.new_character("Blessed", "Sect Disciple", "seed-6", "Palsu", "Api")
	var blessing: Dictionary = {}
	for candidate in rules.events:
		if candidate["id"] == "heavenly_blessing":
			blessing = candidate
	if not blessing.is_empty():
		var max_before := int(blessed["stats"]["max_qi"])
		rules.resolve_choice(blessed, blessing, "terima")
		_check("blessing raises max_qi", int(blessed["stats"]["max_qi"]) > max_before, str(blessed["stats"]["max_qi"]))

	# rng determinism
	var a = load("res://scripts/rng.gd").new("same", 0)
	var b = load("res://scripts/rng.gd").new("same", 0)
	var seq_a: Array = []
	var seq_b: Array = []
	for i in 10:
		seq_a.append(a.randint(1, 100))
		seq_b.append(b.randint(1, 100))
	_check("same seed yields same sequence", seq_a == seq_b, str(seq_a))

	# counter advances once per draw and survives a round trip
	var r = load("res://scripts/rng.gd").new("count", 0)
	r.randint(1, 6)
	r.chance(50.0)
	_check("counter = 2 after two draws", r.counter == 2, str(r.counter))
	var clone = load("res://scripts/rng.gd").from_dict(r.to_dict())
	_check("counter survives round trip", clone.counter == 2, str(clone.counter))

	# save / load
	var path := "user://test_save.json"
	var payload: Dictionary = rules.to_payload(c, ["[Sistem] halo"], 3)
	_check("save writes", rules.save_game(payload, path))
	var restored: Dictionary = rules.load_game(path)
	_check("load returns player", restored.has("player"))
	_check("name survives", str(restored["player"]["name"]) == str(c["name"]))

	# corrupt save falls back instead of crashing
	var bad := FileAccess.open(path, FileAccess.WRITE)
	bad.store_string("{ini bukan json")
	bad.close()
	_check("corrupt save returns empty", rules.load_game(path).is_empty())

	# missing file returns empty
	_check("missing save returns empty", rules.load_game("user://nope.json").is_empty())

	# every event choice is well formed
	for ev in rules.events:
		_check("%s has choices" % ev["id"], ev.get("choices", []).size() >= 2, str(ev.get("choices", []).size()))
		for choice in ev["choices"]:
			_check("%s/%s has a label" % [ev["id"], choice["key"]], str(choice.get("label", "")) != "")

	_report()


func _report() -> void:
	print("")
	print("=== headless rule tests ===")
	print("checks: %d" % checks)
	if failures.is_empty():
		print("RESULT: PASS")
		quit(0)
		return
	print("RESULT: FAIL (%d)" % failures.size())
	for failure in failures:
		print("  - %s" % failure)
	quit(1)
