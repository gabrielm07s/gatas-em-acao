extends Control
## Marcadores sobre as casas e painel da casa escolhida (à direita; embaixo com a tela em pé).
## Alvos de toque com pelo menos 84 px lógicos (48 dp num celular de 720 px lógicos de altura).

signal fase_escolhida(i: int)
signal passo_pedido(d: int)
signal geral_pedida
signal jogar_pedido

const Icone := preload("res://ui/world_map/icone.gd")
const CREME := Color("fff6e6")
const TINTA := Color("3b2a22")
const SUAVE := Color("7a6357")
const OURO := Color("e8a21c")
const BRASA := Color("b4232f")
const MARCADOR := Vector2(196, 112)
const PAINEL := 424.0

var _fases: Array = []
var _marcadores: Array = []  # {botao, nome, numero, linha, petiscos, cadeado, coroa}
var _painel: PanelContainer
var _cabecalho: PanelContainer
var _total: Label
var _n: Label
var _nome: Label
var _sub: Label
var _metas: Array = []  # {icone, titulo, texto}
var _situacao: Label
var jogar: Button
var _geral: Button
var _titulo_mapa: Label


func monta(fases: Array, titulo: String) -> void:
	_fases = fases
	for i in fases.size():
		_marcadores.append(_cria_marcador(i, fases[i]))
	_cria_cabecalho(titulo)
	_cria_painel()
	resized.connect(_ajusta)
	_ajusta()


func em_pe() -> bool:
	return size.x < size.y * 1.15


func area_livre() -> Rect2:
	var tela := get_viewport_rect().size
	if tela.x < tela.y * 1.15:
		return Rect2(0, 110, tela.x, tela.y - _altura_painel(tela) - 110)
	return Rect2(0, 40, tela.x - PAINEL - 16, tela.y - 40)


func _altura_painel(tela: Vector2) -> float:
	return minf(700.0, tela.y * 0.6)


func posiciona(i: int, ponto: Vector2, visivel: bool, embaixo: bool) -> void:
	var b: Button = _marcadores[i].botao
	var r := Rect2(ponto - Vector2(MARCADOR.x * 0.5, 0.0 if embaixo else MARCADOR.y), MARCADOR)
	# sob o cabeçalho o marcador desce em vez de sumir: toda fase continua à vista
	if r.intersects(_cabecalho.get_rect()):
		r.position.y = _cabecalho.get_rect().end.y + 4.0
	r.position.y = clampf(r.position.y, 0, maxf(0, size.y - r.size.y))
	b.position = r.position
	b.visible = visivel and r.position.x >= 0 and r.end.x <= size.x and not r.intersects(_painel.get_rect())


func atualiza(estado: Array, sel: int, geral: bool) -> void:
	var soma := 0
	for i in _fases.size():
		var m: Dictionary = _marcadores[i]
		var aberta: bool = estado[i].aberta
		for k in 3:
			m.petiscos[k].cheio = estado[i].petiscos[k]
			soma += int(estado[i].petiscos[k])
		m.linha.visible = aberta
		m.cadeado.visible = not aberta
		var borda := OURO if i == sel else (BRASA if _fases[i].kind == "chefao" else Color("a8907c"))
		var fundo := CREME if aberta else Color("d9d0c6")
		var caixa := _caixa(fundo, borda, 6 if i == sel else 3, 16)
		for nome in ["normal", "hover", "pressed"]:
			m.botao.add_theme_stylebox_override(nome, caixa)
		m.botao.z_index = 1 if i == sel else 0
	_total.text = "Petiscos %d/%d" % [soma, _fases.size() * 3]

	var f: Dictionary = _fases[sel]
	var e: Dictionary = estado[sel]
	var chefao: bool = f.kind == "chefao"
	_n.text = "Fase %d · Chefão" % f.order if chefao else "Fase %d" % f.order
	_n.add_theme_color_override("font_color", BRASA if chefao else SUAVE)
	_nome.text = f.name
	_sub.text = f.subtitle
	var ganhos := 0
	for meta in f.petiscos:
		var k := int(meta.slot) - 1
		_metas[k].icone.cheio = e.petiscos[k]
		var t := _texto(meta)
		_metas[k].titulo.text = t[0]
		_metas[k].texto.text = t[1]
		ganhos += int(e.petiscos[k])
	jogar.disabled = not e.aberta
	jogar.text = "Jogar" if e.aberta else "Bloqueada"
	if e.aberta:
		_situacao.text = "%d de 3 Petiscos conquistados" % ganhos
	else:
		var antes: Array = _fases.filter(func(x): return x.id == f.unlock_after)
		_situacao.text = "Conclua a Fase %d para abrir" % antes[0].order
	_geral.disabled = geral


