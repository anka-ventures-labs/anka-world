extends Node3D
## Invented shop for the impact lab. Dimensions, pressure and colours are
## stand-ins. Modules follow Ruins' 3.2 m floor height and Pane's 6 mm glass.
## Assumes a horizontal road at the sill. Front faces local +Z.
const Breakable := preload("res://addons/anka_world/breaking/breakable.gd")
const Pane := preload("res://addons/anka_world/breaking/pane.gd")
const MASK := 1|2|4|8|16
const JADE := "104843"
const INK := "192d31"
const STONE := "e5cc9e"
const RED := "c74825"
const GOLD := "ffb53e"
signal fracture(at: Vector3, material: String, energy: float, pieces: int)
signal fell(at: Vector3)
var wall: Breakable
var panes := []
var collapsed := false
var _loose := []
var _sign: RigidBody3D
var _look := {}
var _by_colour := {}
var _trim := []
var _monitor := false
var _restoring := false
var _casing := StaticBody3D.new()

func _ready() -> void:
	_casing.collision_layer=8
	_casing.collision_mask=MASK
	add_child(_casing)
	_shell()
	_face()
	_interior()
	_batch()

func _mat(tint: String) -> Material:
	if not _look.has(tint):
		var m := StandardMaterial3D.new()
		m.albedo_color=Color(tint.trim_prefix("+"))
		m.roughness=.76
		if tint.begins_with("+"):
			m.emission_enabled=true
			m.emission=m.albedo_color
			m.emission_energy_multiplier=1.6
		_look[tint]=m
	return _look[tint]

func _shape(node: CollisionObject3D, at: Vector3, size: Vector3) -> void:
	var hit:=CollisionShape3D.new()
	hit.shape=BoxShape3D.new()
	hit.shape.size=size
	hit.position=at
	node.add_child(hit)

func _block(at: Vector3,size: Vector3,tint: String,solid:=false) -> void:
	if not _by_colour.has(tint): _by_colour[tint]=[]
	_by_colour[tint].append(Transform3D(Basis.from_scale(size),at))
	if solid: _shape(_casing,at,size)

func _batch() -> void:
	for tint in _by_colour:
		var node:=MultiMeshInstance3D.new()
		var mesh:=BoxMesh.new()
		mesh.material=_mat(tint)
		var mm:=MultiMesh.new()
		mm.transform_format=MultiMesh.TRANSFORM_3D
		mm.mesh=mesh
		mm.instance_count=_by_colour[tint].size()
		for i in mm.instance_count: mm.set_instance_transform(i,_by_colour[tint][i])
		node.multimesh=mm
		add_child(node)
	_by_colour.clear()

func _mesh(node: Node3D, at: Vector3, size: Vector3, tint: String) -> void:
	var view:=MeshInstance3D.new()
	view.mesh=BoxMesh.new()
	view.mesh.size=size
	view.material_override=_mat(tint)
	view.position=at
	node.add_child(view)

func _word(node: Node3D, at: Vector3, word: String, high: float, tint: String) -> void:
	var text:=Label3D.new()
	text.horizontal_alignment=HORIZONTAL_ALIGNMENT_CENTER
	text.font_size=96
	text.pixel_size=high/73.
	text.outline_size=0
	text.modulate=Color(tint)
	text.text=word
	text.position=at
	text.double_sided=false
	text.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	node.add_child(text)

