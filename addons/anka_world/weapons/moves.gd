extends RefCounted
# Moves the working parts of a gun model to match its action. The model names them `Bolt`,
# `Magazine`, `Trigger` and `Selector`, with their origins where they turn, muzzle to -Z. A part the model
# lacks is left out. Sheet: `lift` (degrees) and `draw` (m) of the bolt, `drop` (m) of the
# magazine, `rock` (degrees) its foot swings forward on the way out, `pull` (degrees) of the trigger,
# `select` (degrees) the selector's tip rises for each of the action's modes.
#
# Any other part, or one of these that moves otherwise, goes under `parts`, by name: a list of tracks that add up.
#   on    what it follows: "bolt", "reload", "trigger", "open" (the bolt stays back), "shots" (a step each shot)
#         "barrels" (turning barrels) or "empty" (a gun with `chambers` has nothing left in them: there by the end of `out`
#         in the last shot's stroke, and back by the end of `back` in the reload, like a crossbow's string.
#         With "hide" the part is not seen in between: the round that left)
#         or "mode" (a selector that turns about another axis than sideways: `at` has its share for each mode)
#   move  metres and `turn` degrees about x, y and z, at the far end. For "shots" and "barrels", per shot and per turn
#   out   from and to, as shares of the stroke, when it goes there, and `back` when it returns. Without `back` it stays
#         there until the stroke ends. A stroke that ends with the bolt held open stays out, unless "held" is false
# A folding blade goes by `flip`: {spring, hand, bounce}. A spring throws it out in so many seconds, faster and faster until it stops with a
# small bounce, and a hand folds it away in so many. `flip(true)`, then `tick(dt)` each frame before `pose`.
# For example {"Slide": [{"on": "bolt", "move": [0, 0, 0.045], "out": [0, 0.35], "back": [0.45, 1]}]}

var sheet: Dictionary
var parts := {}
var rest := {}
var mode := -1 # as in the action. -1 leaves the selector as the model has it
var open = false # the bolt is held back. For a folding blade the game may set a share, 0 to 1, that runs over time
var empty := false # nothing left in the chambers
var shots := 0
var turned := 0.0
var _was_open := false
var _flip := {} # what the blade is doing: from which share, which way, and for how long already


func _init(model: Node, moves: Dictionary) -> void:
	sheet = moves
	for part in ["Bolt", "Magazine", "Trigger", "Selector"] + sheet.get("parts", {}).keys():
		var node := model.find_child(part, true, false) as Node3D
		if node:
			parts[part] = node
			rest[part] = node.transform


# Everything from the gun itself, each frame. `held` keeps the trigger back.
func follow(gun: RefCounted, held := false) -> void:
	mode = gun.mode
	open = gun.open
	empty = gun.sheet.feed.get("chambers", false) and gun.magazine == 0
	shots = gun.shots
	turned = gun.turned
	pose(gun.doing, gun.phase(), gun.sheet.feed.get("throw", 0.4), held)


# The same by hand, with the gun's `doing`, `phase()` and `feed.throw`.
func pose(doing: String, phase: float, throw := 0.4, held := false) -> void:
	var bolt := phase if doing == "bolt" else 0.0
	# Up, back until the case leaves, forward, down.
	var up := _step(bolt, 0.08, throw * 0.45) - _step(bolt, 0.78, 0.92)
	var back := _step(bolt, throw * 0.45, throw) - _step(bolt, throw + 0.08, 0.78)
	if open and (doing != "bolt" or phase >= throw): back = 1.0
	if open and doing == "bolt" and phase < throw and _was_open: back = 1.0
	if doing != "bolt": _was_open = open
	var out := 0.0
	if doing == "reload": out = _step(phase, 0.08, 0.36) - _step(phase, 0.6, 0.86)
	var pull := 1.0 - _step(bolt, 0.0, 0.12) if doing == "bolt" else 0.0
	if held: pull = 1.0
	_put("Bolt", Vector3(0, 0, sheet.get("draw", 0.1) * back), Vector3.BACK, sheet.get("lift", 60.0) * up)
	# One that rocks lets go at the back first and falls after.
	var rock: float = sheet.get("rock", 0.0)
	var fall := out if rock == 0.0 else _step(out, 0.25, 1.0)
	_put("Magazine", Vector3(0, -sheet.get("drop", 0.2) * fall, 0), Vector3.RIGHT, rock * _step(out, 0.0, 0.4))
	if mode >= 0 and sheet.has("select"): _put("Selector", Vector3.ZERO, Vector3.RIGHT, sheet.select[mode])
	_put("Trigger", Vector3.ZERO, Vector3.RIGHT, -sheet.get("pull", 12.0) * pull)
	for part in sheet.get("parts", {}):
		if parts.has(part): _follow_tracks(part, doing, phase, throw, pull)


