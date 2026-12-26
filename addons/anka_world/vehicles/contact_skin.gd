extends RefCounted
## Coarse collision skin for a nearby free chassis. Sample the SAME displacement
## field used to draw the car. Convex strips keep a local indentation open.
## Build lazily on crush, never per tick or while Jolt reports contacts.
const Wreck := preload("wreck.gd")
const ACROSS := [-1.,-.61,-.36,-.15,.15,.36,.61,1.]
const ALONG := [-1.,-.55,-.20,0.,.20,.55,1.]
const ROOF := [-1.,0.,1.]
const WHOLE := [-1.,1.]
var dirty := false
var active := false
var revisions := 0
var cells: Array[CollisionShape3D] = []
var _stock: Array[CollisionShape3D] = []
var _used := 0
var _wreck: Wreck

func bind(lower: CollisionShape3D, upper: CollisionShape3D, wreck: Wreck) -> void:
	_stock.assign([lower,upper])
	_wreck=wreck
	wreck.changed.connect(mark)
	mark()
	update()

func mark() -> void:
	dirty=true

func update() -> void:
	if not dirty: return
	dirty=false
	var d:=_wreck.depth
	var end_damage:=maxf(d[0],d[1])>.01
	var side_damage:=maxf(d[2],d[3])>.01
	var roof_damage:=d[4]>.01
	if not active and not (end_damage or side_damage or roof_damage): return
	_used=0
	active=end_damage or side_damage or roof_damage
	_stock[0].disabled=active
	_stock[1].disabled=side_damage or roof_damage
	if active:
		# Split only across damaged faces. At most 42 lower hulls when
		# the ends and a side have both been pressed. Common case is 7.
		_layer(_stock[0], ACROSS if end_damage else WHOLE, ALONG if side_damage else WHOLE, false)
		if _stock[1].disabled: _layer(_stock[1],ROOF if roof_damage else WHOLE,ALONG,true)
	for i in range(_used,cells.size()): cells[i].disabled=true
	revisions+=1

func _layer(stock: CollisionShape3D, xs: Array, zs: Array, cab: bool) -> void:
	var half:Vector3=stock.shape.size*.5
	var grid:=PackedVector3Array()
	for z in zs:
		for x in xs:
			var p:=stock.position+Vector3(x*half.x,0.,z*half.z)
			var moved:=point(p)
			var bottom:=moved-Vector3.UP*half.y
			var top:=moved+Vector3.UP*half.y
			if cab:
				var roof:=_wreck.at(p+Vector3.UP*half.y)
				top.y+=clampf(roof.y,-half.y*1.52,0.)
			grid.append(bottom)
			grid.append(top)
	var stride:=xs.size()*2
	for iz in zs.size()-1:
		for ix in xs.size()-1:
			var index:=iz*stride+ix*2
			var points:=grid.slice(index,index+4)
			points.append_array(grid.slice(index+stride,index+stride+4))
			_cell(points)

func _cell(points: PackedVector3Array) -> void:
	var cell: CollisionShape3D
	if _used==cells.size():
		cell=CollisionShape3D.new()
		var hull:=ConvexPolygonShape3D.new()
		hull.margin=.008
		hull.points=points
		cell.shape=hull
		_stock[0].get_parent().add_child(cell)
		cells.append(cell)
	else:
		cell=cells[_used]
		cell.shape.points=points
		cell.disabled=false
	_used+=1

func point(p: Vector3) -> Vector3:
	# Keep the floor and beltline at fixed height. The wheel stops and roof
	# have separate support. Hood folds are too thin to carry the chassis.
	var shift:=_wreck.at(p)
	return p+Vector3(shift.x,0.,shift.z)

func includes(p:Vector3, allowance:float) -> bool:
	var box:=_stock[0]
	var h:Vector3=box.shape.size*.5
	var mid:=box.position
	if absf(p.y-mid.y)>h.y+allowance: return false
	var q:=Vector3(p.x,mid.y,p.z)
	return (p.z>=point(Vector3(p.x,q.y,mid.z-h.z)).z-allowance and
		p.z<=point(Vector3(p.x,q.y,mid.z+h.z)).z+allowance and
		p.x>=point(Vector3(-h.x,q.y,p.z)).x-allowance and
		p.x<=point(Vector3(h.x,q.y,p.z)).x+allowance)
