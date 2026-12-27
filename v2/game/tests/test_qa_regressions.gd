extends SceneTree
# Regressões da auditoria de QA: P0-01 a P0-04, P1-01, P1-02 e P2-02.
# Teste: godot_console --headless --path v2/game --fixed-fps 60 -s res://tests/test_qa_regressions.gd
# SCRIPT ERROR no log também reprova: rode por aqui e confira que a contagem é zero.

const App := preload("res://bootstrap.tscn")


class Errors extends Logger:
	var scripts: Array[String] = []
	func _log_error(_function: String, file: String, line: int, code: String, why: String, _notify: bool, type: int, _traces: Array[ScriptBacktrace]) -> void:
		if type == ERROR_TYPE_SCRIPT:
			scripts.append("%s:%d %s %s" % [file, line, code, why])


var app
var stage
var fight
var zilu
var bel
var log_errors := Errors.new()
var checks := 0
var failures := 0
var save := "user://test_qa_%d.json" % Time.get_ticks_usec()


func _initialize() -> void:
	OS.add_logger(log_errors)
	run.call_deferred()


func check(ok: bool, what: String) -> void:
	checks += 1
	if not ok:
		failures += 1
		printerr("FAIL ", what)


func frames(count: int) -> void:
	for i in count:
		await physics_frame


func place(actor, pos: Vector3, yaw := 0.0) -> void:
	actor.global_position = pos
	actor.rotation.y = yaw
	actor.velocity = Vector3.ZERO
	actor.reset_physics_interpolation()
	stage.ai.reset()


func only(cat) -> void:
	if stage.active != cat:
		stage.swap_left = 0
		stage.swap()


func open_level(id: String) -> void:
	app.play(id)
	await frames(3)
	stage = app.stage
	fight = stage.combat
	bel = stage.active
	zilu = stage.partner
	stage.dialogue.box.pular()
	await frames(4)


## Tira as baratas da fase do caminho, sem matar: a fase não pode acabar no meio do teste.
func clear_enemies() -> void:
	for enemy in fight.enemies:
		enemy.queue_free()
	fight.enemies.clear()
	await frames(2)


func run() -> void:
	seed(42)
	project()
	app = App.instantiate()
	app.save_path = save
	root.add_child(app)
	await process_frame
	scaling()
	await open_level("fase1_casa_araxa")
	await clear_enemies()
	await rabbit()
	await projectiles()
	app.progress.record("fase1_casa_araxa", {"completed": true})
	await open_level("fase2_casa_da_vo")
	await door_level2()
	app.progress.record("fase2_casa_da_vo", {"completed": true})
	await open_level("fase3_apartamento_moderno")
	await door_level3()
	app.progress.record("fase3_apartamento_moderno", {"completed": true})
	await open_level("fase4_casarao_antigo")
	await door_level4()
	app.queue_free()
	await process_frame
	check(log_errors.scripts.is_empty(), "nenhum SCRIPT ERROR: %s" % [log_errors.scripts.slice(0, 3)])
	OS.delay_msec(150)
	await process_frame
	DirAccess.remove_absolute(ProjectSettings.globalize_path(save))
	print("QA: %d verificações, %d falhas" % [checks, failures])
	quit(1 if failures else 0)


# ---- P0-01 -------------------------------------------------------------------

func project() -> void:
	check(ProjectSettings.get_setting("application/run/main_scene") == "res://bootstrap.tscn", "P0-01 cena principal")
	check(ProjectSettings.get_setting("display/window/stretch/aspect") == "expand", "P1-01 tela expandida")
	check(ProjectSettings.get_setting("audio/buses/default_bus_layout") == "res://audio/default_bus_layout.tres", "P2-02 barramentos")
	check(AudioServer.get_bus_index("Music") > 0 and AudioServer.get_bus_index("SFX") > 0, "P2-02 barramentos carregados pelo projeto")
	for track in JSON.parse_string(FileAccess.get_file_as_string("res://audio/music/music_manifest.json")).tracks.values():
		check(track.get("bus", "") == "Music", "P2-02 música no barramento Music")


func scaling() -> void:
	var before := root.size
	for height in [360, 720, 1080, 2160]:
		root.size = Vector2i(height * 16 / 9, height)
		for id in ["alto", "equilibrado", "mobile"]:
			app.graphics(id)
			check(root.scaling_3d_scale <= 1.0 and root.scaling_3d_scale >= 0.4, "P1-02 escala 3D %s em %dp: %.2f" % [id, height, root.scaling_3d_scale])
	root.size = before


