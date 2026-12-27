extends Node3D

signal launched(cat, body)
signal unlatched
signal door_opened
signal golden_found

const Cat := preload("res://gameplay/cat_actor.gd")
const EXCLUSIVE := 4

var house: Node3D
var fx
var props: Dictionary
var combat_enabled := false
var combat
const TREAT := preload("res://items/petisco.glb")
var items := {}
var unlocked := false
var opened := false
var passage: Marker3D
var latch: Marker3D
var push: Marker3D
var door: AnimatableBody3D
var _gate := {}
var _door_hint: Label3D
var _locked_rooms := {}
var _blockers := {}
var _door_room: String
var _stairs_room: String
var _stairs := {}
var _rope_ready := false
var _key_found := false
var _robot: Node3D
var _trigger: Marker3D
var stun_left := 0.0
var _access := {}
var _eating := {}
var guest := false ## co-op guest: plays the gesture, the host decides what it does
var bodies := {} ## network id -> loose object
var _body_serial := 0


func setup(stage: Node3D, level: Dictionary, types: Dictionary, feedback: Node3D) -> void:
	house = stage
	props = types
	fx = feedback
	for puzzle in level.get("puzzles", []):
		if not puzzle.has("mechanism"):
			continue
		for connection in level.connections:
			if connection.get("opened_by") == puzzle.id:
				_setup_gate(puzzle.mechanism, connection.to, level)
	opened = door == null
	var crate := house.get_node_or_null("objetos/caixote_solto")
	if crate:
		_blockers[crate] = 0.0
	for furniture in level.climbables:
		if furniture.access != "ambas":
			_access[furniture.id] = furniture.access
			var body := house.get_node("colisores").find_child(furniture.id, true, false)
			if body is StaticBody3D:
				_guard(body)
	for body in house.get_node("objetos").get_children():
		track(body)
	for marker in house.get_node("marcadores/itens").get_children():
		var kind := "petisquinho"
		if marker.name == "caixa_de_areia":
			kind = "litter"
		elif str(marker.name).begins_with("tigela"):
			kind = "tigela"
		else:
			_treat(marker)
		items[marker] = {"kind": kind, "wait": 0.0}


## Same order on both devices, so the ids match.
func track(body: RigidBody3D) -> void:
	var id := _body_serial
	_body_serial += 1
	bodies[id] = body
	if body.mass <= 2.5:
		body.continuous_cd = true
		get_parent().rig.ignore_prop(body)
	body.tree_exiting.connect(func(): bodies.erase(id))
	if guest:
		body.freeze_mode = RigidBody3D.FREEZE_MODE_KINEMATIC
		body.freeze = true


## What the guest needs to know about doors and items. Bit masks follow the item order.
func summary() -> Array:
	var busy := 0
	var gone := 0
	var bit := 1
	for marker in items:
		busy |= bit if items[marker].wait != 0 else 0
		gone |= 0 if marker.visible else bit
		bit <<= 1
	return [unlocked, opened, busy, gone, _stairs_room != "" and not _locked_rooms.has(_stairs_room)]


func mirror(state: Array) -> void:
	if state[0] and not unlocked and _gate.has("lever"):
		_lower_lever()
	unlocked = state[0]
	if state.size() > 4 and state[4] and _locked_rooms.has(_stairs_room):
		_lower_stairs()
	if state[1] and not opened:
		_open_door()
	var bit := 1
	for marker in items:
		items[marker].wait = -1.0 if state[2] & bit else 0.0
		items[marker].host_wait = items[marker].wait
		marker.visible = not state[3] & bit
		bit <<= 1


func _marker(id: String) -> Marker3D:
	return house.get_node("marcadores/puzzles/" + id)