func _follow_tracks(part: String, doing: String, phase: float, throw: float, pull: float) -> void:
	var place := Transform3D.IDENTITY
	for track in sheet.parts[part]:
		var share := 0.0
		match track.on:
			"trigger": share = pull
			"open": share = float(open)
			"empty":
				# The round itself is gone from the shot until a new one is on its way in.
				if track.get("hide", false):
					parts[part].visible = not empty or (doing == "reload" and phase >= track.back[0])
				share = float(empty)
				if empty and doing == "bolt": share = _step(phase, track.out[0], track.out[1])
				if empty and doing == "reload": share = 1.0 - _step(phase, track.back[0], track.back[1])
			"mode": share = track.at[mode] if mode >= 0 else 0.0
			"barrels": share = fposmod(turned, 1.0)
			"shots": # turns while the action works, and is there when it is done
				share = shots - (1.0 - _step(phase, 0.0, track.get("out", [0.0, 0.6])[1]) if doing == "bolt" else 0.0)
			_:
				if doing == track.on: share = _step(phase, track.out[0], track.out[1])
				if doing == track.on and track.has("back"): share -= _step(phase, track.back[0], track.back[1])
				if track.on == "bolt" and open and track.get("held", true) and (doing != "bolt" or phase >= throw or _was_open): share = 1.0
		var by: Array = track.get("move", [0, 0, 0])
		var turn: Array = track.get("turn", [0, 0, 0])
		var angles := Vector3(turn[0], turn[1], turn[2]) * share * PI / 180.0
		place *= Transform3D(Basis.from_euler(angles), Vector3(by[0], by[1], by[2]) * share)
	parts[part].transform = rest[part] * place


# Throws a folding blade out, or folds it away. It may be turned round half way. Returns the seconds until it is home, for its sound.
func flip(out: bool) -> float:
	var plan: Dictionary = sheet.get("flip", {})
	var from := clampf(float(open), 0.0, 1.0)
	if not _flip.is_empty() and _flip.out == out: return maxf(_flip.time - _flip.clock, 0.0)
	# From rest a steady push needs the root of the way in time. A hand is as fast wherever it begins.
	var time: float = plan.get("spring", 0.1) * sqrt(from) if out else plan.get("hand", 0.5) * (1.0 - from)
	_flip = {"out": out, "from": from, "time": time, "clock": 0.0}
	return time


# Runs what `flip` began. The same at any frame rate.
func tick(dt: float) -> void:
	if _flip.is_empty(): return
	_flip.clock += dt
	var share: float = _flip.clock / maxf(_flip.time, 1e-6)
	if not _flip.out:
		open = lerpf(_flip.from, 1.0, smoothstep(0.0, 1.0, share))
		if share >= 1.0: _flip = {}
	elif share < 1.0: open = _flip.from * (1.0 - share * share)
	else:
		# Back off the stop a little, once, half as long as it took to come.
		var back := (share - 1.0) / 0.5
		open = sheet.get("flip", {}).get("bounce", 0.0) * _flip.from * 4.0 * back * (1.0 - back) if back < 1.0 else 0.0
		if back >= 1.0: _flip = {}


# How far a part is from its place, for a hand that goes with it.
func shift(part: String) -> Vector3:
	return parts[part].position - rest[part].origin if parts.has(part) else Vector3.ZERO


func _put(part: String, step: Vector3, axis: Vector3, degrees: float) -> void:
	if parts.has(part) and not sheet.get("parts", {}).has(part):
		parts[part].transform = rest[part] * Transform3D(Basis(axis, deg_to_rad(degrees)), step)


func _step(x: float, from: float, to: float) -> float:
	return smoothstep(from, to, x)
