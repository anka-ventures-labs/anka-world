extends Node3D
## Visual response to one event. Add to the scene, call go(world_point, normal)
## or crash(world_point, debris_velocity_m_s, severity_0_to_1), then tick(dt).
## Use a separate instance per overlapping event. No autonomous processing.
## Fragments are visual only. Set floor_y to road height before calling go or crash.

const PLUME := preload("eruption.gdshader")
const COUNT := 64
const SOOT := 0
const DUST := 1
const TRAIL := 2
const SPARK := 0
const METAL := 1
const GLASS := 2

class Puff:
	var born: float
	var life: float
	var kind: int
	var start: Vector3
	var velocity: Vector3
	var span: float
	var hot: float
	var spin: float
	var turn: float
	var alpha: float
	var random: Color
	var at: Vector3
	var distance: float

class Chip:
	var kind: int
	var life: float
	var at: Vector3
	var velocity: Vector3
	var size: float
	var angle: float
	var rate: float
	var bounces := 0

var wind := Vector3(.76, 0., -.23)
var floor_y := 0.0
## Set to sheet.burst.fireball to draw only the flame and fragments over a Burst.
## Burst still owns the flash, light, dust, smoke and visibility calculation.
var fireball := {}
var clock := 0.0
var finished := true
var _puffs: Array[Puff] = []
var _chips: Array[Chip] = []
var _rng := RandomNumberGenerator.new()
var _batch := MultiMesh.new()
var _fragments := ImmediateMesh.new()
var _material := ShaderMaterial.new()
var _light := OmniLight3D.new()
var _blast := false
static var _noise: Texture2D


## Can be called once while loading, before the first event.
static func prepare() -> void:
	if _noise: return
	var n := FastNoiseLite.new()
	n.seed = 33820
	n.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
	n.frequency = .036
	n.fractal_octaves = 6
	n.fractal_gain = .59
	var image := n.get_image(384, 384)
	image.generate_mipmaps()
	_noise = ImageTexture.create_from_image(image)


func _init() -> void:
	prepare()
	_material.shader = PLUME
	_material.set_shader_parameter("field", _noise)
	_batch.transform_format = MultiMesh.TRANSFORM_3D
	_batch.use_custom_data = true
	_batch.use_colors = true
	_batch.mesh = QuadMesh.new()
	_batch.instance_count = COUNT
	_batch.visible_instance_count = 0
	var clouds := MultiMeshInstance3D.new()
	clouds.multimesh = _batch
	clouds.material_override = _material
	clouds.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(clouds)
	var chips := MeshInstance3D.new()
	chips.mesh = _fragments
	var mat := StandardMaterial3D.new()
	mat.vertex_color_use_as_albedo = true
	mat.vertex_color_is_srgb = true
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	chips.material_override = mat
	chips.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(chips)
	_light.omni_range = 10.
	_light.light_energy = 0.
	_light.visible = false
	add_child(_light)
	visible = false


func _reset(at: Vector3, blast: bool, random_seed: int) -> void:
	_rng.seed = random_seed
	clock = 0.
	finished = false
	_blast = blast
	_puffs.clear()
	_chips.clear()
	visible = true
	global_transform = Transform3D(Basis.IDENTITY, at)


func _radial() -> Vector3:
	return Vector3.RIGHT.rotated(Vector3.UP, _rng.randf()*TAU)


func _cloud(kind: int, at: Vector3, v: Vector3, size: float, starts: float,
		lasts: float, heat: float, opacity: float) -> void:
	var p := Puff.new()
	p.born = starts
	p.kind = kind
	p.start = at
	p.velocity = v
	p.span = size
	p.life = lasts
	p.hot = heat
	p.alpha = opacity
	p.spin = _rng.randf()
	p.turn = _rng.randf_range(-.24, .24)
	p.random = Color(_rng.randf(), _rng.randf(), _rng.randf())
	_puffs.append(p)


func _emit(kind: int, at: Vector3, velocity: Vector3, size: float) -> void:
	var c := Chip.new()
	c.kind = kind
	c.life = _rng.randf_range(.19,.9) if kind == SPARK else _rng.randf_range(2.2,4.8)
	c.at = at
	c.velocity = velocity
	c.angle = _rng.randf()*TAU
	c.rate = _rng.randf_range(-21.,21.)
	c.size = size
	_chips.append(c)


