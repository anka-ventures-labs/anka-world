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
const PIER_LIMIT := 1.65e5 # incident J/m² per pier, estimated
const SCATTER_LIMIT := 9000 # vertices per material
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
var rear: Breakable
var fixtures: Array[RigidBody3D] = []
var _displays: Array[RigidBody3D] = []
var _pushed: Array[bool] = [false,false]
var _dust_time := 0.
var _wave := {}
var _bars: MultiMeshInstance3D
var _pressure_side := 1.

## Enable before entering the tree. All resistance values below are lab estimates.
var progressive := false
var stress := Vector2.ZERO
var folds := Vector2.ZERO
var shades: Array[RigidBody3D] = []
var boards: Array[RigidBody3D] = []
var _debris := {}

func _ready() -> void:
	preload("shop_dust.gd").prepare()
	_casing.collision_layer=8
	_casing.collision_mask=MASK
	add_child(_casing)
	_shell()
	_face()
	_interior()
	_backroom()
	if progressive: _frontage()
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
		if not progressive:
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
	# Recessed tile, cable duct, framed print and a surviving stair door.
	for i in 7:
		_block(Vector3(-2.34+i*.78,5.08,-3.246),Vector3(.769,3.13,.025),"ba9166" if i%2 else "be966d")
	for x in [-2.35,2.37]:
		_block(Vector3(x,5.1,-3.18),Vector3(.088,3.2,.11),"654938")
	_block(Vector3(1.34,4.53,-3.04),Vector3(1.17,2.23,.145),JADE)
	_block(Vector3(1.34,5.04,-2.96),Vector3(.87,.69,.033),"96acad")
	_block(Vector3(1.72,4.4,-2.94),Vector3(.15,.045,.07),GOLD)
	_block(Vector3(-1.2,5.36,-3.115),Vector3(1.23,.81,.07),INK)
	_block(Vector3(-1.2,5.36,-3.07),Vector3(1.12,.70,.04),RED)
	_word(self,Vector3(-1.2,5.36,-3.045),"SOL",.27,STONE)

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
	if progressive: g.broke.connect(_remember_crack.bind(g),CONNECT_ONE_SHOT)
	panes.append(g)
	add_child(g)
	return g

func _remember_crack(at:Vector3, _kind:String, _energy:float, _count:int, pane:Pane) -> void:
	pane.set_meta("first_crack",pane.to_local(at))

func _face() -> void:
	var parts: Array=[]
	# Two load-bearing piers, bridged by lintel courses, the floor and a cornice.
	for s in [-1.,1.]:
		for i in 6: parts.append(_part(Vector3(s*2.55,.25+i*.5,-.18),Vector3(.34,.50,.36)))
	var upper:=Breakable.blocks(Vector3(5.44,3.90,.26),Vector2(.54,.39),[Rect2(-1.86,1.17,3.72,1.56)])
	for p in upper:
		p.place.origin.y+=3.
		parts.append(p)
	for i in 8:
		var x:float=(i-3.5)*.68
		parts.append(_part(Vector3(x,7.,-.035),Vector3(.68,.20,.41)))
		parts.append(_part(Vector3(x,4.10,.068),Vector3(.68,.14,.136)))
		# Stagger the joints across the depth of the two concrete decks.
		for y in [3.30,6.78]:
			var start:=.26
			for length in [.79+.21*(i%2),.99,.96-.21*(i%2)]:
				parts.append(_part(Vector3(x,y,-start-length*.5),Vector3(.68,.20,length)))
				start+=length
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
		for bay in range(1,3):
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
	if kind in ["brick","concrete"] and energy>350. and _dust_time<=0.:
		var puff:=preload("shop_dust.gd").new()
		add_child(puff)
		puff.settle(at,global_position.y,clampf(sqrt(energy/3200.),.5,1.45))
		_dust_time=.19

