extends SceneTree
# One side of the co-op test. Run by test_d3_coop_lan.py, which starts the processes:
#   godot --headless --path v2/game -s res://tests/test_d3_coop.gd -- role=host dir=C:/temp
# The two sides talk to each other only through the game. Files in `dir` just order the steps.

const App := preload("res://bootstrap.tscn")
const FASE := "fase1_casa_araxa"
var app
var coop
var dir := ""
var role := ""
var checks := 0
var failures := 0
var sounds := []
var effects := []


class Errors extends Logger:
	var list := []

	func _log_error(_function: String, file: String, line: int, code: String, why: String, _editor: bool, type: int, _trace: Array[ScriptBacktrace]) -> void:
		if type != ERROR_TYPE_WARNING:
			list.append("%s:%d %s %s" % [file, line, code, why])

var errors := Errors.new()


func _initialize() -> void:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("role="):
			role = arg.get_slice("=", 1)
		elif arg.begins_with("dir="):
			dir = arg.trim_prefix("dir=")
	OS.add_logger(errors)
	run.call_deferred()


func check(ok: bool, what: String) -> void:
	checks += 1
	failures += 0 if ok else 1
	print("%s [%s] %s" % ["ok  " if ok else "FAIL", role, what])


## Real time: the two processes run at their own pace.
func until(ready: Callable, what: String, seconds := 10.0) -> bool:
	var limit := Time.get_ticks_msec() + seconds * 1000
	while not ready.call():
		if Time.get_ticks_msec() > limit:
			check(false, what + " (tempo esgotado)")
			return false
		await physics_frame
	check(true, what)
	return true


func frames(count: int) -> void:
	for i in count:
		await physics_frame


func mark(step: String, data := {}) -> void:
	var file := FileAccess.open(dir.path_join(step + ".tmp"), FileAccess.WRITE)
	file.store_string(var_to_str(data))
	file.close()
	DirAccess.rename_absolute(dir.path_join(step + ".tmp"), dir.path_join(step))


func wait(step: String, seconds := 40.0) -> Dictionary:
	var path := dir.path_join(step)
	var limit := Time.get_ticks_msec() + seconds * 1000
	var data = null
	while not data is Dictionary:
		# Windows may refuse a file that was renamed this very moment: read again.
		if FileAccess.file_exists(path):
			data = str_to_var(FileAccess.get_file_as_string(path))
			if data is Dictionary:
				break
		if Time.get_ticks_msec() > limit:
			check(false, "esperando o passo " + step)
			await finish()
			return {}
		await physics_frame
	return data


func start() -> void:
	app = App.instantiate()
	app.save_path = dir.path_join("save_%s.json" % role)
	root.add_child(app)
	coop = app.coop
	await process_frame


func listen() -> void:
	app.stage.fx.sound_played.connect(func(id): sounds.append(id))
	app.stage.fx.child_entered_tree.connect(func(node): effects.append(node.scene_file_path.get_file().get_basename()))


func finish() -> void:
	print("ERRORS [%s] %s" % [role, errors.list])
	check(errors.list.is_empty(), "0 erros do motor")
	print("RESULT [%s] %d verificações, %d falhas" % [role, checks, failures])
	if is_instance_valid(app):
		app.queue_free()
	await process_frame
	OS.delay_msec(180) # the audio thread lets go of the last sounds
	await process_frame
	quit(1 if failures else 0)


func run() -> void:
	await start()
	await call("_" + role)
	await finish()


func place(cat, pos: Vector3) -> void:
	cat.global_position = pos
	cat.velocity = Vector3.ZERO
	cat.reset_physics_interpolation()


func gap(cat, pos: Vector3) -> float:
	return cat.global_position.distance_to(pos)


# ---- host -------------------------------------------------------------------------------------

