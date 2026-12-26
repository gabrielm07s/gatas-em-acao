extends Control
## HUD da fase. Só mostra o que recebe: quem calcula vida, tempo e recargas é o jogo.

signal acao_tocada(acao: StringName, pressionada: bool)
signal zoomies_acabou

const Kit := preload("res://ui/hud/ui_kit.gd")
const Peca := preload("res://ui/hud/peca.gd")
const Icone := preload("res://ui/hud/icone.gd")
const BotaoRedondo := preload("res://ui/hud/botao_redondo.gd")
const Toque := preload("res://ui/hud/touch_controls.gd")

@export var toque_ativo := false:
	set(v):
		toque_ativo = v
		if is_node_ready():
			_ajusta()

var toque: Toque
var gata_ativa := "ziluzinha"
var _parceira := "bilili"
var _vida: Dictionary = {}
var _energia: Dictionary = {}
var _zoomies := 0.0
var _faro := 0.0
var _restantes := 0
var _chefao := false

var _area: Control
var _cartao: Control
var _nome: Label
var _barra_vida: ProgressBar
var _texto_vida: Label
var _barra_energia: ProgressBar
var _pilula: Control
var _texto_zoomies: Label
var _barra_zoomies: ProgressBar
var _chip_parceira: Control
var _nome_parceira: Label
var _modo_parceira: Label
var _barra_parceira: ProgressBar
var _chip_tempo: Control
var _tempo: Label
var _chip_baratas: Control
var _conta: Label
var _chip_faro: Control
var _texto_faro: Label
var _habilidades: Control
var _especial: BotaoRedondo
var _miado: BotaoRedondo


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	if OS.has_feature("mobile"):
		toque_ativo = true
	for id: String in ["ziluzinha", "bilili"]:
		_vida[id] = float(Kit.gata(id).stats.hp)
		_energia[id] = float(Kit.spec("characters.json").world.energy.start)
	_area = _livre(self)
	_cria_cartao()
	_cria_parceira()
	_cria_topo()
	_cria_habilidades()
	toque = Toque.new()
	_area.add_child(toque)
	toque.acao_tocada.connect(func(a: StringName, p: bool) -> void: acao_tocada.emit(a, p))
	resized.connect(_ajusta)
	_ajusta()
	define_gata_ativa(gata_ativa)
	define_tempo(0.0)
	define_baratas(0)


# ---- API para o jogo ---------------------------------------------------------

func define_gata_ativa(id: String) -> void:
	gata_ativa = id
	_parceira = "bilili" if id == "ziluzinha" else "ziluzinha"
	_nome.text = Kit.gata(id).name
	_nome_parceira.text = Kit.gata(_parceira).name
	_especial.texto = _habilidade("special").name
	_especial.inicia_recarga(0.0)
	_miado.inicia_recarga(0.0)
	toque.visuais[&"special"].inicia_recarga(0.0)
	toque.visuais[&"meow"].inicia_recarga(0.0)
	_atualiza_barras()


func define_vida(id: String, hp: float) -> void:
	_vida[id] = clampf(hp, 0.0, float(Kit.gata(id).stats.hp))
	_atualiza_barras()


func define_energia(id: String, valor: float) -> void:
	_energia[id] = clampf(valor, 0.0, float(Kit.spec("characters.json").world.energy.max))
	_atualiza_barras()


## "IA" no solo, "P2" no co-op.
func define_modo_parceira(modo: String) -> void:
	_modo_parceira.text = modo


func define_tempo(segundos: float) -> void:
	_tempo.text = Kit.tempo(segundos)


func define_baratas(restantes: int) -> void:
	_restantes = restantes
	_conta.text = str(restantes)
	_atualiza_faro()


func inicia_zoomies() -> void:
	_zoomies = float(Kit.spec("characters.json").status_effects.zoomies.duration_s)
	_barra_zoomies.max_value = _zoomies
	_atualiza_zoomies()


func encerra_zoomies() -> void:
	_zoomies = 0.0
	_atualiza_zoomies()


func ativa_faro() -> void:
	_faro = float(Kit.spec("characters.json").status_effects.faro_de_bigodes.duration_s)
	_atualiza_faro()


## acao: "special" ou "meow" (Miado Sônico). Sem segundos, usa a recarga da ficha.
func inicia_recarga(acao: StringName, segundos := -1.0) -> void:
	if segundos < 0.0:
		segundos = float(_habilidade("special" if acao == &"special" else "meow_hold").cooldown_s)
	(_especial if acao == &"special" else _miado).inicia_recarga(segundos)
	toque.visuais[acao].inicia_recarga(segundos)


