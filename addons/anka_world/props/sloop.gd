extends RefCounted
## A cruising sloop from its published dimensions.
##
## The hull is faired through stations set by length, beam, freeboard and
## draft, and the rig stands on the sail plan's I, J, P and E, the four
## numbers every sailboat data sheet gives. The bow points to −Z, the origin
## is the waterline amidships and y = 0 is the water.

const Shapes := preload("shapes.gd")
const DEFAULT := {
	# Catalina 30, one of the most common cruisers on the US west coast.
	"length": 9.12, "waterline": 7.62, "beam": 3.30, "freeboard": 1.02, "body": 0.45,
	# Foretriangle height and base, mainsail hoist and foot.
	"i": 12.50, "j": 3.51, "p": 10.67, "e": 3.51,
	"hull": "f2efe6", "stripe": "1f3d63", "bottom": "2a2f38", "deck": "e6e0d0",
	"cloth": "f6f3ea", "cover": "23477a", "spar": "c9ccce", "glass": "14181c",
	# "sailing" or "moored", with the main stowed under its cover.
	"rig": "sailing",
	# Which side the sails fill to, and how far the boom is let out.
	"tack": 1.0, "sheet": 14.0,
}


static func profile(style: Dictionary) -> Dictionary:
	return DEFAULT.merged(style, true)


static func _sheer(t: float, p: Dictionary) -> float:
	# Lowest a little aft of the middle, higher at the bow.
	return p.freeboard * (1.0 + 0.34 * pow(1.0 - t, 2.2) + 0.05 * pow(t, 4.0) - 0.06 * sin(PI * t))


static func _half(t: float, p: Dictionary) -> float:
	var fore := pow(sin(minf(t / 0.58, 1.0) * PI * 0.5), 0.78)
	var aft := 1.0 - 0.36 * pow(maxf(0.0, (t - 0.58) / 0.42), 1.9)
	return p.beam * 0.5 * fore * aft


static func _keel(t: float, p: Dictionary) -> float:
	# Stem to waterline, canoe body, then the counter rising to the transom.
	var over: float = (p.length - p.waterline) / p.length
	var fore := over * 0.62
	var aft := 1.0 - over * 0.38
	if t < fore:
		return lerpf(_sheer(0.0, p), 0.0, pow(t / fore, 0.86))
	if t > aft:
		return lerpf(0.0, 0.34 * p.freeboard, (t - aft) / (1.0 - aft))
	return -p.body * pow(sin(PI * (t - fore) / (aft - fore)), 0.8)


static func _z(t: float, p: Dictionary) -> float:
	return (t - 0.5) * p.length


## A point on the hull: t from stem to transom, `rise` the share of the
## height from keel to deck.
static func hull_point(t: float, rise: float, side: float, p: Dictionary) -> Vector3:
	var a := acos(1.0 - pow(clampf(rise, 0.0, 1.0), 1.087))
	# Slack forward, firm bilges amidships and aft.
	var full := lerpf(1.25, 0.62, smoothstep(0.05, 0.55, t))
	return Vector3(side * _half(t, p) * pow(sin(a), full), lerpf(_keel(t, p), _sheer(t, p), rise), _z(t, p))


## Surface 0 is paint and metal with its roughness in alpha, surface 1 cloth.
static func build(style: Dictionary, paint: Material = null, cloth: Material = null) -> ArrayMesh:
	var p := profile(style)
	var body := Shapes.new()
	var sails := Shapes.new()
	_hull(body, p)
	_deck(body, p)
	_rig(body, sails, p)
	var mesh := ArrayMesh.new()
	body.add_to(mesh, paint)
	sails.add_to(mesh, cloth)
	return mesh


static func _tone(hex: String, roughness: float) -> Color:
	var c := Color(hex)
	c.a = roughness
	return c


static func _hull(body: Shapes, p: Dictionary) -> void:
	var top := _tone(p.hull, 0.22)
	var band := _tone(p.stripe, 0.25)
	var low := _tone(p.bottom, 0.85)
	# Bands of paint, from the bottom up, each with its own edge rows.
	for side in [-1.0, 1.0]:
		var bands := [[low, 7], [band, 1], [top, 8], [band, 1], [top, 1]]
		for b in bands.size():
			var rows := []
			for j in 33:
				var t := j / 32.0
				var keel := _keel(t, p)
				var sheer := _sheer(t, p)
				var marks := [keel, 0.06, 0.15, sheer - 0.17, sheer - 0.12, sheer]
				var row := PackedVector3Array()
				for i in bands[b][1] + 1:
					var y := lerpf(maxf(marks[b], keel), maxf(marks[b + 1], keel), float(i) / bands[b][1])
					row.append(hull_point(t, (y - keel) / maxf(sheer - keel, 1e-4), side, p))
				rows.append(row)
			body.skin(rows, bands[b][0], false, [], side)
	# Transom.
	var stern := []
	for i in 13:
		var a := hull_point(1.0, i / 12.0, -1.0, p)
		var row := PackedVector3Array()
		for k in 7:
			var q := a.lerp(Vector3(-a.x, a.y, a.z), k / 6.0)
			q.z += 0.05 * cos((k / 6.0 - 0.5) * PI)
			row.append(q)
		stern.append(row)
	body.skin(stern, top)