func _physics_process(dt:float) -> void:
	_dust_time-=dt
	# The cold cases can ram the concrete lining even if they keep the
	# bonnet itself from touching it. Use kinetic energy at the rear stop.
	for i in _displays.size():
		if _pushed[i]: continue
		var shelf:=_displays[i]
		var normal:=global_basis.z
		var speed:float=-shelf.linear_velocity.dot(normal)
		if speed<2.: continue
		# The case can turn sideways under an offset hit. Sweep its actual
		# projected half extent along the normal to the lining.
		var back:=shelf.basis.inverse()*Vector3.BACK
		var depth:=back.abs().dot(Vector3(.73,.62,.315))
		if shelf.position.z-depth-speed*dt>rear.position.z+.025: continue
		_pushed[i]=true
		var point:=to_global(Vector3(shelf.position.x,.8,-6.62))
		var work:=.5*shelf.mass*speed*speed
		rear.strike(point,-normal,work,.49)
		# A case can punch a narrow hole where it strikes the lining.
		# Do not assume that a fractured tile has detached from its bed.
		if work>1350.:
			var local:=rear.to_local(point)
			var reach:=minf(.85,sqrt(work/19500.))
			rear.loosen(func(box:AABB): return box.get_center().distance_to(local)<reach)
		_release(i,-normal,speed*.33)
	if _monitor and not collapsed:
		var anchored:=false
		for box in wall.stands():
			if box.get_center().y>4.1: anchored=true; break
		if not anchored:
			collapsed=true
			_monitor=false
			_sign.freeze=false
			_tear()
			for t in _trim: t.freeze=false
			for i in fixtures.size():
				_release(i,global_basis.z*_pressure_side,1.7)
			if not panes[5].shattered and panes[5]._late.is_empty(): panes[5].loosen(func(_box): return true)
			fell.emit(to_global(Vector3(0,3.,0)))
	if _wave: _carry()

func blast(at:Vector3,radius:float,energy:float,attenuation:=Callable()) -> void:
	if energy<=0. or radius<=0.: return
	_pressure_side=1. if to_local(at).z<-.18 else -1.
	_wave={"at":at,"radius":radius,"energy":energy,"scale":attenuation,"age":0}
	for pane in panes:
		if pane.shattered: continue
		# A small explosion can still catch a side of a wide sheet.
		var span:Vector3=pane.parts[0].size
		var local:Vector3=pane.to_local(at)
		var spot:Vector3=pane.to_global(Vector3(clampf(local.x,-span.x*.5,span.x*.5),clampf(local.y,0.,span.y),0.))
		var ray:=spot-at
		var force:=_pressure(energy,radius,ray)*_exposure(attenuation,at+ray)
		if force>0.: pane.strike(spot,ray,minf(2200.,force*.048))
	for body in _loose:
		if body.freeze: continue
		var ray:Vector3=body.global_position-at
		var push:=_pressure(energy,radius,ray)*_exposure(attenuation,at+ray)*.00004
		if push<=0.: continue
		body.apply_impulse((ray.normalized()+Vector3.UP*.25)*minf(body.mass*9.5,push*4.), Vector3(.18,.19,.05))
	if progressive: _hit_frontage(at,radius,energy,attenuation)
	# Overpressure on the underside of the floor tears out the exposed
	# courses closest to the source. The outer returns can stay attached.
	var hit_floor:=wall.loosen(func(box:AABB):
		var p:=box.get_center()
		if p.y<3. or p.y>6.96: return false
		# Above the lintel tear a local strip over the impact.
		if p.y>4.22 and absf(p.x-to_local(at).x)>.56: return false
		var world:=to_global(p)
		var pressure:=_pressure(energy,radius,world-at)
		var threshold:=7.8e5 if p.z<-.4 else 3.96e5
		return pressure>threshold and pressure*_exposure(attenuation,world)>threshold)
	if hit_floor: _monitor=true
	# J/m² applied to each pier independently. A lost course cuts the
	# support path. Remaining mortar and the load graph decide what falls.
	for side in [-1.,1.]:
		var point:=to_global(Vector3(side*2.55,1.25,-.18))
		var strength:=_pressure(energy,radius,point-at)*_exposure(attenuation,point)
		if strength<1.: continue
		if progressive:
			# Allow large subcritical pulses to add up. A weak far-field
			# pulse is elastic and never wears the pier down.
			var index:=0 if side<0. else 1
			if strength<.16*PIER_LIMIT or stress[index]>=1.: continue
			stress[index]=minf(1.,stress[index]+strength/PIER_LIMIT)
			wall.skin.set_shader_parameter("fatigue",stress)
			if stress[index]<1.: continue
			# Open the course. Only the current pulse adds momentum.
		if progressive or strength>=PIER_LIMIT:
			_monitor=true
			wall.loosen(func(b): return b.get_center().x*side>2.3 and b.get_center().y>1. and b.get_center().y<1.5)
		wall.strike(point,(point-at).normalized(),strength*.17,.18)