# ---- P0-03: Coelhinho --------------------------------------------------------

func grounded(enemy) -> bool:
	return enemy.collision_layer == 8 and enemy.collision_mask == 1 and absf(enemy.global_position.y) < 0.06


func rabbit() -> void:
	only(zilu)
	var spot := Vector3(3.6, 0.02, 2.1)
	place(zilu, spot)
	place(bel, Vector3(11.4, 0.02, 5.7))
	await frames(6)
	zilu.energy = 100.0
	# Resistente o bastante para levar o golpe inteiro: 7 x 8 + 60.
	var prey = fight.spawn("barata_comum", spot + Vector3(0.1, 0, 1.5))
	prey.target.hp = 500.0
	await frames(3)
	var hits := []
	var worst := 0.0
	var lifted := 0
	var held := 0
	var from: float = zilu.global_position.z
	check(zilu.perform("coelhinho"), "P0-03 golpe sai")
	var hp: float = prey.target.hp
	for i in 66:
		await physics_frame
		if prey.target.hp < hp:
			hits.append([i, hp - prey.target.hp])
			hp = prey.target.hp
		if hits.size() > 1 and hits.size() < 8:  # depois do primeiro chute a barata já está no ponto do agarre
			held += 1
			worst = maxf(worst, prey.global_position.distance_to(zilu.global_position))
			lifted += int(absf(prey.global_position.y - zilu.global_position.y - 0.21) < 0.015 and prey.collision_mask == 0 and not prey.marker.visible)
	check(hits.size() == 8, "P0-03 7 chutes + finalizador: %s" % [hits])
	check(hits.map(func(h): return h[1]) == [8.0, 8.0, 8.0, 8.0, 8.0, 8.0, 8.0, 60.0], "P0-03 dano dividido")
	if hits.size() == 8:
		for k in range(1, hits.size()):
			check(absf((hits[k][0] - hits[0][0]) / 60.0 - k * 0.092) < 0.017, "P0-03 intervalo do golpe %d" % k)
	check(zilu.global_position.z - from > 0.8, "P0-03 aproxima da barata")
	check(held > 25 and lifted == held and worst < 0.35, "P0-03 barata presa nas patas (%d/%d, %.2f m)" % [lifted, held, worst])
	await frames(6)
	check(grounded(prey) and prey.captor == null, "P0-03 volta ao solo ao finalizar %s" % prey.global_position)
	var at: Vector3 = prey.global_position
	place(zilu, at + Vector3(0, 0.02, -0.9))
	await frames(90)
	check(prey.global_position.distance_to(at) > 0.1, "P0-03 barata não fica travada no chão")

	# Interrupções: trocar de gata e desmaiar não deixam nada pendurado.
	for how in ["troca", "desmaio"]:
		only(zilu)
		zilu.hp = 90.0
		zilu.down = 0.0
		place(zilu, spot)
		prey.release()
		prey.global_position = spot + Vector3(0, 0, 0.8)
		prey.target.hp = 500.0
		zilu.cooldown.clear()
		zilu.energy = 100.0
		zilu.perform("coelhinho")
		await frames(24)
		check(prey.captor == zilu, "P0-03 agarrou antes de: " + how)
		if how == "troca":
			stage.swap_left = 0
			stage.swap()
		else:
			fight.protection[zilu] = 0.0
			fight.hurt(zilu, 999.0)
		await frames(8)
		check(prey.captor == null and grounded(prey) and zilu.action == "", "P0-03 solta ao: " + how)
	zilu.down = 0.0
	zilu.hp = 90.0

	# Trocar ainda na aproximação também cancela o impacto pendente.
	only(zilu)
	place(zilu, spot)
	place(prey, spot + Vector3(0, 0, 0.8))
	zilu.cooldown.clear()
	var before_swap: float = prey.target.hp
	check(zilu.perform("coelhinho"), "P0-03 inicia antes da troca")
	await frames(4)
	only(bel)
	await frames(14)
	check(zilu.action == "" and prey.captor == null and prey.target.hp == before_swap, "P0-03 troca antes do impacto")

	# Com vida normal, a Comum morre no quarto chute. O restante não acerta outra barata.
	only(zilu)
	place(zilu, spot)
	place(prey, spot + Vector3(0, 0, 1.8))
	var common = fight.spawn("barata_comum", spot + Vector3(0, 0, 0.7))
	zilu.cooldown.clear()
	zilu.energy = 100.0
	check(zilu.perform("coelhinho"), "P0-03 inicia com dois alvos")
	await frames(36)
	check(common.dead and common.captor == null and grounded(common), "P0-03 morte solta a presa")
	await frames(22)
	check(prey.target.hp == before_swap, "P0-03 sequência não troca de alvo")

	# A Cascuda blindada escapa e cancela o golpe.
	only(zilu)
	place(zilu, spot)
	prey.queue_free()
	fight.enemies.erase(prey)
	var armor = fight.spawn("barata_cascuda", spot + Vector3(0, 0, 0.7))
	fight.protection[zilu] = 0.0
	zilu.cooldown.clear()
	zilu.energy = 100.0
	zilu.perform("coelhinho")
	await frames(14)
	check(zilu.action == "" and armor.captor == null and armor.target.hp == 60 and zilu.hp < 90, "P0-03 solta_agarrao cancela a ação")
	fight.enemies.erase(armor)
	armor.queue_free()

	# Errou: devolve metade da energia.
	place(zilu, spot)
	await frames(4)
	zilu.cooldown.clear()
	zilu.energy = 50.0
	zilu.perform("coelhinho")
	await frames(12)
	check(zilu.energy > 40.0 and zilu.energy < 42.0, "P0-03 reembolso de 10: %.1f" % zilu.energy)
	await frames(60)


