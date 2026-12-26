extends Node3D
## Breakaway roadside fixtures. Place at grade before adding to the scene.
## The root stays at the survey point. Only the body and pieces travel.
const Lamp := preload("../props/street_lamp.gd")
const Shapes := preload("../props/shapes.gd")
const Blow := preload("../blow.gd")
const Chips := preload("../breaking/chips.gd")
# Intact mass (kg), release energy (J), surface. Estimates for tuning.
const SPEC := {
	"lamp": [95., 175., "metal"], "sign": [16., 36., "metal"],
	"bin": [14., 4., "plastic"], "fence": [32., 95., "wood"],
}
signal fracture(at: Vector3, surface: String, energy: float, count: int)

class Mount extends RigidBody3D:
	var held := true
	var threshold: float
	var rest: Transform3D
	var prescribed := Vector3.INF
	func _integrate_forces(state: PhysicsDirectBodyState3D) -> void:
		if not held: return
		# Let Jolt transfer momentum into the fixture. The bolts resist
		# small contacts, shear off under a hard hit and never re-latch.
		var energy := .5 * mass * state.linear_velocity.length_squared()
		if energy < threshold and not prescribed.is_finite():
			state.linear_velocity = Vector3.ZERO
			state.angular_velocity = Vector3.ZERO
			state.transform = rest
			return
		held = false
		var at := rest.origin + Vector3.UP * .55
		var strongest := -1.
		for i in state.get_contact_count():
			var other := state.get_contact_collider_object(i)
			if other is StaticBody3D: continue # exclude the pavement
			var hit := state.get_contact_impulse(i).length_squared()
			if hit > strongest:
				strongest = hit
				at = state.get_contact_local_position(i)
		get_parent()._release.call_deferred(prescribed if prescribed.is_finite() else at,energy)

var kind: String
var body := Mount.new()
var broken := false
var pieces: Array[RigidBody3D] = []
var _parts := []
var _solid := CollisionShape3D.new()
# Source contract for Chips.
var mask := 31
var material: String
var chunks: Array = []
var inside: Material
var skin := StandardMaterial3D.new()

func _init(type := "lamp") -> void:
	kind = type
	material = SPEC[kind][2]
	skin.vertex_color_use_as_albedo = true
	skin.roughness = .78
	if material == "metal":
		skin.metallic = .38
		skin.roughness = .46
	body.mass = SPEC[kind][0]
	body.threshold = SPEC[kind][1]
	body.sleeping = true
	body.gravity_scale = 0.
	body.max_contacts_reported = 4
	_setup(body)
	Blow.feel(body, self)
	add_child(body)
	body.add_child(_solid)
	match kind:
		"lamp": _lamp()
		"sign": _sign()
		"bin": _bin()
		"fence": _fence()

func _ready() -> void:
	body.rest = global_transform

func _setup(part: RigidBody3D) -> void:
	part.collision_layer = 16
	part.collision_mask = mask
	part.continuous_cd = true
	part.set_meta("surface", material)
	chunks.append(part)

func _box(shape: CollisionShape3D, size: Vector3, center := Vector3.ZERO) -> void:
	var box := BoxShape3D.new()
	box.size = size
	shape.shape = box
	shape.position = center

func _draw(art: Shapes, at := Vector3.ZERO) -> MeshInstance3D:
	var mesh := ArrayMesh.new()
	art.add_to(mesh,skin)
	var view := MeshInstance3D.new()
	view.mesh = mesh
	view.position = at
	body.add_child(view)
	return view

func _bar(art: Shapes, at: Vector3, size: Vector3, tint: String, roll := 0.) -> void:
	art.bar(Transform3D(Basis(Vector3.BACK,roll),at),size,Color(tint),.003)

# 9.5 m with a 2.3 m arm, shared survey-derived street_lamp defaults.
func _lamp() -> void:
	var lens := StandardMaterial3D.new()
	lens.emission_enabled = true
	lens.emission = Color("ffedbf")
	var head := MeshInstance3D.new()
	head.mesh = Lamp.build({},skin,lens)
	head.rotation.y = PI*.5
	body.add_child(head)
	var collar := Shapes.new()
	for h in [.20,.88,.97]:
		collar.tube(PackedVector3Array([Vector3.UP*h, Vector3.UP*(h+.055)]),
			PackedFloat32Array([.11,.11]),16,Color("f0af32") if h>.3 else Color("424a50"))
	for x in [-.14,.14]:
		for z in [-.14,.14]: _bar(collar,Vector3(x,.06,z),Vector3(.034,.03,.034),"515659")
	_draw(collar)
	_box(_solid,Vector3(.18,9.25,.18),Vector3.UP*4.625)
	var arm := CollisionShape3D.new()
	_box(arm,Vector3(2.74,.14,.18),Vector3(-1.32,9.4,0))
	body.add_child(arm)

