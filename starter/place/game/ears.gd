extends Node3D
# What is heard. The shared recordings come with `python3 engine.py add ENGINE assets/sounds/everyday`. A place should have its own voices, horns and
# birds: copy the recipe there and pack another bank. Without a bank it is quiet.

const Bank := preload("res://addons/anka_world/audio/bank.gd")
const Voices := preload("res://addons/anka_world/audio/voices.gd")
const Passes := preload("res://addons/anka_world/audio/passes.gd")
const Outdoors := preload("res://addons/anka_world/audio/outdoors.gd")
const AirSound := preload("res://addons/anka_world/audio/air_sound.gd")
const CarSound := preload("res://addons/anka_world/audio/car_sound.gd")
const Radio := preload("res://addons/anka_world/audio/radio.gd")
const CoastSound := preload("res://addons/anka_world/audio/coast_sound.gd")
const Calls := preload("res://addons/anka_world/audio/calls.gd")
const BANK := "res://assets/sounds/everyday/sounds"

var radio := Radio.new()
var voices := Voices.new()
var passes := Passes.new()
var air := AirSound.new()
var car := CarSound.new()
# The sea along its shore, with data/shore.json from atum/tools/landscape/shore.py and a `land` and `place.sea` in main.gd.
var coast: CoastSound
# Birds, with a bank that has a calls.json, named in place.json as "calls": "res://assets/sounds/central_california", and a `growth` in main.gd.
var calls: Calls
var bank: Bank
var game
var _phase := 0.0


func setup(for_game) -> void:
	game = for_game
	for node in [radio, voices, passes, air, car]: add_child(node)
	# Music that this place may use, each with its maker and licence:
	# radio.setup([{"title": "...", "by": "..., CC BY 4.0", "stream": load("res://data/music/....ogg")}])
	if not FileAccess.file_exists(BANK + ".json"): return
	bank = Bank.open(BANK + ".json", BANK + ".bin")
	Bank.protect()
	voices.setup(bank)
	air.setup(bank)
	passes.setup(bank, Outdoors.setup())
	if game.get("land") and game.place.has("sea") and FileAccess.file_exists("res://data/shore.json"):
		coast = CoastSound.new()
		add_child(coast)
		coast.setup(bank, JSON.parse_string(FileAccess.get_file_as_string("res://data/shore.json")), game.land)
		coast.swell(game.place.sea.swell, game.place.sea.length)
	if game.get("growth") and game.place.has("calls") and FileAccess.file_exists(game.place.calls + "/calls.json"):
		var birds := Bank.open(game.place.calls + "/sounds.json", game.place.calls + "/sounds.bin")
		if birds:
			calls = Calls.new()
			add_child(calls)
			calls.setup(birds, JSON.parse_string(FileAccess.get_file_as_string(game.place.calls + "/calls.json")).kinds, game.growth.perches)
	if not game.ride: return
	car.setup(bank, voices, game.ride.car)
	if game.ride.wrecks: car.enable_impacts(game.ride.driver)
	game.ride.bumped.connect(func(closing): car.knock(closing, game.ride.seated and not game.ride.outside))


func hear(dt: float) -> void:
	if not bank: return
	var ear: Vector3 = game.camera.global_position
	voices.listener = ear
	if game.ride:
		var inside: bool = game.ride.seated and not game.ride.outside
		car.sync(dt, ear, {"inside": inside, "awake": game.ride.seated, "rain": game.rain, "load": maxf(0.0, game.hud.keys.way("move", "car").y)})
		var others := {}
		for v in game.ride.traffic.vehicles:
			if not v.away and not is_same(v, game.ride.driver.me): others[v.id] = game.ride.traffic.pose(v).origin + Vector3.UP * 0.4
		passes.update(dt, ear, others, car.loss)
	air.sync(dt, {"rain": game.rain, "night": 1.0 - game.rig.day, "loss": car.loss, "leaves": game.growth.leafy(ear) if game.get("growth") else 0.0})
	if coast: coast.sync(dt, ear, car.loss)
	if calls: calls.sync(dt, ear, {"day": game.rig.day, "rain": game.rain, "loss": car.loss})
	# A step whenever a foot comes down.
	if floori(game.walker.phase) != floori(_phase) and game.state() == "foot": voices.play("step_stone", 50.0, game.walker.body, &"Master", 0.06)
	_phase = game.walker.phase
