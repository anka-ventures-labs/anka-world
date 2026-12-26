extends "trial.gd"
## A common input fixture. Copy it and proof.gd into a clean 4.0 tree for the
## baseline. The post, launch pose and pedal times are identical in both.
const START := 45.
const BACK := 1.58
const AHEAD := 3.22
const STOP := 6.30
var back_speed := 0.
var pulses := []
var pedal := "Coast"
var gauge := 0.
var nose := 0.
var retreat := 0.

func _ready() -> void:
	mode="pillar"
	super._ready()
	# Both test rigs bypass the optional 30 cm airbag cutoff so the
	# comparison measures the surviving drive and the changed envelope.
	player.car.wreck.mortal=false
	nose=Chassis.Car.ends(player.car.sheet).x-player.car.sheet.size[0]*.01
	player.collision.connect(measure)

func vehicle(tint:String,_p:Vector3,yaw:float,_speed:float,model:=MODEL,kg:=1980.) -> Chassis:
	return super.vehicle(tint,Vector3(.46,0,16.55),yaw,START/3.6,model,kg)

func measure(at:Vector3,speed:float,work:float) -> void:
	if work<2200. or at.z>1.2 or (pulses and clock-pulses.back().t<.35): return
	var local:=player.to_local(at)
	pulses.append({"t":clock,"depth":player.car.wreck.depth[0],"z":player.position.z,"hit":local.z,"work":work,"closing":speed})
	print("STRIKE ",pulses.back())

func probe() -> float:
	var query:=PhysicsRayQueryParameters3D.create(player.to_global(Vector3(0,.55,-nose-1.)),
			player.to_global(Vector3(0,.55,0)),2)
	var hit:=get_world_3d().direct_space_state.intersect_ray(query)
	return nose+player.to_local(hit.position).z if hit and hit.collider==player else -1.

func step(dt:float,camera:Camera3D) -> void:
	super.step(dt,camera)
	if driving:
		player.drive_force=0.
		player.brake=0.
		if clock>=STOP:
			pedal="Brake"
			player.brake=1.
		elif clock>=AHEAD:
			pedal="Drive"
			player.drive_force=13200.
		elif clock>=BACK:
			pedal="Reverse"
			player.drive_force=-7400.
		elif impacted.has(player):
			pedal="Brake"
			player.brake=.85
	else:
		pedal="Manual"
	gauge=probe()
	if not pulses.is_empty():
		retreat=maxf(retreat,player.position.z-pulses[0].z)
		back_speed=maxf(back_speed,player.linear_velocity.z)
	if int(round(clock*60.))%30==0 and clock<8.:
		print("GAUGE %.2f %s | x%+.3f z%.3f v%+.2f | retreat %.3f m | nose loss %.3f m"%[
			clock,pedal,player.position.x,player.position.z,-player.linear_velocity.z,retreat,gauge])

func repeat_ok(modern:bool) -> bool:
	if pulses.size()<2 or retreat<=2. or back_speed<=2.: return false
	if not modern: return absf(gauge)<.01
	return gauge>.13 and pulses[1].hit>pulses[0].hit+.09 and pulses[1].depth>pulses[0].depth

func frame(camera:Camera3D,inspect:=false) -> void:
	if inspect or not driving:
		var view:=Basis(Vector3.UP,player.rotation.y)
		var aim:=player.position+view*Vector3(0.,.72,-nose+maxf(0.,gauge) if inspect else -.55)
		camera.position=aim+view*(Vector3(3.3,.58,-.98) if inspect else Vector3(6.8,2.,2.1))
		camera.fov=39. if inspect else 45.
		camera.look_at(aim)
		return
	var p:=player.position
	var w:=smoothstep(1.73,2.49,clock)*(1.-smoothstep(4.45,5.12,clock))
	var near:=smoothstep(5.60,6.80,clock)
	var dist:=maxf(0.,p.z-3.1)
	var eye:=Vector3(5.67+dist*.23+1.2*w,1.41+w*1.84,2.14+dist*.79)
	var look:=Vector3(.46,.78,p.z-1.01)
	camera.position=eye.lerp(Vector3(3.20,1.06,1.17),near)
	camera.fov=41.-near*6.
	camera.look_at(look.lerp(Vector3(.46,.69,.86),near))
