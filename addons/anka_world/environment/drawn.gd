extends RefCounted
## Work that is prepared over several drawn frames asks here before each
## step. A hidden or minimised window keeps processing and draws nothing, so
## counting calls would run every step against pictures that do not exist.

var _new := true
# Nothing ever draws headless, and tests there count the steps.
var _blind := DisplayServer.get_name() == "headless"


func _init() -> void:
	RenderingServer.frame_post_draw.connect(_mark)


func _mark() -> void:
	_new = true


## True once for every frame that has been drawn since the last true.
func next() -> bool:
	if _blind:
		return true
	var out := _new
	_new = false
	return out