func _host() -> void:
	var lan = coop.lan
	check(lan.encode_code("192.168.0.37") == "00JQ" and lan.encode_code("192.168.43.1") == "5C0R", "códigos da spec")
	check(lan.decode_code("oojq", "192.168.9.9") == "192.168.0.37" and lan.decode_code("00JR", "192.168.9.9") == "", "código volta a IP e confere")
	check(root.multiplayer.multiplayer_peer is OfflineMultiplayerPeer, "solo sem porta de rede")
	app.screen.botao_dupla.pressed.emit()
	await process_frame
	var lobby = coop.lobby
	check(lan.get_mode() == "hosting" and lobby._codigo.text == lan.get_code() and lan.get_address() in lobby._endereco.text, "sala criada: " + lobby._endereco.text)
	lobby.cartoes.bilili.pressed.emit()
	check(lobby.selos.bilili.text == "P1" and lobby.selos.ziluzinha.text == "IA", "P1 Belinha, IA Ziluzinha")
	mark("room", {"port": lan.get_port(), "code": lan.get_code()})
	await wait("refused")
	check(lan.get_guest() == 0 and lobby.selos.ziluzinha.text == "IA", "convidado recusado não ocupa a vaga")
	await until(func(): return lan.get_guest() != 0, "P2 na sala", 30)
	check(lobby.selos.bilili.text == "P1" and lobby.selos.ziluzinha.text == "P2", "selos P1/P2 no host")
	await wait("in_lobby")
	mark("full")
	await wait("full_refused")
	check(lobby.selos.ziluzinha.text == "P2", "P2 não perdeu o lugar para um terceiro")
	lobby.botao_comecar.pressed.emit()
	await wait("in_map")
	app.screen.joga()
	await until(func(): return app.stage != null and app.stage.remote, "lugar da Ziluzinha passou a P2", 20)
	var stage = app.stage
	listen()
	var bel = stage.active
	var zilu = stage.partner
	var fight = stage.combat
	check(bel.id == "bilili" and zilu.id == "ziluzinha" and stage.hud._modo_parceira.text == "P2", "HUD P2")
	check(stage.locked and stage.dialogue.box._id == "fase1_abertura", "abertura no host")
	await until(func(): return stage.dialogue.box._indice == 1, "P2 avançou a fala do host")
	await until(func(): return stage.dialogue._vote == "fase1_abertura", "P2 pediu para pular")
	check(stage.locked, "pular espera os dois")
	stage.dialogue.box.pular()
	check(not stage.locked, "os dois pularam")

	# Input of the guest moves the cat here.
	place(bel, Vector3(2.4, 0.02, 1.2))
	place(zilu, Vector3(3.8, 0.02, 2))
	for enemy in fight.enemies:
		enemy.stunned = 1000
	await frames(20)
	mark("placed", {"bel": bel.global_position, "zilu": zilu.global_position})
	await wait("walked")
	check(zilu.position.x > 4.6, "comando do P2 moveu a Ziluzinha: %s" % zilu.position)
	mark("walked_host", {"pos": zilu.global_position})

	# A hit: decided here by CombatResolver.
	var roach = fight.enemies[0]
	var full: float = roach.target.hp
	place(zilu, Vector3(3.8, 0.02, 2))
	zilu.rotation.y = PI / 2
	roach.position = Vector3(4.15, 0.01, 2)
	root.multiplayer.multiplayer_peer.host.pop_statistic(ENetConnection.HOST_TOTAL_SENT_DATA)
	var since := Time.get_ticks_msec()
	mark("target", {"id": roach.net_id, "hp": full})
	await until(func(): return roach.target.hp < full, "golpe do P2 validado no CombatResolver do host")
	mark("hit", {"id": roach.net_id})
	await until(func(): return roach.dead, "P2 abateu a barata", 15)
	check(fight.defeated == 1 and stage.hud._restantes == 14, "14 baratas no host")
	await wait("killed")
	var rate: float = root.multiplayer.multiplayer_peer.host.pop_statistic(ENetConnection.HOST_TOTAL_SENT_DATA) / (Time.get_ticks_msec() - since)
	check(rate < 30, "tráfego do host %.1f KB/s" % rate)

	# Two people, one duet.
	place(bel, Vector3(3.2, 0.02, 2))
	place(zilu, Vector3(3.8, 0.02, 2))
	bel.energy = 100
	zilu.energy = 100
	var hidden = fight.enemies.filter(func(e): return e.target.state == "entocada").front()
	hidden.position = Vector3(3.5, 0.02, 3.4)
	bel.cooldown.clear()
	await frames(20)
	mark("duet")
	Input.action_press("meow")
	await until(func(): return "dueto_sonico" in sounds, "Dueto Sônico no host")
	Input.action_release("meow")
	check(hidden.target.state == "exposta", "Dueto expôs a Entocada pelo CombatResolver")
	await wait("duet_seen")

	# P2's damage counts; it does not cost P1 the cat.
	var damage: float = fight.damage
	fight.protection[zilu] = 0.0
	fight.hurt(zilu, 10)
	check(fight.damage == damage + 10 and stage.active == bel, "dano do P2 entra na conta da dupla")
	place(bel, Vector3(2.4, 0.02, 1.2))
	check(fight.quarry(zilu.position) == zilu and fight.quarry(bel.position) == bel, "inimigo escolhe a gata mais próxima")

	# Pause by either side.
	mark("pause")
	await until(func(): return paused and app.pause.visible, "P2 pausou os dois")
	await until(func(): return not paused, "P2 retomou os dois")

	# Trade and trade back.
	mark("trade")
	await until(func(): return coop._asks[2] > 0, "P2 pediu troca")
	check(stage.active == bel, "troca espera aceite")
	stage.swap()
	check(stage.active == zilu and stage.partner == bel and stage.remote, "troca aceita")
	await wait("traded")
	coop._ask(1)
	coop._ask(2)
	check(stage.active == bel and stage.partner == zilu, "troca desfeita")
	await frames(30)

	# Wi-Fi gone: the runner kills the guest's process.
	var clock: float = stage.elapsed
	place(zilu, Vector3(3.8, 0.02, 2))
	mark("drop")
	await until(func(): return not stage.remote, "P2 caiu: slot volta à IA", 12)
	check(stage == app.stage and stage.hud._modo_parceira.text == "IA" and stage.partner == zilu, "HUD IA, mesma fase, mesma gata")
	check(coop._label.text.begins_with("Jogador 2 saiu"), "aviso discreto: " + coop._label.text)
	check(stage.elapsed > clock + 3 and not stage.locked, "partida não parou")
	place(bel, Vector3(4.6, 0.02, 2))
	place(zilu, Vector3(7.4, 0.02, 2))
	stage.ai.reset()
	await until(func(): return gap(zilu, bel.global_position) < 1.4, "PartnerAI conduz a Ziluzinha", 6)
	mark("stranger")
	await wait("stranger_refused")

	# The match changes while alone; the next guest must receive it.
	var second = fight.enemies.filter(func(e): return e.sheet.id == "barata_comum").front()
	fight.resolve(second, {"golpe": "coelhinho"}, bel)
	check(second.dead and fight.enemies.size() == 13, "host seguiu jogando: 13 baratas")
	var third = fight.enemies[1]
	third.target.hp -= 7
	var cup = stage.get_node("House/objetos/caneca_creme")
	stage.world._launch(bel, cup, 1.0, false)
	zilu.hp = 55
	await until(func(): return cup.sleeping, "caneca parou", 8)
	mark("rejoin", {"cup": cup.global_position, "enemy": third.net_id, "hp": third.target.hp, "port": coop.lan.get_port(), "code": lan.get_code()})
	await until(func(): return stage.remote, "novo P2 assumiu no meio da fase", 30)
	check(app.stage == stage and stage.partner == zilu and stage.hud._modo_parceira.text == "P2" and zilu.hp == 55, "IA para P2 sem reiniciar")
	check(stage.find_children("*", "PetController", false, false).size() == 2, "2 gatas")
	place(zilu, Vector3(3.8, 0.02, 2))
	mark("resumed", {"elapsed": stage.elapsed})
	await wait("walked_again")
	check(zilu.position.x > 4.6, "novo P2 controla a Ziluzinha")

	# Finish the house together.
	for enemy in fight.enemies.duplicate():
		if enemy.target.state == "entocada":
			fight.resolve(enemy, {"golpe": "miado_sonico_grave"}, bel)
		if enemy.target.state == "pousada":
			fight.resolve(enemy, {"event": "gata_proxima"}, zilu)
			fight.resolve(enemy, {"golpe": "miado_sonico_agudo"}, zilu)
		fight.resolve(enemy, {"golpe": "coelhinho"}, zilu)
	check(stage.finished and fight.defeated == 15, "15 abates")
	await until(func(): return stage.dialogue.box._id == "fase1_encerramento" and stage.dialogue.box.esta_tocando(), "encerramento")
	stage.dialogue.box.pular()
	await until(func(): return app.results != null, "resultado no host, P2 não precisou pular (5 s)", 8)
	await wait("results")
	app.results.proxima_pedida.emit()
	await wait("map_again")
	lan.leave()
	await wait("alone")


