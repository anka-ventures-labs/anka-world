extends RefCounted
## Real frames for glazed openings.
##
## A run is a row of panes and leaves fixed to one backing band. This turns
## each run into the members a window wall is made of: jambs at its ends, a
## mullion over every joint, a head and a sloped sill, a meeting stile and
## pull on a sliding pane and a threshold under a door leaf. Members stand
## proud of the glass and reach back to the band, so the glass is set in.
## Sizes come from a style; a record only says where things are.
## See README.md for the record format.

const Kit := preload("kit.gd")

## Metres unless noted. A regional style overrides any of these.
const DEFAULTS := {
	"sight": 0.045,            # face width of a jamb
	"lap": 0.012,              # how far a member covers the glass edge
	"projection": 0.05,        # proud of the glass
	"head": 0.065,
	"sill": 0.05,
	"nosing": 0.03,            # the sill beyond the frame face
	"depth_limit": 0.16,       # never reach farther back than this
	"bridge": 0.45,            # widest joint one mullion covers
	"stile": 0.034,
	"stile_projection": 0.028,
	"slider_width": 1.9,       # panes at least this wide and tall slide
	"slider_height": 2.0,
	"slider_share": 0.62,      # share of those that show a meeting stile
	"pull": [0.022, 0.32, 0.04],
	"threshold": [0.035, 0.07],
	"anodise": 1.35,           # lift of the band's tint on bare metal
	"painted_above": 0.35,     # a band lighter than this is painted wood
	"range": 240.0,            # members are drawn to here
	"fine_range": 70.0,        # stiles and pulls to here
	"cell": 48.0,              # side of one drawn group
}


static func profile(style: Dictionary) -> Dictionary:
	return DEFAULTS.merged(style, true)


## Where a run stands: origin at its first element's foot on the glass
## face, +X along the wall to the viewer's right, +Z out of the wall.
static func frame_of(record: Dictionary) -> Transform3D:
	return Transform3D(Basis(Vector3.UP, record.yaw), Vector3(record.at[0], record.at[1], record.at[2]))


## The members' finish. A dark band is anodised metal, a light one paint.
static func finish_of(run: Dictionary, p: Dictionary) -> Color:
	var band := Color(run.finish[0], run.finish[1], run.finish[2])
	if band.get_luminance() > p.painted_above:
		return Color(band.r, band.g, band.b, 0.0)
	var lift: float = p.anodise
	return Color(band.r * lift + 0.012, band.g * lift + 0.012, band.b * lift + 0.011, 1.0)


static func _pick(seed: float, index: int) -> float:
	return fposmod(sin(seed * 91.7 + index * 12.9898) * 43758.5453, 1.0)