func _shell() -> void:
	_block(Vector3(0,3.46,-7.),Vector3(11.8,6.92,.25),"a88a65",true)
	_block(Vector3(0,6.81,-4.97),Vector3(11.8,.24,3.86),"8d8178",true)
	_block(Vector3(0,3.31,-4.97),Vector3(11.8,.22,3.86),"c4ad92",true)
	for s in [-1.,1.]:
		_block(Vector3(s*5.76,3.46,-3.43),Vector3(.28,6.92,6.86),"b15d3d",true)
		_block(Vector3(s*4.26,6.81,-1.52),Vector3(3.08,.24,3.04),"8d8178",true)
		_block(Vector3(s*4.26,3.31,-1.52),Vector3(3.08,.22,3.04),"c4ad92",true)
		for x in [3.10,5.47]:
			_block(Vector3(s*x,3.46,-.16),Vector3(.68,6.92,.32),"c77951",true)
			_block(Vector3(s*x,.24,.02), Vector3(.75,.48,.19),INK)
			for i in 14: _block(Vector3(s*x,.5+i*.46,.025), Vector3(.686,.024,.07),"975136")
		_block(Vector3(s*4.27,3.46,-.16),Vector3(2.22,1.39,.34),"c47b55",true)
		_block(Vector3(s*4.27,6.35,-.16),Vector3(2.22,1.15,.34),"bf724d",true)
		for x in [3.41,5.16]:
			_block(Vector3(s*x,5.,.018),Vector3(.10,1.73,.17),INK)
			_block(Vector3(s*x,1.5,.018),Vector3(.088,2.48,.17),JADE)
		for y in [4.12,5.82]:
			_block(Vector3(s*4.27,y,.096),Vector3(2.02,.137,.28),STONE)
		for y in [.32,2.76,5.55]: _block(Vector3(s*4.27,y,.044),Vector3(1.82,.072,.12),JADE)
		for y in [1.56,4.98]: _block(Vector3(s*4.27,y,.044),Vector3(.047,2.4 if y<2. else 1.62,.13),INK)
		_block(Vector3(s*4.27,.15,-.075),Vector3(1.82,.30,.24),JADE,true)
		_block(Vector3(s*4.29,6.98,-.032),Vector3(3.25,.24,.42),STONE)
		_block(Vector3(s*4.29,6.69,.041),Vector3(3.25,.097,.21),STONE)
		# Ribbed shade with a recessed amber strip.
		_block(Vector3(s*4.30,2.98,.285),Vector3(3.14,.36,.62),JADE)
		for i in 9:
			_block(Vector3(s*(2.90+.35*i),2.83,.592),Vector3(.176,.18,.045),GOLD if i%2 else STONE)
		_block(Vector3(s*4.27,3.44,.11),Vector3(3.14,.58,.25),RED)
		_word(self,Vector3(s*4.27,3.43,.25),"FRESH  •  DAILY" if s<0 else "OPEN  24  HRS",.194,"fff1c9")
		_block(Vector3(s*4.26,3.84,.11),Vector3(3.13,.092,.26),STONE)
		# A shadowed apartment behind the upper opening.
		_block(Vector3(s*4.29,5.,-1.6),Vector3(2.29,2.04,.1),"392e2b")
		for i in 5: _block(Vector3(s*(4.72+i*.085),4.97,-.24),Vector3(.062,1.61,.10),"d8c196" if i%2 else "bda884")
	_block(Vector3(0,5.,-3.33),Vector3(5.54,3.35,.14),"594635",true)
	_block(Vector3(0,4.17,-3.12),Vector3(4.41,1.37,.14),"413934")
	_block(Vector3(0,6.23,-2.97),Vector3(1.75,.05,.16),"+ffe3a9")

func _pane(x: float, bottom: float, width: float, high: float, z: float) -> Pane:
	var g:=Pane.new(Vector2(width,high),341+panes.size())
	g.position=Vector3(x,bottom,z)
	g.most=12
	g.layer=4
	g.mask=MASK
	g.skin.albedo_color=Color(.32,.66,.71,.25)
	if width > 4.:
		g.skin=ShaderMaterial.new()
		g.skin.shader=preload("shop_glass.gdshader")
	g.broke.connect(_broke)
	panes.append(g)
	add_child(g)
	return g

func _face() -> void:
	var parts: Array=[]
	# Two load-bearing piers, bridged by lintel courses, the floor and a cornice.
	for s in [-1.,1.]:
		for i in 6: parts.append(_part(Vector3(s*2.55,.25+i*.5,-.18),Vector3(.34,.50,.36)))
	var upper:=Breakable.blocks(Vector3(5.44,3.90,.26),Vector2(.68,.39),[Rect2(-1.86,1.17,3.72,1.56)])
	for p in upper:
		p.place.origin.y+=3.
		parts.append(p)
	for i in 8:
		var x:float=(i-3.5)*.68
		parts.append(_part(Vector3(x,7.,-.035),Vector3(.68,.20,.41)))
		parts.append(_part(Vector3(x,4.10,.068),Vector3(.68,.14,.136)))
		for y in [3.30,6.78]: parts.append(_part(Vector3(x,y,-1.63),Vector3(.68,.20,2.74)))
	wall=_structure(parts)
	for s in [-1.,1.]:
		_pane(s*4.29,.36,1.65,2.36,-.079)
		_pane(s*4.29,4.19,1.65,1.56,-.079)
	_pane(0.,4.17,3.72,1.56,-.11)
	var glass:=_pane(0.,.025,4.76,2.94,-.053)
	glass.most=21
	# The driving line needs a clear opening at contact. Pane spreads
	# cuts in the side bays over several ticks on its worker queue.
	glass.threaded=false
	panes.push_front(panes.pop_back())
	# The upper sash and the shop board have their own mass once supports give.
	_sign=_body(Vector3(0,3.44,.21),Vector3(5.52,.98,.39),JADE,147.,true)
	_mesh(_sign,Vector3(0,.42,.208),Vector3(5.54,.042,.055),GOLD)
	_mesh(_sign,Vector3(0,-.424,.208),Vector3(5.54,.042,.055),GOLD)
	_mesh(_sign,Vector3(0,-.411,-.04),Vector3(5.54,.084,1.),INK)
	_mesh(_sign,Vector3(0,-.472,.287),Vector3(5.29,.046,.058),"+ffd598")
	_word(_sign,Vector3(0,0,.224),"M E R C A D O",.473,"ffedbb")
	for x in [-2.31,2.31]:
		_mesh(_sign,Vector3(x,0,.215),Vector3(.18,.18,.045),GOLD)
	for x in [-1.25,0.,1.25]:
		_trim.append(_body(Vector3(x,4.95,-.031),Vector3(.064,1.55,.076),JADE,7.,true))

