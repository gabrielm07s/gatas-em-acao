extends Control
## Camada de toque: analógico nativo à esquerda e botões à direita, todos multitoque.
## Alimenta as ações do InputMap, então o jogo lê Input igual ao teclado e ao controle.

signal acao_tocada(acao: StringName, pressionada: bool)

const Kit := preload("res://ui/hud/ui_kit.gd")
const BotaoRedondo := preload("res://ui/hud/botao_redondo.gd")
const MOVIMENTO := [&"move_left", &"move_right", &"move_forward", &"move_back"]
## ação: [rótulo, diâmetro, centro medido do canto inferior direito, cor]
const BOTOES := {
	&"jump": ["Pular", 150.0, Vector2(112, 118), Color("3f9e5a")],
	&"attack": ["Ataque", 124.0, Vector2(272, 90), Color("d0562f")],
	&"special": ["Especial", 112.0, Vector2(252, 242), Color("7a55b5")],
	&"meow": ["Miar", 104.0, Vector2(100, 286), Color("2f86b5")],
	&"swap": ["Trocar Gata", 104.0, Vector2(96, 410), Color("c78a14")],
	&"interact": ["Usar", 96.0, Vector2(382, 196), Color("7a6357")],
}

var joystick: VirtualJoystick
var visuais: Dictionary = {}  # ação -> BotaoRedondo
var _botoes: Dictionary = {}  # ação -> TouchScreenButton


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	for acao: StringName in MOVIMENTO + BOTOES.keys():
		if not InputMap.has_action(acao):
			InputMap.add_action(acao)
	joystick = VirtualJoystick.new()
	joystick.joystick_mode = VirtualJoystick.JOYSTICK_DYNAMIC
	joystick.joystick_size = 210.0
	joystick.tip_size = 96.0
	joystick.initial_offset_ratio = Vector2(0.38, 0.6)
	joystick.action_left = &"move_left"
	joystick.action_right = &"move_right"
	joystick.action_up = &"move_forward"
	joystick.action_down = &"move_back"
	for estado in ["normal", "pressed"]:
		joystick.add_theme_stylebox_override(estado + "_joystick", _disco(Color(0.23, 0.16, 0.13, 0.42), Color(1, 0.96, 0.9, 0.8)))
		joystick.add_theme_stylebox_override(estado + "_tip", _disco(Kit.CREME, Kit.TINTA))
	add_child(joystick)
	for acao: StringName in BOTOES:
		var ficha: Array = BOTOES[acao]
		var botao := TouchScreenButton.new()
		var forma := CircleShape2D.new()
		forma.radius = ficha[1] * 0.5
		botao.shape = forma
		botao.shape_visible = false
		botao.action = acao
		var visual := BotaoRedondo.new(ficha[0], ficha[1], ficha[3])
		visual.position = -visual.size * 0.5
		botao.add_child(visual)
		botao.pressed.connect(_toque.bind(acao, true))
		botao.released.connect(_toque.bind(acao, false))
		add_child(botao)
		_botoes[acao] = botao
		visuais[acao] = visual
	mostra_interagir(false)
	resized.connect(_ajusta)
	_ajusta()


## O botão de interagir só aparece quando há o que usar por perto.
func mostra_interagir(sim: bool) -> void:
	_botoes[&"interact"].visible = sim


## Áreas ocupadas (globais), para conferir sobreposição.
func areas() -> Array[Rect2]:
	var lista: Array[Rect2] = []
	for visual: Control in visuais.values():
		if visual.is_visible_in_tree():
			lista.append(visual.get_global_rect())
	if is_visible_in_tree():
		var repouso := joystick.global_position + joystick.size * joystick.initial_offset_ratio
		lista.append(Rect2(repouso - Vector2.ONE * joystick.joystick_size * 0.5, Vector2.ONE * joystick.joystick_size))
	return lista


func _toque(acao: StringName, pressionada: bool) -> void:
	visuais[acao].apertado = pressionada
	acao_tocada.emit(acao, pressionada)


func _ajusta() -> void:
	joystick.position = Vector2(0, size.y - 380)
	joystick.size = Vector2(420, 380)
	for acao: StringName in _botoes:
		_botoes[acao].position = size - (BOTOES[acao][2] as Vector2)


func _disco(fundo: Color, borda: Color) -> StyleBoxFlat:
	var s := StyleBoxFlat.new()
	s.bg_color = fundo
	s.border_color = borda
	s.set_border_width_all(5)
	s.set_corner_radius_all(200)
	s.corner_detail = 24
	return s
