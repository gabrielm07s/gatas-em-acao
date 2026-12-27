extends Node
## Co-op on the local network (specs/MULTIPLAYER_SYNC.md): lobby, who plays which cat, and keeping both
## devices on the same screen. LanSyncManager owns the connection, stage_sync.gd the match itself.

const Lobby := preload("res://ui/menus/coop_lobby.tscn")
const Sync := preload("res://net/stage_sync.gd")
const Kit := preload("res://ui/hud/ui_kit.gd")
const DEVICE := "user://coop_device.txt"
const SWAP_MSEC := 3000
const OTHER := {"bilili": "ziluzinha", "ziluzinha": "bilili"}
const REASONS := {
	"protocolo": "Versões diferentes do jogo. Atualize os dois aparelhos.",
	"dados": "Os dados do jogo são diferentes. Atualize o jogo nos dois aparelhos.",
	"lotada": "Esta sala já tem dois jogadores.",
	"reservada": "O lugar está guardado para quem acabou de sair. Tente de novo em 1 minuto.",
	"sem_resposta": "Não conectou. Os dois estão na mesma Wi-Fi? Evite rede de convidados e permita o jogo no firewall do Windows em redes privadas.",
}

var app
var lan := LanSyncManager.new()
var sync := Sync.new()
var lead := "ziluzinha" ## player 1's cat
var lobby
var _place := [] ## host: what the guest was told. guest: what the host said
var _asks := {1: -SWAP_MSEC, 2: -SWAP_MSEC}
var _paused := false
var _pauser := 1
var _label: Label
var _fade: Tween


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	app = get_parent()
	name = "Coop"
	lan.name = "Lan"
	sync.name = "Stage"
	sync.lan = lan
	sync.session = self
	add_child(lan)
	add_child(sync)
	lan.room_name = "Celular" if OS.has_feature("mobile") else "Computador"
	lan.device = _device()
	lan.guest_joined.connect(_guest_joined)
	lan.guest_left.connect(_guest_left)
	lan.joined.connect(func(): lobby.mostra_aviso("Você entrou. Aguardando o Jogador 1."))
	lan.join_failed.connect(_join_failed)
	lan.host_left.connect(_host_left)
	lan.rooms_changed.connect(func(rooms): if is_instance_valid(lobby): lobby.mostra_salas(rooms))
	# Fires before the stage's own _ready, which spawns the cats.
	app.child_entered_tree.connect(_adopt)


## Random, only to give the seat back to who dropped.
func _device() -> String:
	var id := FileAccess.get_file_as_string(DEVICE) if FileAccess.file_exists(DEVICE) else ""
	if id.length() != 32:
		id = Crypto.new().generate_random_bytes(16).hex_encode()
		var file := FileAccess.open(DEVICE, FileAccess.WRITE)
		if file:
			file.store_string(id)
	return id


func hosting() -> bool:
	return lan.get_mode() == "hosting"


func is_guest() -> bool:
	return lan.get_mode() == "joined"


func has_guest() -> bool:
	return lan.get_guest() != 0


# ---- lobby ----------------------------------------------------------------------------

func open_lobby() -> void:
	lobby = Lobby.instantiate()
	app._replace(lobby)
	app.audio.screen("menu_mapa")
	lobby.voltar_pedido.connect(func():
		lan.leave()
		app.menu())
	lobby.criar_sala_pedido.connect(_create)
	lobby.procurar_salas_pedido.connect(_search)
	lobby.entrar_na_sala_pedido.connect(func(room): _join(lan.join_room(room.address, room.port, _hash())))
	lobby.entrar_por_codigo_pedido.connect(func(code):
		if not _join(lan.join_code(code, _hash())):
			lobby.mostra_erro("Código inválido. Confira os 4 caracteres."))
	lobby.entrar_por_ip_pedido.connect(func(ip): _join(lan.join(ip, _hash())))
	lobby.remover_convidado_pedido.connect(_kick)
	lobby.gata_pedida.connect(_cat_asked)
	lobby.comecar_pedido.connect(func(_cat): app.world_map())
	lobby.define_gata_p1(lead)
	lobby.abre()


func _hash() -> String:
	return app.db.get_data_hash()