func _setup_gate(config: Dictionary, room_id: String, level: Dictionary) -> void:
	for room in level.rooms:
		if room.id != room_id:
			continue
		var bounds: Array = room.bounds_m
		for story in level.floors:
			if story.floor_y == room.floor_y:
				var corner := Vector3(bounds[0], room.floor_y - 0.1, bounds[1])
				var size := Vector3(bounds[2] - bounds[0], story.ceiling_m + 0.1, bounds[3] - bounds[1])
				_locked_rooms[room_id] = AABB(corner, size)
				break
	if config.has("blocker"):
		var body := house.get_node("objetos/" + config.blocker)
		_blockers[body] = config.get("clear_z_m", 0.0)
	if config.has("stairs"):
		_stairs = config
		_stairs_room = room_id
		return
	_gate = config
	_door_room = room_id
	door = house.get_node(config.door)
	passage = _marker(config.passage)
	latch = _marker(config.latch)
	if config.has("push"):
		push = _marker(config.push)
	if config.has("obstacle"):
		_door_hint = Label3D.new()
		_door_hint.font_size = 38
		_door_hint.pixel_size = 0.0028
		_door_hint.billboard = BaseMaterial3D.BILLBOARD_ENABLED
		_door_hint.no_depth_test = true
		_door_hint.outline_size = 8
		_door_hint.outline_modulate = Color(0.12, 0.06, 0.02, 0.95)
		_door_hint.position = passage.global_position + Vector3.UP * 0.72
		_door_hint.hide()
		add_child(_door_hint)
	if config.has("hazard"):
		_robot = house.get_node("perigos/" + config.hazard)
		_trigger = _marker(config.trigger)


func _turn(body: Node3D, axis: String, angle: float) -> Tween:
	var tween := create_tween().set_process_mode(Tween.TWEEN_PROCESS_PHYSICS)
	tween.tween_property(body, "rotation:" + axis, angle, 0.48)
	return tween


func _open_door() -> void:
	opened = true
	unlocked = true
	if _door_hint:
		_door_hint.hide()
	_locked_rooms.erase(_door_room)
	var angle := deg_to_rad(_gate.open_deg) if _gate.has("open_deg") else float(door.get_meta("giro_y_aberta"))
	_turn(door, "y", angle).finished.connect(door_opened.emit)


func _guard(body: StaticBody3D) -> void:
	# Extend the restricted top above the highest jump, on a cat-only layer.
	var source: CollisionShape3D = body.get_child(0)
	var bounds := source.shape.get_debug_mesh().get_aabb()
	var guard := StaticBody3D.new()
	guard.collision_layer = EXCLUSIVE
	guard.collision_mask = 0
	add_child(guard)
	var collision := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = Vector3(bounds.size.x, 2.0, bounds.size.z)
	collision.shape = box
	guard.add_child(collision)
	guard.global_transform = source.global_transform.translated_local(bounds.get_center() + Vector3.UP * (bounds.size.y / 2 + 1))


func _treat(marker: Marker3D) -> void:
	var snack := TREAT.instantiate()
	marker.add_child(snack)
	if marker.name == "petisco_dourado":
		var gold := StandardMaterial3D.new()
		gold.albedo_color = Color("ffcb32")
		gold.metallic = 0.5
		for mesh in snack.find_children("*", "MeshInstance3D", true, false):
			mesh.material_override = gold


func visible_to(a: Node3D, b: Node3D) -> bool:
	var exclude: Array[RID] = []
	for actor in [a, b]:
		if actor is CollisionObject3D:
			exclude.append(actor.get_rid())
	for height in [0.06, 0.18]:
		var up := Vector3.UP * float(height)
		var ray := PhysicsRayQueryParameters3D.create(a.global_position + up, b.global_position + up, 1, exclude)
		if get_world_3d().direct_space_state.intersect_ray(ray).is_empty():
			return true
	return false


func cancel_eating(cat: Cat) -> void:
	if _eating.has(cat):
		items[_eating[cat]].wait = 0.0
		_eating.erase(cat)


func attach(cat: Cat) -> void:
	if _access and cat.id not in _access.values():
		cat.collision_mask |= EXCLUSIVE
	if _stairs:
		cat.floor_max_angle = deg_to_rad(50)
		cat.cast.connect(_stairs_cast)
	cat.impact.connect(_impact)


