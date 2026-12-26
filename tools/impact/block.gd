extends SceneTree
## Command line entry for the playable scene, recorder and regression checks.
func _initialize() -> void:
	root.add_child.call_deferred(preload("mercado.gd").new())
