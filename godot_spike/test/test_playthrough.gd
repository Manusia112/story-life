## Plays a whole life through the real UI scene until death, then proves save/load and
## the corrupt-save fallback. Run:
##   godot --path godot_spike --script res://test/test_playthrough.gd
extends SceneTree

var failures: Array = []


func _init() -> void:
	call_deferred("_run")


func _check(label: String, condition: bool, detail: String = "") -> void:
	if not condition:
		failures.append("%s%s" % [label, (" -> " + detail) if detail != "" else ""])


func _frames(n: int) -> void:
	for i in n:
		await process_frame


func _run() -> void:
	var save_path := "user://save.json"
	if FileAccess.file_exists(save_path):
		DirAccess.remove_absolute(ProjectSettings.globalize_path(save_path))

	var scene = load("res://scenes/main.tscn").instantiate()
	root.add_child(scene)
	await _frames(20)

	_check("a character exists", not scene.character.is_empty())
	var start_age := int(scene.character["age"])
	_check("starts at 16", start_age == 16, str(start_age))

	var steps := 0
	while bool(scene.character.get("alive", true)) and steps < 400:
		var choices: Array = scene.current_event.get("choices", []) if not scene.current_event.is_empty() else []
		if not choices.is_empty():
			scene.call("_choose", str(choices[0]["key"]))
		else:
			scene.call("_on_advance")
		await _frames(1)
		steps += 1

	_check("life ended", not bool(scene.character.get("alive", true)), "steps=%d" % steps)
	var death_age := int(scene.character["age"])
	_check("death age is plausible", death_age >= 16 and death_age < 400, str(death_age))
	print("life ended at age %d after %d steps, cause=%s" % [death_age, steps, str(scene.character.get("death", ""))])

	# the save file must exist and round-trip through a fresh engine instance
	_check("save file written", FileAccess.file_exists(save_path))
	var Rules = load("res://scripts/rules.gd")
	var fresh = Rules.new()
	fresh.load_data("res://data")
	var payload: Dictionary = fresh.load_game(save_path)
	_check("save reloads", not payload.is_empty())
	if not payload.is_empty():
		_check("reloaded name matches", str(payload["player"]["name"]) == str(scene.character["name"]))
		_check("reloaded age matches", int(payload["player"]["age"]) == death_age, str(payload["player"]["age"]))
		_check("history survived", payload.get("history", []).size() > 0)

	# corrupt save must fall back to a new life, not crash
	var bad := FileAccess.open(save_path, FileAccess.WRITE)
	bad.store_string("{{{ broken")
	bad.close()
	_check("corrupt save is empty", fresh.load_game(save_path).is_empty())

	# a fresh scene booted on the corrupt save should still come up with a character
	var second = load("res://scenes/main.tscn").instantiate()
	root.add_child(second)
	await _frames(20)
	_check("corrupt save still boots a life", not second.character.is_empty())
	_check("booted character is alive", bool(second.character.get("alive", true)))

	print("")
	print("=== playthrough ===")
	if failures.is_empty():
		print("RESULT: PASS")
		quit(0)
	else:
		print("RESULT: FAIL (%d)" % failures.size())
		for failure in failures:
			print("  - %s" % failure)
		quit(1)
