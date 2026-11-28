## One screen: stats on top, story in the middle, choices at the bottom.
## Everything is built in code and laid out with containers, so the .tscn stays a
## 20-line text file and nothing depends on the editor.
extends Control

const Rules = preload("res://scripts/rules.gd")
const Strings = preload("res://scripts/strings.gd")
const SAVE_PATH := "user://save.json"

var rules
var character: Dictionary = {}
var history: Array = []
var world_year := 1
var current_event: Dictionary = {}
var rng_seed := ""

var story_label: RichTextLabel
var choice_box: VBoxContainer
var age_label: Label
var realm_label: Label
var health_bar: ProgressBar
var qi_bar: ProgressBar
var sanity_bar: ProgressBar
var bar_values: Array = []
var death_panel: PanelContainer
var death_label: Label
var restart_button: Button
var advance_button: Button


func _ready() -> void:
	rules = Rules.new()
	rules.load_data("res://data")
	_build_ui()
	_boot()


# --- UI construction ------------------------------------------------------

func _theme_font(path: String) -> FontFile:
	var font := FontFile.new()
	font.load_dynamic_font(path)
	return font


func _build_ui() -> void:
	var prose_font := _theme_font("res://fonts/prose.dat")
	var ui_font := _theme_font("res://fonts/ui.dat")

	var bg := ColorRect.new()
	bg.color = Color("0b0e12")
	bg.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(bg)

	var margin := MarginContainer.new()
	margin.set_anchors_preset(Control.PRESET_FULL_RECT)
	margin.add_theme_constant_override("margin_left", 18)
	margin.add_theme_constant_override("margin_right", 18)
	margin.add_theme_constant_override("margin_top", 22)
	margin.add_theme_constant_override("margin_bottom", 18)
	add_child(margin)

	var column := VBoxContainer.new()
	column.add_theme_constant_override("separation", 14)
	margin.add_child(column)

	# --- top: name / age / realm
	var top := VBoxContainer.new()
	top.add_theme_constant_override("separation", 4)
	column.add_child(top)

	var title := Label.new()
	title.text = Strings.t("app_title")
	title.add_theme_font_override("font", ui_font)
	title.add_theme_font_size_override("font_size", 13)
	title.add_theme_color_override("font_color", Color("8b93a1"))
	top.add_child(title)

	realm_label = Label.new()
	realm_label.add_theme_font_override("font", ui_font)
	realm_label.add_theme_font_size_override("font_size", 26)
	realm_label.add_theme_color_override("font_color", Color("e6c869"))
	top.add_child(realm_label)

	age_label = Label.new()
	age_label.add_theme_font_override("font", ui_font)
	age_label.add_theme_font_size_override("font_size", 15)
	age_label.add_theme_color_override("font_color", Color("b8bfcb"))
	top.add_child(age_label)

	# --- stat bars
	var bars := VBoxContainer.new()
	bars.add_theme_constant_override("separation", 8)
	column.add_child(bars)
	health_bar = _make_bar(bars, "Health", Color("e2493f"))
	qi_bar = _make_bar(bars, "Qi", Color("3f8ce2"))
	sanity_bar = _make_bar(bars, "Sanity", Color("9b5de5"))

	# --- middle: story
	var story_panel := PanelContainer.new()
	story_panel.size_flags_vertical = Control.SIZE_EXPAND_FILL
	story_panel.size_flags_stretch_ratio = 1.0
	story_panel.add_theme_stylebox_override("panel", _panel_style())
	column.add_child(story_panel)

	var story_margin := MarginContainer.new()
	story_margin.add_theme_constant_override("margin_left", 18)
	story_margin.add_theme_constant_override("margin_right", 18)
	story_margin.add_theme_constant_override("margin_top", 16)
	story_margin.add_theme_constant_override("margin_bottom", 16)
	story_panel.add_child(story_margin)

	story_label = RichTextLabel.new()
	story_label.bbcode_enabled = true
	story_label.scroll_active = true
	story_label.fit_content = false
	story_label.add_theme_font_override("normal_font", prose_font)
	story_label.add_theme_font_size_override("normal_font_size", 19)
	story_label.add_theme_color_override("default_color", Color("dedbd4"))
	story_label.add_theme_constant_override("line_separation", 7)
	story_margin.add_child(story_label)

	# --- choices
	choice_box = VBoxContainer.new()
	choice_box.add_theme_constant_override("separation", 9)
	column.add_child(choice_box)

	advance_button = _make_button(column, Strings.t("continue_label"), true)
	advance_button.pressed.connect(_on_advance)

	# --- death overlay
	death_panel = PanelContainer.new()
	death_panel.set_anchors_preset(Control.PRESET_FULL_RECT)
	death_panel.add_theme_stylebox_override("panel", _panel_style(Color("1a1013")))
	death_panel.visible = false
	add_child(death_panel)

	var death_center := CenterContainer.new()
	death_panel.add_child(death_center)
	var death_column := VBoxContainer.new()
	death_column.add_theme_constant_override("separation", 18)
	death_center.add_child(death_column)

	death_label = Label.new()
	death_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	death_label.custom_minimum_size = Vector2(320, 0)
	death_label.add_theme_font_override("font", prose_font)
	death_label.add_theme_font_size_override("font_size", 21)
	death_label.add_theme_color_override("font_color", Color("ff7264"))
	death_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	death_column.add_child(death_label)

	restart_button = Button.new()
	restart_button.text = Strings.t("new_life")
	restart_button.custom_minimum_size = Vector2(0, 58)
	restart_button.add_theme_font_override("font", ui_font)
	restart_button.add_theme_font_size_override("font_size", 18)
	restart_button.pressed.connect(_on_restart)
	death_column.add_child(restart_button)