func _part(at: Vector3, size: Vector3) -> Dictionary:
	return {"place":Transform3D(Basis.IDENTITY,at),"size":size}

func _structure(parts: Array) -> Breakable:
	var face:=Breakable.new("brick",parts,4125)
	face.fixed=func(p): return p.y<.006
	face.fragmentation=true
	face.bending=true
	face.most=3
	face.threaded=false
	face.layer=4
	face.mask=MASK
	face.broke.connect(_broke)
	face.skin=ShaderMaterial.new()
	face.skin.shader=preload("store.gdshader")
	face.inside=_mat("c39166")
	add_child(face)
	return face

func _body(at: Vector3, size: Vector3, tint: String, weight: float, held: bool) -> RigidBody3D:
	var body:=RigidBody3D.new()
	body.freeze=held
	body.mass=weight
	body.position=at
	body.collision_layer=16
	body.collision_mask=MASK
	_shape(body,Vector3.ZERO,size)
	_mesh(body,Vector3.ZERO,size,tint)
	add_child(body)
	_loose.append(body)
	return body

func _interior() -> void:
	for s in [-1.,1.]:
		# Cold cases along the back wall with lit headers and product rows.
		for bay in 3:
			var x:float=s*(.87+bay*1.54)
			_block(Vector3(x,1.35,-6.34),Vector3(1.50,2.7,.76),"203b40",true)
			_block(Vector3(x,2.46,-5.934),Vector3(1.41,.27,.13),"+f3c66d")
			for tier in 5:
				_block(Vector3(x,.35+tier*.40,-5.836),Vector3(1.4,.035,.20),"ab9c76")
				for i in 4:
					_block(Vector3(x-.50+.332*i,.54+tier*.40,-5.87),Vector3(.26,.30,.18),[RED,"6f945c","4e9687","edcb89"][(tier+bay+i)%4])
		# Shelves stand just outside the driving line. Their steel end frames
		# are one physical assembly, with individual loose boxes above.
		var side:=_body(Vector3(s*2.36,.84,-2.18),Vector3(.74,1.67,2.32),INK,87.,false)
		for y in [-.61,-.18,.25,.77]:
			_mesh(side,Vector3(0,y,0),Vector3(.84,.052,2.41),STONE)
			_mesh(side,Vector3(0,y,1.214),Vector3(.81,.10,.02),RED)
		for k in 4:
			var tint:String=[GOLD,RED,"4e9687",STONE][k]
			var good:=_body(Vector3(s*2.36,1.912,-3.+k*.551),Vector3(.47,.439,.36),tint,3.9,false)
			_mesh(good,Vector3(0,.013,.182),Vector3(.31,.18,.017),STONE)
		_block(Vector3(s*3.21,2.95,-4.35),Vector3(3.29,.075,.23),"+fff0d3")
		_block(Vector3(s*4.25,2.40,-.46),Vector3(1.19,.15,.086),"+ffc26b")
		_word(self,Vector3(s*4.25,2.02,-.46),"COFFEE" if s<0 else "BAKERY",.218,"ffcf74")
	var lamp:=OmniLight3D.new()
	lamp.position=Vector3(0,2.58,-3.7)
	lamp.light_color=Color("ffd18e")
	lamp.light_energy=4.
	lamp.omni_range=6.5
	add_child(lamp)

func _broke(at: Vector3, kind: String, energy: float, pieces: int) -> void:
	if not _restoring: fracture.emit(at,kind,energy,pieces)
	if kind=="brick": _monitor=true

