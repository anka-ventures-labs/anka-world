extends Node3D
## Doors, sliding panels, windows, curtains, taps, seats and things to pick up, in a room that
## was built elsewhere. Metres, Y up, every point in the space of this node's parent.
##
## The host calls `setup()` once and `tick()` every frame, shows `prompt`, and calls
## `use(selected)` when the player acts. Extend `radius`, `words`, `act()` for kinds of its own.
signal pose_changed
## Emitted by leave(), so whoever steers the walker can drop what it was doing on a jump.
signal left
signal prompt_changed(text: String)

## What the prompt says. "%s" is the kind, for things that run.
var words := {
	"stand": "Stand up", "place": "Place here", "return": "Put back", "lift": "Pick up",
	"sit": "Sit down", "lie": "Lie down",
	"door": ["Open door", "Close door"], "window": ["Open window", "Close window"],
	"slider": ["Open sliding door", "Close sliding door"],
	"curtain": ["Draw curtains", "Open curtains"], "run": ["Start %s", "Stop %s"],
}
## How far from its point each kind can be aimed at, and from how far away.
var radius := {"move":.13,"door":.47,"window":.66,"slider":.53,"lie":1.,"sit":.37,"shower":.66,"tap":.29,"curtain":.3}
var reaches := {}
const REACH := 2.75
## Half the walker's width. A leaf stops rather than sweep through them.
var girth := .184
## The height of a sliding panel's collider.
var panel_height := 2.4
## Cloth that a curtain's plain materials are woven from, and the material names drawn sheer.
var weave: Texture2D
var sheer := ["sheer"]
# World-space GLB batches, metres, Y up.
var items := []
var panels := []
var blockers := {}
var camera: Camera3D
var prompt := ""
var selected = null
var seated = null
var held = null
# Sitting, lying and standing up travel for this long. Zero cuts, for reduced motion.
const POSE_TIME := .4
# Kept between the travelling eye and every wall, leaf and pane, past the near plane.
const EYE := .06
var pose_time := POSE_TIME
var easing = null
# Where the walker's eye would be without bob or lean. The camera, unless the host says so.
var body = null
# The host is using taps for something else: offer nothing.
var quiet := false
# A carried prop. Vertices are baked in unit space, so a pose is the world position of
# the compiled grip plus a rotation about it, never a bare node transform.
const LIFT_TIME := .25
const TILT := PI/3
const CARRIED := ["wall","door","window","fixed glass","slider"]
var lift := 0.
var snap := 0.
var reach := .54
var tilt := 0.
var tilt_goal := 0.
var tilt_pointer := -2
var ticked := -1000
var from_grip := Vector3.ZERO
var from_basis := Basis.IDENTITY
var preview := Vector3.ZERO
var settling := []
var surfaces := []
var placement = null
var return_pose: Transform3D
var travel := 0.0
var hem := 0.0
var speed := 0.0
var closed := false

func v(a):
	return Vector3(a[0],a[1],a[2])

func setup(model, data, blocks, eye):
	camera=eye
	surfaces=data.get("surfaces",[])
	blockers=blocks
	for spec in data.get("interactions",[]):
		var a=spec.duplicate(true)
		a.mesh=model.find_child(a.node,false,false)
		a.progress=0.0
		a.on=false
		a.shut=a.get("shut",true)
		a.point=v(a.at)
		match a.kind:
			"door":
				a.original=blocks[a.block].at
				a.point=v(a.handle)
			"slider":
				a.block=a.node
				a.shut=false
			"tap","shower":
				a.water=water(a)
		items.append(a)
	for c in data.get("curtains",[]):
		var panel=model.find_child(c.name,false,false)
		# ``inward`` is signed in the wall's own frame, which is mirrored for a wall of constant x.
		var facing=float(-c.inward if c.axis=="z" else c.inward)
		# Shader vertices travel beyond the gathered mesh bounds.
		panel.extra_cull_margin=c.span+.05
		for i in panel.mesh.get_surface_count():
			var original=panel.mesh.surface_get_material(i)
			var fabric=ShaderMaterial.new()
			fabric.shader=preload("drape.gdshader")
			fabric.set_shader_parameter("tint",original.albedo_color)
			fabric.set_shader_parameter("weave",original.albedo_texture if original.albedo_texture else weave)
			fabric.set_shader_parameter("extent",c.span)
			fabric.set_shader_parameter("side",float(c.side))
			fabric.set_shader_parameter("depth",facing)
			fabric.set_shader_parameter("vertical",c.axis=="z")
			fabric.set_shader_parameter("height",c.height)
			fabric.set_shader_parameter("sheer",original.resource_name in sheer)
			panel.set_surface_override_material(i,fabric)
			panels.append(fabric)
		# The panel starts on the wall's middle line, and the cloth hangs in front of the wall.
		var front=(Vector3.RIGHT if c.axis=="z" else Vector3.BACK)*facing*.17
		items.append({"kind":"curtain","point":panel.position+front+Vector3.UP*1.3,"span":c.span})

