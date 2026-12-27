extends Control
## Pausa e Opções. O volume é aplicado direto nos barramentos; o resto é só avisado.
## Pausar a árvore, aplicar o perfil gráfico, salvar e abrir com Esc são do jogo.

signal continuar_pedido
signal reiniciar_pedido
signal mapa_pedido
signal voltar_pedido  ## modo Opções (vindo do menu principal)
signal volume_alterado(barramento: String, valor: float)  ## 0 a 1
signal perfil_escolhido(id: String)  ## alto, equilibrado ou mobile
signal toque_alterado(ligado: bool)

const Kit := preload("res://ui/hud/ui_kit.gd")
const Moldura := preload("res://ui/hud/moldura.gd")
const Icone := preload("res://core/menus/icone_menu.gd")
const Botao := preload("res://core/menus/botao_menu.gd")
const Comum := preload("res://core/menus/comum.gd")

const PAINEL := Vector2(1160, 630)
const BARRAMENTOS := [["Master", "Geral"], ["Music", "Música"], ["SFX", "Efeitos"], ["Ambience", "Ambiente"], ["UI", "Interface"], ["Voice", "Vozes"]]
const PERFIS := [["alto", "Alto 1080p"], ["equilibrado", "Equilibrado 720p"], ["mobile", "Mobile"]]

var sliders: Dictionary = {}  # barramento -> HSlider
var perfis: Dictionary = {}  # id -> Botao
var botao_toque: Botao
var botao_continuar: Botao
var botao_reiniciar: Botao
var botao_mapa: Botao
var botao_voltar: Botao

var _porcentos: Dictionary = {}
var _titulo: Label
var _so_opcoes := false


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	mouse_filter = Control.MOUSE_FILTER_STOP
	# o project.godot ainda não aponta o layout de áudio; sem isso só existe o Master
	if AudioServer.get_bus_index("SFX") < 0:
		AudioServer.set_bus_layout(load("res://audio/default_bus_layout.tres"))
	var veu := ColorRect.new()
	veu.color = Color(0.16, 0.07, 0.04, 0.68)
	veu.mouse_filter = Control.MOUSE_FILTER_IGNORE
	veu.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(veu)

	var palco := Comum.palco(self, PAINEL)
	var painel := Moldura.new(Kit.CREME, true)
	Comum.poe(palco, painel, Rect2(Vector2.ZERO, PAINEL))
	_titulo = Comum.fita(painel, "Pausa", Rect2(400, -20, 360, 84))
	Comum.texto(painel, Kit.rotulo("Volume", 28, Kit.TINTA, true), Rect2(40, 74, 590, 40))
	Comum.texto(painel, Kit.rotulo("Gráficos", 28, Kit.TINTA, true), Rect2(700, 74, 420, 40))
	var bolinha := _bolinha()
	for i in BARRAMENTOS.size():
		_cria_volume(painel, BARRAMENTOS[i][0], BARRAMENTOS[i][1], 108 + i * 60, bolinha)

	var grupo := ButtonGroup.new()
	for i in PERFIS.size():
		var id: String = PERFIS[i][0]
		var b := Botao.new(PERFIS[i][1], Kit.MADEIRA, Icone.Tipo.NENHUM, 24, true)
		b.button_group = grupo
		Comum.poe(painel, b, Rect2(700, 118 + i * 86, 420, 76))
		b.pressed.connect(func() -> void: perfil_escolhido.emit(id))
		perfis[id] = b
	define_perfil("mobile" if OS.has_feature("mobile") else "alto")
	botao_toque = Botao.new("", Color("2f86b5"), Icone.Tipo.NENHUM, 24, true)
	Comum.poe(painel, botao_toque, Rect2(700, 396, 420, 76))
	botao_toque.toggled.connect(func(ligado: bool) -> void:
		define_toque(ligado)
		toque_alterado.emit(ligado))
	define_toque(DisplayServer.is_touchscreen_available())

	botao_continuar = _acao(painel, "Continuar", Color("3f9e5a"), Icone.Tipo.JOGAR, Rect2(40, 500, 280, 96), continuar_pedido)
	botao_reiniciar = _acao(painel, "Reiniciar Fase", Color("2f86b5"), Icone.Tipo.REINICIAR, Rect2(336, 500, 280, 96), reiniciar_pedido)
	botao_mapa = _acao(painel, "Voltar ao Mapa da Vizinhança", Kit.MADEIRA, Icone.Tipo.MAPA, Rect2(632, 500, 488, 96), mapa_pedido)
	botao_voltar = _acao(painel, "Voltar", Color("3f9e5a"), Icone.Tipo.VOLTAR, Rect2(430, 500, 300, 96), voltar_pedido)
	visible = false


