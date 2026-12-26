extends Camera3D
## Cameras observe the physical run. View 3 is inside the market.
var aim:=Vector3.ZERO
var fresh:=true
var last_inspect:=false
var view:=0

func compose(run,inspect:bool,t:float) -> void:
	var car=run.player
	if view==4:
		position=car.to_global(Vector3(.44,1.27,-.55))
		look_at(car.to_global(Vector3(-.39,1.18,.01)),car.global_basis.y)
		fov=58.
		return
	var p:Vector3=car.global_position
	var pivot:=Vector3.ZERO
	var eye:=Vector3.ZERO
	var lens:=46.
	var near_shop:=1.-smoothstep(4.,17.,p.z)
	var turn:=smoothstep(0.,1.,t)
	match run.mode:
		"parking":
			var approach:=maxf(0.,p.z-4.5)
			eye=Vector3(6.2+approach*.62,2.14+approach*.085,5.72+approach*.41)
			pivot=Vector3(.68,.75,2.0+maxf(0.,p.z-4.)*.56)
			lens=44.
			if inspect:
				eye=Vector3(3.52,1.42,3.68+turn*.62)
				pivot=Vector3(.81,.65,1.58)
				lens=37.
		"pillar":
			eye=Vector3(6.35,1.72,1.56+maxf(0.,p.z-5.)*.45)
			pivot=Vector3(-.14,.84,maxf(2.35,p.z-.94))
			lens=43.
			if inspect:
				eye=Vector3(3.84-turn*1.07,1.19+.32*turn,7.14+.3*turn)
				pivot=Vector3(.19,.69,4.24)
				lens=36.
		"crossing":
			eye=Vector3(-4.25,4.06,12.35+maxf(0.,p.z-8.)*.78)
			var other:Vector3=run.traffic.position
			pivot=p.lerp(other,lerpf(.20,.46,near_shop))
			pivot.y=1.02
			lens=53.
			if inspect:
				eye=Vector3(2.9+turn*.6,1.83,6.58)
				pivot=Vector3(2.89,1.,.6)
				lens=44.
		"shop":
			eye=Vector3(4.56,1.89,8.67+maxf(0.,p.z-7.5)*.91)
			pivot=Vector3(-1.06,1.24,maxf(-.86,p.z-3.1))
			lens=49.
			if inspect:
				eye=Vector3(2.87-turn*.61,2.62,-4.89+1.21*turn)
				pivot=Vector3(-1.14,1.03,-4.01)
				lens=60.
		"fuel":
			eye=Vector3(3.54,2.51,11.56+maxf(0.,p.z-10.)*.84)
			pivot=Vector3(-1.52,1.67+.64*near_shop,maxf(.15,p.z-6.6))
			lens=48.
			if inspect:
				eye=Vector3(-7.42+.41*turn,1.69+.3*turn,6.14)
				pivot=Vector3(-1.7,1.17,1.1)
				lens=49.
		"queue":
			var lead:Vector3=run.cars[-1].position
			pivot=p.lerp(lead,.46)
			var length:=p.distance_to(lead)
			eye=pivot+Vector3(9.+length*.29,6.+length*.37,3.2+length*.25)
			lens=52.
			if inspect:
				eye=Vector3(5.61-1.62*turn,1.27,7.46-turn*1.65)
				pivot=Vector3(.0,.85,6.78)
				lens=52.
	if view==1:
		var facing:=Basis(Vector3.UP,car.rotation.y)
		eye=p+facing*Vector3(.56,2.73,7.48)
		pivot=p+facing*Vector3(0.,1.08,-3.56)
		lens=51.
	elif view==2:
		eye=p+Vector3(8.6,10.,6.8)
		pivot=p
		lens=55.
	elif view==3:
		eye=Vector3(2.96,2.58,-5.55)
		pivot=Vector3(-1.26,1.29,-2.64)
		lens=61.
	var snap:=fresh or inspect!=last_inspect
	position=position.lerp(eye,1. if snap else .27)
	aim=aim.lerp(pivot,1. if snap else .28)
	fov=lens
	look_at(aim)
	var shake:float=run.shake
	if shake>.001:
		rotate_object_local(Vector3.RIGHT,shake*.118*sin(run.clock*57.))
		rotate_object_local(Vector3.BACK,shake*.084*sin(run.clock*37.))
	fresh=false
	last_inspect=inspect
