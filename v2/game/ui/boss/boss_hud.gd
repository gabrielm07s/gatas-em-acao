extends Control
## Apresentação e barra da Dona Baratona: três estágios de enemies.json, no topo da tela.

signal apresentacao_terminada
signal barra_cheia
signal estagio_quebrado(estagio: int)
signal derrotada

const Kit := preload("res://ui/hud/ui_kit.gd")
const Moldura := preload("res://ui/hud/moldura.gd")
const Busto := preload("res://ui/hud/busto.gd")
const Icone := preload("res://ui/hud/icone.gd")

const BARRA := Vector2(556, 126)
const TOPO := 8.0
const SEGMENTOS := 266.0
const FAIXA := 236.0
const RETRATO := 344.0
const COR_VIDA := Color("c94fd8")
const NOMES_GOLPE := {"slam": "Barrigada", "prop_impact": "Objetos", "pounce": "Bote", "sonic": "Miado"}

var estagio := 1
var vida := 0.0
var estado_defesa := ""

var _chefe: Dictionary
var _janela := 0.0

var _barra: Control
var _segmentos: Array = []  # {frente, rastro, base, hp}
var _nome_estagio: Label
var _veu: ColorRect
var _retrato_faixa: TextureRect
var _escudo: Icone
var _texto_selo: Label
var _faixa: Control
var _titulo: Label
var _subtitulo: Label
var _anim: Tween


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_chefe = Kit.por_id(Kit.spec("enemies.json").bosses, "dona_baratona")
	vida = float(_chefe.hp_total)
	_cria_barra()
	_cria_faixa()
	resized.connect(_ajusta)
	_ajusta()
	_barra.visible = false
	_faixa.visible = false
	define_defesa(_chefe.stages[0].initial_defense_state)
	_atualiza_nome_estagio()


# ---- API para o jogo ---------------------------------------------------------

## Banner da cutscene chefao_apresentacao. Sem duração, usa a do roteiro.
func mostra_banner(duracao := -1.0) -> void:
	var passos: Array = Kit.spec("dialogues.json").cutscenes[_chefe.intro_cutscene].steps
	var banner: Dictionary = passos.filter(func(p: Dictionary) -> bool: return p.type == "banner")[0]
	_titulo.text = banner.title
	_subtitulo.text = banner.subtitle
	if duracao < 0.0:
		duracao = banner.duration_s
	get_tree().call_group(&"hud_gatas", &"modo_cinema", true)  # nada de HUD cortado sob a faixa
	_veu.visible = true
	_faixa.visible = true
	_faixa.modulate.a = 0.0
	_faixa.position.x = -size.x * 0.35
	var t := create_tween()
	t.tween_property(_faixa, "position:x", 0.0, 0.3).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	t.parallel().tween_property(_faixa, "modulate:a", 1.0, 0.2)
	t.tween_interval(duracao)
	t.tween_property(_faixa, "modulate:a", 0.0, 0.25)
	t.tween_callback(func() -> void:
		_encerra_banner()
		apresentacao_terminada.emit())


func _encerra_banner() -> void:
	_faixa.visible = false
	_veu.visible = false
	get_tree().call_group(&"hud_gatas", &"modo_cinema", false)


func _exit_tree() -> void:
	if _faixa.visible:
		_encerra_banner()


## A barra só aparece depois da cutscene; os segmentos enchem em sequência.
func mostra_barra(duracao_enchimento := 1.0) -> void:
	_barra.visible = true
	vida = float(_chefe.hp_total)
	estagio = 1
	define_defesa(_chefe.stages[0].initial_defense_state)
	_atualiza_nome_estagio()
	if _anim:
		_anim.kill()
	if duracao_enchimento <= 0.0:
		for s: Dictionary in _segmentos:
			s.frente.value = s.hp
			s.rastro.value = s.hp
		barra_cheia.emit()
		return
	_anim = create_tween()
	for i in range(_segmentos.size() - 1, -1, -1):  # estágio 3 fica à esquerda e enche primeiro
		var s: Dictionary = _segmentos[i]
		s.frente.value = 0.0
		s.rastro.value = 0.0
		_anim.tween_property(s.frente, "value", s.hp, duracao_enchimento / 3.0)
	_anim.tween_callback(func() -> void:
		for s: Dictionary in _segmentos:
			s.rastro.value = s.hp
		barra_cheia.emit())