func abre(so_opcoes := false) -> void:
	_so_opcoes = so_opcoes
	_titulo.text = "Opções" if so_opcoes else "Pausa"
	for b: Botao in [botao_continuar, botao_reiniciar, botao_mapa]:
		b.visible = not so_opcoes
	botao_voltar.visible = so_opcoes
	for barramento: String in sliders:
		var i := AudioServer.get_bus_index(barramento)
		var valor := 0.0 if AudioServer.is_bus_mute(i) else db_to_linear(AudioServer.get_bus_volume_db(i))
		sliders[barramento].set_value_no_signal(roundf(valor * 100.0))
		_porcentos[barramento].text = "%d%%" % sliders[barramento].value
	visible = true
	(botao_voltar if so_opcoes else botao_continuar).grab_focus()


func fecha() -> void:
	visible = false


func define_perfil(id: String) -> void:
	perfis[id].button_pressed = true


func define_toque(ligado: bool) -> void:
	botao_toque.set_pressed_no_signal(ligado)
	botao_toque.text = "Controle touch: ligado" if ligado else "Controle touch: desligado"
	botao_toque.queue_redraw()


## Co-op: só retoma quem pausou ou o host.
func define_pode_continuar(pode: bool) -> void:
	botao_continuar.disabled = not pode


func _unhandled_input(event: InputEvent) -> void:
	if not visible or not event.is_action_pressed("ui_cancel"):
		return
	get_viewport().set_input_as_handled()
	if _so_opcoes:
		voltar_pedido.emit()
	elif not botao_continuar.disabled:
		continuar_pedido.emit()


func _acao(painel: Control, texto: String, cor: Color, desenho: Icone.Tipo, area: Rect2, aviso: Signal) -> Botao:
	var b := Botao.new(texto, cor, desenho, 23)
	Comum.poe(painel, b, area)
	b.pressed.connect(func() -> void: aviso.emit())
	return b


func _cria_volume(painel: Control, barramento: String, nome: String, y: float, bolinha: Texture2D) -> void:
	var rotulo := Comum.texto(painel, Kit.rotulo(nome, 23, Kit.TINTA, true), Rect2(40, y, 150, 64))
	rotulo.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	var s := HSlider.new()
	s.max_value = 100.0
	s.step = 5.0
	s.scrollable = false
	var trilho := Kit.liso(Color("2e1c14"), 9)
	trilho.content_margin_top = 9
	trilho.content_margin_bottom = 9
	var cheio := Kit.liso(Kit.OURO, 9)
	cheio.content_margin_top = 9
	cheio.content_margin_bottom = 9
	s.add_theme_stylebox_override("slider", trilho)
	s.add_theme_stylebox_override("grabber_area", cheio)
	s.add_theme_stylebox_override("grabber_area_highlight", cheio)
	for icone_nome: String in ["grabber", "grabber_highlight", "grabber_disabled"]:
		s.add_theme_icon_override(icone_nome, bolinha)
	Comum.poe(painel, s, Rect2(212, y, 320, 64))
	_porcentos[barramento] = Comum.texto(painel, Kit.rotulo("100%", 23, Kit.SUAVE, true), Rect2(550, y, 80, 64))
	s.value_changed.connect(func(valor: float) -> void:
		var i := AudioServer.get_bus_index(barramento)
		AudioServer.set_bus_mute(i, valor <= 0.0)
		AudioServer.set_bus_volume_db(i, linear_to_db(maxf(valor, 0.01) / 100.0))
		_porcentos[barramento].text = "%d%%" % valor
		volume_alterado.emit(barramento, valor / 100.0))
	sliders[barramento] = s


## Pegador grande o bastante para o dedo.
func _bolinha() -> Texture2D:
	var degrade := Gradient.new()
	degrade.offsets = PackedFloat32Array([0.0, 0.62, 0.66, 0.9, 0.96])
	degrade.colors = PackedColorArray([Color.WHITE, Kit.CREME, Kit.OURO_ESCURO, Kit.OURO_ESCURO, Color(Kit.OURO_ESCURO, 0.0)])
	var t := GradientTexture2D.new()
	t.width = 46
	t.height = 46
	t.gradient = degrade
	t.fill = GradientTexture2D.FILL_RADIAL
	t.fill_from = Vector2(0.5, 0.5)
	t.fill_to = Vector2(1.0, 0.5)
	return t