func _physics_process(dt: float) -> void:
	stun_left = maxf(0.0, stun_left - dt)
	# Bound separation impulses when a door pushes a small prop against a corner.
	if not guest:
		for body: RigidBody3D in bodies.values():
			if not body.freeze and not body.sleeping and body.continuous_cd and body.linear_velocity.length_squared() > 121:
				body.linear_velocity = body.linear_velocity.limit_length(11.0)
	for item in items.values():
		if item.wait > 0:
			item.wait = maxf(0, item.wait - dt)


func allowed_recovery(cat: Cat, point: Vector3) -> bool:
	for id in _locked_rooms:
		if _locked_rooms[id].has_point(house.to_local(point)):
			return (id == _door_room and _gate.get("crawl_into_room", false)
				and cat.id == passage.get_meta("character"))
	return true


func wait_for_door(cat: Cat) -> bool:
	return (unlocked and _gate.has("obstacle") and cat.id == passage.get_meta("character")
		and cat.position.z > door.position.z and cat.position.distance_to(latch.position) < 1.2
		and (not opened or door.rotation.y > -1.5))


func _update_door_hint(cat: Cat) -> void:
	if not _door_hint:
		return
	if opened:
		_door_hint.hide()
		return
	var stage := get_parent()
	if cat != stage.active:
		return
	var dist := cat.global_position.distance_to(passage.global_position)
	if dist > 2.6 or absf(cat.global_position.y - passage.global_position.y) > 0.6:
		_door_hint.hide()
		return
	_door_hint.show()
	if unlocked:
		_door_hint.text = "EMPURRE! (E / Usar)" if cat.id == push.get_meta("character") else "Belinha: empurre a porta!"
		_door_hint.modulate = Color("80ed99")
		_door_hint.position = push.global_position + Vector3.UP * 0.72
	else:
		_door_hint.text = "Passe por baixo!" if cat.id == passage.get_meta("character") else "Zilu: passe por baixo!"
		_door_hint.modulate = Color("ffe77d")
		_door_hint.position = passage.global_position + Vector3.UP * 0.72


func prepare(cat: Cat, move: Vector2) -> void:
	_update_door_hint(cat)
	if not passage or cat.id != passage.get_meta("character") or (opened and not _robot and not _gate.has("lever")):
		cat.set_crawl(false)
		return
	var p := cat.global_position
	var along := Vector3.RIGHT if _gate.axis == "x" else Vector3.BACK
	var across := Vector3.BACK if _gate.axis == "x" else Vector3.RIGHT
	var cross := (passage.global_position - p).dot(across)
	var dir := Vector3(move.x, 0, move.y).dot(along)
	var gap := (door.global_position - p).dot(along)
	var wide_gap := not _robot and not _gate.has("lever")
	var cross_limit := 0.42 if wide_gap else 0.17
	var near := absf(p.y - passage.global_position.y) < (0.14 if wide_gap else 0.09) and absf(cross) < cross_limit
	if _robot:
		# The panel runs alongside the door. Stay small on the way back, too.
		var offset := (p - passage.position).dot(along)
		near = near and offset <= 0.12 and offset >= (latch.position - passage.position).dot(along) - 0.2
	else:
		if _gate.has("lever"):
			gap = (passage.position - p).dot(along) + _gate.duct_length_m
		var reach_gap := 0.56 if wide_gap else 0.43
		var hold_gap := 0.30 if wide_gap else 0.18
		var moving_in := (dir * gap > -0.05) if wide_gap else (dir * gap > 0)
		near = near and absf(gap) < reach_gap and (absf(gap) < hold_gap or moving_in)
	cat.set_crawl(near and cat.action == "")
	if cat.crawling:
		if _gate.has("obstacle") and gap < -0.10 and dir > -0.05:
			cat.velocity.x = -1.6
			cat.global_position.x = move_toward(cat.global_position.x, latch.global_position.x, 0.015)
		elif wide_gap and absf(gap) < 0.48:
			cat.velocity += across * (clampf(cross * 22, -1.7, 1.7) - cat.velocity.dot(across))
			if absf(cross) > 0.025 and (dir * gap > -0.05 or absf(gap) < 0.22):
				cat.global_position += across * clampf(cross * 0.25, -0.035, 0.035)
		elif absf(gap) > 0.14 or _robot:
			cat.velocity += across * (clampf(cross * 22, -1.7, 1.7) - cat.velocity.dot(across))
	if guest:
		return
	if _gate.has("lever"):
		# The wire is in a blind shaft below the pipe. Climb back out after the drop.
		if p.distance_to(latch.position) < 0.72 and unlocked and not opened:
			_open_door()
		if gap < 0 and p.x < door.position.x and p.y < latch.position.y and absf(cross) < 0.52:
			cat.global_position = passage.global_position
			cat.velocity = Vector3.ZERO
			cat.reset_physics_interpolation()
		return
	var latch_radius := 0.95 if wide_gap else 0.52
	if opened or unlocked or absf(p.y - latch.global_position.y) > 0.45 or p.distance_to(latch.global_position) >= latch_radius:
		return
	if _robot:
		if stun_left > 0 and cat.crawling:
			_open_door()
	elif gap < (-0.10 if wide_gap else -0.18):
		if _gate.has("obstacle"):
			unlocked = true
			unlatched.emit()
			fx.sound("prop_clang", latch.global_position)
			fx.sound("prop_clink", p)
			fx.effect("petisco_coleta", latch)
		elif _key_found:
			_open_door()


