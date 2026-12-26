extends RefCounted
# Finds spots that light up for one moment. Bloom makes a disc of light out of a single wrong pixel, and in a still picture, or a hundred, nobody meets it.
# Give it one picture after the other from an eye that stands still while wind and leaves go on. A lamp that blinks or a thing that shines and passes
# counts too: leave those out of the scene.
#   var flashes = preload("res://addons/anka_world/lab/flashes.gd").new()
#   for i in 60:  (move the wind on, draw)  flashes.add(viewport.get_texture().get_image())
#   print(flashes.count, " in ", flashes.moments, ", the worst ", flashes.worst)

# Steps of 255 by which a spot, about a hundredth of the picture wide, has to be brighter than both in the moment before and after.
var limit := 14
var count := 0
var moments := 0
var worst := 0
var _past: Array[PackedByteArray] = []


func add(picture: Image) -> void:
	var small := picture.duplicate()
	small.convert(Image.FORMAT_RGB8)
	small.resize(120, maxi(1, roundi(120.0 * picture.get_height() / picture.get_width())), Image.INTERPOLATE_LANCZOS)
	_past.append(small.get_data())
	moments += 1
	if _past.size() < 3: return
	var most := 0
	for i in _past[1].size(): most = maxi(most, _past[1][i] - maxi(_past[0][i], _past[2][i]))
	worst = maxi(worst, most)
	if most > limit: count += 1
	_past.pop_front()