func _pressure(energy:float,radius:float,ray:Vector3) -> float:
	return energy*maxf(0.,1.-ray.length()/radius)/maxf(.35,ray.length_squared())

## Settled damage for a return visit. Keep the surviving masonry groups
## and prop poses. The progressive version also stores surface fragments
## and the centre and energy of each partly cracked pane. Velocities expire.
func state() -> Dictionary:
	var saved := {"glass":[],"items":[],"structure":_groups(wall),"collapsed":collapsed,
		"lining":_groups(rear),"pushed":_pushed.duplicate(),"side":_pressure_side}
	for pane in panes: saved.glass.append(2 if pane.shattered else (1 if pane.cracked else 0))
	for body in _loose: saved.items.append([body.transform,body.freeze])
	if progressive:
		saved.cracks={}
		for i in panes.size():
			var pane:Pane=panes[i]
			if saved.glass[i]==1:
				saved.cracks[i]=[pane.get_meta("first_crack",Vector3.UP),pane._damage]
		saved.stress=stress
		saved.folds=folds
		saved.debris=_collect_debris()
	return saved

func _groups(fabric: Breakable) -> Array:
	var records: Array=[]
	for chunk in fabric.chunks:
		if not is_instance_valid(chunk) or chunk.is_queued_for_deletion(): continue
		var parts: Array=[]
		for index in chunk.bits:
			var bit:Breakable.Bit=fabric.bits[index]
			if not bit.loose: parts.append(bit.part)
		if parts: records.append([parts,chunk.transform,chunk.held])
	return records

## Call once on a fresh shop, before any car or blast hits it.
func restore(data: Dictionary) -> void:
	if data.is_empty(): return
	_restoring=true
	if progressive:
		stress=data.get("stress",Vector2.ZERO)
		wall.skin.set_shader_parameter("fatigue",stress)
		var angles:Vector2=data.get("folds",Vector2.ZERO)
		for i in shades.size(): _fold(i,angles[i])
		_lay_debris(data.get("debris",{}))
	for i in mini(data.glass.size(),panes.size()):
		var glass:Pane=panes[i]
		if data.glass[i]==2:
			glass.shattered=true
			glass.cracked=true
			for body in glass.chunks: body.free()
			glass.chunks.clear()
		elif data.glass[i]==1:
			var crack:Array=data.get("cracks",{}).get(i,[Vector3.UP,24.])
			# Finish reconstruction before the first live hit can arrive.
			var background:=glass.threaded
			if progressive: glass.threaded=false
			glass.strike(glass.to_global(crack[0]),-global_basis.z,crack[1])
			glass.threaded=background
	for i in mini(data.items.size(),_loose.size()):
		_loose[i].transform=data.items[i][0]
		_loose[i].freeze=data.items[i][1]
	collapsed=data.collapsed
	_restore_wall(wall,data.structure)
	if data.has("lining"): _restore_wall(rear,data.lining)
	if data.has("pushed"): _pushed.assign(data.pushed)
	_pressure_side=data.get("side",1.)
	if collapsed: _tear()
	_restoring=false