func go(at: Vector3, normal := Vector3.UP, random_seed := 561) -> void:
	_reset(at, true, random_seed)
	# Heavy rolling lobes, then smaller, faster eddies on the outside.
	for i in 18:
		var ray := _radial() * _rng.randf_range(.4, 1.) + normal * _rng.randf_range(.2,1.1)
		_cloud(SOOT, ray*.15, ray*_rng.randf_range(4.5,8.5),
			_rng.randf_range(2.1,3.8), _rng.randf_range(0.,.09), _rng.randf_range(4.,6.),
			_rng.randf_range(.7,1.15), .95)
	_cloud(SOOT, Vector3.ZERO, normal*3., 3.7, -.036, 3.6, 1.1, 1.)
	if fireball:
		var factor := clampf(fireball.size / 3., .1, 3.)
		for p in _puffs:
			p.span *= factor
			p.start *= factor
			p.velocity *= factor
			p.life = fireball.time * 1.5
			p.born *= minf(factor, 1.)
	# A skim of dirt off the ground. In free air there is no spray.
	if not fireball and normal.length_squared() > .01:
		for i in 13:
			var ray := _radial()
			_cloud(DUST, ray*.25 + Vector3.DOWN*minf(.4, at.y-floor_y),
				ray*_rng.randf_range(10.,19.), _rng.randf_range(1.4,2.8), .02,
				_rng.randf_range(1.2,2.7), .25, .46)
	for i in (0 if fireball else 7):
		var ray := _radial()*_rng.randf_range(.56,1.) + Vector3.UP*_rng.randf_range(.3,1.)
		for j in 4:
			var k := float(j+1)/4.
			_cloud(TRAIL, Vector3.ZERO, ray*19.*k, 1.6-.85*k, .007*j,
				_rng.randf_range(.4,1.2), .12, .51)
	for i in 170:
		var ray := (_radial() + Vector3.UP*_rng.randf_range(-.1,1.8)).normalized()
		if i < 114:
			_emit(SPARK, ray*.15, ray*_rng.randf_range(9.,32.), _rng.randf_range(.008,.027))
		else:
			_emit(METAL, ray*.3, ray*_rng.randf_range(4.,15.), _rng.randf_range(.05,.18))
	tick(0.)


func crash(at: Vector3, velocity: Vector3, severity: float, random_seed := 731) -> void:
	_reset(at, false, random_seed)
	var level := clampf(severity,0.,1.)
	var v := velocity.limit_length(18.)
	for i in int(4. + 6.*level):
		var ray := _radial()
		_cloud(DUST, ray*.16, ray*_rng.randf_range(2.,7.) + v*.45, .72+level*.86,
			_rng.randf_range(0.,.075), _rng.randf_range(.65,1.8), 0., .17+.22*level)
	for i in int(128.*level):
		var ray := _radial() + Vector3.UP*_rng.randf_range(-.3,1.)
		var pos := ray*_rng.randf_range(.01,.29)
		if i%3 == 0:
			_emit(SPARK, pos, ray*_rng.randf_range(4.,12.) + v*.7, _rng.randf_range(.007,.016))
		elif i%3 == 1:
			_emit(METAL, pos, ray*_rng.randf_range(2.,5.) + v*.55, _rng.randf_range(.03,.115))
		else:
			_emit(GLASS, pos, ray*_rng.randf_range(1.,6.) + v*.65, _rng.randf_range(.02,.064))
	tick(0.)


func tick(dt: float) -> void:
	if finished: return
	clock += dt
	var eye := get_viewport().get_camera_3d()
	var camera := eye.global_position - global_position if eye else Vector3(0,2,8)
	var side := eye.global_basis.x if eye else Vector3.RIGHT
	_light.visible = _blast and not fireball and clock < .8
	if _light.visible:
		_light.position.y = minf(clock*3.8+.52,1.8)
		_light.light_color = Color("ff7926").lerp(Color("ffefba"),exp(-clock*11.))
		_light.light_energy = 24.*exp(-clock*17.) + 4.*(1.-smoothstep(.14,.8,clock))
	_draw_smoke(camera)
	_draw_chips(dt,camera,side)
	if _chips.is_empty() and _puffs.is_empty():
		finished = true
		visible = false