## Libera o topo para a barra do chefão e esconde a caçada.
func modo_chefao(sim: bool) -> void:
	_chefao = sim
	_chip_baratas.visible = not sim
	_atualiza_faro()
	_ajusta()


## Áreas ocupadas (globais), para conferir sobreposição.
func areas() -> Array[Rect2]:
	var lista: Array[Rect2] = []
	for c: Control in [_cartao, _chip_parceira, _chip_tempo, _chip_baratas, _chip_faro]:
		if c.is_visible_in_tree():
			lista.append(c.get_global_rect())
	if _habilidades.visible:
		for b: Control in [_especial, _miado]:
			lista.append(b.get_global_rect())
	if toque.visible:
		lista.append_array(toque.areas())
	return lista


# ---- montagem ----------------------------------------------------------------

func _cria_cartao() -> void:
	_cartao = Peca.new()
	_cartao.size = Vector2(320, 140)
	_area.add_child(_cartao)
	_cartao.draw.connect(func() -> void:
		var emocao := "animada" if _zoomies > 0.0 else "neutra"
		Kit.desenha_retrato(_cartao, Kit.retrato(gata_ativa, emocao), Vector2(60, 66), 46, Kit.COR[gata_ativa]))
	_nome = _poe(_cartao, Kit.rotulo("", 24, Kit.TINTA, true), Vector2(122, 6))
	_barra_vida = _poe(_cartao, Kit.barra(Color("d23b45")), Vector2(122, 42), Vector2(182, 30))
	_texto_vida = Kit.rotulo_solto("", 18)
	_texto_vida.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_texto_vida.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	_poe(_barra_vida, _texto_vida, Vector2.ZERO, Vector2(182, 30))
	_barra_energia = _poe(_cartao, Kit.barra(Color("33a6d6"), 6), Vector2(122, 78), Vector2(182, 16))
	_pilula = _livre(_cartao)
	_barra_zoomies = _poe(_pilula, Kit.barra(Color("ff7ab8")), Vector2(122, 101), Vector2(182, 26))
	_texto_zoomies = Kit.rotulo_solto("", 17)
	_texto_zoomies.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_texto_zoomies.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	_poe(_pilula, _texto_zoomies, Vector2(122, 101), Vector2(182, 26))
	_pilula.visible = false


func _cria_parceira() -> void:
	_chip_parceira = Peca.new(Kit.CREME, Color("b9ab9a"))
	_chip_parceira.size = Vector2(236, 66)
	_area.add_child(_chip_parceira)
	_chip_parceira.draw.connect(func() -> void:
		Kit.desenha_retrato(_chip_parceira, Kit.retrato(_parceira, "neutra"), Vector2(34, 32), 22, Kit.COR[_parceira]))
	_nome_parceira = _poe(_chip_parceira, Kit.rotulo("", 18, Kit.TINTA, true), Vector2(68, 4))
	_barra_parceira = _poe(_chip_parceira, Kit.barra(Color("d23b45"), 6), Vector2(68, 34), Vector2(108, 16))
	var selo := Panel.new()
	selo.mouse_filter = Control.MOUSE_FILTER_IGNORE
	selo.add_theme_stylebox_override("panel", Kit.caixa(Kit.OURO, Kit.TINTA, 3, 10, 0))
	_poe(_chip_parceira, selo, Vector2(184, 12), Vector2(42, 38))
	_modo_parceira = Kit.rotulo("IA", 19, Kit.TINTA, true)
	_modo_parceira.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_modo_parceira.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	_poe(selo, _modo_parceira, Vector2.ZERO, Vector2(42, 34))


func _cria_topo() -> void:
	_chip_tempo = Peca.new()
	_chip_tempo.size = Vector2(150, 54)
	_area.add_child(_chip_tempo)
	_poe(_chip_tempo, Icone.new(Icone.Tipo.RELOGIO, 34), Vector2(14, 8))
	_tempo = _poe(_chip_tempo, Kit.rotulo("", 28, Kit.TINTA, true), Vector2(56, 5))

	_chip_baratas = Peca.new(Kit.CREME, Color("c98a4b"))
	_chip_baratas.size = Vector2(212, 66)
	_area.add_child(_chip_baratas)
	_poe(_chip_baratas, Icone.new(Icone.Tipo.BARATA, 46), Vector2(12, 8))
	_conta = _poe(_chip_baratas, Kit.rotulo("", 36, Kit.TINTA, true), Vector2(66, 4), Vector2(50, 50))
	_conta.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_poe(_chip_baratas, Kit.rotulo("baratas", 19, Kit.SUAVE), Vector2(124, 17))

	_chip_faro = Panel.new()
	_chip_faro.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_chip_faro.add_theme_stylebox_override("panel", Kit.caixa(Color("2f86b5"), Kit.TINTA, 3, 12, 4))
	_chip_faro.size = Vector2(212, 40)
	_area.add_child(_chip_faro)
	_texto_faro = Kit.rotulo("", 18, Color.WHITE, true)
	_texto_faro.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_texto_faro.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	_poe(_chip_faro, _texto_faro, Vector2.ZERO, Vector2(212, 36))