# FHWA MUTCD 11th ed., table 2C-1, W1-8 conventional 18 x 24 in.
func _sign() -> void:
	var post := Shapes.new()
	_bar(post,Vector3.UP*1.36,Vector3(.064,2.72,.064),"858d8f")
	_bar(post,Vector3.UP*.04,Vector3(.15,.08,.15),"525457")
	_bar(post,Vector3(0,2.44,.045),Vector3(.457,.61,.025),"232526")
	_bar(post,Vector3(0,2.44,.06),Vector3(.438,.59,.01),"ffbd1c")
	for side in [-1.,1.]:
		_bar(post,Vector3(0,2.44+side*.107,.068),Vector3(.13,.34,.009),"191910",side*.75)
		_bar(post,Vector3(0,2.44+side*.268,-.032),Vector3(.24,.036,.022),"575c5e")
	_draw(post)
	_box(_solid,Vector3(.08,2.15,.08),Vector3.UP*1.075)
	var plate := CollisionShape3D.new()
	_box(plate,Vector3(.457,.61,.05),Vector3(0,2.44,.04))
	body.add_child(plate)

# Rossignol KOROK 240 L sheet EN56620, 580 x 735 x 1070 mm, 200 mm tyres.
func _bin() -> void:
	body.physics_material_override = PhysicsMaterial.new()
	body.physics_material_override.bounce = .33
	var tub := Shapes.new()
	_bar(tub,Vector3.UP*.085,Vector3(.5,.065,.6),"173c39")
	for s in [-1.,1.]:
		_bar(tub,Vector3(s*.24,.54,0),Vector3(.03,.86,.6),"246552")
		_bar(tub,Vector3(0,.54,s*.29),Vector3(.46,.86,.03),"2e755d")
		for x in [-.18,.18]: _bar(tub,Vector3(x,.55,s*.31),Vector3(.032,.8,.02),"245a47")
		_bar(tub,Vector3(0,.93,s*.316),Vector3(.58,.074,.04),"17473d")
		_bar(tub,Vector3(s*.27,.93,0),Vector3(.04,.074,.6),"17473d")
		_bar(tub,Vector3(s*.21,.032,.23),Vector3(.065,.064,.085),"173c39")
		var axle := Transform3D(Basis(Vector3.UP,PI*.5),Vector3(s*.26,.1,-.23))
		for r in [.1,.047]:
			var w := .028 if r>.05 else .03
			var section := PackedVector2Array([Vector2(0,-w),Vector2(r,-w),Vector2(r,w),Vector2(0,w)])
			tub.turned(axle,section,20,Color("212325") if r>.05 else Color("737577"))
	# Moulded grip and white collection sticker.
	_bar(tub,Vector3(0,.85,-.324),Vector3(.43,.036,.039),"173c39")
	_bar(tub,Vector3(0,.682,.307),Vector3(.22,.19,.009),"eee9d2")
	for h in [.635,.664,.693,.722]:
		_bar(tub,Vector3(-.015,h,.313),Vector3(.154,.012,.004),"375658")
	var cap := Shapes.new()
	var size := Vector3(.58,.077,.69)
	_bar(cap,Vector3.ZERO,size,"e9a326")
	_bar(cap,Vector3(0,.047,-.03),Vector3(.51,.022,.51),"ffbe46")
	_bar(cap,Vector3(0,0,.3575),Vector3(.22,.034,.065),"855615")
	_draw(tub)
	_parts.append([_draw(cap,Vector3.UP*1.01),size,1.8])
	for i in 4:
		var trash := Shapes.new()
		var pack := Vector3(.145,.235,.13)
		var label: String = ["d3c5a3","f0eada","b54325","4585af"][i]
		if i%2 == 0:
			pack = Vector3(.071,.135,.071)
			var shell := PackedVector2Array([Vector2(0,-.067),Vector2(.029,-.067),Vector2(.035,-.06),
				Vector2(.035,.054),Vector2(.029,.064),Vector2(.03,.067),Vector2(0,.067)])
			var frame := Transform3D(Basis(Vector3.RIGHT,-PI*.5),Vector3.ZERO)
			trash.turned(frame,shell,12,Color("aaa9a5"))
			trash.turned(frame,PackedVector2Array([Vector2(.036,-.055),Vector2(.036,.052)]),12,Color(label))
		else:
			_bar(trash,Vector3.ZERO,pack,label)
			_bar(trash,Vector3.ZERO,Vector3(.15,.058,.133),"e2dac7")
		var offset := Vector3(.22*(i%2-.5),.83,.24*(floori(i*.5)-.5))
		_parts.append([_draw(trash,offset),pack,.14])
	# Narrow wheel contact patch at the back, two feet at the front and
	# the flared upper lip. A bumper can catch under the lip.
	var points := PackedVector3Array()
	for s in [-1.,1.]:
		points.append(Vector3(s*.27,0.,-.23))
		points.append(Vector3(s*.21,0.,.23))
		for z in [-1.,1.]:
			points.append(Vector3(s*.25,.16,z*.30))
			points.append(Vector3(s*.29,.968,z*.34))
	var hull := ConvexPolygonShape3D.new()
	hull.points = points
	_solid.shape = hull