func _draw_smoke(camera: Vector3) -> void:
	var alive: Array[Puff] = []
	_material.set_shader_parameter("time_s", clock)
	_material.set_shader_parameter("floor_y", floor_y)
	for p in _puffs:
		var age := clock-p.born
		if age < 0.: continue
		if age >= p.life: continue
		var rise := 1.22 if p.kind == SOOT else .29
		var spread := (1.-exp(-age*4.8))*.2083
		p.at = p.start + spread*p.velocity + wind*(age-spread) + Vector3.UP*rise*age
		p.distance = p.at.distance_squared_to(camera)
		alive.append(p)
	_puffs = _puffs.filter(func(p: Puff): return clock-p.born < p.life)
	alive.sort_custom(func(a: Puff, b: Puff): return a.distance > b.distance)
	_batch.visible_instance_count = alive.size()
	for i in alive.size():
		var p := alive[i]
		var age := clock-p.born
		var f := age/p.life
		var growth := .16 + .84*(1.-exp(-age*12.)) + .68*f
		var size := p.span*growth
		var opacity := p.alpha*(1.-smoothstep(.17,1.,f)) * smoothstep(0.,.030,age)
		var heat := p.hot * (1.-smoothstep(0.,.77*p.hot+.095,age))
		if _blast and fireball: heat = p.hot * (1.-smoothstep(.05, 1., f))
		var shade := 1.-.38*f if p.kind == SOOT else (.59 if p.kind == TRAIL else .07)
		_batch.set_instance_transform(i, Transform3D(Basis.IDENTITY.scaled(Vector3.ONE*size),p.at))
		_batch.set_instance_color(i,p.random)
		_batch.set_instance_custom_data(i,Color(fposmod(p.spin+p.turn*age,1.),heat,opacity,shade))


func _draw_chips(dt: float, camera: Vector3, side: Vector3) -> void:
	_fragments.clear_surfaces()
	var floor_local := floor_y-global_position.y+.015
	var any := false
	for c in _chips:
		if clock >= c.life: continue
		if not any:
			_fragments.surface_begin(Mesh.PRIMITIVE_TRIANGLES)
			any = true
		if c.bounces < 3:
			var spark := c.kind == SPARK
			c.velocity *= exp(-dt*(3.7 if spark else .57))
			c.velocity.y -= 9.81*dt
			c.at += c.velocity*dt
			c.angle += c.rate*dt
			if c.at.y < floor_local and c.velocity.y < 0.:
				c.at.y = floor_local
				c.velocity = c.velocity.bounce(Vector3.UP)*.43
				c.bounces += 1
		var half_width := c.size*.5
		if c.kind == SPARK:
			var tail := c.at-c.velocity*.021
			var across := c.velocity.cross(camera-c.at).normalized()*half_width
			_fragments.surface_set_color(Color("ffe588").lerp(Color("ff5814"),clock/c.life))
			_fragments.surface_add_vertex(c.at+across)
			_fragments.surface_add_vertex(c.at-across)
			_fragments.surface_set_color(Color("e8560b"))
			_fragments.surface_add_vertex(tail)
		else:
			var axis := side.rotated((camera-c.at).normalized(),c.angle)*half_width
			var up := Vector3.UP*half_width if c.bounces < 3 else Vector3.BACK*half_width
			var glint := sin(c.angle*2.)*.5+.5
			var col := Color("445563").lerp(Color("e2faff"),glint) if c.kind == GLASS else Color("211e1b").lerp(Color("746960"),glint)
			_fragments.surface_set_color(col)
			_fragments.surface_add_vertex(c.at-axis)
			_fragments.surface_add_vertex(c.at+axis)
			_fragments.surface_add_vertex(c.at+up)
	if any: _fragments.surface_end()
	_chips = _chips.filter(func(c: Chip): return clock<c.life)