static func _deck(body: Shapes, p: Dictionary) -> void:
	var tone := _tone(p.deck, 0.7)
	var white := _tone(p.hull, 0.4)
	var rows := []
	for j in 25:
		var t := j / 24.0
		var row := PackedVector3Array()
		for k in 9:
			var x := k / 4.0 - 1.0
			row.append(Vector3(x * _half(t, p), _sheer(t, p) + 0.05 * (1.0 - x * x), _z(t, p)))
		rows.append(row)
	body.skin(rows, tone)
	# Coachroof with a sloped front, dark ports along each side.
	var from := 0.31
	var to := 0.70
	var roof := []
	for j in 13:
		var s := j / 12.0
		var t := lerpf(from, to, s)
		var lift: float = 0.44 * smoothstep(0.0, 0.2, s) * (1.0 - 0.16 * s)
		var wide: float = _half(t, p) * 0.64
		var base := _sheer(t, p) + 0.03
		var row := PackedVector3Array()
		for q in [[-1.0, 0.0], [-0.97, 0.5], [-0.93, 0.86], [-0.84, 1.0], [-0.45, 1.09], [0.0, 1.12], [0.45, 1.09], [0.84, 1.0], [0.93, 0.86], [0.97, 0.5], [1.0, 0.0]]:
			row.append(Vector3(q[0] * wide, base + q[1] * lift, _z(t, p)))
		roof.append(row)
	body.skin(roof, white)
	var closing := []
	for k in 2:
		var row := PackedVector3Array()
		for q in roof[-1]:
			row.append(q if k else Vector3(q.x, _sheer(to, p), q.z))
		closing.append(row)
	body.skin(closing, white, false, [], -1.0)
	var pane := _tone(p.glass, 0.08)
	for side in [-1.0, 1.0]:
		for port in [[0.41, 0.09], [0.53, 0.09], [0.635, 0.055]]:
			var t: float = port[0]
			var wide: float = _half(t, p) * 0.64 * 0.975
			body.bar(Transform3D(Basis(Vector3.UP, PI * 0.5).rotated(Vector3.BACK, side * 0.12), Vector3(side * wide, _sheer(t, p) + 0.25, _z(t, p))), Vector3(port[1] * p.length, 0.13, 0.035), pane, 0.015)
	# Cockpit coamings, companionway and a wheel on its pedestal.
	for side in [-1.0, 1.0]:
		var path := PackedVector3Array()
		for t in [0.70, 0.78, 0.86, 0.95]:
			path.append(Vector3(side * _half(t, p) * 0.6, _sheer(t, p) + 0.14, _z(t, p)))
		body.tube(path, PackedFloat32Array([0.11]), 8, white)
	body.bar(Transform3D(Basis.IDENTITY, Vector3(0, _sheer(0.83, p) + 0.045, _z(0.83, p))), Vector3(_half(0.83, p), 0.03, 0.22 * p.length), _tone(p.bottom, 0.8), 0.01)
	body.bar(Transform3D(Basis.IDENTITY, Vector3(0, _sheer(0.7, p) + 0.2, _z(0.702, p))), Vector3(0.6, 0.36, 0.03), pane, 0.01)
	var hub := Vector3(0, _sheer(0.88, p) + 0.62, _z(0.88, p))
	body.tube(PackedVector3Array([hub - Vector3(0, 0.6, 0), hub]), PackedFloat32Array([0.05]), 8, white)
	var steer := PackedVector3Array()
	for k in 19:
		steer.append(hub + Vector3(cos(TAU * k / 18.0), sin(TAU * k / 18.0), 0) * 0.42)
	body.tube(steer, PackedFloat32Array([0.014]), 6, _tone(p.spar, 0.25))
	# Pulpit, pushpit and lifelines on stanchions.
	var steel := _tone(p.spar, 0.25)
	for side in [-1.0, 1.0]:
		var line := PackedVector3Array()
		for k in 13:
			var t := lerpf(0.02, 0.985, k / 12.0)
			var foot := Vector3(side * maxf(0.06, _half(t, p) * 0.96), _sheer(t, p), _z(t, p))
			line.append(foot + Vector3(0, 0.62, 0))
			if k % 2 == 0:
				body.tube(PackedVector3Array([foot, foot + Vector3(0, 0.62, 0)]), PackedFloat32Array([0.013]), 5, steel)
		body.tube(line, PackedFloat32Array([0.007]), 4, steel)


