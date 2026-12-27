extends Node3D
# A self-contained collision fixture for the boss fight. No campaign assets required.

func _ready() -> void:
	for side in [-1, 1]:
		_block(Vector3(8 * side, 1.5, 0), Vector3(0.25, 3, 16), false)
		_block(Vector3(0, 1.5, 8 * side), Vector3(16, 3, 0.25), false)
		for z in [-3, 3]:
			_block(Vector3(3 * side, 0.35, z), Vector3(1.2, 0.7, 1.2), true)


func _block(pos: Vector3, size: Vector3, crate: bool) -> void:
	var body := StaticBody3D.new()
	body.position = pos
	add_child(body)
	if crate:
		body.add_to_group("boss_crate")
	var collision := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = size
	collision.shape = box
	body.add_child(collision)
	var visual := MeshInstance3D.new()
	var mesh := BoxMesh.new()
	mesh.size = size
	var mat := StandardMaterial3D.new()
	mat.albedo_color = Color("b76f3a") if crate else Color("243245")
	mesh.material = mat
	visual.mesh = mesh
	body.add_child(visual)