func water(a):
	var stream=MultiMeshInstance3D.new()
	var mm=MultiMesh.new()
	var drop=SphereMesh.new()
	drop.radial_segments=6
	drop.rings=2
	var mat=StandardMaterial3D.new()
	mat.transparency=BaseMaterial3D.TRANSPARENCY_ALPHA
	mat.albedo_color=Color(.69,.88,1,.48)
	mat.roughness=.07
	mat.emission_enabled=true
	mat.emission=Color(.1,.16,.2)
	drop.material=mat
	mm.transform_format=MultiMesh.TRANSFORM_3D
	mm.mesh=drop
	mm.instance_count=192 if a.kind=="shower" else 25
	stream.multimesh=mm
	stream.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	stream.visible=false
	add_child(stream)
	return stream

func flow(a,t):
	var start=v(a.get("start",a.at))
	var length=start.y-a.end[1]
	var shower=a.kind=="shower"
	var mm=a.water.multimesh
	for i in mm.instance_count:
		var jet=i%24 if shower else 0
		var f=fposmod(t*sqrt(4.905/length)+jet*.618034+floorf(i/24.)/8. if shower else t*sqrt(4.905/length)+i/25.,1.)
		var r=(.024+.085*fmod(jet*.414,1.))*(1.+.75*f*f) if shower else .001
		var pos=start+Vector3(cos(jet*2.4)*r,-length*f*f,sin(jet*2.4)*r)
		var w=.005 if shower else .012
		var h=minf(.025+(.23 if shower else .06)*f,2*length*(1.-f*f))
		mm.set_instance_transform(i,Transform3D(Basis.from_scale(Vector3(w,h,w)),pos))

func point_for(a):
	if a.kind=="door": return a.mesh.transform*v(a.handle)
	# A prop still easing down already counts as standing where it will land.
	if a.kind=="move" and a.has("target"): return a.target*a.point
	if a.kind=="move" or a.kind=="window": return a.mesh.transform*a.point
	if a.kind=="slider": return a.point+a.mesh.position
	return a.point

func clear_path(point,exclude):
	var eye=camera.position
	for id in blockers:
		var b=blockers[id]
		if id==exclude or b.kind not in CARRIED: continue
		var end=point.move_toward(eye,.12)
		var rot=Basis(Vector3.UP,-b.get("rotation",0.))
		if AABB(-b.size*.5,b.size).intersects_segment(rot*(eye-b.at),rot*(end-b.at))!=null:return false
	return true

func pick(pixel,aim=false):
	var best=null
	var score=INF
	# The camera answers in the world, and everything here is in the room's own space.
	var ray=camera.basis*(camera.global_basis.inverse()*camera.project_ray_normal(pixel))
	for a in items:
		var p=point_for(a)
		var delta=p-camera.position
		var dist=delta.length()
		if dist>reaches.get(a.kind,REACH) or delta.dot(ray)<.05:continue
		var wide=radius.get(a.kind,.3)
		var miss=ray.cross(delta).length()
		var rank=miss/(wide+.08)+dist*.07
		if rank>=score or miss>wide+(.39 if aim else .08):continue
		if clear_path(p,a.get("block","")):
			best=a
			score=rank
	return best