func _texto(meta: Dictionary) -> Array:
	match meta.type:
		"conclusao":
			return ["Concluir", meta.goal]
		"tempo_alvo":
			var s := int(meta.max_seconds)
			return ["Tempo-alvo", "Terminar em até %d:%02d." % [s / 60, s % 60]]
		"cuidado_ou_tesouro":
			var partes := []
			for op in meta.any_of:
				if op.type == "dano_maximo":
					partes.append("levar no máximo %d de dano" % op.max_damage_taken)
				elif op.type == "petisco_dourado":
					partes.append("achar o petisco dourado")
			var frase := " ou ".join(partes)
			return ["Cuidado ou tesouro", frase.left(1).to_upper() + frase.substr(1) + "."]
	return [meta.type, ""]


func _ajusta() -> void:
	var tela := size
	if em_pe():
		var h := _altura_painel(tela)
		_painel.position = Vector2(12, tela.y - h - 12)
		_painel.size = Vector2(tela.x - 24, h)
	else:
		_painel.position = Vector2(tela.x - PAINEL - 14, 14)
		_painel.size = Vector2(PAINEL, tela.y - 28)


func _cria_marcador(i: int, fase: Dictionary) -> Dictionary:
	var b := Button.new()
	b.custom_minimum_size = MARCADOR
	b.size = MARCADOR
	b.focus_mode = Control.FOCUS_NONE
	b.pressed.connect(func(): fase_escolhida.emit(i))
	add_child(b)
	var v := VBoxContainer.new()
	v.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT, Control.PRESET_MODE_MINSIZE, 6)
	v.alignment = BoxContainer.ALIGNMENT_CENTER
	v.add_theme_constant_override("separation", 0)
	v.mouse_filter = Control.MOUSE_FILTER_IGNORE
	b.add_child(v)
	var cab := _linha(v, 6)
	var chefao: bool = fase.kind == "chefao"
	if chefao:
		cab.add_child(Icone.new(Icone.Tipo.COROA, 22))
	var numero := _rotulo(cab, "Fase %d" % fase.order, 17, BRASA if chefao else SUAVE)
	var nome := _rotulo(v, fase.name, 17, TINTA)
	nome.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	nome.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	nome.max_lines_visible = 2
	nome.add_theme_constant_override("line_spacing", -3)
	var linha := _linha(v, 6)
	var icones := []
	for k in 3:
		var ic := Icone.new(Icone.Tipo.PETISCO, 32)
		linha.add_child(ic)
		icones.append(ic)
	var cadeado := Icone.new(Icone.Tipo.CADEADO, 32)
	v.add_child(cadeado)
	return {"botao": b, "nome": nome, "numero": numero, "linha": linha, "petiscos": icones, "cadeado": cadeado}


func _cria_cabecalho(titulo: String) -> void:
	_cabecalho = PanelContainer.new()
	_cabecalho.add_theme_stylebox_override("panel", _caixa(CREME, Color("a8907c"), 3, 18, 14))
	_cabecalho.position = Vector2(14, 14)
	_cabecalho.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_cabecalho)
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 0)
	_cabecalho.add_child(v)
	_titulo_mapa = _rotulo(v, titulo, 30, TINTA)
	_total = _rotulo(v, "", 20, SUAVE)


