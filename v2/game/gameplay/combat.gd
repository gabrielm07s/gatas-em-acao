extends Node

const Enemy := preload("res://gameplay/enemy_actor.tscn")
const Boss := preload("res://gameplay/boss_actor.tscn")
const Kit := preload("res://ui/hud/ui_kit.gd")

var resolver := CombatResolver.new()
var stage
var fx
var data: Dictionary
var enemies: Array = []
var boss
var defeated := 0
var damage := 0.0
var golden := false
var shots := {}
var clouds := []
var protection := {}
var scent := 0.0
var _ping := 0.0
var _last_meow := {}
var _pounce := {}
var guest := false
var _serial := 0
var _prey
var _kicker
var _next_kick := 0
var _grab_start := 0.0
var _kick_fx: Node3D


func setup(host, db: SpecDatabase) -> void:
	stage = host
	fx = host.fx
	guest = host.guest
	data = db.get_enemy_data()
	resolver.setup(db)
	for cat in [stage.active, stage.partner]:
		cat.impact.connect(_impact)
		cat.cast.connect(_cast)
		protection[cat] = 0.0
	stage.world.combat_enabled = true
	stage.world.combat = self
	stage.world.launched.connect(_launch)
	stage.world.golden_found.connect(func(): golden = true)
	if stage.level.boss:
		boss = Boss.instantiate()
		add_child(boss)
		boss.start(self, db, Kit.por_id(data.bosses, stage.level.boss))
	else:
		for group in stage.level.enemies:
			for coords in group.get("positions", []):
				spawn(group.enemy_id, Vector3(coords[0], coords[1], coords[2]))
		for marker in stage.get_node("House/marcadores/baratas").get_children():
			if enemies.size() >= stage.level.enemy_total:
				break
			spawn(marker.get_meta("enemy_id"), marker.global_position)
		stage.hud.define_baratas(enemies.size())


func spawn(id: String, pos: Vector3):
	var actor = Enemy.instantiate()
	add_child(actor)
	actor.setup(self, Kit.por_id(data.enemies, id), pos + Vector3.UP * 0.01)
	var region := stage.get_node_or_null("House/navegacao/navegacao_baratas") as NavigationRegion3D
	if region and region.enabled:
		actor.agent.navigation_layers = region.navigation_layers
	actor.net_id = _serial
	_serial += 1
	enemies.append(actor)
	return actor


func targets() -> Array:
	var list := enemies.filter(func(e): return is_instance_valid(e))
	if boss and boss.machine.get_phase() == "combat":
		list.append(boss)
	return list


func visible_to(a, b) -> bool:
	return stage.world.visible_to(a, b)


func other(cat):
	return stage.partner if cat == stage.active else stage.active


## The cat an enemy goes after: always one played by a person.
func quarry(from: Vector3):
	if not stage.remote or stage.partner.down > 0:
		return stage.active
	if stage.active.down > 0:
		return stage.partner
	return stage.active if from.distance_squared_to(stage.active.position) <= from.distance_squared_to(stage.partner.position) else stage.partner


func nearest(cat, reach: float):
	var found
	for enemy in targets():
		var distance: float = cat.global_position.distance_to(enemy.global_position)
		if distance <= reach:
			reach = distance
			found = enemy
	return found


func _cast(cat, key: String) -> void:
	if key == "barrigada_sismica":
		var group := targets().filter(func(e):
			return e.sheet.id == "barata_comum" and e.position.distance_to(cat.position) <= 1.6 and visible_to(cat, e))
		if group.size() >= 3:
			for enemy in group:
				enemy.flee = 0.35
	if key in ["coelhinho", "bote_aereo"]:
		var prey = nearest(cat, cat.data.abilities[key].params.range_m)
		if prey and visible_to(cat, prey):
			if key == "bote_aereo":
				_pounce[cat] = prey
			var aim: Vector3 = prey.position - cat.position
			cat.rotation.y = atan2(aim.x, aim.z)