func label(a):
	if easing!=null:return ""
	if seated!=null:return words.stand
	if held!=null:return words.place if placement!=null else words["return"]
	if a==null:return ""
	match a.kind:
		# ``on`` means moved from where it was drawn, which may be open or shut.
		"door","window","slider":return words[a.kind][int(a.on==a.shut)]
		"curtain":return words.curtain[int(closed)]
		"tap","shower":return words.run[int(a.on)] % a.kind
		"sit","lie":return words[a.kind]
		"move":return words.lift
	return describe(a)

## The prompt for a kind that this script does not know.
func describe(_a) -> String:
	return ""

## What happens when the player uses such a thing.
func act(a) -> void:
	a.on=not a.on

func standing():
	return camera.position if body==null else body

func travel_to(to, done):
	# The camera belongs to this node until the pose arrives. Time only passes in tick(),
	# so a paused player freezes half way and goes on from there.
	easing={"from":camera.transform,"to":to,"age":0.,"done":done}
	if pose_time<=0. or not clear_travel(easing.from.origin,to.origin): arrive()

func arrive():
	camera.transform=easing.to
	var done=easing.done
	easing=null
	done.call()

func clear_travel(from, to):
	# The whole straight way, against the same walls, leaves and panes that stop a prop.
	for id in blockers:
		var b=blockers[id]
		if b.kind not in CARRIED:continue
		var rot=Basis(Vector3.UP,-b.get("rotation",0.))
		if AABB(-b.size*.5,b.size).grow(EYE).intersects_segment(rot*(from-b.at),rot*(to-b.at))!=null:return false
	return true

func ease_pose(step):
	var was=camera.transform.origin
	easing.age=minf(pose_time,easing.age+step)
	var e=smoothstep(0.,1.,easing.age/pose_time) if pose_time>0. else 1.
	var next=easing.from.interpolate_with(easing.to,e)
	# A leaf may have swung into the way since the start. Then cut instead of passing it.
	if easing.age>=pose_time or not clear_travel(was,next.origin):
		arrive()
		return
	camera.transform=next

func _process(_dt):
	# A host that turns the camera from its own look angles runs before this node.
	if easing!=null and easing.age>0.:
		var e=smoothstep(0.,1.,easing.age/pose_time)
		camera.transform=easing.from.interpolate_with(easing.to,e)

func sit(a):
	return_pose=Transform3D(camera.basis,standing())
	seated=a
	var at=v(a.eye)
	travel_to(Transform3D(Basis.looking_at(v(a.target)-at),at),func(): pose_changed.emit())

func stand():
	travel_to(return_pose,func():
		seated=null
		pose_changed.emit())

func leave():
	easing=null
	if seated!=null:
		camera.transform=return_pose
		seated=null
		pose_changed.emit()
	if held!=null:
		held.mesh.transform=held.rest
		release()
	# A jump cuts to a new view, so nothing should still be moving when it arrives.
	for a in settling:
		a.mesh.transform=a.target
		a.erase("target")
	settling.clear()
	left.emit()

func release():
	held=null
	placement=null
	tilt=0.
	tilt_goal=0.
	tilt_pointer=-2

func pose(a,grip,basis):
	a.mesh.transform=Transform3D(basis,grip-basis*a.point)

func lift_up(a):
	# The rest pose is the full transform the prop had, or was on its way back to.
	a.rest=a.target if a.has("target") else a.mesh.transform
	a.erase("target")
	settling.erase(a)
	held=a
	from_grip=a.mesh.transform*a.point
	from_basis=a.mesh.transform.basis
	lift=0.
	snap=0.
	reach=.54
	placement=null
	tilt=0.
	tilt_goal=0.

func set_down():
	# Look again at the landing spot: something may have moved since the last frame.
	var target=held.rest
	if placement!=null and spot_free(placement+Vector3(held.point.x,held.base,held.point.z)):
		target=Transform3D(Basis.IDENTITY,placement)
	held.target=target
	held.settled=0.
	held.from_grip=held.mesh.transform*held.point
	held.from_basis=held.mesh.transform.basis
	settling.append(held)
	release()

