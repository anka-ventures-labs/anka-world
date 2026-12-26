extends RefCounted
## One per crash lab run. Call in the physics loop, once after the vehicle step.
##   var debris := preload("debris_budget.gd").new()
##   if shop: debris.tick(dt, shop.panes, player.global_position, camera.global_position, detail)
## Returns the number retired this tick. These are local soft limits. Sleeping
## splinters near either observer, moving shards and large pieces take priority
## over the cap. Does not change the shared Chunk.most safety limit.
const Pane := preload("res://addons/anka_world/breaking/pane.gd")
const PERIOD := .25
const BATCH := 4
const FULL := 32
const REDUCED := 10
const KEEP := 20. # metres, beyond the shop's immediate action and replay
const KEEP_REDUCED := 7.
const MAX_MASS := 1.8 # kg, about .12 m² of 6 mm window glass
const MAX_SPAN := .80 # m, also preserve long thin shards
var retired := 0
var _elapsed := 0.

func tick(dt: float, panes: Array, player: Vector3, eye: Vector3, detail: bool) -> int:
	_elapsed += dt
	if _elapsed < PERIOD: return 0
	_elapsed = fmod(_elapsed, PERIOD)
	var keep := KEEP if detail else KEEP_REDUCED
	var limit := FULL if detail else REDUCED
	var total := 0
	var candidates := []
	for pane in panes:
		if not is_instance_valid(pane) or not pane is Pane or not pane.shattered: continue
		if pane.is_queued_for_deletion() or not pane.is_inside_tree(): continue
		for body in pane.chunks:
			if not is_instance_valid(body) or body.is_queued_for_deletion(): continue
			if not body._counts or body.held or body.freeze: continue
			total += 1
			if not body.sleeping or body.mass > MAX_MASS or body.bits.size() != 1: continue
			# A new kick may have been submitted before Jolt wakes the body.
			if body.linear_velocity.length_squared()>.01 or body.angular_velocity.length_squared()>.04: continue
			if pane._is_busy(body) or pane._blows.has(body): continue
			var bit = pane.bits[body.bits[0]]
			if not bit.loose or bit.fixed or bit.box.size.length() > MAX_SPAN: continue
			# Chunk origins can be metres from the shard. Protect the nearest
			# point of its oriented bounds, even after translation and rotation.
			var distance := minf(player.distance_squared_to(body.nearest(player)),
					eye.distance_squared_to(body.nearest(eye)))
			if distance > keep * keep: candidates.append([distance,body])
	if total <= limit or candidates.is_empty(): return 0
	candidates.sort_custom(func(a,b): return a[0] > b[0])
	var removed := 0
	for pair in candidates:
		if removed >= mini(BATCH,total-limit): break
		var body = pair[1]
		# leave() wakes neighbours. Do not take support out from under
		# newly moving bodies, and let the shared code update both lists.
		if not body.sleeping or body.is_queued_for_deletion(): continue
		body.leave()
		removed += 1
	retired += removed
	return removed
