## Parity harness: replays the cases exported by
## `story-life/tools/export_parity_cases.py` through the GDScript engine and compares
## the resulting state with the Python answer.
##
## Run: godot --headless --path godot_spike --script res://test/test_parity.gd
extends SceneTree

var failures: Array = []
var matched := 0


func _init() -> void:
	call_deferred("_run")


func _run() -> void:
	var Rules = load("res://scripts/rules.gd")
	var rules = Rules.new()
	rules.load_data("res://data")

	var raw := FileAccess.get_file_as_string("res://data/parity_cases.json")
	var cases = JSON.parse_string(raw)
	if cases == null:
		print("RESULT: FAIL — parity_cases.json missing or invalid")
		quit(1)
		return

	for case in cases:
		_run_case(rules, case)

	print("")
	print("=== parity ===")
	print("cases: %d  matched: %d  different: %d" % [cases.size(), matched, failures.size()])
	if failures.is_empty():
		print("RESULT: PASS")
		quit(0)
	else:
		print("RESULT: FAIL")
		for line in failures:
			print("  - %s" % line)
		quit(1)


func _run_case(rules, case: Dictionary) -> void:
	match str(case["kind"]):
		"value":
			_check_value(rules, case)
		"state":
			_check_state(rules, case)
		"list":
			_check_list(rules, case)
		_:
			failures.append("%s: unknown case kind" % case["name"])


func _probe_character(case: Dictionary) -> Dictionary:
	var inp: Dictionary = case.get("input", {})
	var character: Dictionary = rules_character(inp)
	return character


var _rules


func rules_character(inp: Dictionary) -> Dictionary:
	var character: Dictionary = _rules.new_character(
		"Test",
		str(inp.get("background", "Sect Disciple")),
		"parity",
		str(inp.get("root_quality", "Palsu")),
		"Api"
	)
	if inp.has("realm"):
		character["realm"] = str(inp["realm"])
	if inp.has("stage"):
		character["stage"] = int(inp["stage"])
	if inp.has("age"):
		character["age"] = int(inp["age"])
	return character


func _check_value(rules, case: Dictionary) -> void:
	_rules = rules
	var character := _probe_character(case)
	var actual
	match str(case["probe"]):
		"lifespan":
			actual = rules.lifespan(character)
		"meditation_gain":
			actual = rules.meditation_gain(character)
		_:
			failures.append("%s: unknown probe %s" % [case["name"], case["probe"]])
			return
	var expected = case["expected"]
	if typeof(actual) == TYPE_INT:
		expected = int(expected)
	if actual == expected:
		matched += 1
	else:
		failures.append("%s: expected %s, got %s" % [case["name"], str(expected), str(actual)])


func _check_state(rules, case: Dictionary) -> void:
	_rules = rules
	var character := _probe_character(case)
	for step in case["steps"]:
		if step.has("action"):
			match str(step["action"]):
				"meditate":
					rules.meditate(character)
				"age_up":
					rules.age_up(character)
				_:
					failures.append("%s: unknown action %s" % [case["name"], step["action"]])
		elif step.has("event"):
			var event := _find_event(rules, str(step["event"]))
			if event.is_empty():
				failures.append("%s: event %s missing" % [case["name"], step["event"]])
				return
			rules.resolve_choice(character, event, str(step["choice"]))

	_compare_state(case, character)


func _find_event(rules, event_id: String) -> Dictionary:
	for event in rules.events:
		if str(event["id"]) == event_id:
			return event
	return {}


func _compare_state(case: Dictionary, character: Dictionary) -> void:
	var expected: Dictionary = case["expected"]
	var diffs: Array = []

	if int(character["age"]) != int(expected["age"]):
		diffs.append("age %d != %d" % [int(character["age"]), int(expected["age"])])
	if str(character["realm"]) != str(expected["realm"]):
		diffs.append("realm %s != %s" % [character["realm"], expected["realm"]])
	if int(character["stage"]) != int(expected["stage"]):
		diffs.append("stage %d != %d" % [int(character["stage"]), int(expected["stage"])])

	var alive := int(character["stats"]["health"]) > 0 and int(character["stats"]["sanity"]) > 0
	if alive != bool(expected["alive"]):
		diffs.append("alive %s != %s" % [str(alive), str(expected["alive"])])

	for key in expected["stats"].keys():
		var want := int(expected["stats"][key])
		var got := int(character["stats"][key])
		if want != got:
			diffs.append("%s %d != %d" % [key, got, want])

	# inventory comparison: the spike only tracks ids, Python tracks ids too
	var want_inv: Array = expected.get("inventory", [])
	var got_inv: Array = character.get("inventory", [])
	if want_inv.size() != got_inv.size():
		diffs.append("inventory size %d != %d" % [got_inv.size(), want_inv.size()])

	if diffs.is_empty():
		matched += 1
	else:
		failures.append("%s: %s" % [case["name"], ", ".join(diffs)])


func _check_list(rules, case: Dictionary) -> void:
	_rules = rules
	var character := _probe_character(case)
	var actual: Array = []
	for event in rules.available_events(character):
		actual.append(str(event["id"]))
	actual.sort()
	var expected: Array = case["expected"]
	expected.sort()
	if actual == expected:
		matched += 1
	else:
		var missing: Array = []
		var extra: Array = []
		for item in expected:
			if not actual.has(item):
				missing.append(item)
		for item in actual:
			if not expected.has(item):
				extra.append(item)
		failures.append("%s: missing %s extra %s" % [case["name"], str(missing), str(extra)])
