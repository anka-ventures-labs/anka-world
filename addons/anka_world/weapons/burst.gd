extends Node3D
# What something looks like when it goes off, in the order it happens: a white flash for one frame with its light, a ball of
# fire for a fraction of a second, dust thrown off the surface, and smoke that hangs, drifts and thins out. With
# `smoke.pour` in seconds it is a smoke grenade. BY EYE: no photograph or film has been compared yet.
# All of it is one mesh of soft discs, one draw. Where each disc is, is worked out here, so that `veil` can tell a game what
# the smoke hides.

signal done

const LOOK := preload("res://addons/anka_world/weapons/burst.gdshader")
const PART := 0.42 # size of a puff as a share of the cloud's
const SPREAD := 0.72 # how far out in the cloud its middle may lie
const FULL := 1.17 # the edge of a cloud is too thin to hide anything: so much wider, and what does hide has the volume asked for
const BLOWN := 3.0 # cloud sizes after which the wind has thinned out a puff

class Puff:
	var kind := 0 # 0 smoke, 1 dust, 2 fire, 3 flash
	var born := 0.0
	var from := Vector3.ZERO # against where the burst began
	var way := Vector3.UP
	var far := 0.0
	var slim := 1.0 # smaller than the others
	var limit := INF # metres to a wall
	var blown := Vector3.ZERO
	var some := 0.0 # its own number, 0 to 1
	var at := Vector3.ZERO # these three are what is drawn, `at` against where the burst began
	var radius := 0.0
	var alpha := 0.0
	var heat := 0.0

static var _noise: ImageTexture

# Every part may be left out:
#   flash     metres across, one frame
#   light     {"energy", "range" m, "time" s, "colour"}
#   fireball  {"size" m across, "time" s}
#   dust      {"high" m off the surface, "wide" m along it, "last" s, "colour", "puffs"}
#   smoke     {"volume" m3, "pour" s until it is all out, "last" s until it is gone after that, "rise" m/s, "dense" 0 to 1,
#             "colour", "puffs"}
var settings: Dictionary
var wind := Vector3.ZERO # m/s, where it blows to. May change at any time
var keep := false # true: hides at the end and can `go` again. false: frees itself
var walls := 0 # collision mask of what holds the smoke in. 0: it goes through walls. One ray for each puff, once
var light := OmniLight3D.new()
var puffs: Array[Puff] = []
var clock := 0.0
var _view := MultiMeshInstance3D.new()
var _fresh := false
var _big := 0.0 # metres, the smoke's radius when it is all out
var _long := 0.0 # seconds until nothing is left
var _start := Vector3.ZERO
var _rng := RandomNumberGenerator.new()


# Call it once while loading. It makes the one noise picture that all bursts share, about 10 ms, which the first `Burst.new` of a
# game would otherwise take in the middle of a fight. What the graphics card needs for its first burst is not covered.
static func prepare() -> void:
	_cloud()


func _init(data: Dictionary, seed := 0) -> void:
	settings = data
	if seed: _rng.seed = seed
	light.shadow_enabled = false
	light.visible = false
	add_child(light)
	_view.top_level = true
	_view.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_view.multimesh = MultiMesh.new()
	_view.multimesh.transform_format = MultiMesh.TRANSFORM_3D
	_view.multimesh.use_colors = true
	_view.multimesh.use_custom_data = true
	_view.multimesh.mesh = QuadMesh.new()
	var look := ShaderMaterial.new()
	look.shader = LOOK
	look.set_shader_parameter("noise", _cloud())
	_view.material_override = look
	add_child(_view)
	visible = false
	set_process(false)


