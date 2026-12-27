extends Control
## Camada de toque: analógico nativo à esquerda e botões à direita, todos multitoque.
## Alimenta as ações do InputMap, então o jogo lê Input igual ao teclado e ao controle.

signal acao_tocada(acao: StringName, pressionada: bool)

const Kit := preload("res://ui/hud/ui_kit.gd")
const BotaoRedondo := preload("res://ui/hud/botao_redondo.gd")
const Icone := preload("res://ui/hud/icone.gd")
const Anel := preload("res://ui/hud/anel.gd")
const MOVIMENTO := [&"move_left", &"move_right", &"move_forward", &"move_back"]
## ação: [rótulo, diâmetro, centro medido do canto inferior direito, cor, ícone]
## Ataque, Especial e Miar ficam num arco em volta do Pular, ao alcance do polegar.
const BOTOES := {
	&"jump": ["Pular", 150.0, Vector2(112, 118), Color("3f9e4d"), Icone.Tipo.PULO],
	&"attack": ["Ataque", 124.0, Vector2(274, 108), Color("dc5a2b"), Icone.Tipo.GARRAS],
	&"special": ["Especial", 112.0, Vector2(243, 249), Color("7d4fc0"), Icone.Tipo.PATA_BRILHO],
	&"meow": ["Miar", 108.0, Vector2(108, 305), Color("2b86c5"), Icone.Tipo.MIADO],
	&"swap": ["Trocar Gata", 104.0, Vector2(104, 436), Color("d79b1e"), Icone.Tipo.TROCA],
	&"interact": ["Usar", 96.0, Vector2(232, 385), Color("8a6a4f"), Icone.Tipo.PATA],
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
		joystick.add_theme_stylebox_override(estado + "_joystick", Anel.new())
		joystick.add_theme_stylebox_override(estado + "_tip", Anel.new(true))
	add_child(joystick)
	for acao: StringName in BOTOES:
		var ficha: Array = BOTOES[acao]
		var botao := TouchScreenButton.new()
		var forma := CircleShape2D.new()
		forma.radius = ficha[1] * 0.5
		botao.shape = forma
		botao.shape_visible = false
		botao.action = acao
		var visual := BotaoRedondo.new(ficha[0], ficha[1], ficha[3], ficha[4])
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


func define_rotulo_interagir(texto: String) -> void:
	var visual: BotaoRedondo = visuais[&"interact"]
	if visual.texto != texto:
		visual.texto = texto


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