# ---- guests --------------------------------------------------------------------------------------

## Other games may be on the network: position of ours in the list.
func found(room: Dictionary) -> int:
	return coop.lan.get_rooms().find_custom(func(r): return r.port == room.port and r.code == room.code)


func _refused() -> void:
	var room: Dictionary = await wait("room")
	# A real difference: one number in a copy of the data.
	var copy := dir.path_join("other_data")
	DirAccess.make_dir_recursive_absolute(copy)
	var source := ProjectSettings.globalize_path("res://").path_join("../../specs/data").simplify_path()
	for name in ["characters.json", "dialogues.json", "enemies.json", "levels.json"]:
		var text := FileAccess.get_file_as_string(source.path_join(name))
		if name == "enemies.json":
			text = text.replace('"contact_damage": ', '"contact_damage": 1')
			check(text != FileAccess.get_file_as_string(source.path_join(name)), "dado alterado")
		var file := FileAccess.open(copy.path_join(name), FileAccess.WRITE)
		file.store_string(text)
		file.close()
	var hash: String = app.db.get_data_hash()
	check(app.db.load_from(copy) and app.db.get_data_hash() != hash, "hash diferente")
	coop.open_lobby()
	var lobby = coop.lobby
	lobby.aba_entrar.button_pressed = true
	lobby.aba_entrar.pressed.emit()
	await until(func(): return found(room) >= 0, "sala incompatível ouvida")
	var line: Button = lobby._lista.get_child(found(room))
	check(line.disabled and line.text.ends_with("Atualize o jogo"), "sala bloqueada na lista")
	var reasons := []
	coop.lan.join_failed.connect(func(reason): reasons.append(reason))
	lobby.campo_ip.text = "127.0.0.1"
	lobby.botao_ip.pressed.emit()
	await until(func(): return not reasons.is_empty(), "entrada recusada pelo host", 8)
	check(reasons == ["dados"] and "dados do jogo são diferentes" in lobby._aviso.text, "motivo na tela: " + lobby._aviso.text)
	coop.lan.leave()
	mark("refused")
	# Same data now, but another device: the seat is kept 60 s for who dropped.
	await wait("full", 60)
	app.db.load_from(source)
	coop.lan.device = "outro_aparelho"
	coop._search()
	reasons.clear()
	coop.lan.join_room("127.0.0.1", room.port, coop._hash())
	await until(func(): return not reasons.is_empty(), "sala cheia", 8)
	check(reasons == ["lotada"], "terceiro jogador recusado: %s" % [reasons])
	mark("full_refused")
	await wait("stranger", 90)
	coop._search()
	reasons.clear()
	coop.lan.join_room("127.0.0.1", room.port, coop._hash())
	await until(func(): return not reasons.is_empty(), "lugar reservado", 8)
	check(reasons == ["reservada"], "outro aparelho recusado: %s" % [reasons])
	mark("stranger_refused")