func _restore_wall(fabric: Breakable, records: Array) -> void:
	var all:=fabric.chunks.duplicate()
	for old in all: old.free()
	fabric.chunks.clear()
	for record in records:
		var ids: Array=record[0]
		if ids.is_empty(): continue
		var chunk:=Breakable.Chunk.new(fabric,ids)
		fabric.add_child(chunk)
		chunk.transform=record[1]
		fabric.chunks.append(chunk)
		chunk.settle(record[2])

func _backroom() -> void:
	# Brittle rear concrete lining on a retained party wall.
	rear=Breakable.new("concrete",Breakable.blocks(Vector3(3.31,3.18,.17),Vector2(.55,.53)),774)
	rear.position.z=-6.62
	rear.fixed=func(p): return p.y<.006 or p.y>3.17
	rear.fragmentation=true
	rear.most=3
	rear.skin=_mat("b6a393")
	rear.inside=_mat("928477")
	rear.layer=4
	rear.mask=MASK
	rear.broke.connect(_broke)
	add_child(rear)
	for side in [-1.,1.]:
		var x:float=.77*side
		var bin:=_body(Vector3(x,.63,-5.73),Vector3(1.46,1.24,.63),"203b40",123.,false)
		_displays.append(bin)
		_mesh(bin,Vector3(0,.46,.324),Vector3(1.37,.22,.03),RED)
		_mesh(bin,Vector3(0,-.11,.324),Vector3(1.36,.83,.032),"566d69")
		_word(bin,Vector3(0,.46,.35),"ICE",.146,STONE)
		for i in 4:
			var box:=_body(Vector3(x-.513+i*.343,1.475,-5.73),Vector3(.317,.43,.37),[GOLD,JADE,RED,STONE][i],2.6,false)
			_mesh(box,Vector3(0,.04,.19),Vector3(.28,.11,.014),STONE)
		# Twin fluorescent strips. One hanger breaks, the surviving end
		# stays pinned to the surviving rear slab, free to swing on Jolt.
		var bar:=_body(Vector3(x*1.53,2.91,-3.94),Vector3(1.51,.093,.23),INK,12.,true)
		fixtures.append(bar)
		for z in [-.072,.072]:
			_mesh(bar,Vector3(0,-.061,z),Vector3(1.44,.045,.056),"+fff3cf")
		_mesh(bar,Vector3(side*.67,.162,0),Vector3(.028,.285,.028),"483d33")
		var pin:=PinJoint3D.new()
		pin.position=bar.position+Vector3(.67*side,.296,0)
		add_child(pin)
		pin.node_a=pin.get_path_to(_casing)
		pin.node_b=pin.get_path_to(bar)

func _release(index:int, direction:Vector3, speed:float) -> void:
	var fixture:=fixtures[index]
	if not fixture.freeze: return
	fixture.freeze=false
	fixture.apply_central_impulse(direction*fixture.mass*minf(speed,5.))

func _exposure(test:Callable,point:Vector3) -> float:
	return clampf(float(test.call(point)),0.,1.) if test.is_valid() else 1.

func _carry() -> void:
	# The graph separates the chunks on its next physics step. Transfer
	# a capped share of incident energy once, at the actual released mass.
	_wave.age+=1
	if _wave.age==1: return
	for chunk in wall.chunks:
		if not is_instance_valid(chunk) or chunk.held: continue
		var pos:Vector3=chunk.middle()
		var ray:Vector3=pos-_wave.at
		var work:=_pressure(_wave.energy,_wave.radius,ray)*_exposure(_wave.scale,pos)
		var v:=minf(sqrt(.009*work/maxf(8.,chunk.mass)),7.)
		chunk.apply_central_impulse(ray.normalized()*chunk.mass*v)
	if not _sign.freeze:
		var dir:Vector3=_sign.global_position-_wave.at
		var pressure:=_pressure(_wave.energy,_wave.radius,dir)*_exposure(_wave.scale,_sign.global_position)
		var strength:=minf(4.,sqrt(.002*pressure/_sign.mass))
		_sign.apply_impulse(dir.normalized()*_sign.mass*strength,global_basis*Vector3(clampf(-dir.dot(global_basis.x),-2.3,2.3),-.18,0))
	_wave.clear()

