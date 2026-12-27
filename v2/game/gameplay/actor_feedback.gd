extends Node3D

# Short local hit stop keeps co-op input, audio and the simulation clock running.
const HIT_STOP := 0.035
const RIM := preload("res://gameplay/actor_rim.gdshader")
const SHADOW := preload("res://gameplay/contact_shadow.gdshader")

var pause_left := 0.0
var _body: CharacterBody3D
var _shadow := MeshInstance3D.new()
var _material := ShaderMaterial.new()
var _flash := 0.0
var _meshes: Array[Node]
var _rim := false


func setup(body: CharacterBody3D, model: Node3D, diameter: float, rim := false) -> void:
	_body = body
	body.add_child(self)
	_material.shader = RIM
	_material.set_shader_parameter("rim", 0.23 if rim else 0.0)
	_meshes = model.find_children("*", "MeshInstance3D", true, false)
	_rim = rim
	if rim:
		_overlay(_material)
	var plane := PlaneMesh.new()
	plane.size = Vector2(diameter * 0.75, diameter)
	var shade := ShaderMaterial.new()
	shade.shader = SHADOW
	plane.material = shade
	_shadow.mesh = plane
	_shadow.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(_shadow)
	_shadow.hide()


func _overlay(material: Material) -> void:
	for mesh in _meshes:
		mesh.material_overlay = material


func hit(direction: Vector3) -> void:
	pause_left = HIT_STOP
	_overlay(_material)
	_flash = 0.10
	_material.set_shader_parameter("flash", 1.0)
	var sparks := CPUParticles3D.new()
	sparks.amount = 7
	sparks.one_shot = true
	sparks.explosiveness = 1.0
	sparks.lifetime = 0.16
	sparks.direction = (direction.normalized() + Vector3.UP * 0.7).normalized()
	sparks.spread = 34
	sparks.initial_velocity_min = 1.0
	sparks.initial_velocity_max = 2.3
	sparks.gravity = Vector3.DOWN * 5
	var chip := BoxMesh.new()
	chip.size = Vector3(0.012, 0.035, 0.012)
	var gold := StandardMaterial3D.new()
	gold.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	gold.albedo_color = Color(1.9, 1.05, 0.25)
	chip.material = gold
	sparks.mesh = chip
	_body.get_parent().add_child(sparks)
	sparks.global_position = global_position + Vector3.UP * 0.09
	sparks.finished.connect(sparks.queue_free)
	sparks.restart()


func _physics_process(dt: float) -> void:
	if _flash > 0:
		_flash = maxf(0, _flash - dt)
		_material.set_shader_parameter("flash", _flash * 10)
		if not _rim and _flash == 0:
			_overlay(null)
	var origin := _body.global_position
	var ray := PhysicsRayQueryParameters3D.create(origin + Vector3.UP * 0.09, origin - Vector3.UP * 1.4, 1)
	var floor_hit := get_world_3d().direct_space_state.intersect_ray(ray)
	_shadow.visible = not floor_hit.is_empty() and floor_hit.normal.y > 0.65
	if _shadow.visible:
		var normal: Vector3 = floor_hit.normal
		var x := _body.global_basis.x.slide(normal).normalized()
		var fade := 1.0 - clampf(origin.y - floor_hit.position.y, 0, 1.4) * 0.43
		_shadow.global_transform = Transform3D(Basis(x, normal, x.cross(normal)).scaled(Vector3.ONE * fade),
			floor_hit.position + normal * 0.004)