# `normal` of the surface it lies on. Zero in the open air: no dust, and smoke to all sides. Moving this node moves the
# place where smoke still comes out: set `global_position` while a smoke grenade rolls. Smoke already out stays behind.
func go(at: Vector3, normal := Vector3.UP) -> void:
	global_transform = Transform3D(Basis.IDENTITY, at)
	_start = at
	_view.global_transform = Transform3D(Basis.IDENTITY, at)
	clock = 0.0
	_long = 0.05
	puffs.clear()
	var dust = settings.get("dust")
	if dust and normal != Vector3.ZERO:
		var side := normal.cross(Vector3.RIGHT if absf(normal.x) < 0.8 else Vector3.UP).normalized()
		for i in int(dust.get("puffs", 18)):
			var p := _puff(1)
			var out := side.rotated(normal, i * 2.399963 + p.some)
			# Every third runs out along the ground, the others go up in a cone.
			if i % 3 == 0: p.way = (out + normal * 0.12) * dust.wide * _rng.randf_range(0.4, 1.0)
			else:
				# Few get high, and those are thin: a torn crown and not a block.
				var up := pow(_rng.randf(), 1.6)
				p.way = normal * dust.high * lerpf(0.15, 1.0, up) + out * dust.wide * _rng.randf_range(0.1, 0.55)
				p.slim = 1.0 - 0.6 * up
			p.far = p.way.length()
			p.way /= maxf(p.far, 1e-4)
		_long = maxf(_long, dust.last)
	var smoke = settings.get("smoke")
	if smoke:
		var many := int(smoke.get("puffs", 28))
		# Half a ball over the ground, a whole one in the air.
		_big = FULL * pow(smoke.volume * (3.0 if normal == Vector3.ZERO else 6.0) / (4.0 * PI), 1.0 / 3.0)
		var last_born: float = smoke.pour * 0.95
		for i in many:
			var p := _puff(0)
			# Evenly through the cloud, and more of them early, when it swells fastest.
			p.born = last_born * pow(float(i) / many, 1.5)
			var up := fmod(i * 0.618034 + 0.31, 1.0) * (2.0 if normal == Vector3.ZERO else 1.0) - (1.0 if normal == Vector3.ZERO else 0.0)
			var turn := i * 2.399963 + p.some * 0.7
			p.way = Vector3(cos(turn) * sqrt(1.0 - up * up), up, sin(turn) * sqrt(1.0 - up * up))
			p.far = SPREAD * pow(fmod(i * 0.754878 + 0.5, 1.0), 1.0 / 3.0)
			_hold_in(p)
		_long = maxf(_long, smoke.pour + smoke.last)
	var fire = settings.get("fireball")
	if fire:
		for i in 7:
			var p := _puff(2)
			p.way = (Vector3(_rng.randfn(), _rng.randfn(), _rng.randfn()) + normal * 0.8).normalized()
			p.far = fire.size * _rng.randf_range(0.1, 0.32)
		_long = maxf(_long, fire.time)
	if settings.get("flash", 0.0) > 0.0: _puff(3).way = normal
	var shine = settings.get("light")
	if shine:
		light.light_color = _colour(shine.get("colour"), Color(1.0, 0.78, 0.5))
		light.omni_range = shine.range
		light.position = normal * minf(0.5, shine.range * 0.1) # not in the ground
		_long = maxf(_long, shine.time)
	_view.multimesh.instance_count = 0
	_view.multimesh.instance_count = puffs.size()
	_fresh = true
	visible = true
	set_process(true)
	_place(0.0)


func _process(dt: float) -> void:
	if _fresh: # its first frame is drawn once, whatever the frame rate
		_fresh = false
		return
	tick(dt)


func tick(dt: float) -> void:
	if not visible: return
	_fresh = false
	clock += dt
	if clock < _long:
		_place(dt)
		return
	visible = false
	set_process(false)
	puffs.clear()
	done.emit()
	if not keep: queue_free()


# How much of the line from `a` to `b` the smoke hides, 0 to 1, for whether somebody can be seen through it.
func veil(a: Vector3, b: Vector3) -> float:
	var left := 1.0
	for p in puffs:
		if p.kind > 1 or p.alpha <= 0.0: continue
		var middle := p.at + _start
		var miss := Geometry3D.get_closest_point_to_segment(middle, a, b).distance_to(middle) / p.radius
		left *= 1.0 - p.alpha * smoothstep(1.0, 0.45, miss) # as in the shader, without its torn edge
	return 1.0 - left


func _puff(kind: int) -> Puff:
	var p := Puff.new()
	p.kind = kind
	p.some = _rng.randf()
	puffs.append(p)
	return p


# Smoke does not go through a wall: it stops half a puff before it.
func _hold_in(p: Puff) -> void:
	if walls == 0 or not is_inside_tree(): return
	var a := _start + p.from
	var out := p.way * (p.far + PART * 0.5) * _big
	var hit := get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(a, a + out, walls))
	p.limit = maxf(a.distance_to(hit.position) - PART * 0.5 * _big, 0.0) if hit else INF