func _stairs_cast(cat: Cat, key: String) -> void:
	var jump := _marker(_stairs.jump)
	if key == jump.get_meta("ability") and cat.id == jump.get_meta("character") and cat.position.distance_to(jump.position) < 1.2:
		_rope_ready = true


func _slam(cat: Cat, key: String, params: Dictionary) -> void:
	if guest:
		return
	if _robot and not opened and cat.id == _trigger.get_meta("character") and key == _trigger.get_meta("ability"):
		var offset := cat.global_position - _robot.global_position
		if absf(offset.y) <= params.max_height_diff_m and offset.length() <= params.radius_m and visible_to(cat, _robot):
			stun_left = _gate.stun_s
	if _rope_ready and _locked_rooms.has(_stairs_room):
		var rope := _marker(_stairs.rope)
		if key == rope.get_meta("ability") and cat.id == rope.get_meta("character") and cat.position.distance_to(rope.position) <= params.radius_m:
			_lower_stairs()


func _lower_stairs() -> void:
	var stairs := house.get_node(_stairs.stairs)
	_turn(stairs, "z", stairs.get_meta("giro_z_baixada"))
	house.get_node(_stairs.link).enabled = true
	_locked_rooms.erase(_stairs_room)


func _lower_lever() -> void:
	unlocked = true
	var lever := house.get_node(_gate.lever)
	_turn(lever, "z", lever.get_meta("giro_z_baixada"))


func _near_item(cat: Cat) -> Marker3D:
	var nearest: Marker3D
	var best := INF
	for marker: Marker3D in items:
		if items[marker].wait != 0 or _access.get(marker.get_meta("on", ""), cat.id) != cat.id:
			continue
		var distance := cat.global_position.distance_to(marker.position)
		var key := "cavar_areia" if items[marker].kind == "litter" else "comer"
		if distance < best and distance <= cat.data.abilities[key].params.range_m:
			nearest = marker
			best = distance
	return nearest


func _at_door(cat: Cat) -> bool:
	if not push or opened or cat.id != push.get_meta("character"):
		return false
	var can_push := not unlocked if _gate.has("lever") else unlocked
	var reach := 1.15 if not _gate.has("lever") else 0.58
	return can_push and absf(cat.global_position.y - push.global_position.y) < 0.45 and cat.global_position.distance_to(push.global_position) < reach


func _armored_enemy(cat: Cat):
	if not combat_enabled or not combat or "empurrao_pesado" not in cat.sheet.abilities:
		return null
	for enemy in combat.enemies:
		if not is_instance_valid(enemy) or enemy.dead or enemy.target.state != "blindada":
			continue
		var diff: Vector3 = enemy.global_position - cat.global_position
		if absf(diff.y) <= 0.45 and diff.slide(Vector3.UP).length() <= 0.85:
			return enemy
	return null


