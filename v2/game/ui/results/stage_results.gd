extends Control
## Fim de fase: os 3 Petiscos, as estatísticas e para onde ir.
## Quem decide os Petiscos é o jogo (RatingSystem); aqui só mostra, com as metas de levels.json.

signal petisco_revelado(slot: int, ganho: bool)
signal animacao_terminada
signal proxima_pedida
signal repetir_pedido

const Kit := preload("res://ui/hud/ui_kit.gd")
const Peca := preload("res://ui/hud/peca.gd")
const Icone := preload("res://ui/hud/icone.gd")

const PAINEL := Vector2(820, 636)
const NOMES := ["Casa Limpa", "Tempo-Alvo", "Cuidado ou Tesouro"]

var botao_proxima: Button
var botao_repetir: Button
var _painel: Control
var _titulo: Label
var _fase: Label
var _slots: Array = []  # {icone, nome, meta, situacao}
var _placar: Label
var _stats: Array = []  # {titulo, valor}
var _ganhos: Array = []
var _anim: Tween


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_STOP
	var fundo := ColorRect.new()
	fundo.color = Color(0.12, 0.07, 0.11, 0.82)
	fundo.set_anchors_preset(Control.PRESET_FULL_RECT)
	fundo.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(fundo)
	_cria_painel()
	resized.connect(_ajusta)
	_ajusta()
	visible = false


## estatisticas: {tempo_s, dano, baratas}. petiscos: três booleanos, um por slot.
func mostra(fase_id: String, estatisticas: Dictionary, petiscos: Array) -> void:
	assert(petiscos.size() == 3)
	var fase := Kit.por_id(Kit.spec("levels.json").levels, fase_id)
	_ganhos = petiscos
	var chefao: bool = fase.kind == "chefao"
	_titulo.text = "Rainha derrotada!" if chefao else "Casa limpa!"
	_fase.text = "Fase %d · %s" % [fase.order, fase.name]
	for meta: Dictionary in fase.petiscos:
		var i := int(meta.slot) - 1
		_slots[i].meta.text = _texto_meta(meta)
		_slots[i].icone.cheio = false
		_slots[i].situacao.text = ""
	_placar.text = ""
	_stats[0].valor.text = Kit.tempo(estatisticas.tempo_s)
	_stats[1].valor.text = str(int(estatisticas.dano))
	_stats[2].titulo.text = "Chefona vencida" if chefao else "Baratas abatidas"
	_stats[2].valor.text = "%d / %d" % [int(estatisticas.baratas), int(fase.enemy_total)]
	botao_proxima.disabled = true
	botao_repetir.disabled = true
	visible = true
	_anima()


func pula_animacao() -> void:
	if _anim and _anim.is_valid():
		_anim.custom_step(100.0)


func _anima() -> void:
	if _anim:
		_anim.kill()
	var destino := (size - PAINEL) * 0.5
	_painel.position = destino + Vector2(0, -60)
	_anim = create_tween()
	_anim.tween_property(_painel, "position", destino, 0.35).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	for i in 3:
		var icone: Icone = _slots[i].icone
		icone.scale = Vector2.ONE * 0.01
		_anim.tween_interval(0.2)
		_anim.tween_callback(_revela.bind(i))
		_anim.tween_property(icone, "scale", Vector2.ONE, 0.35).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	_anim.tween_callback(_conclui)


func _revela(i: int) -> void:
	var ganho: bool = _ganhos[i]
	_slots[i].icone.cheio = ganho
	_slots[i].situacao.text = "Conquistado!" if ganho else "Ficou para a próxima"
	_slots[i].situacao.add_theme_color_override("font_color", Color("2f7d46") if ganho else Kit.SUAVE)
	petisco_revelado.emit(i + 1, ganho)


func _conclui() -> void:
	_placar.text = "%d de 3 Petiscos" % _ganhos.count(true)
	botao_proxima.disabled = false
	botao_repetir.disabled = false
	botao_proxima.grab_focus()
	animacao_terminada.emit()


func _input(event: InputEvent) -> void:
	var toque := event is InputEventMouseButton and (event as InputEventMouseButton).pressed
	if visible and botao_proxima.disabled and (toque or event.is_action_pressed("ui_accept")):
		get_viewport().set_input_as_handled()
		pula_animacao()


