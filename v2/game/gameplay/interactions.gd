extends Node3D

signal launched(cat, body)
signal unlatched
signal golden_found

const Cat := preload("res://gameplay/cat_actor.gd")
const EXCLUSIVE := 4

var house: Node3D
var fx
var props: Dictionary
var combat_enabled := false
var items := {}
var unlocked := false
var opened := false
var passage: Marker3D
var latch: Marker3D
var push: Marker3D
var door: AnimatableBody3D
var _access := {}
var _eating := {}
var guest := false ## co-op guest: plays the gesture, the host decides what it does
var bodies := {} ## network id -> loose object
var _body_serial := 0


func setup(stage: Node3D, level: Dictionary, types: Dictionary, feedback: Node3D) -> void:
	house = stage
	props = types
	fx = feedback
	door = house.get_node_or_null("porta_do_banheiro")
	opened = door == null
	if door:
		var puzzles := house.get_node("marcadores/puzzles")
		passage = puzzles.get_node("porta_do_banheiro_passagem")
		latch = puzzles.get_node("porta_do_banheiro_trinco")
		push = puzzles.get_node("porta_do_banheiro_empurrao")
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
	return [unlocked, opened, busy, gone]


func mirror(state: Array) -> void:
	unlocked = state[0]
	if state[1] and not opened:
		_open_door()
	var bit := 1
	for marker in items:
		items[marker].wait = -1.0 if state[2] & bit else 0.0
		items[marker].host_wait = items[marker].wait
		marker.visible = not state[3] & bit
		bit <<= 1


func _open_door() -> void:
	opened = true
	var tween := create_tween().set_process_mode(Tween.TWEEN_PROCESS_PHYSICS)
	tween.tween_property(door, "rotation:y", deg_to_rad(-97), 0.48)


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
	var mesh := MeshInstance3D.new()
	var snack := CylinderMesh.new()
	snack.top_radius = 0.048
	snack.bottom_radius = 0.06
	snack.height = 0.04
	snack.radial_segments = 6
	var mat := StandardMaterial3D.new()
	mat.albedo_color = Color("ffcb32") if marker.name == "petisco_dourado" else Color("dc8739")
	snack.material = mat
	mesh.mesh = snack
	mesh.position.y = 0.035
	marker.add_child(mesh)


func attach(cat: Cat) -> void:
	if _access and cat.id not in _access.values():
		cat.collision_mask |= EXCLUSIVE
	cat.impact.connect(_impact)


func _physics_process(dt: float) -> void:
	for item in items.values():
		if item.wait > 0:
			item.wait = maxf(0, item.wait - dt)


func allowed_recovery(cat: Cat, point: Vector3) -> bool:
	# No shortcut to the locked bathroom, even when following through a wall.
	return opened or cat.id == passage.get_meta("character") or not (
		point.y > 2.8 and point.z > door.position.z and point.x > 4.6 and point.x < 7.3)


func wait_for_door(cat: Cat) -> bool:
	return (unlocked and cat.id == passage.get_meta("character")
		and cat.position.z > door.position.z and cat.position.distance_to(latch.position) < 1.2
		and (not opened or door.rotation.y > -1.5))


func prepare(cat: Cat, move: Vector2) -> void:
	if opened or cat.id != passage.get_meta("character"):
		cat.set_crawl(false)
		return
	var p := cat.global_position
	var dx := passage.position.x - p.x
	var dz := door.position.z - p.z
	var near := absf(dz) < 0.43 and absf(dx) < 0.17 and absf(p.y - passage.position.y) < 0.08
	cat.set_crawl(near and cat.action == "" and (absf(dz) < 0.18 or move.y * dz > 0))
	if cat.crawling and dz < -0.125 and move.y > 0:
		# After clearing the frame, slide left around the basket behind the door.
		cat.velocity.x = -1.6
	elif cat.crawling and absf(dz) > 0.14:
		# Guide the capsule past the narrow jambs before it enters the opening.
		cat.velocity.x = clampf(dx * 22, -1.7, 1.7)
	if p.z > door.position.z + 0.18 and p.distance_to(latch.position) < 0.52 and not unlocked and not guest:
		unlocked = true
		unlatched.emit()
		fx.sound("prop_clink", p)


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
	return not opened and unlocked and cat.id == push.get_meta("character") and cat.global_position.distance_to(push.position) < 0.58


func can_interact(cat: Cat) -> bool:
	return _at_door(cat) or _near_item(cat) != null or _nearest_prop(cat, 0.55) != null


func interact(cat: Cat, held: bool) -> bool:
	if _at_door(cat):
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
				for body: RigidBody3D in house.get_node("objetos").get_children():
					var offset := body.global_position - pos
					if absf(offset.y) <= params.max_height_diff_m and offset.length() <= params.radius_m:
						_launch(cat, body, 3.5, true)
		"coelhinho":
			if beat == "impact":
				fx.sound(key, pos)
				if not combat_enabled:
					fx.effect("coelhinho", cat)
		"bote_aereo":
			fx.effect("arranhao", cat, true)
		"empurrao_pesado":
			if _at_door(cat):
				if guest:
					return
				_open_door()
				_launch(cat, house.get_node("objetos/cesto_roupa"), params.knockback_mps, false)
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
		direction = (direction + Vector3.UP * 0.32).normalized()
	launched.emit(cat, body)
	body.freeze = false
	body.continuous_cd = true
	body.sleeping = false
	var transfer := minf(1, 2.0 * cat.stats.mass_kg / (cat.stats.mass_kg + body.mass))
	body.apply_central_impulse(direction * speed * body.mass * transfer)
	fx.sound("prop_" + props[body.get_meta("prop_type")].sound, body.global_position)