# ---- P0-04 -------------------------------------------------------------------

func projectiles() -> void:
	var before := log_errors.scripts.size()
	var cap := RigidBody3D.new()
	cap.set_meta("prop_type", "metal")
	cap.position = Vector3(3, 1.5, 2)
	stage.get_node("House/objetos").add_child(cap)
	stage.world._launch(bel, cap, 9.0, false)
	check(fight.shots.has(cap), "P0-04 tampinha em voo")
	var roach = fight.spawn("barata_comum", Vector3(3, 0, 1))
	fight.shots[cap].hit.append(roach.get_instance_id())
	cap.free()
	await frames(4)
	check(fight.shots.is_empty(), "P0-04 corpo liberado sai da lista")
	roach.free()
	check(fight.targets().is_empty(), "P0-04 alvo liberado não volta em targets()")
	fight.enemies.clear()
	check(log_errors.scripts.size() == before, "P0-04 sem SCRIPT ERROR: %s" % [log_errors.scripts.slice(before, before + 2)])
	await frames(2)


# ---- P0-02 -----------------------------------------------------------

func walk(cat, goal: Vector3, ticks := 240) -> bool:
	only(cat)
	stage.rig.yaw = 0.0
	for i in ticks:
		var delta: Vector3 = goal - cat.global_position
		if Vector2(delta.x, delta.z).length() < 0.09:
			break
		for axis in [["move_right", delta.x], ["move_left", -delta.x], ["move_back", delta.z], ["move_forward", -delta.z]]:
			if axis[1] > 0.045:
				Input.action_press(axis[0], clampf(axis[1] * 4.0, 0.35, 1.0))
			else:
				Input.action_release(axis[0])
		await physics_frame
	for action in ["move_right", "move_left", "move_back", "move_forward"]:
		Input.action_release(action)
	await frames(2)
	return Vector2(goal.x - cat.global_position.x, goal.z - cat.global_position.z).length() < 0.2


func reachable(from: Vector3, enemy) -> bool:
	var map: RID = enemy.agent.get_navigation_map()
	var path := NavigationServer3D.map_get_path(map, from, enemy.spawn, true, enemy.agent.navigation_layers)
	if path.is_empty():
		return false
	# A roach sheltered under furniture must be within claw reach and in sight.
	var end: Vector3 = path[-1]
	var reach: float = stage.spec.abilities.arranhao_veloz.params.range_m
	if Vector2(end.x - enemy.spawn.x, end.z - enemy.spawn.z).length() > reach:
		return false
	var ray := PhysicsRayQueryParameters3D.create(end + Vector3.UP * 0.14, enemy.spawn + Vector3.UP * 0.14, 1)
	var hit: Dictionary = stage.get_world_3d().direct_space_state.intersect_ray(ray)
	if hit:
		print("Blocked ", enemy.spawn, " from ", end, " by ", hit.collider.name)
	return hit.is_empty()