static func _rig(body: Shapes, sails: Shapes, p: Dictionary) -> void:
	var spar := _tone(p.spar, 0.35)
	var stem := Vector3(0, _sheer(0.0, p) + 0.04, _z(0.012, p))
	var mast_z: float = stem.z + p.j
	var step := Vector3(0, _sheer(0.4, p) + 0.4, mast_z)
	var goose := step + Vector3(0, 0.55, 0.12)
	var head: float = goose.y + p.p + 0.25
	var masthead := Vector3(0, head, mast_z)
	body.tube(PackedVector3Array([step, step.lerp(masthead, 0.8), masthead]), PackedFloat32Array([0.075, 0.07, 0.05]), 10, spar)
	var hounds := Vector3(0, minf(head, stem.y + p.i), mast_z)
	var wire := PackedFloat32Array([0.006])
	var stern := Vector3(0, _sheer(1.0, p), _z(0.995, p))
	body.tube(PackedVector3Array([stern, masthead]), wire, 4, spar)
	var chain := _half(0.44, p) * 0.94
	for side in [-1.0, 1.0]:
		var foot := Vector3(side * chain, _sheer(0.44, p), mast_z + 0.12)
		var tip := Vector3(side * chain * 0.82, lerpf(step.y, head, 0.5), mast_z + 0.05)
		body.tube(PackedVector3Array([foot, tip, masthead]), wire, 4, spar)
		body.tube(PackedVector3Array([foot, Vector3(0, tip.y - 0.1, mast_z)]), wire, 4, spar)
		body.tube(PackedVector3Array([Vector3(0, tip.y, mast_z), tip]), PackedFloat32Array([0.03, 0.018]), 6, spar)
	var swing: float = deg_to_rad(p.sheet) * p.tack if p.rig == "sailing" else 0.0
	var aft := Vector3(sin(swing), 0.02, cos(swing))
	var clew: Vector3 = goose + aft * p.e
	body.tube(PackedVector3Array([goose, goose + aft * (p.e + 0.18)]), PackedFloat32Array([0.055]), 8, spar)
	if p.rig != "sailing":
		# Main flaked on the boom under its cover, jib rolled on the stay.
		var cover := _tone(p.cover, 0.9)
		var stow := PackedVector3Array()
		for k in 9:
			var s := k / 8.0
			stow.append(goose + aft * (p.e * s) + Vector3(0, 0.17 - 0.06 * s + 0.008 * sin(s * 21.0), 0))
		body.tube(stow, PackedFloat32Array([0.17, 0.175, 0.17, 0.16, 0.15, 0.14, 0.125, 0.11, 0.08]), 10, cover)
		body.tube(PackedVector3Array([stem + Vector3(0, 0.35, 0.09), stem.lerp(hounds, 0.5), stem.lerp(hounds, 0.95)]), PackedFloat32Array([0.075, 0.06, 0.03]), 8, cover)
		body.tube(PackedVector3Array([stem, hounds]), wire, 4, spar)
		return
	var lee := Vector3(p.tack, 0, 0)
	# Cambered cloth with the draft forward and some twist aloft.
	var main := []
	var tints := []
	var fabric := Color(p.cloth)
	var seam := fabric.darkened(0.07)
	for j in 29:
		var v := j / 28.0
		var luff := goose.lerp(Vector3(0, goose.y + p.p, mast_z + 0.09), v)
		# Roach outside the straight line from clew to head.
		var chord: float = p.e * ((1.0 - v) + 0.17 * sin(PI * pow(v, 0.85)))
		var twist: float = swing + deg_to_rad(9.0) * p.tack * v
		var out := Vector3(sin(twist), 0, cos(twist))
		var row := PackedVector3Array()
		var tone := PackedColorArray()
		for i in 13:
			var u := i / 12.0
			var camber: float = 0.11 * chord * 6.75 * u * (1.0 - u) * (1.0 - u) * smoothstep(0.0, 0.12, v + 0.03)
			row.append(luff + out * chord * u + lee * camber)
			tone.append(seam if j % 4 == 0 else fabric)
		main.append(row)
		tints.append(tone)
	sails.skin(main, fabric, false, tints)
	var jib := []
	tints = []
	var tack := stem + Vector3(0, 0.25, 0.1)
	var jib_clew := Vector3(p.tack * _half(0.5, p) * 0.72, step.y + 0.25, mast_z + p.j * 0.12)
	for j in 25:
		var v := j / 24.0
		var luff := tack.lerp(hounds, v * 0.97)
		var leech := jib_clew.lerp(luff if j == 24 else tack.lerp(hounds, 0.97), v)
		var row := PackedVector3Array()
		var tone := PackedColorArray()
		for i in 11:
			var u := i / 10.0
			var at := luff.lerp(leech, u)
			row.append(at + lee * 0.12 * luff.distance_to(leech) * 6.75 * u * (1.0 - u) * (1.0 - u))
			tone.append(seam if j % 4 == 0 else fabric)
		jib.append(row)
		tints.append(tone)
	sails.skin(jib, fabric, false, tints)