func _create() -> void:
	if lan.host(_hash()):
		_place = []
		lobby.mostra_sala(lan.get_code(), lan.get_address(), lan.get_port())
	else:
		lobby.falha_ao_criar("Não foi possível abrir a sala: portas 24560 a 24569 ocupadas.")


func _search() -> void:
	if not lan.search(_hash()):
		lobby.mostra_erro("A lista automática não abriu neste aparelho. Use o código ou o IP.")


func _join(started: bool) -> bool:
	if started:
		lobby.mostra_aviso("Conectando…")
	return started


func _join_failed(reason: String) -> void:
	if is_instance_valid(lobby):
		_search()
		lobby.mostra_erro(REASONS.get(reason, REASONS.sem_resposta))


func _cat_asked(id: String) -> void:
	if hosting() and not has_guest():
		lead = id
	elif (hosting() and id != lead) or (is_guest() and id == lead):
		ask_swap()


func _kick() -> void:
	_farewell.rpc_id(lan.get_guest(), "O Jogador 1 removeu você da sala.")
	await get_tree().create_timer(0.3).timeout
	lan.kick()


@rpc("authority", "call_remote", "reliable")
func _farewell(text: String) -> void:
	_quit(text)


# ---- people coming and going --------------------------------------------------------------

func _guest_joined() -> void:
	_place = []
	if is_instance_valid(lobby):
		lobby.define_jogador2(true)


func _guest_left() -> void:
	sync.guest_left()
	if is_instance_valid(lobby):
		lobby.define_jogador2(false)
	if _paused and _pauser == 2 and app.stage:
		app.resume()


func _host_left() -> void:
	_quit("O Jogador 1 encerrou a partida. Seu progresso está salvo.")


## Guest: back to playing alone.
func _quit(text: String) -> void:
	_place = []
	sync.release()
	lan.leave()
	if is_instance_valid(lobby):
		lobby.saiu_da_sala(text)
		_search()
	elif app.stage or app.results:
		app.world_map()
	say(text)


## The guest follows; it does not pick the house or restart it.
func refuses_play() -> bool:
	if is_guest():
		say("Quem escolhe a casa é o Jogador 1.")
	return is_guest()


# ---- both devices on the same screen ---------------------------------------------------------

func _adopt(node: Node) -> void:
	if not node.has_signal("completed"):
		return
	if hosting():
		node.lead = lead
		sync.bind(node, sync.number + 1)
	elif is_guest():
		node.guest = true
		node.lead = OTHER[lead]
		sync.bind(node, _place[1])


func _process(_dt: float) -> void:
	if hosting():
		var live: bool = app.stage != null and not app.stage.finished
		if app.stage and not app.stage.remote:
			lead = app.stage.active.id # Next to the AI, the host swaps at will.
		lan.level = app.stage.level_id if live else ""
		lan.slot_free = OTHER[lead]
		var kind := "stage" if live else ("lobby" if is_instance_valid(lobby) else "map")
		var now := [kind, sync.number, _house() if live else "", lead]
		if app.stage and app.stage.finished:
			now = _place # Results: the guest closes its own.
		if has_guest() and not now.is_empty() and now != _place:
			_place = now
			_go.rpc_id(lan.get_guest(), now)
	elif is_guest() and not _place.is_empty() and _place[0] == "stage" and app.stage == null:
		_quit("Você saiu da dupla.")
	if get_tree().paused != _paused:
		_paused = get_tree().paused
		_pauser = 2 if is_guest() else 1
		app.pause.define_pode_continuar(true)
		if app.stage and sync.linked:
			if is_guest():
				_pause.rpc_id(1, _paused)
			else:
				_pause.rpc_id(lan.get_guest(), _paused)


func _house() -> String:
	return "arena" if app.arena_only else app.stage.level_id


@rpc("authority", "call_remote", "reliable")
func _go(place: Array) -> void:
	var before := _place
	_place = place
	lead = place[3]
	match place[0]:
		"lobby":
			if is_instance_valid(lobby):
				lobby.entrou_na_sala(lead)
		"map":
			if not app.results:
				app.world_map()
				say("Aguardando o Jogador 1 escolher a casa.")
		"stage":
			if not before.is_empty() and before[0] == "stage" and before[1] == place[1]:
				return
			if place[2] == "arena": # boot option --arena: the boss without the campaign
				app.arena()
			else:
				app.play(place[2], true)
			if app.stage:
				sync.send("ready", [])
			else:
				_quit("Esta casa não existe neste aparelho. Atualize o jogo.")


