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
	_sparks(direction, 7, Color(1.9, 1.05, 0.25), Vector3(0.012, 0.035, 0.012), 1.0, 2.3, 0.16)


func crack(direction: Vector3) -> void:
	pause_left = HIT_STOP
	_overlay(_material)
	_flash = 0.22
	_material.set_shader_parameter("flash", 1.0)
	_sparks(direction, 16, Color(1.6, 0.92, 0.3), Vector3(0.02, 0.045, 0.02), 1.4, 3.1, 0.32)
	callout("CASCA RACHADA!", Color("ffd166"))


func flip() -> void:
	_overlay(_material)
	_flash = 0.14
	_material.set_shader_parameter("flash", 1.0)
	callout("VIRADA!", Color("90e0ef"))


func callout(text: String, color: Color) -> void:
	if not is_inside_tree():
		return
	var label := Label3D.new()
	label.text = text
	label.font_size = 38
	label.pixel_size = 0.0028
	label.modulate = color
	label.outline_size = 8
	label.outline_modulate = Color(0.12, 0.06, 0.02, 0.95)
	label.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	label.no_depth_test = true
	var parent := _body.get_parent()
	parent.add_child(label)
	label.global_position = _body.global_position + Vector3.UP * 0.28
	var tween := label.create_tween()
	tween.set_parallel(true)
	tween.tween_property(label, "global_position:y", label.global_position.y + 0.30, 0.9)
	tween.tween_property(label, "modulate:a", 0.0, 0.9).set_delay(0.25)
	tween.chain().tween_callback(label.queue_free)


func _sparks(direction: Vector3, count: int, color: Color, chip_size: Vector3, min_speed: float, max_speed: float, life: float) -> void:
	var sparks := CPUParticles3D.new()
	sparks.amount = count
	sparks.one_shot = true
	sparks.explosiveness = 1.0
	sparks.lifetime = life
	var aim := direction.normalized() if direction.length_squared() > 0.0001 else Vector3.UP
	sparks.direction = (aim + Vector3.UP * 0.7).normalized()
	sparks.spread = 42 if count > 8 else 34
	sparks.initial_velocity_min = min_speed
	sparks.initial_velocity_max = max_speed
	sparks.gravity = Vector3.DOWN * 5
	var chip := BoxMesh.new()
	chip.size = chip_size
	var gold := StandardMaterial3D.new()
	gold.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	gold.albedo_color = color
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
