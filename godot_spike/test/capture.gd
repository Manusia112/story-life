## Renders real frames to PNG so UI claims can be checked by looking, not by trusting.
extends SceneTree

func _init() -> void:
	call_deferred("_run")

func _run() -> void:
	var scene = load("res://scenes/main.tscn").instantiate()
	root.add_child(scene)
	for i in 30:
		await process_frame
	await RenderingServer.frame_post_draw
	var img := root.get_texture().get_image()
	img.save_png("/tmp/spike_frame_initial.png")
	print("CAPTURED initial ", img.get_size())
	# age up a few times to force an event and choices
	for i in 4:
		if scene.has_method("_on_advance"):
			scene.call("_on_advance")
		for j in 12:
			await process_frame
	await RenderingServer.frame_post_draw
	var img2 := root.get_texture().get_image()
	img2.save_png("/tmp/spike_frame_event.png")
	print("CAPTURED event ", img2.get_size())
	quit(0)