## Add one run's members. `coarse` takes what reads from the road, `fine`
## what only reads at arm's length. Returns how many panes it framed.
static func add_run(coarse: Kit, fine: Kit, run: Dictionary, p: Dictionary) -> int:
	var elements: Array = run.elements
	if elements.is_empty():
		return 0
	var frame := frame_of(run)
	var tint := finish_of(run, p)
	var back: float = -minf(run.proud, p.depth_limit)
	var front: float = p.projection
	if run.get("screened", false):
		# A screen hangs just in front. Stay behind it.
		front = minf(front, 0.012)
	var band: Array = run.band
	var count := elements.size()
	var framed := 0
	# How far each element's members come forward, and what joins it.
	var reach := PackedFloat32Array()
	var joined := PackedByteArray()
	reach.resize(count)
	joined.resize(count)
	for i in count:
		var e: Dictionary = elements[i]
		reach[i] = front if e.kind == "glass" else maxf(front, e.out + 0.012)
		joined[i] = 1 if i + 1 < count and elements[i + 1].u[0] - e.u[1] < p.bridge else 0
	var below := func(e: Dictionary) -> float: return e.v[0] - clampf(e.v[0] - band[2], 0.02, p.sill)
	var above := func(e: Dictionary) -> float: return e.v[1] + clampf(band[3] - e.v[1], 0.02, p.head)
	var i := 0
	while i < count:
		# A group shares one head and one sill: neighbours of one height.
		var last := i
		while joined[last] and elements[last + 1].kind == elements[i].kind \
				and absf(elements[last + 1].v[0] - elements[i].v[0]) < 0.006 \
				and absf(elements[last + 1].v[1] - elements[i].v[1]) < 0.006:
			last += 1
		var first: Dictionary = elements[i]
		var final: Dictionary = elements[last]
		var glass: bool = first.kind == "glass"
		var lap: float = p.lap if glass else 0.0
		var out: float = reach[i]
		# Ends: half a joint where a mullion follows, else a jamb.
		var left: float
		if i > 0 and joined[i - 1]:
			left = (elements[i - 1].u[1] + first.u[0]) * 0.5
		else:
			var room: float = first.u[0] - (band[0] if i == 0 else elements[i - 1].u[1])
			# Stop just short of the band's end so two faces never share a plane.
			left = first.u[0] - clampf(room - 0.004, 0.02, p.sight)
			coarse.block(frame, Vector3(left, below.call(first), back), Vector3(first.u[0] + lap, above.call(first), out), tint, Kit.LOW_Z)
		var right: float
		if joined[last]:
			right = (final.u[1] + elements[last + 1].u[0]) * 0.5
		else:
			var room: float = (band[1] if last == count - 1 else elements[last + 1].u[0]) - final.u[1]
			right = final.u[1] + clampf(room - 0.004, 0.02, p.sight)
			coarse.block(frame, Vector3(final.u[1] - lap, below.call(final), back), Vector3(right, above.call(final), out), tint, Kit.LOW_Z)
		# Head, then a sill that sheds water or a threshold under a leaf.
		coarse.block(frame, Vector3(left, first.v[1] - lap, back), Vector3(right, above.call(first), out), tint, Kit.LOW_Z | Kit.LOW_X | Kit.HIGH_X)
		if glass:
			coarse.block(frame, Vector3(left, below.call(first), back), Vector3(right, first.v[0] + lap, out + p.nosing), tint, Kit.LOW_Z, 0.012)
		else:
			coarse.block(frame, Vector3(left, first.v[0] - p.threshold[0], back), Vector3(right, first.v[0], first.out + p.threshold[1]), tint, Kit.LOW_Z)
		for k in range(i, last + 1):
			var e: Dictionary = elements[k]
			if joined[k]:
				var next: Dictionary = elements[k + 1]
				var next_lap: float = p.lap if next.kind == "glass" else 0.0
				var e_lap: float = p.lap if e.kind == "glass" else 0.0
				coarse.block(frame,
					Vector3(e.u[1] - e_lap, minf(below.call(e), below.call(next)), back),
					Vector3(next.u[0] + next_lap, maxf(above.call(e), above.call(next)), maxf(reach[k], reach[k + 1])),
					tint, Kit.LOW_Z)
			if e.kind != "glass":
				continue
			framed += 1
			var width: float = e.u[1] - e.u[0]
			if width < p.slider_width or e.v[1] - e.v[0] < p.slider_height:
				continue
			if _pick(run.seed, k) > p.slider_share:
				continue
			# Two leaves meet off centre, one pull beside the stile.
			var side := -1.0 if _pick(run.seed, k + 53) < 0.5 else 1.0
			var mid: float = e.u[0] + width * (0.5 + 0.04 * side)
			var half: float = p.stile * 0.5
			fine.block(frame, Vector3(mid - half, e.v[0] + lap, 0.0), Vector3(mid + half, e.v[1] - lap, minf(p.stile_projection, out - 0.008)), tint, Kit.LOW_Z | Kit.LOW_Y | Kit.HIGH_Y)
			var grip: float = mid + side * (half + p.pull[0] * 0.5 + 0.004)
			fine.block(frame,
				Vector3(grip - p.pull[0] * 0.5, e.v[0] + 0.92, 0.0),
				Vector3(grip + p.pull[0] * 0.5, e.v[0] + 0.92 + p.pull[1], minf(p.pull[2], out - 0.004)),
				Color(tint.r * 1.6 + 0.05, tint.g * 1.6 + 0.05, tint.b * 1.6 + 0.05, tint.a), Kit.LOW_Z)
		i = last + 1
	return framed


## Draw many runs. They are grouped on a square grid so each group stops
## being drawn at its own distance. Nothing here casts a shadow: a member
## five centimetres deep shades only glass, which shows none.
## The returned node carries "panes", "members" and "triangles" as metadata.
static func build(runs: Array, style: Dictionary, material: Material) -> Node3D:
	var p := profile(style)
	var groups := {}
	for run in runs:
		var key := Vector2i(floori(run.at[0] / p.cell), floori(run.at[2] / p.cell))
		if not groups.has(key):
			groups[key] = [Kit.new(), Kit.new(), 0]
		groups[key][2] += add_run(groups[key][0], groups[key][1], run, p)
	var out := Node3D.new()
	out.name = "Frames"
	var panes := 0
	var members := 0
	var triangles := 0
	for key in groups:
		panes += groups[key][2]
		for level in 2:
			var kit: Kit = groups[key][level]
			if kit.is_empty():
				continue
			var node := MeshInstance3D.new()
			node.name = "%s_%d_%d" % ["Fine" if level else "Members", key.x, key.y]
			node.mesh = kit.mesh()
			node.material_override = material
			node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			node.visibility_range_end = p.fine_range if level else p.range
			node.visibility_range_end_margin = 8.0 if level else 20.0
			node.visibility_range_fade_mode = GeometryInstance3D.VISIBILITY_RANGE_FADE_SELF
			out.add_child(node)
			members += kit.solids
			triangles += kit.triangles()
	out.set_meta("panes", panes)
	out.set_meta("members", members)
	out.set_meta("triangles", triangles)
	return out
