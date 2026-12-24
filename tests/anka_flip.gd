extends SceneTree
# A folding blade thrown out by its spring and folded away by hand, for two unlike knives: a quick one with a bounce, and a slow one that
# says nothing of itself. Headless. Both are invented.
const Moves := preload("res://addons/anka_world/weapons/moves.gd")
const RATES := [1.0 / 24.0, 1.0 / 60.0, 1.0 / 144.0, 2.0] # the last one is a single long stall
const QUICK := {"flip": {"spring": 0.1, "hand": 0.4, "bounce": 0.04}, "parts": {"Blade": [{"on": "open", "turn": [-180, 0, 0]}]}}
const PLAIN := {"parts": {"Blade": [{"on": "open", "turn": [0, 90, 0]}]}}
var failed := false


func check(ok: bool, label: String) -> void:
	if ok: return
	failed = true
	push_error(label)


func near(a: float, b: float, by: float, label: String) -> void:
	check(absf(a - b) <= by, "%s: %.5f, not %.5f" % [label, a, b])


func knife(sheet: Dictionary, model: Node3D) -> RefCounted:
	var moves := Moves.new(model, sheet)
	moves.open = 1.0
	return moves


func run(moves: RefCounted, seconds: float, dt: float) -> float:
	while seconds > 1e-9:
		moves.tick(minf(dt, seconds))
		seconds -= dt
	return float(moves.open)


func _initialize() -> void:
	var model := Node3D.new()
	var blade := Node3D.new()
	blade.name = "Blade"
	model.add_child(blade)
	for sheet in [QUICK, PLAIN]:
		var plan: Dictionary = sheet.get("flip", {})
		var hand: float = plan.get("hand", 0.5)
		for dt: float in RATES:
			var label := "at %.0f a second" % (1.0 / dt)
			var it := knife(sheet, model)
			it.tick(1.0)
			check(it.open == 1.0, "nothing moves by itself")
			near(it.flip(true), 0.1, 1e-6, "how long the spring takes")
			near(run(it, 0.05, dt), 0.75, 1e-5, label + ": half the time, a quarter of the way: it gets faster")
			near(it.flip(true), 0.05, 1e-6, "a second press changes nothing")
			near(run(it, 0.075, dt), plan.get("bounce", 0.0), 1e-5, label + ": the bounce")
			near(run(it, 1.0, dt), 0.0, 0.0, label + ": home")
			it.pose("", 0.0)
			check(blade.transform.is_equal_approx(Transform3D.IDENTITY), "the model lies as it was made")
			near(it.flip(false), hand, 1e-6, "how long the hand takes")
			near(run(it, hand / 2.0, dt), 0.5, 1e-5, label + ": half folded")
			# Pressed again half way: from there, and not from the beginning.
			near(it.flip(true), 0.1 * sqrt(0.5), 1e-5, "half the way for the spring")
			near(it.open, 0.5, 1e-5, "without a jump")
			near(run(it, 0.02, dt), 0.5 * (1.0 - 0.04 / 0.5), 1e-5, label + ": out again")
			var left: float = it.open
			near(it.flip(false), hand * (1.0 - left), 1e-5, "and back")
			near(run(it, 0.0001, dt), left, 1e-3, label + ": without a jump")
			near(run(it, 3.0, dt), 1.0, 0.0, label + ": folded away")
	var it := knife(QUICK, model)
	it.pose("", 0.0)
	near(blade.basis.z.dot(Vector3.FORWARD), 1.0, 1e-6, "folded, the blade points back")
	it.flip(true)
	run(it, 1.0, 0.01)
	it.open = 1.0 # a game that sets it by itself still can
	it.tick(0.1)
	check(it.open == 1.0, "what is over is over")
	it.open = false
	it.pose("", 0.0)
	check(blade.transform.is_equal_approx(Transform3D.IDENTITY), "set by hand")
	model.free()
	if not failed: print("ANKA FLIP OK")
	quit(int(failed))