func skill(action: String, ticks: int) -> void:
	Input.action_press(action)
	await frames(ticks)
	Input.action_release(action)


func _guest() -> void:
	var made: Dictionary = await wait("room")
	await wait("refused")
	coop.open_lobby()
	var lobby = coop.lobby
	lobby.aba_entrar.button_pressed = true
	lobby.aba_entrar.pressed.emit()
	await until(func(): return found(made) >= 0, "sala descoberta por UDP")
	var room: Dictionary = coop.lan.get_rooms()[found(made)]
	check(room.compativel and room.slot_free == "ziluzinha", "hash idêntico: %s" % [room])
	lobby._lista.get_child(found(made)).pressed.emit()
	await until(func(): return lobby._conectado, "handshake aceito")
	check(lobby.selos.bilili.text == "P1" and lobby.selos.ziluzinha.text == "P2" and lobby.botao_comecar.disabled, "selos P1/P2 no convidado")
	mark("in_lobby")
	await until(func(): return app.screen is Node3D and app.stage == null, "mapa junto com o host")
	app.screen.joga()
	check(app.stage == null and "Jogador 1" in coop._label.text, "convidado não escolhe a casa")
	mark("in_map")
	await until(func(): return app.stage != null and coop.sync.in_control, "mesma fase, no controle", 20)
	var stage = app.stage
	listen()
	var zilu = stage.active
	var bel = stage.partner
	check(stage.level_id == FASE and zilu.id == "ziluzinha" and bel.id == "bilili" and stage.hud._modo_parceira.text == "P1", "gata, câmera e HUD do P2")
	check(stage.rig.target == zilu, "câmera própria na Ziluzinha")
	await until(func(): return stage.dialogue.box._id == "fase1_abertura" and stage.dialogue.box.esta_tocando(), "abertura no convidado")
	stage.dialogue.box.avancar()
	stage.dialogue.box.avancar()
	await frames(20)
	stage.dialogue.box.pular()
	await until(func(): return not stage.locked, "abertura fechou nos dois")
	stage.rig.yaw = 0

	var spots: Dictionary = await wait("placed")
	await until(func(): return gap(zilu, spots.zilu) < 0.02 and gap(bel, spots.bel) < 0.02, "posições do host")
	Input.action_press("move_right")
	await frames(3)
	var early: float = zilu.position.x
	await frames(27)
	Input.action_release("move_right")
	check(early > 3.8, "gata própria responde na hora")
	await frames(40)
	var mine: Vector3 = zilu.global_position
	mark("walked")
	var there: Dictionary = await wait("walked_host")
	check(mine.distance_to(there.pos) < 0.05, "previsão e host a %.1f cm" % (mine.distance_to(there.pos) * 100))

	var target: Dictionary = await wait("target")
	var roach = coop.sync._foes[target.id]
	await until(func(): return gap(roach, Vector3(4.15, 0.01, 2)) < 0.1 and gap(zilu, Vector3(3.8, 0.02, 2)) < 0.1, "alvo replicado")
	zilu.rotation.y = PI / 2
	await skill("attack", 3)
	check(roach.target.hp == target.hp, "dano espera o host")
	await until(func(): return roach.target.hp < target.hp, "resultado do golpe replicado")
	await wait("hit")
	for i in 6:
		if roach.dead:
			break
		await skill("attack", 3)
		await frames(65)
	check(roach.dead and stage.combat.enemies.size() == 14 and stage.hud._restantes == 14, "14 baratas no convidado")
	await until(func(): return "barata_abate" in sounds and "vfx_barata_abate" in effects, "som e efeito do abate", 2)
	mark("killed")

	await wait("duet")
	sounds.clear()
	effects.clear()
	await skill("meow", 40)
	await until(func(): return "dueto_sonico" in sounds, "Dueto Sônico no convidado")
	await until(func(): return "vfx_miado_sonico" in effects, "efeito 360° no convidado", 2)
	await until(func(): return stage.combat.enemies.any(func(e): return e.target.state == "exposta"), "exposição replicada")
	mark("duet_seen")

	await wait("pause")
	app.options()
	await create_timer(0.8, true).timeout
	app.resume()

	await wait("trade")
	stage.swap()
	check(stage.active == zilu, "pedido de troca enviado")
	await until(func(): return stage.active == bel and coop.sync.in_control, "trocou: P2 com a Belinha")
	check(stage.rig.target == bel and stage.hud.gata_ativa == "bilili", "câmera e HUD na nova gata")
	mark("traded")
	await until(func(): return stage.active == zilu, "destrocou")
	await wait("drop")
	print("ERRORS [%s] %s" % [role, errors.list])
	check(errors.list.is_empty(), "0 erros do motor")
	print("RESULT [%s] %d verificações, %d falhas" % [role, checks, failures])
	mark("kill_me")
	await create_timer(60).timeout