func _cria_painel() -> void:
	_painel = PanelContainer.new()
	_painel.add_theme_stylebox_override("panel", _caixa(CREME, Color("a8907c"), 3, 24, 18))
	_painel.z_index = 2
	add_child(_painel)
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 6)
	_painel.add_child(v)

	var topo := _linha(v, 8)
	var antes := _botao(topo, "‹", 40, Vector2(84, 72), false)
	antes.pressed.connect(func(): passo_pedido.emit(-1))
	_n = _rotulo(topo, "", 24, SUAVE)
	_n.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_n.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	var depois := _botao(topo, "›", 40, Vector2(84, 72), false)
	depois.pressed.connect(func(): passo_pedido.emit(1))

	# o miolo rola se a tela for baixa demais; Jogar fica sempre visível
	var rolagem := ScrollContainer.new()
	rolagem.size_flags_vertical = Control.SIZE_EXPAND_FILL
	rolagem.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	v.add_child(rolagem)
	var miolo := VBoxContainer.new()
	miolo.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	miolo.add_theme_constant_override("separation", 8)
	rolagem.add_child(miolo)
	_nome = _paragrafo(miolo, 30, TINTA)
	_sub = _paragrafo(miolo, 20, SUAVE)
	miolo.add_child(HSeparator.new())
	for k in 3:
		var linha := HBoxContainer.new()
		linha.add_theme_constant_override("separation", 12)
		miolo.add_child(linha)
		var ic := Icone.new(Icone.Tipo.PETISCO, 52)
		ic.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		linha.add_child(ic)
		var txt := VBoxContainer.new()
		txt.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		txt.add_theme_constant_override("separation", 0)
		linha.add_child(txt)
		_metas.append({"icone": ic, "titulo": _paragrafo(txt, 23, TINTA), "texto": _paragrafo(txt, 20, SUAVE)})

	_situacao = _paragrafo(v, 20, SUAVE)
	_situacao.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	jogar = _botao(v, "Jogar", 34, Vector2(0, 88), true)
	jogar.pressed.connect(func(): jogar_pedido.emit())
	_geral = _botao(v, "Ver o bairro", 22, Vector2(0, 84), false)
	_geral.pressed.connect(func(): geral_pedida.emit())


func _linha(pai: Control, sep: int) -> HBoxContainer:
	var h := HBoxContainer.new()
	h.alignment = BoxContainer.ALIGNMENT_CENTER
	h.add_theme_constant_override("separation", sep)
	h.mouse_filter = Control.MOUSE_FILTER_IGNORE
	pai.add_child(h)
	return h


func _rotulo(pai: Control, texto: String, tam: int, cor: Color) -> Label:
	var l := Label.new()
	l.text = texto
	l.add_theme_font_size_override("font_size", tam)
	l.add_theme_color_override("font_color", cor)
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	pai.add_child(l)
	return l


func _paragrafo(pai: Control, tam: int, cor: Color) -> Label:
	var l := _rotulo(pai, "", tam, cor)
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	l.custom_minimum_size.x = 100
	return l


func _botao(pai: Control, texto: String, tam: int, minimo: Vector2, principal: bool) -> Button:
	var b := Button.new()
	b.text = texto
	b.custom_minimum_size = minimo
	b.focus_mode = Control.FOCUS_NONE
	b.add_theme_font_size_override("font_size", tam)
	var fundo := Color("c8552d") if principal else Color("f1e2c8")
	var letra := Color.WHITE if principal else TINTA
	b.add_theme_stylebox_override("normal", _caixa(fundo, fundo.darkened(0.3), 3, 18))
	b.add_theme_stylebox_override("hover", _caixa(fundo.lightened(0.1), fundo.darkened(0.3), 3, 18))
	b.add_theme_stylebox_override("pressed", _caixa(fundo.darkened(0.15), fundo.darkened(0.4), 3, 18))
	b.add_theme_stylebox_override("disabled", _caixa(Color("ddd3c5"), Color("b9ab9a"), 3, 18))
	for n in ["font_color", "font_hover_color", "font_pressed_color"]:
		b.add_theme_color_override(n, letra)
	b.add_theme_color_override("font_disabled_color", Color("8b7d70"))
	pai.add_child(b)
	return b


func _caixa(fundo: Color, borda: Color, larg: int, raio: int, margem := 4) -> StyleBoxFlat:
	var s := StyleBoxFlat.new()
	s.bg_color = fundo
	s.border_color = borda
	s.set_border_width_all(larg)
	s.set_corner_radius_all(raio)
	s.set_content_margin_all(margem)
	s.shadow_color = Color(0.15, 0.07, 0.05, 0.25)
	s.shadow_size = 6
	s.shadow_offset = Vector2(0, 3)
	return s