func _blocker(cat: Cat) -> RigidBody3D:
	if "empurrao_pesado" in cat.sheet.abilities:
		for body in _blockers:
			if body.position.distance_to(cat.position) < 0.95:
				return body
	return null


func _move_blocker(body: RigidBody3D) -> void:
	var goal := house.get_node("marcadores/objetos/destino_" + str(body.name))
	var slide := create_tween().set_process_mode(Tween.TWEEN_PROCESS_PHYSICS)
	slide.tween_property(body, "position", goal.position, 0.45)
	# The attic chest must also slide sideways to clear the narrow opening.
	if _blockers[body] != 0:
		slide.tween_property(body, "position:z", goal.position.z + _blockers[body], 0.4)
	_blockers.erase(body)


func can_interact(cat: Cat) -> bool:
	return _at_door(cat) or _blocker(cat) != null or _armored_enemy(cat) != null or _near_item(cat) != null or _nearest_prop(cat, 0.55) != null


func interact_label(cat: Cat) -> String:
	if _at_door(cat) or _blocker(cat) != null:
		return "Empurrar"
	if _armored_enemy(cat) != null:
		return "Virar"
	return "Usar"


func interact(cat: Cat, held: bool) -> bool:
	if _at_door(cat):
		return cat.perform(push.get_meta("ability"))
	if _blocker(cat):
		return cat.perform("empurrao_pesado")
	if _armored_enemy(cat) != null:
		return cat.perform("empurrao_pesado")
	var marker := _near_item(cat)
	if marker:
		var item: Dictionary = items[marker]
		if item.kind == "litter":
			if not cat.perform("cavar_areia"):
				return false
			item.wait = cat.data.status_effects.zoomies.litter_box_recharge_s + cat.data.abilities.cavar_areia.params.duration_s
		else:
			if not cat.perform("comer"):
				return false
			_eating[cat] = marker
			item.wait = -1.0
		var toward := marker.position - cat.global_position
		cat.rotation.y = atan2(toward.x, toward.z)
		return true
	if held and "empurrao_pesado" in cat.sheet.abilities:
		return cat.perform("empurrao_pesado")
	return cat.perform("derrubar_com_pata")


func attack(cat: Cat) -> void:
	if not cat.is_on_floor():
		cat.perform(cat.ability_for("attack_in_air"))
		return
	var swat := cat.ability_for("attack_near_prop")
	if swat:
		var prop := _nearest_prop(cat, cat.data.abilities[swat].params.range_m, true)
		if prop and cat.perform(swat):
			var aim := prop.global_position - cat.global_position
			cat.rotation.y = atan2(aim.x, aim.z)
			return
	cat.perform(cat.ability_for("attack"))


func _nearest_prop(cat: Cat, reach: float, light_only := false) -> RigidBody3D:
	var nearest: RigidBody3D
	var origin := cat.global_position + Vector3.UP * 0.19
	for body: RigidBody3D in house.get_node("objetos").get_children():
		if light_only and body.mass > cat.data.abilities.tapa_arremessador.params.max_prop_mass_kg:
			continue
		var distance := origin.distance_to(body.global_position)
		if distance <= reach:
			reach = distance
			nearest = body
	return nearest


func _eat(cat: Cat) -> void:
	if not _eating.has(cat):
		return
	var marker: Marker3D = _eating[cat]
	_eating.erase(cat)
	var item: Dictionary = items[marker]
	if guest:
		item.wait = item.get("host_wait", 0.0)
		return
	fx.actor = null
	var food: Dictionary = cat.data.consumables[item.kind]
	cat.hp = minf(cat.stats.hp, cat.hp + food.hp)
	cat.energy = minf(cat.data.world.energy.max, cat.energy + food.energy)
	fx.sound("comer_tigela", cat.global_position)
	if food.respawn_s == null:
		marker.hide()
		if marker.name == "petisco_dourado":
			golden_found.emit()
		fx.effect("petisco_coleta", cat)
	else:
		item.wait = food.respawn_s


