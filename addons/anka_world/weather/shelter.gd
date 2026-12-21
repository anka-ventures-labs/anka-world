extends RefCounted
## Small static collection of horizontal roofs. Y up, rigid yaw transforms,
## dimensions in metres. Keep open-canopy and enclosed-room transmission separate.
const LIMIT := 8
var centers := PackedVector4Array()
var axes := PackedVector4Array()
var strengths := PackedFloat32Array()

func add(frame: Transform3D, span: Vector2, clearance: float, shade: float) -> void:
	assert(strengths.size() < LIMIT)
	assert(span.x > 0. and span.y > 0. and clearance > 0.)
	assert(frame.basis.y.is_equal_approx(Vector3.UP) and frame.basis.is_conformal())
	var p := frame.origin
	centers.append(Vector4(p.x,p.z,p.y,p.y+clearance))
	axes.append(Vector4(frame.basis.x.x,frame.basis.x.z,span.x*.5,span.y*.5))
	strengths.append(clampf(shade,0.,1.))

# Ease weather sound over the first metre under each roof. Overlaps use
# the strongest protection, independent of insertion order.
func amount(eye: Vector3) -> float:
	var shelter := 0.
	for i in strengths.size():
		var p := centers[i]
		if eye.y < p.z or eye.y > p.w: continue
		var a := axes[i]
		var x := eye.x-p.x
		var z := eye.z-p.y
		var depth := minf(a.z-absf(x*a.x+z*a.y),a.w-absf(z*a.x-x*a.y))
		shelter = maxf(shelter,strengths[i]*smoothstep(0.,1.,depth))
	return shelter

func bind(material: ShaderMaterial) -> void:
	var c := centers.duplicate()
	var a := axes.duplicate()
	c.resize(LIMIT)
	a.resize(LIMIT)
	material.set_shader_parameter("shelter_centers",c)
	material.set_shader_parameter("shelter_axes",a)
	material.set_shader_parameter("shelter_count",strengths.size())