func settle(step):
	for a in settling.duplicate():
		a.settled=minf(1.,a.settled+step/LIFT_TIME)
		if a.settled>=1.:
			# Land on the stored transform itself, so repeated handling cannot drift.
			a.mesh.transform=a.target
			a.erase("target")
			settling.erase(a)
			continue
		var e=smoothstep(0.,1.,a.settled)
		var arc=Vector3.UP*.04*sin(PI*e)
		pose(a,a.from_grip.lerp(a.target*a.point,e)+arc,a.from_basis.slerp(a.target.basis,e))

func spot_free(point):
	for obj in items:
		if obj.kind=="move" and obj!=held and point_for(obj).distance_to(point)<.24:
			return false
	return true

func fits(grip,basis):
	# The prop's turned bounds stay ahead of the near plane and out of walls and leaves.
	var bounds=held.mesh.get_aabb()
	var at=Transform3D(basis,grip-basis*held.point)
	var corners=[]
	for i in 8:
		var c=at*bounds.get_endpoint(i)
		if (c-camera.position).dot(-camera.basis.z)<camera.near+.015:return false
		corners.append(c)
	for id in blockers:
		var b=blockers[id]
		if b.kind not in CARRIED:continue
		var rot=Basis(Vector3.UP,-b.get("rotation",0.))
		var box=AABB(rot*(corners[0]-b.at),Vector3.ZERO)
		for c in corners:box=box.expand(rot*(c-b.at))
		if AABB(-b.size*.5,b.size).intersects(box):return false
	return true

func hand(distance):
	# Hold it nearer the middle on an upright phone, where the full offset leaves the screen.
	var view=camera.get_viewport().get_visible_rect().size
	return camera.position-camera.basis.z*distance-camera.basis.y*.17+camera.basis.x*.13*clampf(view.x/view.y,.35,1.)

func carry(step):
	lift=minf(1.,lift+step/LIFT_TIME)
	tilt=lerpf(tilt,tilt_goal,1.-exp(-step*16.))
	if absf(tilt-tilt_goal)<.0005:tilt=tilt_goal
	var upright=held.rest.basis
	# Too close to a wall: draw the prop in, then lean it less, before letting it clip.
	var best=null
	for lean in [tilt,tilt*.5,0.]:
		for distance in [.54,.46,.38,.31]:
			var turned=Basis(camera.basis.x,lean)*upright
			if fits(hand(distance),turned):
				best=[distance,turned]
				break
		if best!=null:break
	if best!=null:
		# Come in at once, go back out smoothly.
		reach=minf(best[0],reach+step*.8)
		var grip=hand(reach)
		if placement!=null:preview=placement+held.point+Vector3.UP*.065
		snap=move_toward(snap,1. if placement!=null else 0.,step/.18)
		if snap>0.:grip=grip.lerp(preview,smoothstep(0.,1.,snap))
		var e=smoothstep(0.,1.,lift)
		pose(held,from_grip.lerp(grip,e)+Vector3.UP*.04*sin(PI*e),from_basis.slerp(best[1].orthonormalized(),e))
	# Otherwise nothing fits here, and the prop waits in its last safe pose.

func _input(e):
	# Drag up or down in the lower third to tip a held prop and look inside it. This node
	# sits below the player, so it sees the event first and keeps it from turning the view.
	if held==null or Time.get_ticks_msec()-ticked>250:
		tilt_goal=0.
		tilt_pointer=-2
		return
	var view=get_viewport().get_visible_rect().size
	if e is InputEventScreenTouch or (e is InputEventMouseButton and e.button_index==MOUSE_BUTTON_LEFT):
		var id=e.index if e is InputEventScreenTouch else -1
		if e.pressed and tilt_pointer==-2 and e.position.y>view.y*2./3.:
			tilt_pointer=id
			get_viewport().set_input_as_handled()
		elif not e.pressed and id==tilt_pointer:
			tilt_pointer=-2
			tilt_goal=0.
			get_viewport().set_input_as_handled()
	elif e is InputEventScreenDrag or e is InputEventMouseMotion:
		var id=e.index if e is InputEventScreenDrag else -1
		if id==tilt_pointer:
			# Down tips the mouth toward the eye. A quarter of the screen is the full range.
			tilt_goal=clampf(tilt_goal+e.relative.y/(view.y*.25)*TILT,-TILT,TILT)
			get_viewport().set_input_as_handled()