func _impact(cat: Cat, key: String, beat: String) -> void:
	var pos := cat.global_position
	var params: Dictionary = cat.data.abilities[key].params
	match key:
		"comer":
			_eat(cat)
		"miado":
			fx.sound("miado_" + cat.id, pos)
			if not combat_enabled:
				fx.effect("faro_bigodes", cat)
		"miado_sonico_grave", "miado_sonico_agudo":
			fx.sound(key, pos)
			fx.effect("miado_sonico_grave" if key.ends_with("grave") else "miado_sonico", cat)
		"barrigada_sismica":
			if beat == "impact":
				fx.sound(key, pos)
				fx.effect("barrigada", cat)
				_slam(cat, key, params)
				var stage := get_parent()
				if stage.active.global_position.distance_to(pos) <= params.shake_radius_m:
					stage.rig.shake_left = 0.2
				for body: RigidBody3D in house.get_node("objetos").get_children():
					var offset := body.global_position - pos
					if absf(offset.y) <= params.max_height_diff_m and offset.length() <= params.radius_m and visible_to(cat, body):
						_launch(cat, body, 3.5, true)
		"coelhinho":
			if beat == "impact":
				fx.sound(key, pos)
				if not combat_enabled:
					fx.effect("coelhinho", cat)
		"bote_aereo":
			fx.effect("arranhao", cat, true)
		"empurrao_pesado":
			if guest:
				return
			var blocker := _blocker(cat)
			if blocker:
				_move_blocker(blocker)
			elif _at_door(cat):
				if _gate.has("lever"):
					_lower_lever()
				else:
					_open_door()
					_launch(cat, house.get_node("objetos/" + _gate.obstacle), params.knockback_mps, false)
			else:
				var body := _nearest_prop(cat, params.range_m)
				if body and body.mass <= params.max_prop_mass_kg:
					_launch(cat, body, params.knockback_mps, false)
		"tapa_arremessador":
			fx.sound(key, pos)
			_launch(cat, _nearest_prop(cat, params.range_m, true), params.launch_speed_mps, true)
		"unhada_dupla", "arranhao_veloz", "derrubar_com_pata":
			fx.sound("unhada_arranhao", pos)
			fx.effect("arranhao", cat, true, {"espelhado": beat == "hit_2"})
			var nudge: Dictionary = cat.data.abilities.derrubar_com_pata.params
			_launch(cat, _nearest_prop(cat, params.range_m, true), nudge.nudge_speed_mps, false)


func _launch(cat: Cat, body: RigidBody3D, speed: float, lift: bool) -> void:
	if not body or guest:
		return
	fx.actor = null
	var direction := body.global_position - cat.global_position
	direction.y = 0
	direction = direction.normalized() if direction.length_squared() > 0.001 else cat.basis.z
	if lift:
		var lift_ratio := 0.32
		if cat.action == "tapa_arremessador" or is_equal_approx(speed, cat.data.abilities.tapa_arremessador.params.launch_speed_mps):
			lift_ratio = 0.075
			if combat:
				var best := cos(deg_to_rad(cat.data.abilities.tapa_arremessador.params.aim_assist_deg))
				var forward := direction
				for enemy in combat.targets():
					var offset: Vector3 = enemy.global_position - body.global_position
					if absf(offset.y) > 0.45 or offset.length() > 4.0:
						continue
					var aim := offset.slide(Vector3.UP).normalized()
					var score := forward.dot(aim)
					if score >= best and visible_to(body, enemy):
						best = score
						direction = aim
		direction = (direction + Vector3.UP * lift_ratio).normalized()
	if body.name == _gate.get("key_prop", ""):
		_key_found = true
	launched.emit(cat, body)
	body.freeze = false
	body.continuous_cd = true
	body.sleeping = false
	var transfer := minf(1, 2.0 * cat.stats.mass_kg / (cat.stats.mass_kg + body.mass))
	body.apply_central_impulse(direction * speed * body.mass * transfer)
	fx.sound("prop_" + props[body.get_meta("prop_type")].sound, body.global_position)
