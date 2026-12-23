extends RefCounted
# Everything outside goes through one bus. Glass and walls take the treble
# first, so a closed car hears a truck as a rumble and not as a quiet truck.
const BUS := &"Outdoors"
const OPEN := 20500.0
const SHUT := 620.0


static func setup() -> StringName:
	if AudioServer.get_bus_index(BUS) < 0:
		var i := AudioServer.bus_count
		AudioServer.add_bus(i)
		AudioServer.set_bus_name(i, BUS)
		AudioServer.set_bus_send(i, &"Master")
		var filter := AudioEffectLowPassFilter.new()
		filter.cutoff_hz = OPEN
		filter.db = AudioEffectFilter.FILTER_6DB
		filter.resonance = 0.35
		AudioServer.add_bus_effect(i, filter)
	return BUS


# 0 in the open, 1 behind shut glass. Pitch is heard in octaves, so the
# corner moves in octaves too.
static func corner(shut: float) -> float:
	return OPEN * pow(SHUT / OPEN, clampf(shut, 0.0, 1.0))


static func muffle(shut: float, dt: float, rate := 9.0) -> void:
	var i := AudioServer.get_bus_index(BUS)
	if i < 0: return
	var filter: AudioEffectLowPassFilter = AudioServer.get_bus_effect(i, 0)
	filter.cutoff_hz = exp(lerpf(log(filter.cutoff_hz), log(corner(shut)), 1.0 - exp(-dt * rate)))
