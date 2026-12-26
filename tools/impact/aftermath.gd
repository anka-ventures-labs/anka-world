extends RefCounted
## One local, settled scene. Store native transforms and crush grids, never
## Nodes or Resources. Launch impulses and live effects must not replay.
const FILE := "user://crash-lab-5.save"
const FORMAT := 0x41543501 # AT5, layout revision 1
const LIMIT := 8*1024*1024
const Drive := preload("return_drive.gd")
const MODES := preload("trial.gd").TYPES+["return"]

static func _mode(run) -> String:
	return "return" if run is Drive else run.mode

static func save(run,mode:String,path:=FILE) -> bool:
	if not run.generation5 or mode not in MODES: return false
	if _mode(run)!=mode: return false
	var data:={"mode":mode,"cars":[],"fixtures":[],"people":[],"shop":{},
		"spent":run.spent,"secondary":run.secondary,"drum":Transform3D.IDENTITY,
		"sites":[],"burns":[],"marks":run.residue.tracks,"used":run.residue.used}
	if mode=="fuel" and not run.spent: data.drum=run.drum.transform
	if run.shop: data.shop=run.shop.state()
	for shell in run.cars:
		var drive:Dictionary=shell.mechanical_state()
		for key in drive.pending: drive.pending[key]=Vector3.ZERO
		for wheel in drive.loose.values():
			wheel[1]=Vector3.ZERO
			wheel[2]=Vector3.ZERO
		data.cars.append({"pose":shell.global_transform,"wreck":shell.car.wreck.state(),
			"missing":shell.panels(),"drive":drive})
	for obj in run.fixtures:
		var broken:Dictionary=obj.state()
		if broken:
			broken.linear.fill(Vector3.ZERO)
			broken.angular.fill(Vector3.ZERO)
		data.fixtures.append(broken)
	for body in run.crowd: data.people.append(body.who.position)
	for site in run.heat._sites: data.sites.append(site.used)
	for patch in run.heat._marks: data.burns.append([patch.transform,patch.mesh.size])
	var bytes:=var_to_bytes(data)
	if bytes.size()>LIMIT: return false
	# Keep the previous save until the whole new one reaches disk.
	var tmp:=path+".tmp"
	var file:=FileAccess.open(tmp,FileAccess.WRITE)
	if not file: return false
	file.store_32(FORMAT)
	file.store_32(hash(bytes))
	file.store_buffer(bytes)
	file.flush()
	var ok:=file.get_error()==OK and file.get_position()==bytes.size()+8
	file.close()
	return ok and DirAccess.rename_absolute(tmp,path)==OK

static func read(path:=FILE) -> Dictionary:
	var file:=FileAccess.open(path,FileAccess.READ)
	if not file or file.get_length()<=8 or file.get_length()>LIMIT+8 or file.get_32()!=FORMAT: return {}
	var expected:=file.get_32()
	var bytes:=file.get_buffer(file.get_length()-8)
	if hash(bytes)!=expected: return {}
	var data=bytes_to_var(bytes)
	if not data is Dictionary or not _valid(data): return {}
	return data

static func _valid(data:Dictionary) -> bool:
	if data.get("mode") not in MODES or not data.get("shop") is Dictionary: return false
	if not data.get("spent") is bool or not data.get("secondary") is bool or not data.get("drum") is Transform3D: return false
	for key in ["cars","fixtures","people","sites","burns","marks"]:
		if not data.get(key) is Array: return false
	if not data.get("used") is int or data.used<0 or data.marks.size()>data.used: return false
	for row in data.cars:
		if not row is Dictionary or not row.get("pose") is Transform3D or not row.pose.is_finite(): return false
		if not row.get("wreck") is Dictionary or not row.get("drive") is Dictionary or not row.get("missing") is Array: return false
	for point in data.people:
		if not point is Vector3 or not point.is_finite(): return false
	for row in data.fixtures:
		if not row is Dictionary or (row and not row.has_all(["poses","linear","angular"])): return false
	for row in data.marks:
		if not row is Array or row.size()!=2 or not row[0] is Transform3D or not row[1] is Color: return false
	for row in data.burns:
		if not row is Array or row.size()!=2 or not row[0] is Transform3D or not row[1] is Vector2: return false
	return not data.cars.is_empty()

## Call on a matching fresh Trial after add_child, before its first tick.
static func restore(run,data:Dictionary) -> bool:
	if not run.generation5 or not _valid(data): return false
	if _mode(run)!=data.mode: return false
	if data.cars.size()!=run.cars.size() or data.people.size()!=run.crowd.size(): return false
	if data.fixtures.size()!=run.fixtures.size() or data.sites.size()!=run.heat._sites.size(): return false
	if data.marks.size()!=mini(data.used,run.residue.TRACKS) or data.burns.size()>run.heat.MAX_MARKS: return false
	if run.shop and not data.shop.has_all(["glass","items","structure","collapsed"]): return false
	run.driving=false
	if run.shop: run.shop.restore(data.shop)
	for i in run.fixtures.size(): run.fixtures[i].restore(data.fixtures[i])
	for i in run.crowd.size(): run.crowd[i].who.position=data.people[i]
	if run.mode=="fuel":
		run.spent=data.spent
		run.secondary=data.secondary
		if run.spent: run.drum.free()
		else: run.drum.transform=data.drum
		if run.secondary: run.second.free()
	for i in run.cars.size():
		var shell=run.cars[i]
		var row:Dictionary=data.cars[i]
		shell.global_transform=row.pose
		shell.car.global_transform=row.pose
		shell.car.put(0.)
		shell.linear_velocity=Vector3.ZERO
		shell.angular_velocity=Vector3.ZERO
		shell._before=Vector3.ZERO
		shell._last_velocity=Vector3.ZERO
		shell.brake=1.
		shell.car.wreck.restore(row.wreck)
		shell.restore_panels(row.missing)
		shell.restore_mechanical(row.drive)
		shell.skin.update()
		if shell.car.wreck.depth[0]>.255: run.residue.leaks[shell]=-10.
	run.reactions._previous=Vector3.ZERO
	run.residue.used=data.used
	for i in data.marks.size(): run.residue.set_mark(i,data.marks[i])
	run.residue.marks.visible_instance_count=data.marks.size()
	for i in data.sites.size(): run.heat._sites[i].used=data.sites[i]
	# Replay saved geometry directly. The original surface may have
	# collapsed or moved away before the scene is reloaded.
	for row in data.burns:
		var patch:=MeshInstance3D.new()
		patch.mesh=PlaneMesh.new()
		patch.mesh.size=row[1]
		patch.transform=row[0]
		patch.material_override=ShaderMaterial.new()
		patch.material_override.shader=run.heat.SOOT
		patch.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		run.heat.add_child(patch)
		run.heat._marks.append(patch)
	return true
