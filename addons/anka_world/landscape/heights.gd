extends RefCounted
## The heights of a piece of ground on a grid. They never change once made, so any thread may ask, also after the land that they came from is gone.

var cell := 1.0
var x := 0.0
var z := 0.0
var columns := 0
var rows := 0
var y := PackedFloat32Array()


## `what` is { cell, x, z, columns, rows }, `values` the rows from north to south.
func _init(what: Dictionary, values: PackedFloat32Array) -> void:
	cell = what.cell
	x = what.x
	z = what.z
	columns = int(what.columns)
	rows = int(what.rows)
	y = values


## The ground there, on the planes that are drawn. Beyond the grid it is as high as at its edge.
func height_at(px: float, pz: float) -> float:
	var u := (px - x) / cell
	var v := (pz - z) / cell
	var i := clampi(floori(u), 0, columns - 2)
	var j := clampi(floori(v), 0, rows - 2)
	u = clampf(u - i, 0, 1)
	v = clampf(v - j, 0, 1)
	var at := j * columns + i
	var b := y[at + 1]
	var c := y[at + columns]
	if u + v <= 1.0: return y[at] + (b - y[at]) * u + (c - y[at]) * v
	var d := y[at + columns + 1]
	return d + (c - d) * (1.0 - u) + (b - d) * (1.0 - v)
