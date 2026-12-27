extends Node3D

signal switched(cat)
var level_id := "fase1_casa_araxa"
var locked := false

const Kit := preload("res://ui/hud/ui_kit.gd")
const Cat := preload("res://gameplay/cat_actor.gd")
const Actor := preload("res://gameplay/cat_actor.tscn")
const BITS := {"attack": 1, "special": 2, "jump": 4, "meow": 8, "interact": 16}
const KEYS := {
	"move_forward": [KEY_W, KEY_UP], "move_back": [KEY_S, KEY_DOWN],
	"move_left": [KEY_A, KEY_LEFT], "move_right": [KEY_D, KEY_RIGHT],
	"swap": [KEY_TAB, KEY_R], "jump": [KEY_SPACE], "interact": [KEY_E],
	"meow": [KEY_F], "attack": [KEY_J], "special": [KEY_Q],
}

@onready var hud = $Overlay/HUD
@onready var rig = $Rig
@onready var world = $Interactions
@onready var fx = $Feedback
var spec := Kit.spec("characters.json")
var active: Cat
var partner: Cat
var ai := PartnerAI.new()
var swap_left := 0.0
var elapsed := 0.0
var lead := "bilili"
var coop ## net/stage_sync.gd when this match is open to a second player, null in solo
var remote := false ## host: the partner is played on the other device
var guest := false ## this device mirrors the host
var _holds := {}
var _recovery_wait := 0.0


func _ready() -> void:
	_bind_controls()
	var levels := Kit.spec("levels.json")
	var level := Kit.por_id(levels.levels, level_id)
	world.guest = guest
	world.setup($House, level, levels.prop_types, fx)
	active = _spawn(lead)
	partner = _spawn("ziluzinha" if lead == "bilili" else "bilili")
	ai.configure(spec.partner_ai)
	rig.touch_controls = hud.toque
	hud.define_modo_parceira("IA")
	hud.define_baratas(level.enemy_total)
	_focus()
	if not hud.toque_ativo and DisplayServer.get_name() != "headless":
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED


func _exit_tree() -> void:
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE


func _bind_controls() -> void:
	for action in KEYS:
		for code in KEYS[action]:
			var key := InputEventKey.new()
			key.physical_keycode = code
			if not InputMap.action_has_event(action, key):
				InputMap.action_add_event(action, key)
	for action in ["attack", "special"]:
		var button := InputEventMouseButton.new()
		button.button_index = MOUSE_BUTTON_LEFT if action == "attack" else MOUSE_BUTTON_RIGHT
		button.device = 0
		if not InputMap.action_has_event(action, button):
			InputMap.action_add_event(action, button)


func _spawn(id: String) -> Cat:
	var cat: Cat = Actor.instantiate()
	add_child(cat)
	cat.setup(Kit.gata(id), spec, fx)
	cat.guest = guest
	cat.global_transform = $House.get_node("marcadores/gatas/spawn_" + id).global_transform
	cat.reset_physics_interpolation()
	world.attach(cat)
	cat.cast.connect(_cast)
	return cat


func _cast(cat: Cat, key: String) -> void:
	if cat != active:
		return
	var skill: Dictionary = spec.abilities[key]
	if skill.input in ["special", "meow_hold"]:
		hud.inicia_recarga("special" if skill.input == "special" else "meow", skill.cooldown_s)
	elif key == "miado":
		hud.ativa_faro()


func _focus() -> void:
	rig.follow(active, spec.world.swap.camera_blend_s)
	hud.define_gata_ativa(active.id)
	for input in ["special", "meow_hold"]:
		var key := active.ability_for(input)
		hud.inicia_recarga("special" if input == "special" else "meow", active.cooldown.get(key, 0.0))
	_sync_hud()


func swap() -> bool:
	if remote or guest:
		return coop.ask_swap()
	if locked or partner.down > 0 or swap_left > 0.00001:
		return false
	exchange()
	fx.sound("troca_personagem", active.global_position)
	switched.emit(active)
	return true


func exchange() -> void:
	var previous := active
	active = partner
	partner = previous
	swap_left = spec.world.swap.cooldown_s
	_holds.clear()
	ai.reset()
	_focus()


func _sync_hud() -> void:
	for cat in [active, partner]:
		hud.define_vida(cat.id, cat.hp)
		hud.define_energia(cat.id, cat.energy)
	hud.sincroniza_zoomies(active.zoomies)
	hud.define_tempo(elapsed)
	hud.toque.mostra_interagir(world.can_interact(active))
	hud.toque.define_rotulo_interagir(world.interact_label(active))


func _physics_process(dt: float) -> void:
	if locked:
		return
	if guest:
		coop.mirror(dt)
		_sync_hud()
		return
	elapsed += dt
	swap_left = maxf(0, swap_left - dt)
	if Input.is_action_just_pressed("swap"):
		swap()
	var pressed := 0
	var released := 0
	for key in BITS:
		pressed |= BITS[key] if Input.is_action_just_pressed(key) else 0
		released |= BITS[key] if Input.is_action_just_released(key) else 0
	drive(active, read_move(), rig.yaw, pressed, released, _holds, dt)
	if remote:
		coop.drive_partner(dt)
	else:
		_follow(dt)
	_sync_hud()