func _physics_process(_dt:float) -> void:
	if _monitor and not collapsed:
		var anchored:=false
		for box in wall.stands():
			if box.get_center().y>4.1: anchored=true; break
		if not anchored:
			collapsed=true
			_monitor=false
			_sign.freeze=false
			for t in _trim: t.freeze=false
			if not panes[5].shattered and panes[5]._late.is_empty(): panes[5].loosen(func(_box): return true)
			fell.emit(to_global(Vector3(0,3.,0)))

func blast(at:Vector3,radius:float,energy:float) -> void:
	if energy<=0. or radius<=0.: return
	for pane in panes:
		if pane.shattered: continue
		# A small explosion can still catch a side of a wide sheet.
		var span:Vector3=pane.parts[0].size
		var local:Vector3=pane.to_local(at)
		var spot:Vector3=pane.to_global(Vector3(clampf(local.x,-span.x*.5,span.x*.5),clampf(local.y,0.,span.y),0.))
		var ray:=spot-at
		var force:=_pressure(energy,radius,ray)
		if force>0.: pane.strike(spot,ray,minf(2200.,force*.048))
	for body in _loose:
		if body.freeze: continue
		var ray:Vector3=body.global_position-at
		var push:=_pressure(energy,radius,ray)*.00004
		if push<=0.: continue
		body.apply_impulse((ray.normalized()+Vector3.UP*.25)*minf(body.mass*9.5,push*4.), Vector3(.18,.19,.05))
	# Overpressure on the underside of the floor tears out the exposed
	# courses closest to the source. The outer returns can stay attached.
	wall.loosen(func(box:AABB):
		var p:=box.get_center()
		if p.y<3. or p.y>4.22: return false
		return _pressure(energy,radius,to_global(p)-at)>(8.8e5 if p.z<-.4 else 3.96e5))
	# J/m² applied to each pier independently. A lost course cuts the
	# support path. Remaining mortar and the load graph decide what falls.
	for side in [-1.,1.]:
		var point:=to_global(Vector3(side*2.55,1.25,-.18))
		var strength:=_pressure(energy,radius,point-at)
		if strength<1.: continue
		if strength>=1.65e5:
			_monitor=true
			wall.loosen(func(b): return b.get_center().x*side>2.3 and b.get_center().y>1. and b.get_center().y<1.5)
		wall.strike(point,(point-at).normalized(),strength*.17,.18)

func _pressure(energy:float,radius:float,ray:Vector3) -> float:
	return energy*maxf(0.,1.-ray.length()/radius)/maxf(.35,ray.length_squared())

## Settled damage for a return visit. Keep the surviving masonry groups
## and prop poses. Ephemeral glass shards, loose chips and velocities expire.
func state() -> Dictionary:
	var saved := {"glass":[],"items":[],"structure":[],"collapsed":collapsed}
	for pane in panes: saved.glass.append(2 if pane.shattered else (1 if pane.cracked else 0))
	for body in _loose: saved.items.append([body.transform,body.freeze])
	for chunk in wall.chunks:
		if not is_instance_valid(chunk) or chunk.is_queued_for_deletion(): continue
		var parts: Array=[]
		for index in chunk.bits:
			var bit:Breakable.Bit=wall.bits[index]
			if not bit.loose: parts.append(bit.part)
		if parts: saved.structure.append([parts,chunk.transform,chunk.held])
	return saved

## Call once on a fresh shop, before any car or blast hits it.
func restore(data: Dictionary) -> void:
	if data.is_empty(): return
	_restoring=true
	for i in mini(data.glass.size(),panes.size()):
		var glass:Pane=panes[i]
		if data.glass[i]==2:
			glass.shattered=true
			glass.cracked=true
			for body in glass.chunks: body.free()
			glass.chunks.clear()
		elif data.glass[i]==1: glass.strike(glass.to_global(Vector3.UP),-global_basis.z,24.)
	for i in mini(data.items.size(),_loose.size()):
		_loose[i].transform=data.items[i][0]
		_loose[i].freeze=data.items[i][1]
	collapsed=data.collapsed
	_restore_wall(data.structure)
	_restoring=false

func _restore_wall(records: Array) -> void:
	var all:=wall.chunks.duplicate()
	for old in all: old.free()
	wall.chunks.clear()
	for record in records:
		var ids: Array=record[0]
		if ids.is_empty(): continue
		var chunk:=Breakable.Chunk.new(wall,ids)
		wall.add_child(chunk)
		chunk.transform=record[1]
		wall.chunks.append(chunk)
		chunk.settle(record[2])
