extends Node3D
## Spatial contact sounds for streets/driver.gd and breaking/breakable.gd.
## Add one stationary instance to the world. Connect driver.crashed to crash,
## each breakable's broke to fracture, and call blast once per detonation.
## All positions are world positions. For a town on a hill, replace hit.at.y
## with the road's world height plus contact height before calling crash.

const NAMES := ["contact", "buckle", "glass", "rubble", "panel", "slide", "scrape", "blast", "approach"]
const LIMIT := 20
## Set before adding to the tree for silent tests and offline mixing.
var enabled := true
var bus := &"Master"
var gain_db := -4.0
var _voices: Array[AudioStreamPlayer3D] = []
var _samples := {}
var _rng := RandomNumberGenerator.new()


func _ready() -> void:
	if not enabled: return
	var folder: String = get_script().resource_path.get_base_dir()
	for id in NAMES:
		var path := folder.path_join(id + ".wav.bin")
		if not FileAccess.file_exists(path):
			push_warning("Missing %s. Include the impact kit's *.bin files in the export." % path)
			return
		var stream := AudioStreamWAV.load_from_buffer(FileAccess.get_file_as_bytes(path))
		if not stream:
			push_error("Cannot decode " + path)
			return
		_samples[id] = stream
	for i in LIMIT:
		var voice := AudioStreamPlayer3D.new()
		voice.unit_size = 8.0
		voice.max_distance = 135.0
		voice.max_db = -2.0
		add_child(voice)
		_voices.append(voice)


func available() -> bool:
	return not _voices.is_empty()


func stop() -> void:
	for voice in _voices: voice.stop()


## A single layer. Use full level for a close severe collision.
func sound(id: String, at: Vector3, level := 1.0, pitch := 1.0) -> void:
	if level < 0.01 or _voices.is_empty() or not _samples.has(id): return
	var choice: AudioStreamPlayer3D
	for voice in _voices:
		if not voice.playing:
			choice = voice
			break
		if choice == null or voice.volume_db < choice.volume_db: choice = voice
	var db := gain_db + linear_to_db(minf(level, 1.0))
	if choice.playing and choice.volume_db >= db: return
	choice.stop()
	choice.stream = _samples[id]
	choice.global_position = at
	choice.bus = bus
	choice.volume_db = db
	choice.max_db = minf(db + 4.0, -2.0)
	choice.pitch_scale = clampf(pitch * _rng.randf_range(.95, 1.05), .5, 2.0)
	choice.play()


## "closing" is normal speed in m/s. "energy" is the work left in one car.
func crash(hit: Dictionary) -> void:
	var at: Vector3 = hit.at
	var speed: float = hit.closing
	if speed < .5: return
	var force := clampf(sqrt(maxf(hit.energy, 0.0) / 80000.0), 0.0, 1.0)
	sound("contact", at, clampf(speed / 14.0, .04, 1.0), 1.23 - .33 * force)
	if force > .12: sound("buckle", at, force)
	if force > .45: sound("panel", at, force * .48)
	var along := absf((hit.normal as Vector3).dot(hit.way))
	if along < .88: sound("scrape", at, clampf(speed / 6.0, .1, 1.0) * (1.0 - along))
	if hit.get("broke", false): sound("rubble", at, force)


func fracture(at: Vector3, material: String, energy: float, pieces: int) -> void:
	if pieces < 1: return
	var level := clampf(sqrt(maxf(energy, 0.0) / 8000.0), .12, 1.0)
	match material:
		"glass": sound("glass", at, level)
		"brick", "concrete", "plaster", "stone": sound("rubble", at, level)
		"metal": sound("panel", at, level)


func blast(at: Vector3, level := 1.0) -> void:
	sound("blast", at, level)
