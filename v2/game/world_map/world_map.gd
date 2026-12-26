extends Node3D
## Mapa da Vizinhança: seleção de fase e placar de Petiscos. Só apresentação.
## As fases vêm de levels.json. O progresso entra por set_progress() (o save é da Etapa D).

signal jogar_pressionado(level_id: String)

const MAPA := Vector2(34, 22)  # o mesmo MAP_W, MAP_H de build_world_map.py
const FOV := 30.0
const INCLINACAO := 46.0
const INCLINACAO_FOCO := 35.0  # mais baixa: mostra as fachadas
const GIRO := -8.0
# meia largura e meia altura do bairro, em metros, para a visão geral caber
const MEIO_BAIRRO := Vector2(20.0, 10.0)
const LUZES := {"casarao": Color(0.45, 0.5, 1.0), "ralo_coroa": Color(0.45, 1.0, 0.35)}

var levels: Array = []
var titulo := ""
var progresso := {}  # id da fase -> [bool, bool, bool]
var selecionada := 0
var geral := true

var _alvos: Array[Vector3] = []
var _topos: Array[float] = []
var _alvo := Vector3.ZERO
var _dist := 55.0
var _inclina := INCLINACAO
var _desloca := Vector2.ZERO  # h_offset e v_offset
var _tempo := 0.0

@onready var camera: Camera3D = $Camera
@onready var hud = $HUD/Raiz
@onready var anel: MeshInstance3D = $Anel
@onready var foco: OmniLight3D = $Foco


func _ready() -> void:
	_carrega_dados()
	var sufixo := "_mobile" if OS.has_feature("mobile") else ""
	var diorama: Node3D = load("res://world_map/world_map%s.glb" % sufixo).instantiate()
	add_child(diorama)
	for l in levels:
		var p := no_mapa(l.map_node)
		_alvos.append(p)
		var casa := diorama.find_child(l.id, true, false) as MeshInstance3D
		var topo := 3.0  # fase sem modelo ainda: marcador a uma altura padrão
		if casa:
			topo = casa.get_aabb().end.y
		_topos.append(topo)
		if LUZES.has(l.map_node.icon):
			_lampada(p + Vector3(0, 2.6, 2.2), LUZES[l.map_node.icon], 2.4, 8.0)
		if l.kind == "chefao":
			_anel_fixo(p, Color(1.0, 0.18, 0.25))
	hud.monta(levels, titulo)
	hud.fase_escolhida.connect(seleciona)
	hud.passo_pedido.connect(func(d: int): seleciona(wrapi(selecionada + d, 0, levels.size())))
	hud.geral_pedida.connect(ve_bairro)
	hud.jogar_pedido.connect(joga)
	get_viewport().size_changed.connect(_atualiza_hud)
	selecionada = _sugerida()
	_atualiza_hud()
	_enquadra(1.0)


func _carrega_dados() -> void:
	# rodando do projeto, o dado vivo é specs/data; no jogo exportado, a cópia em res://data
	var caminho := "res://data/levels.json"
	if OS.has_feature("editor"):
		var fonte := ProjectSettings.globalize_path("res://").path_join("../../specs/data/levels.json").simplify_path()
		if FileAccess.file_exists(fonte):
			caminho = fonte
	var dados = JSON.parse_string(FileAccess.get_file_as_string(caminho))
	if not (dados is Dictionary and dados.get("schema_version") == 1.0):
		push_error("levels.json inválido ou ausente: " + caminho)
		return
	levels = dados.levels
	levels.sort_custom(func(a, b): return a.order < b.order)
	titulo = dados.map.name


func no_mapa(no: Dictionary) -> Vector3:
	return Vector3((no.x - 0.5) * MAPA.x, 0, (no.y - 0.5) * MAPA.y)


func petiscos(id: String) -> Array:
	return progresso.get(id, [false, false, false])


func desbloqueada(i: int) -> bool:
	var antes = levels[i].unlock_after
	return antes == null or petiscos(antes)[0]


func set_progress(novo: Dictionary) -> void:
	progresso = novo
	selecionada = _sugerida()
	_atualiza_hud()


## A primeira casa aberta que ainda não foi concluída.
func _sugerida() -> int:
	var ultima := 0
	for i in levels.size():
		if desbloqueada(i):
			ultima = i
			if not petiscos(levels[i].id)[0]:
				return i
	return ultima


func seleciona(i: int) -> void:
	selecionada = i
	geral = false
	_atualiza_hud()


func ve_bairro() -> void:
	geral = true
	_atualiza_hud()


