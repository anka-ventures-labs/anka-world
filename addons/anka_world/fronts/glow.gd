extends Node3D
## What lit rooms throw on the street: a lamp for every bright pane near the ground and the eye, as strong and in the colour of what the pane shows. It falls on
## the pavement, on cars, people and hedges alike.
##
##   var glow := Glow.new()
##   add_child(glow)
##   glow.setup(fronts)
##   glow.follow(camera.position)      # each frame, after fronts.light()
##
## Which rooms are lit is asked of the same dice as in front.gdshaderinc, so a dark window throws nothing, but for one in some hundred: see dice(). The lamps cast no shadow and stand a step inside the
## room. One is a cosine lobe with the flux of the pane, as in architecture/window_light.gd: right from about a window's width on.
const Cells := preload("cells.gd")
const FIELDS := 20
# As in front.gdshaderinc.
const LAMPS := [Vector3(1.0, 0.72, 0.42), Vector3(1.0, 0.86, 0.68), Vector3(0.86, 0.95, 1.0)]

## Metres from the eye within which windows have lamps, how far one is counted to, how high over the lowest door or window around a cell may begin, and the least square metres.
var near := 55.0
var reach := 8.0
var high := 2.6
var least := 1.0
## 1 is as much as the panes show.
var strength := 1.0
var burning := 0

var _fronts
var _shown := {}
var _lit := Vector2(-1.0, -1.0)   # the share of rooms and the strength of lamps that ours were set for
var _looked := Vector3.INF


func setup(fronts) -> void: _fronts = fronts


## Follows the eye, and the share of rooms with a light on that fronts.light() was told last. A section each frame gets its lamps, or `all` at once after a cut.
func follow(at: Vector3, all := false) -> void:
	if _fronts == null or _fronts.index.is_empty(): return
	var lit := Vector2(_told("anka_front_lit", 0.0), _told("anka_front_lamp", 0.55))
	if lit.x <= 0.0 and burning == 0 and _shown.is_empty(): return
	if all or at.distance_to(_looked) > 4.0:
		_looked = at
		for id in _shown.keys():
			if _fronts._away(_shown[id].row, at) > near * 1.25:
				_shown[id].node.queue_free()
				_shown.erase(id)
				_lit.x = -1.0
		for row in _fronts.index.sections:
			if _shown.has(row.id) or row.strips[1] == 0 or _fronts._away(row, at) > near: continue
			var node := Node3D.new()
			add_child(node)
			var lamps := []
			for pane in panes(row): lamps.append([pane, _lamp(node, pane)])
			_shown[row.id] = {"row": row, "node": node, "lamps": lamps}
			_lit.x = -1.0
			if not all:
				_looked = Vector3.INF
				break
	# Dusk goes on for minutes, and nobody sees a hundredth of it.
	if absf(lit.x - _lit.x) < 0.01 and absf(lit.y - _lit.y) < 0.01 and (lit.x > 0.0) == (_lit.x > 0.0): return
	_lit = lit
	burning = 0
	for one in _shown.values():
		for lamp in one.lamps:
			lamp[1].visible = lit.y > 0.0 and lamp[0].dice < lit.x * lamp[0].share
			if lamp[1].visible: _burn(lamp[1], lamp[0])
			burning += int(lamp[1].visible)


func _told(key: String, usual: Variant) -> Variant:
	var said = _fronts.materials()[0].get_shader_parameter(key)
	return usual if said == null else said


func _lamp(node: Node3D, pane: Dictionary) -> SpotLight3D:
	var lamp := SpotLight3D.new()
	lamp.spot_angle = 89.0
	lamp.spot_angle_attenuation = 1.0
	lamp.spot_attenuation = 2.0
	lamp.spot_range = reach
	lamp.light_specular = 0.5
	lamp.distance_fade_enabled = true
	lamp.distance_fade_begin = near * 0.7
	lamp.distance_fade_length = near * 0.3
	lamp.visible = false
	lamp.transform = Transform3D(Basis.looking_at(pane.out), pane.at - pane.out * 0.35)
	node.add_child(lamp)
	return lamp


func _burn(lamp: SpotLight3D, pane: Dictionary) -> void:
	var tone := shine(pane)
	var peak := maxf(maxf(tone.x, maxf(tone.y, tone.z)), 1e-6)
	lamp.light_color = Color(tone.x / peak, tone.y / peak, tone.z / peak).linear_to_srgb()
	lamp.light_energy = peak * pane.area / PI * strength