func freeze_enemies() -> void:
	for enemy in fight.enemies:
		enemy.sheet = enemy.sheet.duplicate()
		enemy.sheet.perception_m = 0.0
		enemy.sheet.contact_damage = 0


func inside(room: String) -> Array:
	var info: Dictionary = stage.Kit.por_id(stage.level.rooms, room)
	var bounds: Array = info.bounds_m
	return fight.enemies.filter(func(e): return e.spawn.y >= info.floor_y and e.spawn.y < info.floor_y + 2.0 and e.spawn.x > bounds[0] and e.spawn.x < bounds[2] and e.spawn.z > bounds[1] and e.spawn.z < bounds[3])


func door_level2() -> void:
	freeze_enemies()
	var world = stage.world
	check(world.door != null and world.door.name == "porta_da_despensa" and not world.opened, "P0-02 porta da despensa vem do levels.json")
	if world.door == null:
		return
	check(not world.allowed_recovery(bel, Vector3(6.5, 0, 1.2)) and world.allowed_recovery(bel, Vector3(4.5, 0, 1.2)), "P0-02 despensa fechada para a IA")
	var pantry := inside("despensa")
	check(pantry.size() == 4, "4 baratas na despensa")
	place(bel, Vector3(2.6, 0.02, 5.4))
	place(zilu, Vector3(4.9, 0.02, 2.085))
	await frames(5)
	# Sem a chave, a fresta deixa entrar mas o trinco não cede.
	check(await walk(zilu, Vector3(5.95, 0, 2.085)), "P0-02 Zilu passa pela fresta %s" % zilu.global_position)
	await walk(zilu, Vector3(5.8, 0, 1.6))
	check(not world.opened, "P0-02 precisa da chave do pote")
	var jar := stage.get_node("House/objetos/pote_doce_leite") as RigidBody3D
	place(zilu, Vector3(3.55, 2.07, 0.27))
	await frames(5)
	check(world.interact(zilu, false), "P0-02 interage com o pote")
	await frames(36)
	check(not jar.freeze and not world.opened, "P0-02 derruba o pote, falta o trinco")
	place(zilu, Vector3(4.9, 0.02, 2.085))
	await walk(zilu, Vector3(5.95, 0, 2.085))
	await walk(zilu, Vector3(5.8, 0, 1.6))
	await frames(4)
	check(world.opened and world.unlocked, "P0-02 trinco abre com a chave")
	await frames(60)
	check(absf(world.door.rotation.y - deg_to_rad(-100)) < 0.02, "P0-02 folha aberta")
	for enemy in pantry:
		check(reachable(Vector3(4.6, 0, 1.6), enemy), "P0-02 %s alcançável em %s" % [enemy.sheet.id, enemy.spawn])
	place(bel, Vector3(4.9, 0.02, 1.7))
	await frames(4)
	await walk(bel, Vector3(5.0, 0, 1.2))
	check(await walk(bel, Vector3(6.4, 0, 1.2)), "P0-02 Belinha entra na despensa %s" % bel.global_position)


