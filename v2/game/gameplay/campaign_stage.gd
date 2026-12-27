extends "res://gameplay/stage_controller.gd"

signal completed(run: Dictionary)
signal retry
signal pause_requested

const Dialogue := preload("res://gameplay/dialogue_director.gd")
const Combat := preload("res://gameplay/combat.gd")
var dialogue := Dialogue.new()
var combat := Combat.new()
var finished := false
var level: Dictionary
var audio
var db: SpecDatabase
var pause_button := Button.new()
var won := false


func configure(source: PackedScene, info: Dictionary, database: SpecDatabase, director) -> void:
	level = info
	level_id = info.id
	audio = director
	db = database
	var house := source.instantiate()
	house.name = "House"
	add_child(house)


func _ready() -> void:
	super()
	if not guest:
		_navigation()
	add_child(dialogue)
	dialogue.setup(self, audio)
	add_child(combat)
	combat.setup(self, db)
	if level.boss:
		rig.yaw = 0
	pause_button.text = "Ⅱ"
	pause_button.tooltip_text = "Pausa (Esc)"
	pause_button.add_theme_font_size_override("font_size", 24)
	pause_button.add_theme_stylebox_override("normal", Kit.caixa(Kit.MADEIRA, Kit.OURO, 3, 16, 1))
	pause_button.position = Vector2(955 if level.boss else 805, 20)
	pause_button.size = Vector2(58, 56)
	pause_button.focus_mode = Control.FOCUS_NONE
	$Overlay.add_child(pause_button)
	pause_button.pressed.connect(pause_requested.emit)
	dialogue.closed.connect(_after_scene)
	if guest:
		freeze_controls(true) # until the host's state arrives
	dialogue.scene(level.dialogues.intro)


func _navigation() -> void:
	if $House.find_children("*", "NavigationRegion3D", true, false):
		return
	var region := NavigationRegion3D.new()
	var mesh := NavigationMesh.new()
	mesh.cell_size = 0.05
	mesh.cell_height = 0.05
	mesh.agent_radius = 0.1
	mesh.agent_height = 0.2
	mesh.agent_max_climb = 0.1
	mesh.geometry_parsed_geometry_type = NavigationMesh.PARSED_GEOMETRY_STATIC_COLLIDERS
	mesh.geometry_source_geometry_mode = NavigationMesh.SOURCE_GEOMETRY_GROUPS_WITH_CHILDREN
	mesh.geometry_source_group_name = &"d2_floor"
	$House.add_to_group(&"d2_floor")
	region.navigation_mesh = mesh
	add_child(region)
	region.bake_navigation_mesh(false)
	# The runtime bake includes the closed door. Rebuild once it has swung clear.
	world.door_opened.connect(func(): region.bake_navigation_mesh(false))


func exchange() -> void:
	# Local swaps and LAN trades both change control here.
	combat.end_grab(true)
	for cat in [active, partner]:
		if cat.action == "coelhinho": # Still in startup, before the first kick.
			cat.action = ""
	super()


func freeze_controls(value: bool) -> void:
	locked = value
	pause_button.visible = not value
	rig.set_process_input(not value)
	hud.modo_cinema(value)
	for enemy in combat.enemies:
		enemy.noise.stream_paused = value
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE if value or hud.toque_ativo or DisplayServer.get_name() == "headless" else Input.MOUSE_MODE_CAPTURED


func dialogue_done(key: String) -> void:
	if not combat.boss:
		return
	match key:
		"fase5_abertura":
			combat.boss.present()
		"chefao_apresentacao":
			combat.boss.finish_intro()
		"chefao_derrota":
			win()


func _physics_process(dt: float) -> void:
	if locked:
		return
	super(dt)
	if locked:
		return
	if guest:
		combat.mirror(dt)
	else:
		combat.update(dt)
	if not finished:
		audio.zoom(active.zoomies > 0 or partner.zoomies > 0)


func win() -> void:
	if finished:
		return
	finished = true
	freeze_controls(true)
	audio.zoom(false)
	for enemy in combat.enemies:
		enemy.noise.stop()
	for cat in [active, partner]:
		var spot := get_node_or_null("House/marcadores/gatas/vitoria_" + cat.id)
		if spot:
			cat.global_transform = spot.global_transform
			cat.reset_physics_interpolation()
		cat.animation.play("victory", 0.15)
	if combat.boss:
		combat.boss.bar.esconde_barra()
		var shot := get_node_or_null("House/marcadores/cutscene/vitoria_camera") as Marker3D
		if shot:
			var camera := Camera3D.new()
			shot.add_child(camera)
			camera.fov = shot.get_meta("fov")
			camera.look_at(shot.get_meta("alvo"))
			camera.make_current()
	else:
		var zilu = active if active.id == "ziluzinha" else partner
		rig.follow(zilu, 0.25)
		rig.yaw = 1.3 if level_id == "fase1_casa_araxa" else rig.yaw
		rig.pitch = -0.16
	await get_tree().create_timer(1.2, false).timeout
	if is_inside_tree():
		dialogue.scene(level.dialogues.outro)


func _after_scene(key: String) -> void:
	if key == level.dialogues.outro and not won and not guest:
		won = true
		completed.emit({"completed": true, "time_s": elapsed, "damage_taken": combat.damage,
			"golden_found": combat.golden, "kills": combat.defeated})