func _cria_habilidades() -> void:
	_habilidades = _livre(_area)
	_especial = BotaoRedondo.new("", 116, Color("7a55b5"))
	_miado = BotaoRedondo.new("Miar e Faro", 104, Color("2f86b5"))
	_habilidades.add_child(_miado)
	_habilidades.add_child(_especial)


func _ajusta() -> void:
	var margem := Kit.margens_seguras(size.x)
	_area.position = Vector2(margem.x, 0)
	_area.size = Vector2(size.x - margem.x - margem.y, size.y)
	var t := _area.size
	toque.position = Vector2.ZERO
	toque.size = t
	toque.visible = toque_ativo
	_habilidades.visible = not toque_ativo
	_cartao.position = Vector2(16, 20)
	_chip_parceira.position = Vector2(16, 174)
	_chip_baratas.position = Vector2(t.x - _chip_baratas.size.x - 16, 20)
	_chip_faro.position = Vector2(t.x - _chip_faro.size.x - 16, 96)
	_chip_tempo.position = Vector2(t.x - _chip_tempo.size.x - 16, 20) if _chefao else Vector2((t.x - _chip_tempo.size.x) * 0.5, 20)
	_especial.position = t - Vector2(116 + 24, 116 + 24)
	_miado.position = t - Vector2(116 + 24 + 104 + 18, 104 + 24)


func _atualiza_barras() -> void:
	var maximo := float(Kit.gata(gata_ativa).stats.hp)
	_barra_vida.max_value = maximo
	_barra_vida.value = _vida[gata_ativa]
	_texto_vida.text = "%d / %d" % [ceili(_vida[gata_ativa]), int(maximo)]
	_barra_energia.max_value = float(Kit.spec("characters.json").world.energy.max)
	_barra_energia.value = _energia[gata_ativa]
	_barra_parceira.max_value = float(Kit.gata(_parceira).stats.hp)
	_barra_parceira.value = _vida[_parceira]
	var falta_especial: bool = _energia[gata_ativa] < float(_habilidade("special").energy_cost)
	_especial.disponivel = not falta_especial
	toque.visuais[&"special"].disponivel = not falta_especial
	_cartao.queue_redraw()
	_chip_parceira.queue_redraw()


func _atualiza_zoomies() -> void:
	_pilula.visible = _zoomies > 0.0
	_barra_zoomies.value = _zoomies
	_texto_zoomies.text = "ZOOMIES %ds" % ceili(_zoomies)
	_cartao.queue_redraw()


func _atualiza_faro() -> void:
	var sempre: bool = _restantes > 0 and _restantes <= int(Kit.spec("characters.json").status_effects.faro_de_bigodes.always_on_when_enemies_left)
	_chip_faro.visible = not _chefao and (sempre or _faro > 0.0)
	_texto_faro.text = "Faro sempre ativo" if sempre else "Faro de Bigodes %ds" % ceili(_faro)


func _process(delta: float) -> void:
	if _zoomies > 0.0:
		_zoomies = maxf(0.0, _zoomies - delta)
		_atualiza_zoomies()
		if _zoomies == 0.0:
			zoomies_acabou.emit()
	if _faro > 0.0:
		_faro = maxf(0.0, _faro - delta)
		_atualiza_faro()


## Habilidade da gata ativa ligada a um tipo de entrada da ficha.
func _habilidade(entrada: String) -> Dictionary:
	var todas: Dictionary = Kit.spec("characters.json").abilities
	for id: String in Kit.gata(gata_ativa).abilities:
		if todas[id].input == entrada:
			return todas[id]
	push_error("UI: %s sem habilidade em %s" % [gata_ativa, entrada])
	return {}


static func _livre(pai: Node) -> Control:
	var c := Control.new()
	c.mouse_filter = Control.MOUSE_FILTER_IGNORE
	pai.add_child(c)
	return c


static func _poe(pai: Node, no: Control, pos: Vector2, tam := Vector2.ZERO) -> Control:
	pai.add_child(no)
	no.position = pos
	if tam != Vector2.ZERO:
		no.size = tam
	return no
