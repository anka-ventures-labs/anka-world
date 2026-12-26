extends RigidBody3D
## A gameplay hazard. A grazing impact can roll it away intact.
signal ruptured(at: Vector3)
var spent := false
const MIN_IMPULSE := 940. # Ns, game tuning

func _ready() -> void:
	mass=115.
	continuous_cd=true
	collision_layer=16
	collision_mask=31
	max_contacts_reported=8
	var shape:=CollisionShape3D.new()
	shape.shape=CylinderShape3D.new()
	shape.shape.radius=.392
	shape.shape.height=1.14
	add_child(shape)
	for spec in [[0.,1.14,.38,"bd2914"],[0.,.26,.382,"f0c964"],
			[.54,.044,.393,"332f2b"],[-.54,.044,.393,"332f2b"],
			[.23,.033,.391,"982510"],[-.23,.033,.391,"982510"]]:
		var view:=MeshInstance3D.new()
		view.mesh=CylinderMesh.new()
		view.mesh.radial_segments=24
		view.mesh.height=spec[1]
		view.mesh.top_radius=spec[2]
		view.mesh.bottom_radius=spec[2]
		view.position.y=spec[0]
		view.material_override=StandardMaterial3D.new()
		view.material_override.albedo_color=Color(spec[3])
		add_child(view)
	var notice:=Label3D.new()
	notice.text="FUEL"
	notice.position.z=.39
	notice.font_size=64
	notice.pixel_size=.0027
	notice.modulate=Color("291816")
	notice.outline_size=0
	add_child(notice)

func _integrate_forces(state: PhysicsDirectBodyState3D) -> void:
	if spent: return
	var impulse:=Vector3.ZERO
	for i in state.get_contact_count():
		var other:=state.get_contact_collider_object(i) as RigidBody3D
		if other: impulse+=state.get_contact_impulse(i)
	if impulse.length()>MIN_IMPULSE:
		spent=true
		call_deferred("emit_signal","ruptured",state.transform.origin)