## The panes near the ground in a section: [{at: their middle, out: the way they look, area, seed, shop, tint: their glass, dice, share}]. Lit where `dice` lies below
## `share` times the share of rooms with a lamp on.
func panes(row: Dictionary) -> Array:
	var records: PackedFloat32Array = _fronts._records
	var styles: Dictionary = _fronts._styles
	var first := int(row.strips[0]) * FIELDS
	var end := first + int(row.strips[1]) * FIELDS
	var out := []
	# The lowest window or door in every five metres.
	var floors := {}
	for i in range(first, end, FIELDS):
		var kind: Dictionary = styles.kinds[_fronts.index.kinds[int(records[i + 12])]]
		if not kind.has("body") and Cells.said(kind, "back") in [0.0, 2.0]:
			var cell := Vector2i(floori(records[i + 3] / 5.0), floori(records[i + 11] / 5.0))
			floors[cell] = minf(floors.get(cell, INF), records[i + 7])
	for i in range(first, end, FIELDS):
		var kind: Dictionary = styles.kinds[_fronts.index.kinds[int(records[i + 12])]]
		if kind.has("body") or Cells.said(kind, "back") != 0.0: continue
		var size := Vector2(records[i + 16], records[i + 17])
		var glass := Vector2(size.x - Cells.said(kind, "left") - Cells.said(kind, "right"), size.y - Cells.said(kind, "sill") - Cells.said(kind, "head"))
		if glass.x <= 0.0 or glass.y <= 0.0 or glass.x * glass.y < least: continue
		var foot := Vector3(records[i + 3], records[i + 7], records[i + 11])
		var along := Vector3(records[i], records[i + 4], records[i + 8]).normalized()
		var way := Vector3(records[i + 2], 0.0, records[i + 10]).normalized()
		# The ground floor here: the lowest window or door around, as walls go on into the earth and on a slope the next house stands higher.
		var ground := foot.y
		for dx in range(-2, 3):
			for dz in range(-2, 3): ground = minf(ground, floors.get(Vector2i(floori(foot.x / 5.0) + dx, floori(foot.z / 5.0) + dz), INF))
		var palette: Dictionary = _fronts.palette_of(styles.palettes, _fronts.index.palettes[int(records[i + 13])])
		var share: float = Cells.said(kind, "lit") * palette.get("lived", 1.0)
		var tint := Color(palette.glass[0]).srgb_to_linear()
		tint.a = palette.glass[1]
		for storey in int(records[i + 14]):
			var up := foot.y + storey * size.y
			if up > ground + high: break
			var seed_: float = Vector2(fposmod(records[i + 19] + storey * 0.61803, 1.0), 0.0).x
			var shop := Cells.said(kind, "room") > 7.0
			var middle := foot + along * (Cells.said(kind, "left") + glass.x * 0.5) + Vector3.UP * (storey * size.y + Cells.said(kind, "sill") + glass.y * 0.5)
			out.append({"at": middle, "out": way, "area": glass.x * glass.y, "seed": seed_, "shop": shop, "tint": tint, "dice": dice(seed_, (SHOP if shop else HOME)[0], (SHOP if shop else HOME)[1]), "share": share})
	return out


const SHOP := [Vector2(613.0, 271.0), Vector2(0.0, 1.0)]
const HOME := [Vector2(917.0, 331.0), Vector2(0.0, 3.0)]


## What a pane shows on the whole while its lamp is on: anka_shop and anka_room.
func shine(pane: Dictionary) -> Vector3:
	var lamp: float = _told("anka_front_lamp", 0.55)
	if pane.shop:
		var tone: Vector3 = LAMPS[1 + int(dice(pane.seed, SHOP[0], SHOP[1] + Vector2(3.3, 3.3)) * 1.999)] * 0.8
		if _told("anka_front_goods_kinds", 0.0) > 0.0: tone = _shop_lamp(pane.seed) * 0.6
		return tone * lamp * _through(pane.tint)
	var tones: Vector3 = _told("anka_front_tones", Vector3(0.5, 0.36, 0.14))
	var c := dice(pane.seed, HOME[0], HOME[1] + Vector2(9.7, 9.7))
	var e := dice(pane.seed, HOME[0], HOME[1] + Vector2(17.3, 17.3))
	var k := 0 if e < tones.x else (1 if e < tones.x + tones.y else 2)
	var tone: Vector3 = LAMPS[k]
	var afar: float = _told("anka_front_afar", 0.0)
	if k < 2: tone = tone.lerp(Vector3(pow(tone.x, 1.7), pow(tone.y, 1.7), pow(tone.z, 1.7)), afar)
	return tone * lamp * float(_told("anka_front_homes", 1.0)) * (0.45 + 0.9 * c) * 0.42 * _through(pane.tint)


# anka_shop_lamp: by what is sold there, where pictures of goods stand in the shops.
func _shop_lamp(seed_: float) -> Vector3:
	var rows: float = _told("anka_front_word_rows", 0.0)
	var trade: int = _told("anka_front_trade", PackedInt32Array([-1]))[mini(int(fposmod(seed_ * 3.0, 1.0) * rows * 0.9999), 47)] if rows > 0.0 else -1
	var roll := dice(seed_, SHOP[0], Vector2(0.0, 18.0))
	var warm := clampf((_told("anka_front_warm", PackedFloat32Array([0.5]))[mini(trade, 15)] if trade >= 0 else 0.5) + (roll - 0.5) * 0.35, 0.0, 1.0)
	return LAMPS[2].lerp(LAMPS[0], warm) * lerpf(0.65, 1.15, fposmod(roll * 7.0, 1.0))


# anka_through: what the glass lets pass.
func _through(tint: Color) -> Vector3:
	var most := maxf(maxf(tint.r, tint.g), maxf(tint.b, 1e-3))
	var plain := Vector3(tint.r, tint.g, tint.b)
	return plain.lerp(Vector3.ONE.lerp(plain / most, 0.35) * pow(most, 0.35), _told("anka_front_afar", 0.0)) * (1.0 - tint.a)


## anka_dice(vec2(seed * by.x + more.x, seed * by.y + more.y)). Its last step multiplies by thousands, so every step here is rounded to 32 bits as it is there, and
## the two factors of `seed` are taken together first, as Metal's compiler does. One room in three hundred still falls otherwise: tests/anka_glow_views.gd.
static func dice(seed_: float, by: Vector2, more: Vector2) -> float:
	var one := Vector3(0.1031, 0.1030, 0.0973)
	var along := Vector3(by.x, by.y, by.x) * one
	var q := Vector3(seed_, seed_, seed_) * along + Vector3(more.x, more.y, more.x) * one
	q.y = (Vector2(0.0, seed_) * by + more).y * one.y
	q -= q.floor()
	var d := q.dot(Vector3(q.y, q.z, q.x) + Vector3(33.33, 33.33, 33.33))
	q += Vector3(d, d, d)
	var got := Vector2(q.x + q.y, 0.0) * q.z
	return got.x - floorf(got.x)