func _place(dt: float) -> void:
	var smoke: Dictionary = settings.get("smoke", {})
	var dust: Dictionary = settings.get("dust", {})
	var fire: Dictionary = settings.get("fireball", {})
	var smoke_colour := _colour(smoke.get("colour"), Color(0.3, 0.29, 0.28))
	var dust_colour := _colour(dust.get("colour"), Color(0.27, 0.23, 0.18))
	var out := 0.0 # radius of the cloud now
	var thin := 0.0 # share of its fading that is over
	var settle := 1.0
	if smoke:
		thin = clampf((clock - smoke.pour) / smoke.last, 0.0, 1.0)
		out = _big * pow(clampf(clock / smoke.pour, 0.0, 1.0), 1.0 / 3.0) * (1.0 + 0.3 * thin)
		settle = clampf(smoke.pour * 0.05, 0.12, 1.2)
	var here := global_position - _start
	var box := AABB()
	var data := PackedFloat32Array()
	data.resize(puffs.size() * 20)
	var k := 0
	for p in puffs:
		var age := clock - p.born
		var colour := Color.WHITE
		p.alpha = 0.0
		p.heat = 0.0
		if age >= 0.0:
			match p.kind:
				0:
					if age <= dt: p.from = here
					p.blown += wind * minf(dt, age)
					var gone := p.blown.length() / (_big * BLOWN)
					if gone > 1.0 and clock < smoke.pour: # blown away while more comes out: it starts again
						p.born = clock
						p.from = here
						p.blown = Vector3.ZERO
						age = 0.0
						gone = 0.0
						_hold_in(p)
					var there := 1.0 - exp(-age / settle)
					p.radius = maxf(PART * out * (0.12 + 0.88 * there) * (0.85 + 0.3 * p.some), 0.02)
					p.at = p.from + p.way * minf(p.far * out, p.limit) * there + p.blown
					p.at.y += smoke.get("rise", 0.0) * 3.0 * (1.0 - exp(-age / 3.0))
					p.alpha = smoke.get("dense", 0.9) * (1.0 - smoothstep(0.0, 1.0, thin)) * (1.0 - smoothstep(0.6, 1.0, gone))
					colour = smoke_colour
				1:
					var share := age / float(dust.last)
					var there := 1.0 - exp(-age / 0.16)
					p.blown += wind * dt * there
					p.radius = dust.wide * (0.05 + 0.2 * there + 0.12 * sqrt(share)) * (0.7 + 0.6 * p.some) * p.slim
					p.at = p.way * p.far * there + p.blown + Vector3.DOWN * dust.high * 0.25 * share
					p.alpha = 0.6 * p.slim * pow(maxf(1.0 - share, 0.0), 1.5)
					colour = dust_colour
				2:
					var share: float = age / fire.time
					var there := 1.0 - exp(-age / 0.03)
					p.radius = fire.size * (0.12 + 0.18 * there + 0.06 * share) * (0.8 + 0.4 * p.some)
					p.at = p.way * p.far * (0.3 + 0.7 * there) + Vector3.UP * fire.size * 0.2 * share
					p.heat = clampf(1.0 - share, 0.0, 1.0)
					p.alpha = clampf(2.0 * p.heat, 0.0, 1.0)
					colour = Color(0.05, 0.045, 0.04)
				3:
					p.radius = settings.flash * 0.5
					p.at = p.way * p.radius * 0.35
					p.alpha = 1.0 if clock == 0.0 else 0.0
		var r := p.radius if p.alpha > 0.001 else 0.0
		data[k] = r
		data[k + 5] = r
		data[k + 10] = r
		data[k + 3] = p.at.x
		data[k + 7] = p.at.y
		data[k + 11] = p.at.z
		var tint := 0.85 + 0.3 * p.some # no two puffs are quite the same
		if p.kind == 0: tint *= lerpf(0.6, 1.1, clampf(p.at.y / maxf(out, 0.1), 0.0, 1.0)) # the cloud shades its own foot
		data[k + 12] = colour.r * tint
		data[k + 13] = colour.g * tint
		data[k + 14] = colour.b * tint
		data[k + 15] = p.alpha
		data[k + 16] = p.some
		data[k + 17] = p.heat
		data[k + 18] = age
		data[k + 19] = p.kind
		k += 20
		if r > 0.0: box = box.merge(AABB(p.at - Vector3.ONE * r, Vector3.ONE * r * 2.0))
	_view.multimesh.buffer = data
	_view.custom_aabb = box
	var shine = settings.get("light")
	light.visible = shine != null and clock < shine.time
	if light.visible: light.light_energy = shine.energy * pow(1.0 - clock / shine.time, 2.0)


# A sheet gives a colour as [r, g, b], linear, 0 to 1.
static func _colour(given, usual: Color) -> Color:
	if given == null: return usual
	return given if given is Color else Color(given[0], given[1], given[2])


static func _cloud() -> ImageTexture:
	if _noise: return _noise
	var make := FastNoiseLite.new()
	make.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
	make.frequency = 0.03
	make.fractal_octaves = 4
	var image := make.get_seamless_image(128, 128)
	image.generate_mipmaps()
	_noise = ImageTexture.create_from_image(image)
	return _noise