func _make_bar(parent: VBoxContainer, title: String, colour: Color) -> ProgressBar:
	var row := VBoxContainer.new()
	row.add_theme_constant_override("separation", 3)
	parent.add_child(row)

	var head_row := HBoxContainer.new()
	row.add_child(head_row)

	var head := Label.new()
	head.text = title
	head.add_theme_font_size_override("font_size", 13)
	head.add_theme_color_override("font_color", colour.lightened(0.25))
	head.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	head_row.add_child(head)

	var value_label := Label.new()
	value_label.text = "0/0"
	value_label.add_theme_font_size_override("font_size", 13)
	value_label.add_theme_color_override("font_color", colour.lightened(0.45))
	value_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	head_row.add_child(value_label)
	bar_values.append(value_label)

	var bar := ProgressBar.new()
	bar.custom_minimum_size = Vector2(0, 8)
	bar.show_percentage = false
	bar.max_value = 100
	bar.value = 100
	var fill := StyleBoxFlat.new()
	fill.bg_color = colour
	fill.set_corner_radius_all(99)
	var back := StyleBoxFlat.new()
	back.bg_color = Color("1e2531")
	back.set_corner_radius_all(99)
	bar.add_theme_stylebox_override("fill", fill)
	bar.add_theme_stylebox_override("background", back)
	row.add_child(bar)
	return bar


func _make_button(parent: VBoxContainer, text: String, primary: bool) -> Button:
	var button := Button.new()
	button.text = text
	button.custom_minimum_size = Vector2(0, 56)
	button.add_theme_font_override("font", _theme_font("res://fonts/ui_bold.dat"))
	button.add_theme_font_size_override("font_size", 17)
	var normal := StyleBoxFlat.new()
	normal.bg_color = Color("1d2430") if not primary else Color("c9a227")
	normal.set_corner_radius_all(14)
	normal.content_margin_left = 16
	normal.content_margin_right = 16
	normal.content_margin_top = 12
	normal.content_margin_bottom = 12
	var hover := normal.duplicate()
	hover.bg_color = normal.bg_color.lightened(0.08)
	button.add_theme_stylebox_override("normal", normal)
	button.add_theme_stylebox_override("hover", hover)
	button.add_theme_stylebox_override("pressed", hover)
	if primary:
		button.add_theme_color_override("font_color", Color("1a1405"))
	parent.add_child(button)
	return button


func _panel_style(tint := Color("161b23")) -> StyleBoxFlat:
	var style := StyleBoxFlat.new()
	style.bg_color = tint
	style.set_corner_radius_all(16)
	style.border_color = Color("262e3b")
	style.set_border_width_all(1)
	return style


# --- game flow ------------------------------------------------------------

func _boot() -> void:
	var payload: Dictionary = rules.load_game(SAVE_PATH)
	if payload.is_empty():
		# A corrupt or missing save starts a new life instead of crashing.
		if FileAccess.file_exists(SAVE_PATH):
			_append_note(Strings.t("corrupt"))
		_start_new(false)
		return
	character = payload["player"]
	history = payload.get("history", [])
	world_year = int(payload.get("world", {}).get("year", 1))
	var meta: Dictionary = payload.get("meta", {})
	rules.rng = load("res://scripts/rng.gd").new(str(meta.get("seed", "")), int(meta.get("rng_counter", 0)))
	_append_note(Strings.t("load_ok"))
	_refresh()
	_next_step()


