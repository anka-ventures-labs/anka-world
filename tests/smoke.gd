extends SceneTree
const Frame = preload("res://addons/anka_world/lab/frame.gd")
const Chassis = preload("res://addons/anka_world/vehicles/chassis.gd")

func _initialize():
	run.call_deferred()

func run():
	var chart := Image.create(20, 10, false, Image.FORMAT_RGB8)
	chart.fill(Color.BLACK)
	chart.fill_rect(Rect2i(10,0,10,10), Color.WHITE)
	var args := OS.get_cmdline_user_args()
	if args.size() == 1:
		assert(chart.save_png(args[0].path_join("chart.png")) == OK)
	var result := Frame.measure(chart, Rect2i(), 1)
	assert(result.samples == 200 and result.mean_y == 127.5)
	assert(result.p5_y == 0 and result.p95_y == 255)
	assert(result.channel_clip_fraction == .5 and result.black_fraction == .5)
	assert(Frame.measure(chart, Rect2i(10,0,12,10),1).p50_y == 255)
	assert(Frame.measure(chart, Rect2i(30,0,5,5)).is_empty())
	assert(Frame.measure(chart, Rect2i(),0).is_empty())
	var camera := Camera3D.new()
	root.add_child(camera)
	camera.position = Vector3(2,3,7)
	var record := Frame.camera_record(camera,chart)
	assert(record.eye_m == [2.,3.,7.] and record.forward == [0.,0.,-1.])
	camera.free()
	var previous := 0.
	for lever in [.25,.65]:
		var car := Chassis.new()
		for i in 120:
			car.update(1./60., 8., float(i)/180., lever)
		assert(absf(car.roll)>previous and car.body().is_finite())
		previous=absf(car.roll)
		for i in 120:
			car.update(1./60.,0.,0.,lever,true)
		assert(absf(car.roll)<.0001 and absf(car.heave)<.0001)
	print("PASS chart, camera, two chassis heights and parked settling")
	quit()
