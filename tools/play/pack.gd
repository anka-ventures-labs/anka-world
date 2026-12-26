extends SceneTree
## Packs the pictures of a place for graphics cards, once, before it is played or exported: a quarter of their memory, and a quicker start.
##
##   godot --headless --path game --script /WHERE/atum/tools/play/pack.gd
##
## It starts the game without a screen, packs whatever that asks for, and writes data/pictures (see addons/anka_world/pictures.gd). Some four seconds for each million pixels the
## first time, and only what is new after that. Needs the Godot editor's program, not an exported game. Run it again when scans, plants, people, goods or cars change: packed.py tells.

const Fleet := preload("res://addons/anka_world/streets/fleet.gd")
const Pictures := preload("res://addons/anka_world/pictures.gd")


func _initialize() -> void: run.call_deferred()


func run() -> void:
	Pictures.packing = true
	var begun := Time.get_ticks_msec()
	var game = load("res://main.tscn").instantiate()
	root.add_child(game)
	game.set_process(false)
	await process_frame
	# Vehicles read theirs when somebody comes near.
	for node in game.find_children("*", "Node3D", true, false):
		if node is Fleet: node.prepare()
	var stay := Pictures.tidy()
	var bytes := 0
	for name in DirAccess.get_files_at(Pictures.folder) if stay else PackedStringArray(): bytes += FileAccess.open(Pictures.folder.path_join(name), FileAccess.READ).get_length()
	print("PACKED %d pictures, %.0f MB in %s, %.0f s" % [stay, bytes / 1048576.0, Pictures.folder, (Time.get_ticks_msec() - begun) / 1000.0])
	quit()