func _tear() -> void:
	if _bars: return
	# Ends still embedded in the cut faces of the fixed returns, kinked
	# toward the impulse. One instanced mesh, decorative, no extra contacts.
	var rods:=MultiMesh.new()
	var steel:=CylinderMesh.new()
	steel.top_radius=.017
	steel.bottom_radius=.017
	steel.height=1.
	steel.radial_segments=6
	steel.rings=0
	steel.material=_mat("673b29")
	rods.mesh=steel
	rods.transform_format=MultiMesh.TRANSFORM_3D
	rods.instance_count=2*2*6*3
	var rng:=RandomNumberGenerator.new()
	rng.seed=8841
	var slot:=0
	for side in [-1.,1.]:
		for y in [3.31,6.79]:
			for i in 6:
				var base:=Vector3(side*2.75,y,-.21-i*.47)
				for link in 3:
					var line:=Vector3(-side*rng.randf_range(.13,.33),-.087*link,
						_pressure_side*rng.randf_range(-.05,.14))
					var pose:=Basis(Quaternion(Vector3.UP,line.normalized()))
					rods.set_instance_transform(slot,Transform3D(pose.scaled_local(Vector3(1.,line.length(),1.)),base+.5*line))
					base+=line
					slot+=1
	_bars=MultiMeshInstance3D.new()
	_bars.multimesh=rods
	add_child(_bars)

func _frontage() -> void:
	# Each sheet folds about its middle purlin. The outer bracket stays
	# bolted to the return. Keep both collision boxes on the same body.
	for side in [-1.,1.]:
		var half:=Vector3(1.49,.24,.56)
		var sheet:=_body(Vector3(side*4.29,2.96,.50),half,JADE,43.,true)
		for piece in sheet.get_children(): piece.position.x=side*.745
		_shape(sheet,Vector3(-side*.745,0,0),half)
		_mesh(sheet,Vector3(-side*.745,0,0),half,JADE)
		for i in 10:
			var x:=.30*i-1.35
			_mesh(sheet,Vector3(x,-.096,.286),Vector3(.17,.185,.034),GOLD if i%2 else STONE)
			_mesh(sheet,Vector3(x,.13,0),Vector3(.046,.033,.56),"38726a")
		sheet.set_meta("surface","metal")
		sheet.angular_damp=1.6
		shades.append(sheet)
		var hinge:=HingeJoint3D.new()
		hinge.position=sheet.position+Vector3(side*1.40,0,0)
		add_child(hinge)
		hinge.node_a=hinge.get_path_to(_casing)
		hinge.node_b=hinge.get_path_to(sheet)
		hinge.set_flag(HingeJoint3D.FLAG_USE_LIMIT,true)
		hinge.set_param(HingeJoint3D.PARAM_LIMIT_LOWER,-1.21 if side>0. else -.04)
		hinge.set_param(HingeJoint3D.PARAM_LIMIT_UPPER,.04 if side>0. else 1.21)
		# Separate painted timber boards expose the raw wood at torn seams.
		var labels:=["FRESH","•","DAILY"] if side<0. else ["OPEN","24","HRS"]
		for j in 3:
			var width:=.60 if j==1 else 1.17
			var at:=Vector3(side*4.29+(j-1)*.91,3.44,.21)
			var board:=_body(at,Vector3(width,.56,.124),"ce9959",width*16.,true)
			_mesh(board,Vector3(0,0,.065),Vector3(width,.56,.012),RED)
			_word(board,Vector3(0,0,.08),labels[j],.19,"fff1c9")
			board.set_meta("surface","wood")
			boards.append(board)