func _impact(cat, key: String, beat: String) -> void:
	fx.actor = null
	if stage.finished or beat == "recover":
		return
	var ability: Dictionary = stage.spec.abilities[key]
	var params: Dictionary = ability.params
	if key == "miado":
		if stage.remote and cat == stage.partner:
			return # The Faro belongs to whoever meowed: the other device draws it.
		if boss:
			fx.effect("faro_bigodes", cat, false, {"direcao": boss.position - cat.position})
		scent = stage.spec.status_effects.faro_de_bigodes.duration_s
		_ping = 0
		return
	if guest:
		return # Damage waits for the host.
	if not ability.damage_type or ability.damage_type == "prop_impact":
		return # Damage is applied when the launched body reaches the enemy.
	var attack := key
	var origin: Vector3 = cat.position
	var reach: float = params.get("radius_m", params.get("range_m", 0.7))
	var arc: float = params.get("arc_deg", 360)
	if ability.damage_type == "sonic":
		var duet: Dictionary = stage.spec.status_effects.dueto_sonico
		var friend = other(cat)
		if stage.elapsed - _last_meow.get(friend, -10.0) <= duet.window_s:
			attack = "dueto_sonico"
			_last_meow.clear()
			reach = duet.radius_m
			arc = 360
			origin = cat.position.lerp(friend.position, 0.5)
			fx.sound(attack, origin)
			fx.effect(attack, cat).global_position = origin
			for gas in clouds.duplicate():
				if origin.distance_to(gas.pos) <= reach:
					if is_instance_valid(gas.fx):
						gas.fx.stop()
					clouds.erase(gas)
		else:
			_last_meow[cat] = stage.elapsed
			if cat == stage.active and not stage.remote:
				friend.perform(friend.ability_for("meow_hold"))
	var candidates := targets()
	if key == "bote_aereo":
		var prey = _pounce.get(cat)
		_pounce.erase(cat)
		if is_instance_valid(prey) and prey in candidates:
			candidates = [prey]
	candidates.sort_custom(func(a, b): return a.position.distance_squared_to(origin) < b.position.distance_squared_to(origin))
	for enemy in candidates:
		var diff: Vector3 = enemy.global_position - cat.global_position
		var distance := diff.length()
		var allowance := 0.55 if enemy == boss else 0.1
		if key == "barrigada_sismica":
			if absf(diff.y) > params.max_height_diff_m + 0.10:
				continue
			distance = diff.slide(Vector3.UP).length()
			allowance = 0.25
		elif ability.damage_type == "push" and enemy != boss:
			distance = diff.slide(Vector3.UP).length()
			allowance = 0.35
		if distance > reach + allowance or not visible_to(cat, enemy):
			continue
		if arc < 360 and cat.basis.z.dot(diff.slide(Vector3.UP).normalized()) < cos(deg_to_rad(arc * 0.5)):
			continue
		var hit := {"golpe": attack, "distance_m": distance}
		if beat.begins_with("hit_"):
			hit.combo = int(beat.right(1)) - 1
		if key == "coelhinho":
			_start_grab(cat, enemy, hit)
			return
		var result := resolve(enemy, hit, cat)
		if key == "bote_aereo" and result.get("dano_aplicado", 0) > 0:
			cat.velocity.y = sqrt(2 * stage.spec.world.gravity_mps2 * params.bounce_height_on_hit_m)
		if ability.damage_type == "pounce":
			break
	if key == "coelhinho":
		cat.energy = minf(stage.spec.world.energy.max, cat.energy + params.energy_refund_on_miss)


func _start_grab(cat, enemy, hit: Dictionary) -> void:
	hit.combo = 0
	var result := resolve(enemy, hit, cat)
	if result.get("bloqueado", true) or cat.action != "coelhinho" or enemy.dead:
		return
	_kicker = cat
	_prey = enemy
	_next_kick = 1
	_grab_start = stage.elapsed
	if enemy != boss:
		var offset: Vector3 = (enemy.global_position - cat.global_position).slide(Vector3.UP)
		cat.rotation.y = atan2(offset.x, offset.z)
		cat.move_and_collide(offset.limit_length(maxf(0, offset.length() - 0.2)))
		enemy.grab(cat)
	_kick_fx = fx.effect("coelhinho", cat, true)


func end_grab(cancel := false) -> void:
	if is_instance_valid(_prey) and _prey != boss:
		_prey.release()
	if cancel:
		if _kicker and _kicker.action == "coelhinho":
			_kicker.action = ""
		if is_instance_valid(_kick_fx):
			_kick_fx.stop()
	_prey = null
	_kicker = null
	_kick_fx = null