func esconde_barra() -> void:
	_barra.visible = false


## Vida total restante (0 a hp_total). Dano desce com rastro; fim de segmento quebra o estágio.
func define_vida(restante: float) -> void:
	if _anim:
		_anim.kill()
	vida = clampf(restante, 0.0, float(_chefe.hp_total))
	_anim = create_tween().set_parallel()
	for s: Dictionary in _segmentos:
		var parte := clampf(vida - s.base, 0.0, s.hp)
		s.frente.value = parte
		_anim.tween_property(s.rastro, "value", parte, 0.5).set_delay(0.25)
	while estagio <= _chefe.stages.size() and vida <= _segmentos[estagio - 1].base:
		_quebra(estagio)
		estagio += 1
		if estagio <= _chefe.stages.size():
			define_defesa(_chefe.stages[estagio - 1].initial_defense_state)
	if estagio > _chefe.stages.size():
		_escudo.visible = false
		_texto_selo.visible = false
		derrotada.emit()
	_atualiza_nome_estagio()


## Estado de defesa do estágio atual. Estado com duração é janela aberta.
func define_defesa(estado: String) -> void:
	var fichas: Dictionary = _chefe.stages[mini(estagio, 3) - 1].defense_states
	if not fichas.has(estado):
		push_error("UI: estado %s não existe no estágio %d" % [estado, estagio])
		return
	estado_defesa = estado
	var aberta: bool = fichas[estado].duration_s != null
	_janela = float(fichas[estado].duration_s) if aberta else 0.0
	_escudo.visible = true
	_escudo.troca(Icone.Tipo.ESCUDO_ABERTO if aberta else Icone.Tipo.ESCUDO)
	_texto_selo.visible = true
	_texto_selo.add_theme_color_override("font_color", Kit.OURO_CLARO if aberta else Kit.CREME)
	if aberta:
		_texto_selo.text = "Aberta! %ds" % ceili(_janela)
	else:
		define_golpes(_golpes(fichas[estado])[0].on_hit, 0)


## Progresso para abrir a defesa, ex.: ("slam", 1) mostra "Carapaça 1/2".
func define_golpes(tipo: String, feitos: int) -> void:
	var fichas: Dictionary = _chefe.stages[mini(estagio, 3) - 1].defense_states
	for g: Dictionary in _golpes(fichas[estado_defesa]):
		if g.on_hit == tipo:
			var nome: String = "Carapaça" if estado_defesa == "carapaca" else NOMES_GOLPE[tipo]
			_texto_selo.text = "%s %d/%d" % [nome, feitos, int(g.hits_needed)]


## Áreas ocupadas (globais), para conferir sobreposição.
func areas() -> Array[Rect2]:
	var lista: Array[Rect2] = []
	if _barra.visible:
		lista.append(_barra.get_global_rect())
	return lista


# ---- interno -----------------------------------------------------------------

func _golpes(ficha: Dictionary) -> Array:
	return ficha.transitions.filter(func(t: Dictionary) -> bool: return t.has("on_hit"))


func _atualiza_nome_estagio() -> void:
	if estagio > _chefe.stages.size():
		_nome_estagio.text = "Derrotada!"
	else:
		_nome_estagio.text = "Estágio %d/3" % estagio


