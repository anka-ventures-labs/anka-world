extends SceneTree
# 160 people walk in a town with grounds for 7.5 minutes: is the edge shut, are the gates free, who goes through a wall, how many through gates, who stands in a thing. In a place whose finish has grounds. No words.
const Town := preload("res://addons/anka_world/streets/town.gd")
const Grounds := preload("res://addons/anka_world/roadside/grounds.gd")
const Strollers := preload("res://addons/anka_world/streets/strollers.gd")
func _initialize():
	var town := Town.new()
	root.add_child(town)
	town.open("res://data/town") if town.has_method("open") else null
	var f = town.footing
	var g := Grounds.new()
	print("grounds ", g.open("res://data/finish"))
	var looks = JSON.parse_string(FileAccess.get_file_as_string("res://data/finish/finish.json")).how.grounds.looks
	g.furnish(f, looks)
	var holes := 0
	var tried := 0
	for w in g.book.walls:
		var a := Vector2(w[0], w[1]); var b := Vector2(w[2], w[3])
		var n := maxi(1, int(a.distance_to(b)))
		var d := (b - a).normalized(); var o := Vector2(-d.y, d.x) * 0.8
		for k in n:
			var p := a.lerp(b, (k + 0.5) / n)
			tried += 1
			if f.hit(Vector3(p.x - o.x, 0, p.y - o.y), Vector3(p.x + o.x, 0, p.y + o.y), 0.2) < 0: holes += 1
	print("edge asked at ", tried, ", open at ", holes)
	for row in g.book.gates:
		var t := Transform3D(Basis(Vector3.UP, row.turn), Vector3(row.at[0], row.at[1], row.at[2]))
		var free := 0
		for x in 20: if f.opens(t * Vector3((x / 19.0 - 0.5) * row.wide, 0, 2.0), t * Vector3((x / 19.0 - 0.5) * row.wide, 0, -2.0), 0.25, 0.2): free += 1
		print("gate ", row.at, " free over ", free * 5, " %")
	var s := Strollers.new()
	s.count = 160
	s.near = 5.0
	s.far = 190.0
	s.setup(JSON.parse_string(FileAccess.get_file_as_string("res://data/finish/paths.json")), f, 3)
	s.blocked = func(p): return f.taken(p, 0.25)
	var eye := Vector3(20, 1.6, 20)
	s.fill(eye)
	var through := 0
	var broke := 0
	var inside := 0
	var in_gate := 0
	var boxes: Dictionary = f.blocks
	var before := {}
	for i in 9000:
		s.step(0.05, eye)
		for one in s.people:
			var now := Vector2(one.body.x, one.body.z)
			if before.has(one.id) and before[one.id].distance_to(now) < 1.5:
				var was: Vector2 = before[one.id]
				for w in g.book.walls: if Geometry2D.segment_intersects_segment(was, now, Vector2(w[0], w[1]), Vector2(w[2], w[3])) != null:
					broke += 1
					print("wall ", w, " from ", was, " to ", now, " line ", one.line, " s ", one.s, " side ", one.side, " kind ", s.lines[one.line].kind)
				for row in g.book.gates:
					var t := Transform3D(Basis(Vector3.UP, row.turn), Vector3(row.at[0], 0, row.at[2])).affine_inverse()
					var p := t * Vector3(was.x, 0, was.y); var q := t * Vector3(now.x, 0, now.y)
					if absf(p.x) < row.wide * 0.5 and p.z * q.z < 0.0: through += 1
			before[one.id] = now
			if i % 20 == 0:
				inside += 1
				if f.taken(one.body, 0.0): in_gate += 1
	print("people ", s.people.size(), " in 7.5 minutes: through gates ", through, ", through walls ", broke, "; ", in_gate, " of ", inside, " looks stand in a thing")
	quit()