func _second() -> void:
	var room: Dictionary = await wait("rejoin", 90)
	coop.open_lobby()
	var lobby = coop.lobby
	lobby.aba_entrar.button_pressed = true
	lobby.aba_entrar.pressed.emit()
	var own: String = coop.lan.local_address()
	check(coop.lan.decode_code(room.code, own) == own, "código aponta para o host")
	lobby.campo_codigo.text = room.code
	lobby.botao_codigo.pressed.emit()
	await until(func(): return app.stage != null and coop.sync.in_control, "entrou pelo código, direto na fase", 20)
	var stage = app.stage
	var zilu = stage.active
	check(zilu.id == "ziluzinha" and zilu.hp == 55 and not stage.locked, "Ziluzinha com a vida que a IA deixou")
	check(stage.combat.enemies.size() == 13 and stage.hud._restantes == 13, "13 baratas no retrato da fase")
	check(coop.sync._foes[room.enemy].target.hp == room.hp, "vida da barata ferida")
	check(gap(stage.get_node("House/objetos/caneca_creme"), room.cup) < 0.02, "caneca onde caiu")
	stage.rig.yaw = 0
	var info: Dictionary = await wait("resumed")
	check(absf(stage.elapsed - info.elapsed) < 0.6, "relógio %.2f e %.2f" % [stage.elapsed, info.elapsed])
	await until(func(): return gap(zilu, Vector3(3.8, 0.02, 2)) < 0.05, "posição do host")
	await skill("move_right", 30)
	await frames(30)
	mark("walked_again")
	await until(func(): return stage.finished and stage.combat.enemies.is_empty(), "vitória nos dois")
	await until(func(): return app.results != null, "resultado no convidado", 15)
	check(app.progress.get_petisco_count(FASE) >= 1 and FileAccess.file_exists(app.save_path), "progresso salvo no convidado")
	app.results.proxima_pedida.emit()
	mark("results")
	await frames(20)
	check(coop.is_guest() and app.stage == null, "no mapa, ainda em dupla")
	mark("map_again")
	await until(func(): return not coop.is_guest(), "host encerrou")
	check("progresso está salvo" in coop._label.text and root.multiplayer.multiplayer_peer is OfflineMultiplayerPeer, "aviso e volta ao solo")
	mark("alone")