# Nominal 4 x 8 ft cedar panel, rounded to 1.20 x 2.40 m.
func _fence() -> void:
	var rail := Shapes.new()
	_bar(rail,Vector3.UP*.30,Vector3(2.4,.09,.06),"895d3c")
	_draw(rail)
	rail = Shapes.new()
	_bar(rail,Vector3.ZERO,Vector3(2.4,.09,.06),"996841")
	_parts.append([_draw(rail,Vector3.UP*.90),Vector3(2.4,.09,.06),3.])
	for i in 12:
		var plank := Shapes.new()
		var size := Vector3(.174,1.20,.036)
		var shade := Color("ae8052").lerp(Color("daa56f"),float(i*7%12)/12.)
		plank.bar(Transform3D.IDENTITY,size,shade,.006)
		for h in [-.30,.30]:
			_bar(plank,Vector3(0,h,.019),Vector3(.012,.012,.006),"454237")
		_parts.append([_draw(plank,Vector3((i-5.5)*.2,.60,.05)),size,2.15])
	_box(_solid,Vector3(2.4,1.20,.10),Vector3(0,.60,.02))

func struck(blow: Dictionary) -> Dictionary:
	if body.held:
		var transfer := .5*float(blow.push)**2/body.mass
		if transfer < body.threshold: return {}
		# Velocity changes only reach the node on the next physics tick.
		# Split in the same callback as contacts so pieces inherit motion.
		body.prescribed = blow.at
	body.apply_impulse(blow.way * blow.push, blow.at-body.global_position)
	return {"broke":true}

func blast(at: Vector3, radius: float, energy: float) -> void:
	for part: RigidBody3D in chunks:
		var hit := part.global_position
		if part == body:
			var height := .30 if broken and kind=="fence" else .7
			hit = part.to_global(Vector3.UP * height)
		var offset := hit-at
		var d := offset.length()
		if d >= radius or energy <= 0.: continue
		var work := energy*.05*(1.-d/radius)**2/maxf(.7,d*d)
		var push := minf(part.mass*13.,sqrt(2.*work*part.mass))
		Blow.land(Blow.of(hit,offset if d>.001 else Vector3.UP,work,push,"blast",{"on":part}))

func _release(at: Vector3, energy: float, silent := false) -> void:
	if broken: return
	broken = true
	body.held = false
	body.gravity_scale = 1.
	body.sleeping = false
	var drift := body.linear_velocity
	var omega := body.angular_velocity
	var roll := RandomNumberGenerator.new()
	roll.seed = hash([kind, global_position])
	var factor := clampf(drift.length()/10.,.0,1.)
	var center := body.global_transform * _solid.position
	if kind == "bin":
		center = body.to_global(Vector3.UP * .5)
	var total := body.mass
	var momentum := drift * total
	for part in _parts:
		var view: MeshInstance3D = part[0]
		var loose := RigidBody3D.new()
		_setup(loose)
		loose.mass = part[2]
		loose.transform = body.transform*view.transform
		var shape := CollisionShape3D.new()
		_box(shape,part[1])
		loose.add_child(shape)
		add_child(loose)
		view.reparent(loose,false)
		view.transform = Transform3D.IDENTITY
		pieces.append(loose)
		var kick := Vector3(roll.randfn(),roll.randfn(),roll.randfn())
		if kind == "bin":
			loose.add_collision_exception_with(body)
			kick.y += 3. if loose.mass < 1. else 4.
		loose.linear_velocity = drift + omega.cross(loose.global_position - center) + kick*factor
		loose.angular_velocity = omega + Vector3(roll.randfn(),roll.randfn(),roll.randfn())*factor*4.
		body.mass -= loose.mass
		momentum -= loose.linear_velocity * loose.mass
	if kind == "fence":
		_box(_solid,Vector3(2.4,.09,.06),Vector3.UP*.30)
		body.linear_velocity = drift + omega.cross(body.global_transform * _solid.position - center)
		if not silent and Chips.active<Chips.LIMIT:
			inside = StandardMaterial3D.new()
			inside.albedo_color = Color("d9a776")
			var spray := Chips.new()
			add_child(spray)
			spray.burst(self,at,drift.normalized(),energy)
	# Relative scatter draws on the original motion. Remove any net drift.
	if pieces:
		var delta := (momentum - body.linear_velocity * body.mass) / total
		for part: RigidBody3D in chunks: part.linear_velocity += delta
	if not silent: fracture.emit(at,material,energy,1+pieces.size())

func state() -> Dictionary:
	if not broken: return {}
	var out := {"poses":[],"linear":[],"angular":[]}
	for chunk in chunks:
		out.poses.append(chunk.transform)
		out.linear.append(chunk.linear_velocity)
		out.angular.append(chunk.angular_velocity)
	return out

func restore(data: Dictionary) -> void:
	if data.is_empty(): return
	_release(Vector3.ZERO,0.,true)
	for i in chunks.size():
		var part: RigidBody3D = chunks[i]
		part.transform = data.poses[i]
		part.linear_velocity = data.linear[i]
		part.angular_velocity = data.angular[i]