func _advance_grab() -> void:
	if not _kicker:
		return
	if not is_instance_valid(_prey) or _prey.dead or _kicker.down > 0 or _kicker.action != "coelhinho":
		end_grab(true)
		return
	var skill: Dictionary = stage.spec.abilities.coelhinho
	# Absolute deadlines avoid accumulating a frame of rounding on every kick.
	while stage.elapsed - _grab_start >= _next_kick * skill.params.kick_interval_s:
		var result := resolve(_prey, {"golpe": "coelhinho", "combo": _next_kick}, _kicker)
		_next_kick += 1
		if result.get("bloqueado", true) or result.morreu or _next_kick >= skill.damage_by_hit.size():
			end_grab(result.get("bloqueado", true) or _next_kick < skill.damage_by_hit.size())
			return


func resolve(enemy, hit: Dictionary, cat) -> Dictionary:
	if enemy.dead or stage.finished or (enemy == boss and boss.machine.get_phase() != "combat"):
		return {}
	hit.attacker = cat.id
	hit.zoomies = cat.zoomies > 0
	var target: Dictionary = boss.machine.get_target() if enemy == boss else enemy.target
	var result := resolver.resolve(hit, target)
	if not result.valido:
		push_error("CombatResolver: " + result.erro)
		return {}
	# The actor plays attack feedback at the clip event. Defense feedback belongs to the target.
	if result.bloqueado:
		fx.sound(result.evento_som, enemy.global_position)
		fx.effect(result.evento_vfx, enemy)
		stage.dialogue.hint(enemy.sheet)
	if result.carapaca_quebrou and enemy != boss:
		fx.sound("prop_crash", enemy.global_position)
		enemy.polish.crack(enemy.global_position - cat.global_position)
		stage.dialogue.bark("combo_da_dupla")
	elif result.estado_novo == "virada" and result.estado_anterior != "virada" and enemy != boss:
		fx.sound("prop_thud", enemy.global_position)
		enemy.polish.flip()
	if result.retaliacao:
		var response: Dictionary = result.retaliacao
		hurt(cat, response.damage)
		if response.effect == "solta_agarrao":
			cat.action = ""
		if result.repelido_por_toxina:
			var away: Vector3 = (cat.position - enemy.position).slide(Vector3.UP).normalized()
			cat.action = ""
			cat.velocity = away * 4.0 + Vector3.UP * 1.8
			cloud(enemy.position, response.radius_m, 4.0 if response.effect == "nuvem_toxica" else 0.7)
	if result.dano_aplicado > 0:
		if not (result.carapaca_quebrou and enemy != boss):
			enemy.polish.hit(enemy.global_position - cat.global_position)
		if hit.get("golpe") in ["ataque_basico", "arranhao_veloz", "unhada_dupla", "bote_aereo"]:
			cat.polish.pause_left = cat.polish.HIT_STOP
	enemy.accept(result)
	return result


func _launch(cat, body: RigidBody3D) -> void:
	fx.actor = null
	var material: Dictionary = stage.world.props[body.get_meta("prop_type")]
	shots[body] = {"cat":cat, "last":body.position, "left":3.0, "hit":[]}
	for enemy in enemies:
		var delta: Vector3 = body.position - enemy.position
		if absf(delta.y) <= 1.05 and delta.length() <= material.noise_radius_m:
			if enemy.target.state == "entocada" or visible_to(enemy, body):
				resolve(enemy, {"event":"barulho_de_objeto"}, cat)


func _projectiles(dt: float) -> void:
	for body in shots.keys():
		var shot: Dictionary = shots[body]
		shot.left -= dt
		if not is_instance_valid(body) or shot.left <= 0 or body.sleeping:
			shots.erase(body)
			continue
		if body.linear_velocity.length() < 0.4:
			continue
		for enemy in targets():
			if enemy.get_instance_id() in shot.hit:
				continue
			var center: Vector3 = enemy.position + Vector3.UP * (0.45 if enemy == boss else 0.07)
			var point := Geometry3D.get_closest_point_to_segment(center, shot.last, body.position)
			if point.distance_to(center) <= (0.65 if enemy == boss else 0.24):
				shot.hit.append(enemy.get_instance_id())
				resolve(enemy, {"golpe":"objeto_arremessado", "prop_type":body.get_meta("prop_type")}, shot.cat)
		shot.last = body.position