func read_move() -> Vector2:
	return Input.get_vector("move_left", "move_right", "move_forward", "move_back")


## One tick of a cat played by a person, on this device or on the other one.
func drive(cat: Cat, move: Vector2, yaw: float, pressed: int, released: int, holds: Dictionary, dt: float) -> void:
	world.prepare(cat, move.rotated(-yaw))
	if pressed & BITS.attack:
		world.attack(cat)
	if pressed & BITS.special:
		cat.perform(cat.ability_for("special"))
	_hold(cat, "meow", spec.abilities[cat.ability_for("meow_hold")].params.charge_s, pressed, released, holds, dt)
	_hold(cat, "interact", 0.35, pressed, released, holds, dt)
	var buttons := Cat.JUMP if pressed & BITS.jump else 0
	if released & BITS.jump:
		buttons |= Cat.RELEASE
	cat.tick(move, yaw, buttons, dt)


func _hold(cat: Cat, key: String, threshold: float, pressed: int, released: int, holds: Dictionary, dt: float) -> void:
	if pressed & BITS[key]:
		holds[key] = 0.0
	if not holds.has(key):
		return
	holds[key] += dt
	var held: bool = holds[key] >= threshold
	if held or released & BITS[key]:
		holds.erase(key)
		if key == "meow":
			cat.perform(cat.ability_for("meow_hold") if held else "miado")
		else:
			world.interact(cat, held)


func _follow(dt: float) -> void:
	var start := partner.global_position
	var goal := active.global_position
	var offset := Vector3.UP * 0.2
	var ray := PhysicsRayQueryParameters3D.create(start + offset, goal + offset, partner.collision_mask)
	var space := get_world_3d().direct_space_state
	var clear := space.intersect_ray(ray).is_empty()
	var move := ai.follow(start, goal, clear, dt)
	# Wait beyond the swing of the door while Belinha moves the basket.
	if world.wait_for_door(partner):
		move = Vector2(0, 1) if start.z < 3.54 else Vector2.ZERO
	world.prepare(partner, move)
	# Round the handrail at either landing before turning onto the ramp.
	if level_id == "fase1_casa_araxa" and goal.z < 1.12 and start.z > 0.82 and goal.x < 5.65 and start.y > 2.75 and start.x > 5.56:
		move = Vector2(6.03 - start.x, 0.56 - start.z).normalized()
	elif level_id == "fase1_casa_araxa" and goal.z < 1.12 and start.z > 0.82 and goal.x > 1.34 and start.y < 0.13 and start.x < 2.3:
		move = Vector2(1.02 - start.x, 0.56 - start.z).normalized()
	var jump := 0
	if active.is_on_floor() and partner.is_on_floor() and partner.is_on_wall() and goal.y - start.y > 0.22 and not partner.crawling and start.distance_to(goal) > 1.16:
		jump = Cat.JUMP
	var delta_xz := Vector2(start.x - goal.x, start.z - goal.z)
	if delta_xz.length() < 0.56 and absf(start.y - goal.y) < 0.38 and not partner.crawling:
		move = delta_xz.normalized() * 0.52
	partner.tick(move, 0, jump, dt)
	_recovery_wait -= dt
	if ai.needs_recovery() and _recovery_wait <= 0 and partner.action == "":
		_recovery_wait = 0.2
		_recover(space)


func _hidden(point: Vector3, space: PhysicsDirectSpaceState3D) -> bool:
	var view: Camera3D = rig.camera
	var center := point + Vector3.UP * 0.2
	if not view.is_position_in_frustum(center):
		return true
	var line := PhysicsRayQueryParameters3D.create(view.global_position, center, 1)
	return not space.intersect_ray(line).is_empty()


func _recover(space: PhysicsDirectSpaceState3D) -> void:
	if not _hidden(partner.global_position, space) or not active.is_on_floor():
		return
	var query := PhysicsShapeQueryParameters3D.new()
	query.shape = partner.get_node("Body").shape
	query.collision_mask = partner.collision_mask
	for i in 16:
		var direction := Vector3.BACK.rotated(Vector3.UP, rig.yaw + i * TAU / 16)
		var point := active.global_position + direction * 1.45
		var ray := PhysicsRayQueryParameters3D.create(point + Vector3.UP * 0.4, point - Vector3.UP, partner.collision_mask)
		var floor_hit := space.intersect_ray(ray)
		if not floor_hit or floor_hit.normal.y < 0.75:
			continue
		point = floor_hit.position + Vector3.UP * 0.01
		query.transform = Transform3D(Basis.IDENTITY, point + Vector3.UP * 0.2)
		var line := PhysicsRayQueryParameters3D.create(active.global_position + Vector3.UP * 0.2, query.transform.origin, partner.collision_mask)
		if space.intersect_ray(line) or space.intersect_shape(query, 1) or not _hidden(point, space):
			continue
		if not world.allowed_recovery(partner, point):
			continue
		partner.global_position = point
		partner.velocity = Vector3.ZERO
		partner.reset_physics_interpolation()
		ai.reset()
		return