# ---- the boss, in the test arena ---------------------------------------------------------------------

func _boss_host() -> void:
	coop.lead = "bilili"
	coop.open_lobby()
	mark("room", {"port": coop.lan.get_port()})
	await until(func(): return coop.lan.get_guest() != 0, "P2 na sala", 30)
	app.arena()
	var stage = app.stage
	var boss = stage.combat.boss
	var sm = boss.machine
	await until(func(): return stage.remote, "P2 na arena", 20)
	stage.dialogue.box.pular()
	await wait("intro_skip")
	await until(func(): return boss.presenting, "apresentação", 6)
	await wait("presenting")
	stage.dialogue.skip_intro()
	await until(func(): return stage.dialogue.box._id == "chefao_apresentacao", "os dois pularam a apresentação")
	await wait("conversation")
	stage.dialogue.box.pular()
	check(stage.locked, "fala da chefona espera os dois")
	mark("skip_talk")
	await until(func(): return sm.get_phase() == "combat", "luta começou")
	place(stage.active, Vector3(-6, 0.02, 6))
	place(stage.partner, Vector3(1.5, 0.02, -1))
	check(stage.combat.quarry(boss.position) == stage.partner, "chefona mira a gata mais próxima, a do P2")
	await until(func(): return boss.action_time > 0, "ataque anunciado", 8)
	var bel = stage.active
	var zilu = stage.partner
	for number in [1, 2, 3]:
		var opens: Array = [["barrigada_sismica", bel, 2], ["bote_aereo", zilu, 2], ["dueto_sonico", bel, 1]][number - 1]
		for i in opens[2]:
			stage.combat.resolve(boss, {"golpe": opens[0]}, opens[1])
		check(sm.get_state() == ["rachada", "caida", "sem_folego"][number - 1], "janela %d" % number)
		stage.combat.resolve(boss, {"golpe": "coelhinho"}, zilu)
		mark("window%d" % number, {"hp": sm.get_total_hp(), "state": sm.get_state(), "stage": number})
		await wait("window%d_seen" % number)
		for i in 20:
			if sm.get_phase() != "combat":
				break
			stage.combat.resolve(boss, {"golpe": "coelhinho"}, zilu)
		if number < 3:
			await until(func(): return sm.get_phase() == "combat", "estágio %d" % (number + 1), 6)
			await frames(5)
			if stage.dialogue.box.esta_tocando():
				stage.dialogue.finish(stage.dialogue.box._id)
	check(sm.get_phase() == "defeated", "Dona Baratona derrotada")
	await frames(5)
	stage.dialogue.finish(stage.dialogue.box._id)
	await until(func(): return stage.dialogue.box._id == "fase5_encerramento" and stage.dialogue.box.esta_tocando(), "encerramento")
	stage.dialogue.finish("fase5_encerramento")
	await until(func(): return app.results != null, "resultado")
	await wait("boss_done")