func killed(enemy) -> void:
	enemies.erase(enemy)
	defeated += 1
	fx.sound("barata_abate", enemy.position)
	fx.effect("barata_abate", enemy)
	if not boss:
		stage.hud.define_baratas(enemies.size())
		_ping = 0
		if enemies.is_empty():
			stage.win()


func cloud(pos: Vector3, radius: float, seconds: float, dps := 4.0) -> void:
	if guest:
		return
	var gas = fx.effect("nuvem_toxica", stage.active, false, {"raio":radius})
	gas.global_position = pos
	clouds.append({"pos":pos, "radius":radius, "left":seconds, "tick":1.0, "fx":gas, "dps":dps})
	fx.sound("barata_nuvem_toxica", pos)


func hurt(cat, amount: float) -> void:
	if guest or stage.locked or cat.down > 0 or protection[cat] > 0:
		return
	if cat.action != "" and "invulnerable" in stage.spec.abilities[cat.action].get("flags", []):
		return
	if cat == stage.active or stage.remote:
		damage += minf(amount, cat.hp)
	else:
		amount *= stage.spec.partner_ai.damage_taken_multiplier
	cat.hp = maxf(cat.hp - amount, 0)
	protection[cat] = stage.spec.world.invulnerability_after_hit_s
	fx.sound("dano_gata", cat.position)
	if cat.hp > 0:
		cat.animation.play("hurt", 0.05)
		return
	cat.down = stage.spec.world.knockout.respawn_s
	stage.world.cancel_eating(cat)
	cat.clear_buffs()
	cat.animation.speed_scale = 1.0
	if cat == _kicker:
		end_grab(true)
	cat.animation.play("faint")
	cat.action = ""
	stage.dialogue.bark("gata_desmaiou")
	if stage.active.down and stage.partner.down:
		stage.retry.emit()
	elif cat == stage.active and not stage.remote:
		stage.swap_left = 0
		stage.swap()


func update(dt: float) -> void:
	_advance_grab()
	var player = stage.active
	for cat in [stage.active, stage.partner]:
		protection[cat] -= dt
		if cat.down > 0:
			cat.down = maxf(0, cat.down - dt)
			if cat.down == 0:
				cat.position = other(cat).position
				cat.hp = cat.stats.hp * stage.spec.world.knockout.respawn_hp_ratio
				cat.reset_physics_interpolation()
	var limit: int = data.rules.max_simultaneous_attackers_low_hp if player.hp <= data.rules.low_hp_threshold else data.rules.max_simultaneous_attackers
	for enemy in enemies.duplicate():
		enemy.tick(dt, quarry(enemy.position), limit > 0)
		if enemy.windup > 0:
			limit -= 1
	_projectiles(dt)
	for gas in clouds.duplicate():
		gas.left -= dt
		gas.tick -= dt
		if gas.tick <= 0:
			for cat in [player, stage.partner]:
				if cat.position.distance_to(gas.pos) < gas.radius and cat.zoomies <= 0:
					hurt(cat, gas.dps)
			gas.tick += 1
		if gas.left <= 0:
			clouds.erase(gas)
	if boss:
		boss.advance(dt)
	else:
		_scent(dt)


## Co-op guest: only its own Faro runs here.
func mirror(dt: float) -> void:
	if not boss:
		_scent(dt)


func _scent(dt: float) -> void:
	scent -= dt
	_ping -= dt
	var config: Dictionary = stage.spec.status_effects.faro_de_bigodes
	var always: bool = enemies.size() <= config.always_on_when_enemies_left
	for enemy in enemies:
		var delta: Vector3 = enemy.position - stage.active.position
		var nearby: bool = scent > 0 and delta.length() <= config.radius_m and absf(delta.y) <= config.max_height_diff_m
		enemy.marker.visible = enemy.anim.current_animation != "held" and (always or nearby)
	if (always or scent > 0) and _ping <= 0:
		var found = nearest(stage.active, INF if always else config.radius_m)
		if found and found.marker.visible:
			fx.effect("faro_bigodes", stage.active, false, {"direcao": found.position - stage.active.position})
		elif scent > 0:
			fx.effect("faro_bigodes", stage.active)
		_ping = config.duration_s