func use(a):
	if easing!=null or quiet:return
	if seated!=null:
		stand()
		return
	if held!=null:
		set_down()
		return
	if a==null:return
	match a.kind:
		"curtain":closed=not closed
		"sit","lie":
			sit(a)
		"move":
			lift_up(a)
		"tap","shower":
			a.on=not a.on
			a.water.visible=a.on
		"door","window","slider":a.on=not a.on
		_:act(a)

func animate_leaf(a,p):
	var tr=Transform3D.IDENTITY
	if a.kind=="door":
		tr.basis=Basis(Vector3.UP,a.angle*p)
		var pivot=v(a.pivot)
		tr.origin=pivot-tr.basis*pivot
		var center=tr*a.original
		var b=blockers[a.block]
		# Match the walker's expanded footprint at the proposed rotation.
		# Keep a clear return position if the user sits during a swing.
		var player=return_pose.origin if seated!=null else standing()
		var offset=tr.basis.transposed()*(player-center)
		if absf(offset.x)<b.size.x*.5+girth and absf(offset.z)<b.size.z*.5+girth:
			return false
		b.at=center
		b.rotation=a.angle*p
	else:
		tr.origin=v(a.delta)*p
		if a.kind=="slider":
			var dir=v(a.delta).normalized().abs()
			var size=dir*a.width+Vector3(dir.z,0,dir.x)*.09+Vector3.UP*panel_height
			var center=a.point-v(a.delta).normalized()*(a.width*.5-.06)+tr.origin
			if p==0.:
				# The parked panel is already covered by fixed glass.
				blockers.erase(a.block)
			else:
				var player=return_pose.origin if seated!=null else standing()
				if AABB(center-size*.5,size).grow(girth).has_point(player):return false
				blockers[a.block]={"at":center,"size":size,"kind":"slider"}
	a.mesh.transform=tr
	a.progress=p
	return true

func tick(dt,enabled):
	if not enabled:
		if prompt!="":
			prompt=""
			prompt_changed.emit("")
		return
	var t=Time.get_ticks_msec()*.001
	var step=minf(dt,.033)
	ticked=Time.get_ticks_msec()
	travel=move_toward(travel,1. if closed else 0.,step*.81)
	speed+=((smoothstep(0.,1.,travel)-hem)*74.-speed*11.)*step
	hem+=speed*step
	for panel in panels:
		panel.set_shader_parameter("draw",smoothstep(0.,1.,travel))
		panel.set_shader_parameter("hem",hem)
	for a in items:
		if a.kind in ["tap","shower"] and a.on: flow(a,t)
		if a.kind in ["door","slider","window"]:
			var target=1. if a.on else 0.
			if a.progress!=target:
				var p=move_toward(a.progress,target,step*1.7)
				if not animate_leaf(a,p): a.on=not a.on
	settle(step)
	if easing!=null:ease_pose(minf(dt,.1))
	if held!=null:
		var ray=-camera.basis.z
		placement=null
		var best=.34
		# Tipping a prop to look inside must not snap it onto a table.
		for spot in (surfaces if tilt_pointer==-2 and absf(tilt)<.05 else []):
			var point=v(spot)
			var delta=point-camera.position
			var miss=delta.cross(ray).length()
			if delta.dot(ray)<0 or delta.length()>2.5 or miss>=best:continue
			if not clear_path(point,""):continue
			if not spot_free(point):continue
			best=miss
			placement=point-Vector3(held.point.x,held.base,held.point.z)
		carry(step)
	selected=null if quiet or easing!=null else pick(get_viewport().get_visible_rect().size*.5,true)
	var text=label(selected)
	if text!=prompt:
		prompt=text
		prompt_changed.emit(text)