func _fold(i:int, angle:float) -> void:
	if angle<=0. or folds[i]>0.: return
	folds[i]=angle
	var side:float=2.*i-1.
	var kink:=Transform3D(Basis(Vector3.BACK,side*angle),Vector3.ZERO)
	for piece in shades[i].get_children():
		if piece.position.x*side<0.: piece.transform=kink*piece.transform

func _hit_frontage(at:Vector3, radius:float, energy:float, attenuation:Callable) -> void:
	for i in shades.size():
		var sheet:=shades[i]
		if not sheet.freeze: continue
		# Sample the unsupported end. A pulled fastener frees the hinge.
		var point:=sheet.to_global(Vector3((1.-2.*i)*1.32,0,0))
		var load_at_tip:=_pressure(energy,radius,point-at)*_exposure(attenuation,point)
		if load_at_tip<62000.: continue
		_fold(i,clampf(.16+(load_at_tip-62000.)/1.5e6,.16,.62))
		sheet.freeze=false
		_broke(point,"metal",load_at_tip*.015,1)
	for board in boards:
		if not board.freeze: continue
		var point:=board.global_position
		var ray:=point-at
		var load_at_face:=_pressure(energy,radius,ray)*_exposure(attenuation,point)
		if load_at_face<38000.: continue
		board.freeze=false
		var speed:=minf(6.,sqrt(.001*load_at_face/board.mass))
		board.apply_impulse(ray.normalized()*speed*board.mass,global_basis*Vector3(.13,-.16,0))
		_broke(point,"wood",load_at_face*.012,1)
	# A concentrated burst inside the shop can spall the concrete lining
	# without throwing a case against it.
	var local:=rear.to_local(at)
	var point:=rear.to_global(Vector3(clampf(local.x,-1.65,1.65),clampf(local.y,.08,3.1),.085))
	var work:=_pressure(energy,radius,point-at)*_exposure(attenuation,point)
	if work>96000.: rear.strike(point,(point-at).normalized(),work*.049,.36)

## Keep a bounded, inert scatter of actual fragment triangles on a return
## visit. Intact blocks already have physical records in _groups.
func _collect_debris() -> Dictionary:
	var result:=_debris.duplicate(true)
	for fabric in panes+[wall,rear]:
		if fabric is Pane and not fabric.shattered: continue
		var tint:String=fabric.material
		var triangles:PackedVector3Array=result.get(tint,PackedVector3Array())
		for chunk in fabric.chunks:
			if triangles.size()>=SCATTER_LIMIT: break
			if not is_instance_valid(chunk) or chunk.is_queued_for_deletion(): continue
			if chunk.held or chunk.linear_velocity.length_squared()>.09: continue
			var pose:Transform3D=fabric.transform*chunk.transform
			for idx in chunk.bits:
				var bit:Breakable.Bit=fabric.bits[idx]
				if not bit.loose and not fabric is Pane: continue
				if (pose*bit.centre).y<-.1: continue
				var count:int=0
				for face in bit.arrays: count+=face[0].size()
				if triangles.size()+count>SCATTER_LIMIT: break
				for face in bit.arrays: triangles.append_array(pose*face[0])
				if triangles.size()>=SCATTER_LIMIT: break
		if triangles.size(): result[tint]=triangles
	return result

func _lay_debris(data:Dictionary) -> void:
	_debris=data
	for tint in data:
		var surface:=SurfaceTool.new()
		surface.begin(Mesh.PRIMITIVE_TRIANGLES)
		for vertex in data[tint]: surface.add_vertex(vertex)
		surface.generate_normals()
		var scatter:=MeshInstance3D.new()
		scatter.mesh=surface.commit()
		match tint:
			"glass": scatter.material_override=panes[1].skin
			"concrete": scatter.material_override=rear.inside
			"brick": scatter.material_override=wall.inside
		add_child(scatter)
