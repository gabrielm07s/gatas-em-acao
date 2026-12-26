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

const BARRA := Vector2(556, 168)
const TOPO := 8.0
const SEGMENTOS := 374.0
const FAIXA := 236.0
const NOMES_ESTADO := {
	"carapaca": "Carapaça", "rachada": "Rachada! Ataque!",
	"voando": "Voando", "caida": "Caída! Ataque!",
	"furiosa": "Furiosa", "sem_folego": "Sem fôlego! Ataque!",
}
const NOMES_GOLPE := {"slam": "Barrigada", "prop_impact": "Objetos", "pounce": "Bote Aéreo", "sonic": "Miado Sônico"}

var estagio := 1
var vida := 0.0
var estado_defesa := ""

var _chefe: Dictionary
var _janela := 0.0

var _barra: Control
var _segmentos: Array = []  # {frente, rastro, base, hp}
var _carapaca: Control
var _nome_estagio: Label
var _selo: Panel
var _veu: ColorRect
var _retrato_faixa: Busto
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
		_selo.visible = false
		_escudo.visible = false
		_carapaca.visible = false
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
	_selo.visible = true
	_escudo.visible = true
	_escudo.troca(Icone.Tipo.ESCUDO_ABERTO if aberta else Icone.Tipo.ESCUDO)
	_selo.add_theme_stylebox_override("panel", Kit.caixa(Kit.BRASA if aberta else Color("5a3a7e"), Kit.OURO, 3, 17, 0))
	_carapaca.visible = estado == "carapaca"
	_atualiza_carapaca()
	if aberta:
		_texto_selo.text = "%s %ds" % [NOMES_ESTADO[estado], ceili(_janela)]
	else:
		var golpes := _golpes(fichas[estado])
		if golpes.is_empty():
			_texto_selo.text = NOMES_ESTADO[estado]
		else:
			define_golpes(golpes[0].on_hit, 0)


## Progresso para abrir a defesa, ex.: ("slam", 1) mostra "Barrigada 1/2".
func define_golpes(tipo: String, feitos: int) -> void:
	var fichas: Dictionary = _chefe.stages[mini(estagio, 3) - 1].defense_states
	for g: Dictionary in _golpes(fichas[estado_defesa]):
		if g.on_hit == tipo:
			_texto_selo.text = "%s · %s %d/%d" % [NOMES_ESTADO[estado_defesa], NOMES_GOLPE[tipo], feitos, int(g.hits_needed)]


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
		_nome_estagio.text = "Estágio %d de 3 · %s" % [estagio, _chefe.stages[estagio - 1].name]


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
	fundo.position = Vector2(36, 22)
	fundo.size = Vector2(520, 122)
	_barra.add_child(fundo)
	var coroa := Icone.new(Icone.Tipo.COROA, 42)
	coroa.position = Vector2(275, 0)
	_barra.add_child(coroa)
	var nome := Kit.rotulo_solto(_chefe.name, 22, Kit.OURO_CLARO)
	nome.position = Vector2(118, 42)
	_barra.add_child(nome)
	var titulo := Kit.rotulo(_chefe.title, 15, Kit.CREME)
	titulo.position = Vector2(342, 49)
	_barra.add_child(titulo)

	_selo = Panel.new()
	_selo.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_selo.position = Vector2(156, 134)
	_selo.size = Vector2(292, 34)
	_barra.add_child(_selo)
	_texto_selo = Kit.rotulo_solto("", 15)
	_texto_selo.position = Vector2(6, 1)
	_texto_selo.size = Vector2(280, 28)
	_texto_selo.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_texto_selo.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	_selo.add_child(_texto_selo)
	_escudo = Icone.new(Icone.Tipo.ESCUDO, 42)
	_escudo.position = Vector2(500, 63)
	_barra.add_child(_escudo)

	# vida esvazia da direita para a esquerda: o estágio 1 é o segmento da direita
	var total := float(_chefe.hp_total)
	var x := 118.0
	var base := 0.0
	_segmentos.resize(_chefe.stages.size())
	for i in range(_chefe.stages.size() - 1, -1, -1):
		var hp := float(_chefe.stages[i].hp)
		var largura := SEGMENTOS * hp / total - 4.0
		var rastro := Kit.barra(Color("fff0b0"), 8)
		var frente := Kit.barra([Color("ff5d5d"), Color("f0589c"), Color("b96bff")][i], 8)
		frente.add_theme_stylebox_override("background", StyleBoxEmpty.new())
		for b: ProgressBar in [rastro, frente]:
			b.max_value = hp
			b.step = 0.0
			b.value = hp
			b.position = Vector2(x, 72)
			b.size = Vector2(largura, 24)
			_barra.add_child(b)
		_segmentos[i] = {"frente": frente, "rastro": rastro, "base": base, "hp": hp}
		base += hp
		x += largura + 4.0

	_carapaca = Control.new()
	_carapaca.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_barra.add_child(_carapaca)
	_carapaca.draw.connect(func() -> void:
		var n := int(_carapaca.size.x / 20.0)
		for i in n:
			var c := Vector2((i + 0.5) * _carapaca.size.x / n, _carapaca.size.y * 0.5)
			var placa := PackedVector2Array([c + Vector2(-9, -8), c + Vector2(9, -8), c + Vector2(9, 2), c + Vector2(0, 9), c + Vector2(-9, 2)])
			_carapaca.draw_colored_polygon(placa, Color(0.83, 0.86, 0.93, 0.7))
			placa.append(placa[0])
			_carapaca.draw_polyline(placa, Kit.OURO_CLARO, 1.5, true))

	# o busto entra por cima de tudo, na ponta esquerda
	var busto := Busto.new(104, "dona_baratona")
	busto.position = Vector2(0, 40)
	_barra.add_child(busto)

	_nome_estagio = Kit.rotulo_solto("", 15)
	_nome_estagio.position = Vector2(118, 101)
	_nome_estagio.size = Vector2(420, 22)
	_nome_estagio.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_barra.add_child(_nome_estagio)


func _atualiza_carapaca() -> void:
	var seg: ProgressBar = _segmentos[0].frente
	_carapaca.position = seg.position
	_carapaca.size = seg.size
	_carapaca.queue_redraw()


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
		var foco := _retrato_faixa.position + _retrato_faixa.size * 0.5
		for i in 9:  # raios atrás da chefona, sem sair da faixa
			var y0 := h * i / 4.5 - h * 0.5
			var raio := PackedVector2Array([foco, Vector2(w, foco.y + y0 * 3.0), Vector2(w, foco.y + (y0 + h * 0.1) * 3.0)])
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
	_retrato_faixa = Busto.new(236, "dona_baratona")
	_faixa.add_child(_retrato_faixa)


func _ajusta() -> void:
	_barra.position = Vector2((size.x - BARRA.x) * 0.5, TOPO)
	_faixa.size = Vector2(size.x, FAIXA)
	_faixa.position = Vector2(0, (size.y - FAIXA) * 0.5 + 20)
	var x := (size.x - 1280.0) * 0.25 + 10.0  # o busto acompanha telas mais largas
	_retrato_faixa.position = Vector2(x + 70.0, (FAIXA - 236.0) * 0.5)
	var inicio := x + 350.0
	var largura := size.x - inicio - 20.0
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
	_texto_selo.text = "%s %ds" % [NOMES_ESTADO[estado_defesa], ceili(_janela)]
	if _janela == 0.0:
		define_defesa(_chefe.stages[estagio - 1].defense_states[estado_defesa].next)
