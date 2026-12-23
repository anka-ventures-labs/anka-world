extends RefCounted
# Moves the working parts of a gun model to match its action. The model names them `Bolt`,
# `Magazine` and `Trigger`, with their origins where they turn, muzzle to -Z. A part the model
# lacks is left out. Sheet: `lift` (degrees) and `draw` (m) of the bolt, `drop` (m) of the
# magazine, `pull` (degrees) of the trigger.

var sheet: Dictionary
var parts := {}
var rest := {}


func _init(model: Node, moves: Dictionary) -> void:
	sheet = moves
	for part in ["Bolt", "Magazine", "Trigger"]:
		var node := model.find_child(part, true, false) as Node3D
		if node:
			parts[part] = node
			rest[part] = node.transform


# Call each frame with the gun's `doing`, `phase()` and `feed.throw`. `held` keeps the trigger back.
func pose(doing: String, phase: float, throw := 0.4, held := false) -> void:
	var bolt := phase if doing == "bolt" else 0.0
	# Up, back until the case leaves, forward, down.
	var up := _step(bolt, 0.08, throw * 0.45) - _step(bolt, 0.78, 0.92)
	var back := _step(bolt, throw * 0.45, throw) - _step(bolt, throw + 0.08, 0.78)
	var out := 0.0
	if doing == "reload": out = _step(phase, 0.08, 0.36) - _step(phase, 0.6, 0.86)
	var pull := 1.0 - _step(bolt, 0.0, 0.12) if doing == "bolt" else 0.0
	if held: pull = 1.0
	_put("Bolt", Vector3(0, 0, sheet.get("draw", 0.1) * back), Vector3.BACK, sheet.get("lift", 60.0) * up)
	_put("Magazine", Vector3(0, -sheet.get("drop", 0.2) * out, 0), Vector3.RIGHT, 0.0)
	_put("Trigger", Vector3.ZERO, Vector3.RIGHT, -sheet.get("pull", 12.0) * pull)


# How far a part is from its place, for a hand that goes with it.
func shift(part: String) -> Vector3:
	return parts[part].position - rest[part].origin if parts.has(part) else Vector3.ZERO


func _put(part: String, step: Vector3, axis: Vector3, degrees: float) -> void:
	if parts.has(part):
		parts[part].transform = rest[part] * Transform3D(Basis(axis, deg_to_rad(degrees)), step)


func _step(x: float, from: float, to: float) -> float:
	return smoothstep(from, to, x)