## Guest: the match ended here too. It counts for houses this device has already opened.
func finish_stage(run: Dictionary) -> void:
	_place = ["map", 0, "", lead]
	var training: bool = app.arena_only
	app.arena_only = training or not app.progress.is_unlocked(app.stage.level_id)
	app.stage.completed.emit(run)
	app.arena_only = training


## Anyone pauses. Only who paused, or the host, resumes.
@rpc("any_peer", "call_remote", "reliable")
func _pause(on: bool) -> void:
	var from := multiplayer.get_remote_sender_id()
	if app.stage == null or (from != 1 and (from != lan.get_guest() or (not on and _pauser != 2))):
		return
	if on:
		app.options()
		if get_tree().paused:
			_pauser = 1 if is_guest() else 2
			app.pause.define_pode_continuar(not is_guest())
			say("O outro jogador pausou.")
	else:
		app.pause.define_pode_continuar(true)
		app.resume()
	_paused = get_tree().paused


# ---- trading cats: asked by one, accepted by the other within 3 s ---------------------------------

func ask_swap() -> bool:
	if is_guest():
		_swap_asked.rpc_id(1)
		say("Pedido de troca enviado ao Jogador 1.")
	else:
		_ask(1)
	return false


@rpc("any_peer", "call_remote", "reliable")
func _swap_asked() -> void:
	if has_guest() and multiplayer.get_remote_sender_id() == lan.get_guest():
		_ask(2)


func _ask(who: int) -> void:
	var now := Time.get_ticks_msec()
	_asks[who] = now
	if now - _asks[3 - who] > SWAP_MSEC:
		tell(3 - who, "O Jogador %d quer trocar de gata. Para aceitar, troque também em 3 s." % who)
		return
	_asks = {1: -SWAP_MSEC, 2: -SWAP_MSEC}
	if app.stage and not sync.trade():
		return
	lead = OTHER[lead]
	if is_instance_valid(lobby):
		lobby.define_gata_p1(lead)


# ---- notices ----------------------------------------------------------------------------------------

func tell(who: int, text: String) -> void:
	if who == 1:
		say(text)
	elif has_guest():
		say.rpc_id(lan.get_guest(), text)


## A line under the clock that leaves by itself. Never takes input.
@rpc("authority", "call_remote", "reliable")
func say(text: String) -> void:
	if _label == null:
		_label = Kit.rotulo("", 21, Kit.CREME, true)
		_label.add_theme_stylebox_override("normal", Kit.caixa(Color(Kit.MADEIRA, 0.92), Kit.OURO, 3, 18, 10))
		_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		_label.mouse_filter = Control.MOUSE_FILTER_IGNORE
		_label.set_anchors_and_offsets_preset(Control.PRESET_CENTER_TOP)
		_label.grow_horizontal = Control.GROW_DIRECTION_BOTH
		_label.offset_top = 96
		app.overlay.add_child(_label)
	_label.text = text
	_label.autowrap_mode = TextServer.AUTOWRAP_OFF
	_label.custom_minimum_size.x = 0
	if _label.get_minimum_size().x > 540: # the gap between the cat's card and the roach counter
		_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		_label.custom_minimum_size.x = 540
	_label.reset_size()
	_label.reset_size.call_deferred() # the height of a wrapped line is only known now
	_label.modulate.a = 1
	if _fade:
		_fade.kill()
	_fade = create_tween()
	_fade.tween_interval(3.5)
	_fade.tween_property(_label, "modulate:a", 0.0, 0.4)


## A phone call must not cost the match: while the host's app sleeps, both wait up to 30 s.
# shortcut: not tried on a real phone; check in the first APK with the co-op.
func _notification(what: int) -> void:
	if what == NOTIFICATION_APPLICATION_PAUSED and hosting():
		lan.set_guest_timeout(30000)
	elif what == NOTIFICATION_APPLICATION_RESUMED and hosting():
		await get_tree().create_timer(2.0).timeout
		sync.watch_guest()