func _boss_guest() -> void:
	await enter()
	await until(func(): return app.stage != null and coop.sync.in_control, "na arena, no controle", 20)
	var stage = app.stage
	var boss = stage.combat.boss
	check(stage.combat.guest and boss.machine.get_phase() == "idle", "chefona simulada só no host")
	stage.dialogue.box.pular()
	mark("intro_skip")
	await until(func(): return boss.presenting and boss.intro.current, "cutscene também aqui", 6)
	boss.combat.stage.dialogue.skip_intro()
	mark("presenting")
	await until(func(): return stage.dialogue.box._id == "chefao_apresentacao" and stage.dialogue.box.esta_tocando(), "conversa da chefona")
	mark("conversation")
	await wait("skip_talk")
	stage.dialogue.box.pular()
	await until(func(): return boss.bar._barra.visible and not stage.locked, "barra da chefona")
	check(stage.rig.camera.current, "câmera do P2 de volta")
	var seen := {}
	boss.acted.connect(func(event): seen[event.type] = true)
	for number in [1, 2, 3]:
		var there: Dictionary = await wait("window%d" % number)
		await until(func(): return absf(boss.bar.vida - there.hp) < 0.5 and boss.stance == there.state and boss.bar.estagio == there.stage, "janela %d: vida %.0f" % [number, there.hp])
		mark("window%d_seen" % number)
	check(seen.has("attack_telegraph") or seen.has("state_changed"), "eventos: %s" % [seen.keys()])
	await until(func(): return boss.bar.vida == 0 and stage.finished, "derrota nos dois", 15)
	await until(func(): return app.results != null, "resultado no convidado", 15)
	check(app.progress.get_petisco_count(stage.level_id) == 0, "arena não altera a campanha")
	mark("boss_done")


# ---- 100 ms and 3% of loss (MULTIPLAYER_SYNC 8.5) ----------------------------------------------------------

func _lag_host() -> void:
	coop.lead = "bilili"
	coop.open_lobby()
	coop.lobby.botao_comecar.pressed.emit()
	app.play(FASE)
	var stage = app.stage
	await frames(5)
	stage.dialogue.box.pular()
	for enemy in stage.combat.enemies:
		enemy.stunned = 1000
	mark("room", {"port": coop.lan.get_port()})
	await until(func(): return stage.remote, "P2 entrou pela rede ruim", 20)
	place(stage.active, Vector3(3.2, 0.02, 1.2))
	place(stage.partner, Vector3(3.8, 0.02, 2))
	await frames(30)
	mark("go")
	while not FileAccess.file_exists(dir.path_join("stopped")): # P1 walks too, for the other screen
		Input.action_press("move_right")
		await frames(40)
		Input.action_release("move_right")
		Input.action_press("move_left")
		await frames(40)
		Input.action_release("move_left")
	await frames(40)
	mark("final", {"pos": stage.partner.global_position})
	await wait("lag_done")


func _lag_guest() -> void:
	await wait("proxy")
	coop.open_lobby()
	coop.lan.join_room("127.0.0.1", 24569, coop._hash())
	if not await until(func(): return app.stage != null and coop.sync.in_control, "no controle pela rede ruim", 20):
		return
	await wait("go")
	await frames(30)
	var zilu = app.stage.active
	var bel = app.stage.partner
	app.stage.rig.yaw = 0
	var steps := [0.0, 0.0]
	var last := [zilu.global_position, bel.global_position]
	var clock := Time.get_ticks_msec()
	# A busy PC that freezes either process is not the network: skip what follows a freeze. Nothing hides
	# a silence longer than the 100 ms buffer (two states lost in a row still fit).
	var calm := 0
	var measured := 0
	for turn in 8:
		var key := "move_right" if turn % 2 == 0 else "move_left"
		Input.action_press(key)
		if turn % 3 == 1:
			Input.action_press("jump")
		for i in 40:
			await physics_frame
			var now := [zilu.global_position, bel.global_position]
			calm += 1
			if Time.get_ticks_msec() - clock > 100 or coop.sync._silence > 0.12:
				calm = 0
			clock = Time.get_ticks_msec()
			if calm > 10:
				measured += 1
				for who in 2:
					steps[who] = maxf(steps[who], now[who].distance_to(last[who]))
			last = now
		Input.action_release(key)
		Input.action_release("jump")
	mark("stopped")
	check(measured > 160, "medido em %d de 320 quadros" % measured)
	# 0.13 m a tick is a running jump (3.6 and 6.3 m/s). More than that would be a visible leap.
	check(steps[0] < 0.16, "própria gata sem salto: maior passo %.1f cm" % (steps[0] * 100))
	check(steps[1] < 0.16, "outra gata sem salto: maior passo %.1f cm" % (steps[1] * 100))
	var there: Dictionary = await wait("final")
	check(gap(zilu, there.pos) < 0.06, "parou a %.1f cm do host" % (gap(zilu, there.pos) * 100))
	mark("lag_done")