## Pecinhas saltam do fim do segmento quebrado e a barra treme.
func _quebra(qual: int) -> void:
	var s: Dictionary = _segmentos[qual - 1]
	var origem: Vector2 = s.frente.position + Vector2(s.frente.size.x * 0.5, 12)
	for i in 10:
		var caco := ColorRect.new()
		caco.color = [Kit.OURO, Kit.BRASA, Kit.CREME][i % 3]
		caco.size = Vector2(14, 10)
		caco.position = origem
		caco.mouse_filter = Control.MOUSE_FILTER_IGNORE
		_barra.add_child(caco)
		var destino := origem + Vector2((i - 4.5) * 26.0, 50.0 + (i % 4) * 18.0)
		var t := caco.create_tween().set_parallel()
		t.tween_property(caco, "position", destino, 0.7).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
		t.tween_property(caco, "rotation", (i - 5) * 0.8, 0.7)
		t.tween_property(caco, "modulate:a", 0.0, 0.7).set_ease(Tween.EASE_IN)
		t.chain().tween_callback(caco.queue_free)
	_barra.modulate = Color(2.2, 2.0, 1.6)
	create_tween().tween_property(_barra, "modulate", Color.WHITE, 0.35)
	var base := Vector2((size.x - BARRA.x) * 0.5, TOPO)
	var tremor := create_tween()
	for dx: float in [12.0, -10.0, 7.0, -4.0, 0.0]:
		tremor.tween_property(_barra, "position", base + Vector2(dx, 0), 0.05)
	estagio_quebrado.emit(qual)


func _cria_barra() -> void:
	_barra = Control.new()
	_barra.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_barra.size = BARRA
	add_child(_barra)
	var fundo := Moldura.new(Kit.ROXO_REAL, true)
	fundo.position = Vector2(36, 44)
	fundo.size = Vector2(520, 80)
	_barra.add_child(fundo)
	var coroa := Icone.new(Icone.Tipo.COROA, 58)
	coroa.position = Vector2(267, 4)  # a base assenta na borda dourada
	_barra.add_child(coroa)
	var nome := Kit.rotulo_solto(_chefe.name, 21, Kit.OURO_CLARO)
	nome.position = Vector2(118, 51)
	_barra.add_child(nome)
	_nome_estagio = Kit.rotulo_solto("", 15)
	_nome_estagio.position = Vector2(292, 54)
	_nome_estagio.size = Vector2(96, 24)
	_nome_estagio.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	_barra.add_child(_nome_estagio)

	var trilho := Panel.new()
	trilho.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var sulco := Kit.liso(Color("241031"), 11)
	sulco.border_color = Kit.OURO
	sulco.set_border_width_all(3)
	trilho.add_theme_stylebox_override("panel", sulco)
	trilho.position = Vector2(114, 82)
	trilho.size = Vector2(SEGMENTOS + 8, 28)
	_barra.add_child(trilho)
	# vida esvazia da direita para a esquerda: o estágio 1 é o segmento da direita
	var total := float(_chefe.hp_total)
	var x := 118.0
	var base := 0.0
	var divisorias: Array[float] = []
	_segmentos.resize(_chefe.stages.size())
	for i in range(_chefe.stages.size() - 1, -1, -1):
		var hp := float(_chefe.stages[i].hp)
		var largura := SEGMENTOS * hp / total
		var rastro := Kit.barra(Color("fff0b0"), 5)
		var frente := Kit.barra(COR_VIDA, 5)
		for b: ProgressBar in [rastro, frente]:
			b.add_theme_stylebox_override("background", StyleBoxEmpty.new())
			b.max_value = hp
			b.step = 0.0
			b.value = hp
			b.position = Vector2(x, 86)
			b.size = Vector2(largura, 20)
			_barra.add_child(b)
		_segmentos[i] = {"frente": frente, "rastro": rastro, "base": base, "hp": hp}
		base += hp
		x += largura
		if i > 0:
			divisorias.append(x)
	for onde: float in divisorias:
		var traco := ColorRect.new()
		traco.color = Kit.OURO_CLARO
		traco.mouse_filter = Control.MOUSE_FILTER_IGNORE
		traco.position = Vector2(onde - 2, 83)
		traco.size = Vector2(4, 26)
		_barra.add_child(traco)

	_escudo = Icone.new(Icone.Tipo.ESCUDO, 38)
	_escudo.position = Vector2(394, 77)
	_barra.add_child(_escudo)
	_texto_selo = Kit.rotulo_solto("", 15)
	_texto_selo.position = Vector2(436, 83)
	_texto_selo.size = Vector2(108, 26)
	_texto_selo.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	_barra.add_child(_texto_selo)

	# o busto entra por cima de tudo, na ponta esquerda
	var busto := Busto.new(100, "dona_baratona")
	busto.position = Vector2(0, 28)
	_barra.add_child(busto)


