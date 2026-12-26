extends SceneTree
## Whether what stands in a town stands on ground that feet know, and as high as that is there or a foot beside it: not in a house, in water, off the map or in the air. Trees, hedges and beds, lamps, bins, tubs and covers.
##
##   {"name": "stands", "args": ["--set", "res://data/ground/set.json", "--sunk", "ball:0.3"], "passed": "^STANDS OK"}        # in tests/checks.json
##
## It reads data/finish, which tools/finish writes, and any list of a place's own that `--set` names: {kind: [[x, y, z, ...], ...]}, or that under "set". `--sunk` says what is set into the
## ground on purpose, metres for a thing of size 1. `--leave KIND,KIND` leaves some out, and that is printed. `--town` and `--finish` name other folders.
## The tools reckon on squares of half a metre and feet on finer ones, so one in 2,000 may be wrong. It looks at the middle of each thing, not at how wide it is, and starts no game.

const Footing := preload("res://addons/anka_world/streets/footing.gd")
# On walls and in the air, with sizes of their own.
const HUNG := ["wires", "downpipe", "spout", "gutter", "meters", "step", "creeper", "climber", "spill", "porch"]

# A cover beside a kerb and a gate where the pavement ends may lie as high as either side.
const NEAR := [Vector2.ZERO, Vector2(0.3, 0), Vector2(-0.3, 0), Vector2(0, 0.3), Vector2(0, -0.3)]


func said(word: String, other: String) -> String:
	var args := OS.get_cmdline_user_args()
	var i := args.find(word)
	return args[i + 1] if i >= 0 and i + 1 < args.size() else other


func read(path: String) -> Variant: return JSON.parse_string(FileAccess.get_file_as_string(path)) if FileAccess.file_exists(path) else null


func _initialize() -> void:
	var folder := said("--town", "res://data/town")
	var finish := said("--finish", "res://data/finish")
	var plan = read(folder.path_join("town.json"))
	if plan == null:
		print("STANDS FAILED There is no town in ", folder)
		quit(1)
		return
	var feet := Footing.new()
	feet.open(plan, folder)
	var sunk := {}
	for one in said("--sunk", "").split(",", false): sunk[one.get_slice(":", 0)] = float(one.get_slice(":", 1))
	# Kind -> x, y, z and size, one after the other.
	var all := {}
	var book = read(finish.path_join("finish.json"))
	if book != null:
		var rows := FileAccess.get_file_as_bytes(finish.path_join("plants.bin")).to_float32_array()
		for kind in book.plants_at:
			var part: Array = book.plants_at[kind]
			for i in range(int(part[0]), int(part[0] + part[1])): put(all, kind, rows[i * 5], rows[i * 5 + 1], rows[i * 5 + 2], rows[i * 5 + 4])
	var lists := [read(finish.path_join("things.json"))]
	for path in said("--set", "").split(",", false):
		var own = read(path)
		if own == null:
			print("STANDS FAILED No list of things in ", path)
			quit(1)
			return
		lists.append(own.get("set", own))
	for list in lists:
		if list == null: continue
		for kind in list:
			if kind in HUNG: continue
			for row in list[kind]: put(all, kind, row[0], row[1], row[2], row[4] if row.size() > 4 else 1.0)
	# What grows in a tub stands higher than the ground.
	var tubs := {}
	for p: Vector4 in all.get("tub", []):
		var square := Vector2i(floori(p.x), floori(p.z))
		if not tubs.has(square): tubs[square] = []
		tubs[square].append(p)
	var left := said("--leave", "").split(",", false)
	var bad := 0
	var count := 0
	for kind in all:
		if kind in left:
			print("Left out: %d %s" % [all[kind].size(), kind])
			continue
		var got := [0, 0, 0, 0, 0]
		var high := 0
		var where := ""
		# Square by square: the town unpacks a few at a time.
		var list: Array = all[kind]
		list.sort_custom(func(a, b): return Vector2i(floori(a.x / feet.size), floori(a.z / feet.size)) < Vector2i(floori(b.x / feet.size), floori(b.z / feet.size)))
		for p: Vector4 in list:
			var what := feet.kind(p.x, p.z)
			got[what] += 1
			var off := what in [Footing.FLUSH, Footing.RAISED]
			for by: Vector2 in NEAR:
				var y := feet.floor_height_at(Vector3(p.x + by.x, p.y + 1.0, p.z + by.y))
				if not is_nan(y) and absf(y - p.y - p.w * sunk.get(kind, 0.0)) < 0.02: off = false
				if not off: break
			if off and in_a_tub(p, tubs): off = false
			high += int(off)
			if where == "" and (off or what not in [Footing.FLUSH, Footing.RAISED]): where = "%.1f, %.2f, %.1f" % [p.x, p.y, p.z]
		var wrong: int = got[Footing.NOTHING] + got[Footing.HOUSE] + got[Footing.WET] + high
		bad += wrong
		count += list.size()
		if wrong: print("%s: of %d %d stand off the map, %d in a house, %d in water, %d too high or low. The first at %s" % [kind, list.size(), got[Footing.NOTHING], got[Footing.HOUSE], got[Footing.WET], high, where])
	var ok := count > 0 and bad * 2000 <= count
	print("%s %d of %d things stand wrong" % ["STANDS OK" if ok else "STANDS FAILED", bad, count])
	quit(0 if ok else 1)


# The list of tubs is rounded to a millimetre and that of plants is not, so the same spot is not the same number, and may lie on either side of a square's edge.
func in_a_tub(p: Vector4, tubs: Dictionary) -> bool:
	for i in range(-1, 2):
		for j in range(-1, 2):
			for q: Vector4 in tubs.get(Vector2i(floori(p.x) + i, floori(p.z) + j), []):
				if Vector2(p.x - q.x, p.z - q.z).length() < 0.05 and p.y > q.y and p.y < q.y + 1.0: return true
	return false


func put(all: Dictionary, kind: String, x: float, y: float, z: float, size: float) -> void:
	if not all.has(kind): all[kind] = []
	all[kind].append(Vector4(x, y, z, size))
