extends Control
## Apresentação e barra da Dona Baratona: três estágios de enemies.json, no topo da tela.

signal apresentacao_terminada
signal barra_cheia
signal estagio_quebrado(estagio: int)
signal derrotada

const Kit := preload("res://ui/hud/ui_kit.gd")
const Peca := preload("res://ui/hud/peca.gd")
const Icone := preload("res://ui/hud/icone.gd")

const BARRA := Vector2(592, 120)
const SEGMENTOS := 552.0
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
	_faixa.visible = true
	_faixa.modulate.a = 0.0
	_faixa.position.x = -size.x * 0.35
	var t := create_tween()
	t.tween_property(_faixa, "position:x", 0.0, 0.3).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	t.parallel().tween_property(_faixa, "modulate:a", 1.0, 0.2)
	t.tween_interval(duracao)
	t.tween_property(_faixa, "modulate:a", 0.0, 0.25)
	t.tween_callback(func() -> void:
		_faixa.visible = false
		apresentacao_terminada.emit())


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
	_escudo.troca(Icone.Tipo.ESCUDO_ABERTO if aberta else Icone.Tipo.ESCUDO)
	_selo.add_theme_stylebox_override("panel", Kit.caixa(Kit.BRASA if aberta else Color("4a4f63"), Kit.TINTA, 3, 12, 0))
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
	var base := Vector2((size.x - BARRA.x) * 0.5, 16)
	var tremor := create_tween()
	for dx: float in [12.0, -10.0, 7.0, -4.0, 0.0]:
		tremor.tween_property(_barra, "position", base + Vector2(dx, 0), 0.05)
	estagio_quebrado.emit(qual)


func _cria_barra() -> void:
	_barra = Peca.new(Kit.CREME, Color("8a1f6b"))
	_barra.size = BARRA
	add_child(_barra)
	var coroa := Icone.new(Icone.Tipo.COROA, 40)
	coroa.position = Vector2(18, 8)
	_barra.add_child(coroa)
	var nome := Kit.rotulo(_chefe.name, 23, Kit.TINTA, true)
	nome.position = Vector2(68, 2)
	_barra.add_child(nome)
	var titulo := Kit.rotulo(_chefe.title, 15, Kit.SUAVE)
	titulo.position = Vector2(68, 31)
	_barra.add_child(titulo)

	_selo = Panel.new()
	_selo.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_selo.position = Vector2(280, 9)
	_selo.size = Vector2(292, 42)
	_barra.add_child(_selo)
	_escudo = Icone.new(Icone.Tipo.ESCUDO, 30)
	_escudo.position = Vector2(8, 5)
	_selo.add_child(_escudo)
	_texto_selo = Kit.rotulo("", 16, Color.WHITE, true)
	_texto_selo.position = Vector2(42, 0)
	_texto_selo.size = Vector2(244, 38)
	_texto_selo.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_texto_selo.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	_selo.add_child(_texto_selo)

	# vida esvazia da direita para a esquerda: o estágio 1 é o segmento da direita
	var total := float(_chefe.hp_total)
	var x := 20.0
	var base := 0.0
	_segmentos.resize(_chefe.stages.size())
	for i in range(_chefe.stages.size() - 1, -1, -1):
		var hp := float(_chefe.stages[i].hp)
		var largura := SEGMENTOS * hp / total - 4.0
		var rastro := Kit.barra(Color("fff0b0"), 7)
		var frente := Kit.barra(Kit.BRASA if i == 0 else (Color("c4305f") if i == 1 else Color("8a1f6b")), 7)
		frente.add_theme_stylebox_override("background", StyleBoxEmpty.new())
		for b: ProgressBar in [rastro, frente]:
			b.max_value = hp
			b.step = 0.0
			b.value = hp
			b.position = Vector2(x, 56)
			b.size = Vector2(largura, 26)
			_barra.add_child(b)
		_segmentos[i] = {"frente": frente, "rastro": rastro, "base": base, "hp": hp}
		base += hp
		x += largura + 4.0

	_carapaca = Control.new()
	_carapaca.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_barra.add_child(_carapaca)
	_carapaca.draw.connect(func() -> void:
		var n := int(_carapaca.size.x / 22.0)
		for i in n:
			var c := Vector2((i + 0.5) * _carapaca.size.x / n, _carapaca.size.y * 0.5)
			_carapaca.draw_circle(c, 10, Color(0.79, 0.82, 0.88, 0.85), true, -1.0, true)
			_carapaca.draw_arc(c, 10, 0, TAU, 20, Kit.TINTA, 2.5, true)
			_carapaca.draw_circle(c + Vector2(-3, -3), 2.5, Color.WHITE))

	_nome_estagio = Kit.rotulo("", 17, Kit.TINTA, true)
	_nome_estagio.position = Vector2(0, 84)
	_nome_estagio.size = Vector2(BARRA.x, 22)
	_nome_estagio.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_barra.add_child(_nome_estagio)


func _atualiza_carapaca() -> void:
	var seg: ProgressBar = _segmentos[0].frente
	_carapaca.position = seg.position
	_carapaca.size = seg.size
	_carapaca.queue_redraw()


func _cria_faixa() -> void:
	_faixa = Control.new()
	_faixa.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_faixa)
	_faixa.draw.connect(func() -> void:
		var w := _faixa.size.x
		var h := _faixa.size.y
		_faixa.draw_rect(Rect2(0, 0, w, h), Color(0.11, 0.04, 0.12, 0.94))
		for y: float in [8.0, h - 18.0]:
			_faixa.draw_rect(Rect2(0, y, w, 10), Kit.OURO))
	var coroa := Icone.new(Icone.Tipo.COROA, 60)
	coroa.name = "Coroa"
	_faixa.add_child(coroa)
	_titulo = Kit.rotulo("", 70, Kit.OURO, true)
	_subtitulo = Kit.rotulo("", 32, Kit.CREME)
	for l: Label in [_titulo, _subtitulo]:
		l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		_faixa.add_child(l)


func _ajusta() -> void:
	_barra.position = Vector2((size.x - BARRA.x) * 0.5, 16)
	_faixa.size = Vector2(size.x, 226)
	_faixa.position = Vector2(0, (size.y - 226) * 0.5)
	(_faixa.get_node("Coroa") as Control).position = Vector2((size.x - 60) * 0.5, 22)
	_titulo.position = Vector2(0, 76)
	_titulo.size = Vector2(size.x, 96)
	_subtitulo.position = Vector2(0, 168)
	_subtitulo.size = Vector2(size.x, 40)
	_faixa.queue_redraw()


func _process(delta: float) -> void:
	if _janela <= 0.0 or not _barra.visible or estagio > _chefe.stages.size():
		return
	_janela = maxf(0.0, _janela - delta)
	_texto_selo.text = "%s %ds" % [NOMES_ESTADO[estado_defesa], ceili(_janela)]
	if _janela == 0.0:
		define_defesa(_chefe.stages[estagio - 1].defense_states[estado_defesa].next)