func _cria_faixa() -> void:
	_veu = ColorRect.new()
	_veu.color = Color(0.09, 0.03, 0.12, 0.55)
	_veu.set_anchors_preset(Control.PRESET_FULL_RECT)
	_veu.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_veu.visible = false
	add_child(_veu)
	_faixa = Control.new()
	_faixa.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_faixa)
	_faixa.draw.connect(func() -> void:
		var w := _faixa.size.x
		var h := _faixa.size.y
		_faixa.draw_rect(Rect2(0, 0, w, h), Kit.ROXO_REAL)
		var foco := _retrato_faixa.position + _retrato_faixa.size * Vector2(0.45, 0.66)
		for i in 9:  # raios atrás da chefona, sem sair da faixa
			var y0 := h * i / 4.5 - h * 0.5
			var raio := PackedVector2Array([foco, Vector2(0, foco.y + y0 * 3.0), Vector2(0, foco.y + (y0 + h * 0.1) * 3.0)])
			for parte: PackedVector2Array in Geometry2D.intersect_polygons(raio, PackedVector2Array([Vector2.ZERO, Vector2(w, 0), Vector2(w, h), Vector2(0, h)])):
				_faixa.draw_colored_polygon(parte, Color(0.75, 0.45, 1.0, 0.10))
		for y: float in [0.0, h - 14.0]:
			_faixa.draw_rect(Rect2(0, y, w, 14), Kit.OURO_ESCURO)
			_faixa.draw_rect(Rect2(0, y + 2, w, 10), Kit.OURO)
			_faixa.draw_rect(Rect2(0, y + 3, w, 3), Kit.OURO_CLARO))
	var coroa := Icone.new(Icone.Tipo.COROA, 64)
	coroa.name = "Coroa"
	_faixa.add_child(coroa)
	_titulo = Kit.rotulo_solto("", 72, Kit.OURO_CLARO)
	_subtitulo = Kit.rotulo_solto("", 30)
	for l: Label in [_titulo, _subtitulo]:
		l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		_faixa.add_child(l)
	# encostado na borda direita da tela: o corte do casco no retrato fica fora dela
	_retrato_faixa = TextureRect.new()
	_retrato_faixa.texture = Kit.retrato("dona_baratona", "brava")
	_retrato_faixa.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_retrato_faixa.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	_retrato_faixa.size = Vector2(RETRATO, RETRATO)
	_retrato_faixa.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_faixa.add_child(_retrato_faixa)


func _ajusta() -> void:
	_barra.position = Vector2((size.x - BARRA.x) * 0.5, TOPO)
	_faixa.size = Vector2(size.x, FAIXA)
	_faixa.position = Vector2(0, (size.y - FAIXA) * 0.5 + 20)
	_retrato_faixa.position = Vector2(size.x - RETRATO, FAIXA - RETRATO - 12.0)
	var inicio := 40.0
	var largura := size.x - RETRATO - inicio + 30.0
	(_faixa.get_node("Coroa") as Control).position = Vector2(inicio + largura * 0.5 - 32, 16)
	_titulo.position = Vector2(inicio, 76)
	_titulo.size = Vector2(largura, 96)
	_subtitulo.position = Vector2(inicio, 170)
	_subtitulo.size = Vector2(largura, 40)
	_faixa.queue_redraw()


func _process(delta: float) -> void:
	if _janela <= 0.0 or not _barra.visible or estagio > _chefe.stages.size():
		return
	_janela = maxf(0.0, _janela - delta)
	_texto_selo.text = "Aberta! %ds" % ceili(_janela)
	if _janela == 0.0:
		define_defesa(_chefe.stages[estagio - 1].defense_states[estado_defesa].next)