func _start_new(auto_start := true) -> void:
	rng_seed = "spike-%d" % Time.get_unix_time_from_system()
	character = rules.new_character("Wu Jing", "Sect Disciple", rng_seed)
	history = []
	world_year = 1
	_append_note(Strings.t("life_begins"))
	_append_story(Strings.t("opening") % [
		character["name"], int(character["age"]), rules.realm_label(character),
	])
	_refresh()
	if auto_start:
		_next_step()


func _next_step() -> void:
	if not bool(character.get("alive", true)):
		_show_death()
		return

	current_event = rules.pick_event(character)
	if current_event.is_empty():
		_show_choices([])
		return
	_append_story(str(current_event.get("text", "")))
	_show_choices(current_event["choices"])


func _show_choices(choices: Array) -> void:
	for child in choice_box.get_children():
		child.queue_free()
	if choices.is_empty():
		advance_button.text = Strings.t("continue_label")
		return
	for choice in choices:
		var button := _make_button(choice_box, str(choice["label"]), false)
		var key := str(choice["key"])
		button.pressed.connect(func(): _choose(key))
	advance_button.text = Strings.t("age") + " +1"


func _choose(key: String) -> void:
	if current_event.is_empty():
		return
	var lines: Array = rules.resolve_choice(character, current_event, key)
	for line in lines:
		_append_note(line.replace("[Sistem] ", ""))
	current_event = {}
	_save()
	_refresh()
	if not bool(character.get("alive", true)):
		_show_death()
		return
	_next_step()


func _on_advance() -> void:
	if not current_event.is_empty():
		return
	var lines: Array = rules.age_up(character)
	world_year += 1
	for line in lines:
		_append_note(line.replace("[Sistem] ", ""))
	_save()
	_refresh()
	if not bool(character.get("alive", true)):
		_show_death()
	else:
		_next_step()


func _on_restart() -> void:
	death_panel.visible = false
	if FileAccess.file_exists(SAVE_PATH):
		DirAccess.remove_absolute(ProjectSettings.globalize_path(SAVE_PATH))
	_start_new()


# --- presentation ---------------------------------------------------------

func _append_note(text: String) -> void:
	history.append(text)
	if history.size() > 40:
		history = history.slice(history.size() - 40)
	_render_history()


func _append_story(text: String) -> void:
	history.append("[Event] " + text)
	_render_history()


func _render_history() -> void:
	if story_label == null:
		return
	var parts: Array = []
	for line in history:
		var text := str(line)
		if text.begins_with("[Event] "):
			parts.append("[color=#dedbd4][font_size=21]%s[/font_size][/color]" % text.substr(8))
		else:
			parts.append("[color=#8b93a1]%s[/color]" % text)
	story_label.text = "\n\n".join(parts)
	await get_tree().process_frame
	story_label.scroll_to_line(max(0, story_label.get_line_count() - 1))


func _refresh() -> void:
	if character.is_empty():
		return
	var stats: Dictionary = character["stats"]
	realm_label.text = rules.realm_label(character)
	age_label.text = "%s %s  ·  %s %d" % [
		Strings.t("age"), str(character["age"]),
		Strings.t("lifespan"), rules.lifespan(character),
	]
	health_bar.value = float(stats["health"]) / max(1.0, float(stats["max_health"])) * 100.0
	qi_bar.value = float(stats["qi"]) / max(1.0, float(stats["max_qi"])) * 100.0
	sanity_bar.value = float(stats["sanity"])
	if bar_values.size() == 3:
		bar_values[0].text = "%d/%d" % [int(stats["health"]), int(stats["max_health"])]
		bar_values[1].text = "%d/%d" % [int(stats["qi"]), int(stats["max_qi"])]
		bar_values[2].text = "%d/100" % int(stats["sanity"])


func _show_death() -> void:
	var reason := str(character.get("death", "health"))
	if reason == "sanity":
		death_label.text = "%s\n\n%s" % [
			Strings.t("dead_sanity"),
			Strings.t("dead_sanity_body") % [character["name"], int(character["age"])],
		]
	else:
		death_label.text = "%s\n\n%s" % [
			Strings.t("dead_health"),
			Strings.t("dead_health_body") % [character["name"], int(character["age"])],
		]
	death_panel.visible = true


func _save() -> void:
	rules.save_game(rules.to_payload(character, history, world_year), SAVE_PATH)