func joga() -> void:
	if not levels.is_empty() and desbloqueada(selecionada):
		jogar_pressionado.emit(levels[selecionada].id)


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("ui_right"):
		seleciona(wrapi(selecionada + 1, 0, levels.size()))
	elif event.is_action_pressed("ui_left"):
		seleciona(wrapi(selecionada - 1, 0, levels.size()))
	elif event.is_action_pressed("ui_accept"):
		joga()
	elif event.is_action_pressed("ui_cancel"):
		ve_bairro()


func _exit_tree() -> void:
	get_window().content_scale_factor = 1.0


## Com a tela em pé, o esticamento pela largura deixaria o texto minúsculo: compensa.
func _ajusta_escala() -> void:
	var janela := get_window()
	var base := Vector2(janela.content_scale_size)
	var fator := maxf(1.0, base.x / base.y) if janela.size.x < janela.size.y and base.y > 0 else 1.0
	if not is_equal_approx(janela.content_scale_factor, fator):
		janela.content_scale_factor = fator


func _atualiza_hud() -> void:
	_ajusta_escala()
	if levels.is_empty():
		return
	var estado := []
	for i in levels.size():
		estado.append({"aberta": desbloqueada(i), "petiscos": petiscos(levels[i].id)})
	hud.atualiza(estado, selecionada, geral)


func _process(delta: float) -> void:
	if levels.is_empty():
		return
	_tempo += delta
	_enquadra(1.0 - exp(-delta * 4.0))
	var p := _alvos[selecionada]
	anel.position = p + Vector3(0, 0.12, 0)
	anel.scale = Vector3.ONE * (1.0 + 0.035 * sin(_tempo * 3.2))
	foco.position = foco.position.lerp(p + Vector3(-1.0, 4.5, 3.5), 1.0 - exp(-delta * 6.0))
	for i in levels.size():
		# casa da frente leva o marcador embaixo, a do fundo em cima: não se cobrem
		var embaixo: bool = not geral or levels[i].map_node.y > 0.5
		var ancora := _alvos[i] + (Vector3(0, 0, 3.1) if embaixo else Vector3(0, _topos[i] + 0.3, 0))
		hud.posiciona(i, camera.unproject_position(ancora), not camera.is_position_behind(ancora), embaixo)


func _enquadra(k: float) -> void:
	var tela := get_viewport().get_visible_rect().size
	var livre: Rect2 = hud.area_livre()
	var tg := tan(deg_to_rad(FOV) * 0.5)
	var alvo := Vector3(0, 0, 0.6)
	var dist: float = maxf(MEIO_BAIRRO.x / (tg * livre.size.x / livre.size.y), MEIO_BAIRRO.y / tg) * tela.y / livre.size.y
	if not geral:
		alvo = _alvos[selecionada] + Vector3(0, 1.7, 0)
		# perto o bastante para a casa encher a área livre (uns 8,5 m de largura por 10,5 m de altura)
		dist = tela.y / (2.0 * tg * minf(livre.size.x / 8.5, livre.size.y / 10.5))
	_alvo = _alvo.lerp(alvo, k)
	_dist = lerpf(_dist, dist, k)
	# h_offset e v_offset levam o alvo para o meio da área que o painel deixa livre
	var metro_por_px := 2.0 * _dist * tg / tela.y
	var sobra := (tela * 0.5 - livre.get_center()) * metro_por_px
	_desloca = _desloca.lerp(Vector2(sobra.x, -sobra.y), k)
	_inclina = lerpf(_inclina, INCLINACAO if geral else INCLINACAO_FOCO, k)
	var a := deg_to_rad(_inclina)
	var g := deg_to_rad(GIRO)
	camera.position = _alvo + Vector3(sin(g) * cos(a), sin(a), cos(g) * cos(a)) * _dist
	camera.look_at(_alvo)
	camera.h_offset = _desloca.x
	camera.v_offset = _desloca.y
	var atr: CameraAttributesPractical = camera.attributes
	atr.dof_blur_far_enabled = not geral
	atr.dof_blur_near_enabled = not geral
	atr.dof_blur_far_distance = _dist + 6.0
	atr.dof_blur_near_distance = _dist - 7.0


func _lampada(pos: Vector3, cor: Color, energia: float, alcance: float) -> void:
	var l := OmniLight3D.new()
	l.position = pos
	l.light_color = cor
	l.light_energy = energia
	l.omni_range = alcance
	add_child(l)


func _anel_fixo(pos: Vector3, cor: Color) -> void:
	var malha := TorusMesh.new()
	malha.inner_radius = 3.6
	malha.outer_radius = 3.85
	var mat := StandardMaterial3D.new()
	mat.albedo_color = cor
	mat.emission_enabled = true
	mat.emission = cor
	mat.emission_energy_multiplier = 1.6
	malha.material = mat
	var mi := MeshInstance3D.new()
	mi.mesh = malha
	mi.position = pos + Vector3(0, 0.07, 0.15)
	mi.scale.y = 0.3
	add_child(mi)