# ---- the host answers nobody while it loads a house --------------------------------------------------------

func _busy_host() -> void:
	coop.open_lobby()
	mark("room", {"port": coop.lan.get_port()})
	await create_timer(0.3).timeout
	OS.delay_msec(6500)
	await until(func(): return coop.lan.get_guest() != 0, "P2 entrou depois do carregamento", 15)
	await wait("inside")


func _busy_guest() -> void:
	await wait("room")
	await create_timer(0.6).timeout
	await enter()
	await until(func(): return coop.is_guest() and coop.lobby._conectado, "entrou mesmo com o host ocupado", 15)
	mark("inside")


## Straight in by address: the discovery port belongs to one process at a time.
func enter() -> void:
	var room: Dictionary = await wait("room")
	if not is_instance_valid(coop.lobby):
		coop.open_lobby()
	coop.lan.join_room("127.0.0.1", room.port, coop._hash())


# ---- in and out ten times (MULTIPLAYER_SYNC 8.3) -------------------------------------------------------

func _cycle_host() -> void:
	coop.lead = "bilili"
	coop.open_lobby()
	coop.lobby.botao_comecar.pressed.emit()
	app.play(FASE)
	var stage = app.stage
	await frames(5)
	stage.dialogue.box.pular()
	mark("room", {"port": coop.lan.get_port()})
	var before: float = stage.elapsed
	var began := Engine.get_physics_frames()
	for turn in 10:
		if not await until(func(): return stage.remote, "entrada %d" % (turn + 1), 15):
			return
		mark("in%d" % turn)
		if not await until(func(): return not stage.remote, "saída %d" % (turn + 1), 15):
			return
		check(stage.partner.id == "ziluzinha" and stage.hud._modo_parceira.text == "IA", "IA de volta")
	check(app.stage == stage and stage.find_children("*", "PetController", false, false).size() == 2, "2 gatas, mesma fase")
	check(stage.combat.enemies.size() + stage.combat.defeated == 15, "15 baratas no total")
	var real := (Engine.get_physics_frames() - began) / 60.0
	check(absf(stage.elapsed - before - real) < 0.1, "relógio contínuo: %.1f s de jogo em %.1f s" % [stage.elapsed - before, real])
	# One cat faints: nobody loses control. Both: the house restarts for the two.
	await until(func(): return stage.remote, "última entrada", 15)
	var fight = stage.combat
	fight.protection = {stage.active: 0.0, stage.partner: 0.0}
	fight.hurt(stage.active, 999)
	check(stage.active.id == "bilili" and stage.active.down > 0 and app.stage == stage, "P1 desmaiou e segue com a Belinha")
	await wait("saw_faint")
	fight.hurt(stage.partner, 999)
	await until(func(): return app.stage != null and is_instance_valid(app.stage) and app.stage.elapsed < 5 and app.stage.remote, "fase reiniciada para os dois", 20)
	await wait("restarted")
	app.world_map()
	await wait("back_on_map")


func _cycle_guest() -> void:
	for turn in 10:
		await enter()
		if not await until(func(): return app.stage != null and coop.sync.in_control, "dentro %d" % (turn + 1), 15):
			return
		await wait("in%d" % turn)
		check(app.stage.combat.enemies.size() <= 15 and app.stage.hud._modo_parceira.text == "P1", "fase sincronizada")
		app.world_map() # Leaving the stage leaves the pair.
		await until(func(): return coop.lan.get_mode() == "idle", "fora")
	await enter()
	await until(func(): return app.stage != null and coop.sync.in_control, "última entrada", 15)
	var first = app.stage
	await until(func(): return first.partner.down > 0, "desmaio da Belinha visto aqui")
	mark("saw_faint")
	await until(func(): return is_instance_valid(app.stage) and app.stage != null and coop.sync.number == 2 and coop.sync.in_control, "fase nova no convidado", 20)
	check(app.stage.combat.enemies.size() == 15 and app.stage.dialogue.box.esta_tocando(), "15 baratas e abertura de novo")
	mark("restarted")
	await until(func(): return app.stage == null, "host voltou ao mapa, convidado foi junto")
	check(coop.is_guest(), "a dupla continua")
	mark("back_on_map")