func door_level3() -> void:
	freeze_enemies()
	var world = stage.world
	check(world.door != null and world.door.name == "porta_do_quarto" and not world.opened, "P0-02 porta do quarto vem do levels.json")
	if world.door == null:
		return
	check(not world.allowed_recovery(zilu, Vector3(7.3, 0, 7.2)) and not world.allowed_recovery(bel, Vector3(7.3, 0, 7.2)), "P0-02 quarto fechado para as duas")
	var room := inside("quarto_moderno")
	check(room.size() == 5, "5 baratas no quarto")
	place(bel, Vector3(3.3, 0.02, 2.0))
	place(zilu, Vector3(9.7, 0.02, 4.95))
	await frames(5)
	check(await walk(zilu, Vector3(9.78, 0, 5.395)), "P0-02 Zilu na boca do vão %s" % zilu.global_position)
	check(await walk(zilu, Vector3(8.75, 0, 5.395)), "P0-02 Zilu rasteja até o botão %s" % zilu.global_position)
	check(zilu.crawling and not world.opened, "P0-02 botão não responde com o robô de pé")
	# Uma Barrigada distante não ativa a janela do botão.
	world._impact(bel, "barrigada_sismica", "impact")
	check(world.stun_left == 0, "P0-02 Barrigada longe do robô")
	# Belinha cai em cima do robô: seis segundos de janela.
	place(bel, stage.get_node("House/perigos/robo_aspirador").global_position + Vector3(0.4, 0.02, 0))
	only(bel)
	await frames(4)
	check(bel.perform("barrigada_sismica"), "P0-02 inicia Barrigada no robô")
	await frames(35)
	check(world.stun_left > 5.9, "P0-02 Barrigada vira o robô")
	only(zilu)
	place(zilu, Vector3(9.7, 0.02, 4.95))
	await walk(zilu, Vector3(9.78, 0, 5.395))
	await walk(zilu, Vector3(8.75, 0, 5.395))
	await frames(3)
	check(world.opened, "P0-02 botão abre o quarto")
	await frames(60)
	check(absf(wrapf(world.door.rotation.y - deg_to_rad(170), -PI, PI)) < 0.02, "P0-02 porta do quarto aberta")
	for enemy in room:
		check(reachable(Vector3(8.0, 0, 4.9), enemy), "P0-02 %s alcançável em %s" % [enemy.sheet.id, enemy.spawn])
	place(bel, Vector3(8.0, 0.02, 4.9))
	await frames(4)
	check(await walk(bel, Vector3(8.0, 0, 6.3)), "P0-02 Belinha entra no quarto %s" % bel.global_position)


func door_level4() -> void:
	freeze_enemies()
	var world = stage.world
	var cellar := Vector3(9.4, -2.8, 3)
	var attic := Vector3(1.75, 3.4, 3)
	check(inside("adega").size() == 3 and inside("sotao").size() == 8, "P0-02 baratas da adega e do sótão")
	for cat in [zilu, bel]:
		check(not world.allowed_recovery(cat, cellar) and not world.allowed_recovery(cat, attic), "P0-02 áreas trancadas")
		check(world.allowed_recovery(cat, Vector3(9.4, 0, 3)), "P0-02 térreo livre")
	place(bel, Vector3(5.9, -2.78, 1.45))
	place(zilu, Vector3(6.3, -0.58, 0.4))
	await frames(5)
	check(world.interact(bel, true), "P0-02 empurra caixote")
	await frames(60)
	check(await walk(bel, Vector3(7.45, -2.8, 1.45)), "P0-02 chega à alavanca %s" % bel.position)
	check(world.interact(bel, true) and world.unlocked and not world.opened, "P0-02 alavanca não abre sozinha")
	place(zilu, Vector3(6.35, -0.58, 0.4))
	await walk(zilu, Vector3(7.7, -1.9, 0.4), 38)
	await frames(65)
	check(world.opened and world.allowed_recovery(bel, cellar) and not world.allowed_recovery(bel, attic), "P0-02 fio libera apenas a adega %s" % zilu.position)
	place(bel, Vector3(7, -2.78, 3))
	check(await walk(bel, cellar), "P0-02 entra na adega %s" % bel.position)
	place(zilu, Vector3(10.6, 2.54, 5.74), PI)
	only(zilu)
	await frames(2)
	check(zilu.perform("bote_aereo"), "P0-02 bote no lustre")
	await frames(36)
	place(bel, Vector3(11.15, 0.02, 4.42))
	only(bel)
	await frames(5)
	check(bel.perform("barrigada_sismica"), "P0-02 Barrigada na corda")
	await frames(75)
	check(world.allowed_recovery(bel, attic) and stage.get_node("House/navegacao/ligacao_escada_do_sotao").enabled, "P0-02 escada liberada")
	place(bel, Vector3(6, 0.02, 3))
	check(await walk(bel, attic) and bel.position.y > 3.3, "P0-02 sobe ao sótão %s" % bel.position)

	place(bel, Vector3(7.88, 3.42, 2.95))
	await frames(5)
	check(world.interact(bel, true), "P0-02 empurra baú do sótão")
	await frames(60)
	check(await walk(bel, Vector3(10.2, 3.4, 2.95)), "P0-02 cruza a barricada do sótão %s" % bel.position)
	for enemy in inside("adega"):
		check(reachable(Vector3(7, -2.8, 3), enemy), "P0-02 adega %s" % enemy.spawn)
	for enemy in inside("sotao"):
		check(reachable(Vector3(6, 0, 3), enemy), "P0-02 sótão %s" % enemy.spawn)