func _texto_meta(meta: Dictionary) -> String:
	match meta.type:
		"conclusao":
			return meta.goal
		"tempo_alvo":
			return "Terminar em até %s." % Kit.tempo(meta.max_seconds)
		"cuidado_ou_tesouro":
			var partes: Array = []
			for op: Dictionary in meta.any_of:
				if op.type == "dano_maximo":
					partes.append("Levar até %d de dano" % int(op.max_damage_taken))
				elif op.type == "petisco_dourado":
					partes.append("achar o petisco dourado")
			return " ou ".join(partes) + "."
	push_error("UI: tipo de Petisco desconhecido %s" % meta.type)
	return ""


func _cria_painel() -> void:
	_painel = Peca.new()
	_painel.size = PAINEL
	add_child(_painel)
	_titulo = _centro(_painel, Kit.rotulo("", 46, Kit.TINTA, true), Rect2(0, 14, PAINEL.x, 62))
	_fase = _centro(_painel, Kit.rotulo("", 22, Kit.SUAVE), Rect2(0, 78, PAINEL.x, 30))
	for i in 3:
		var coluna: Panel = Panel.new()
		coluna.mouse_filter = Control.MOUSE_FILTER_IGNORE
		coluna.add_theme_stylebox_override("panel", Kit.caixa(Color("f1e2c8"), Color("a8907c"), 3, 16, 0))
		coluna.position = Vector2(24 + i * 262, 118)
		coluna.size = Vector2(248, 260)
		_painel.add_child(coluna)
		var icone := Icone.new(Icone.Tipo.PETISCO, 112)
		icone.position = Vector2(68, 4)
		icone.pivot_offset = Vector2(56, 56)
		coluna.add_child(icone)
		var nome := _centro(coluna, Kit.rotulo(NOMES[i], 20, Kit.TINTA, true), Rect2(4, 116, 240, 30))
		var meta := _centro(coluna, Kit.rotulo("", 17, Kit.SUAVE), Rect2(12, 148, 224, 74))
		meta.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		var situacao := _centro(coluna, Kit.rotulo("", 17, Kit.SUAVE, true), Rect2(4, 224, 240, 26))
		_slots.append({"icone": icone, "nome": nome, "meta": meta, "situacao": situacao})
	_placar = _centro(_painel, Kit.rotulo("", 28, Color("8a4b10"), true), Rect2(0, 386, PAINEL.x, 40))
	for i in 3:
		var x := 24 + i * 262
		var titulo := _centro(_painel, Kit.rotulo(["Tempo", "Dano sofrido", ""][i], 18, Kit.SUAVE), Rect2(x, 434, 248, 26))
		var valor := _centro(_painel, Kit.rotulo("", 32, Kit.TINTA, true), Rect2(x, 460, 248, 44))
		_stats.append({"titulo": titulo, "valor": valor})
	botao_proxima = _botao("Próxima Fase / Mapa da Vizinhança", Color("3f9e5a"), Rect2(24, 522, 508, 90))
	botao_proxima.pressed.connect(func() -> void: proxima_pedida.emit())
	botao_repetir = _botao("Jogar Novamente", Color("2f86b5"), Rect2(548, 522, 248, 90))
	botao_repetir.pressed.connect(func() -> void: repetir_pedido.emit())


func _botao(texto: String, cor: Color, area: Rect2) -> Button:
	var b := Button.new()
	b.text = texto
	b.add_theme_font_override("font", Kit.negrito())
	b.add_theme_font_size_override("font_size", 23)
	for nome in ["font_color", "font_hover_color", "font_pressed_color", "font_focus_color"]:
		b.add_theme_color_override(nome, Color.WHITE)
	b.add_theme_color_override("font_disabled_color", Color(1, 1, 1, 0.6))
	b.add_theme_stylebox_override("normal", Kit.caixa(cor))
	b.add_theme_stylebox_override("hover", Kit.caixa(cor.lightened(0.12)))
	b.add_theme_stylebox_override("pressed", Kit.caixa(cor.darkened(0.2)))
	b.add_theme_stylebox_override("disabled", Kit.caixa(cor.lerp(Color(0.5, 0.5, 0.5), 0.6)))
	var foco := Kit.caixa(Color.TRANSPARENT, Kit.OURO, 5)
	foco.draw_center = false
	b.add_theme_stylebox_override("focus", foco)
	b.position = area.position
	b.size = area.size
	_painel.add_child(b)
	return b


func _centro(pai: Control, l: Label, area: Rect2) -> Label:
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	l.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	l.position = area.position
	l.size = area.size
	pai.add_child(l)
	return l


func _ajusta() -> void:
	_painel.position = (size - PAINEL) * 0.5
