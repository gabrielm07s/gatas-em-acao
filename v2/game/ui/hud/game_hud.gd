extends Control
## HUD da fase. Só mostra o que recebe: quem calcula vida, tempo e recargas é o jogo.

signal acao_tocada(acao: StringName, pressionada: bool)
signal zoomies_acabou

const Kit := preload("res://ui/hud/ui_kit.gd")
const Moldura := preload("res://ui/hud/moldura.gd")
const Busto := preload("res://ui/hud/busto.gd")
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
var _busto: Busto
var _busto_parceira: Busto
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
	add_to_group(&"hud_gatas")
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
	if _vida.get(id) == hp:
		return
	_vida[id] = clampf(hp, 0.0, float(Kit.gata(id).stats.hp))
	_atualiza_barras()


func define_energia(id: String, valor: float) -> void:
	if _energia.get(id) == valor:
		return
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


func sincroniza_zoomies(restante: float) -> void:
	if restante == _zoomies:
		return
	_barra_zoomies.max_value = float(Kit.spec("characters.json").status_effects.zoomies.duration_s)
	_zoomies = restante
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


## Some com o HUD inteiro durante o banner e os enquadramentos de cinema.
func modo_cinema(sim: bool) -> void:
	_area.visible = not sim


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
	_cartao = Moldura.new()
	_cartao.size = Vector2(330, 138)
	_area.add_child(_cartao)
	_busto = _poe(_cartao, Busto.new(116, "ziluzinha", true), Vector2(-4, 8))
	_nome = _poe(_cartao, Kit.rotulo("", 23, Kit.TINTA, true), Vector2(124, 9))
	_icone_de(_cartao, Icone.Tipo.CORACAO, Vector2(116, 43), 28)
	_barra_vida = _poe(_cartao, Kit.barra(Color("e4515a")), Vector2(148, 45), Vector2(166, 26))
	_texto_vida = Kit.rotulo_solto("", 17)
	_texto_vida.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_texto_vida.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	_poe(_barra_vida, _texto_vida, Vector2.ZERO, Vector2(166, 26))
	_icone_de(_cartao, Icone.Tipo.PATA, Vector2(118, 74), 26)
	_barra_energia = _poe(_cartao, Kit.barra(Color("2fa7d8"), 7), Vector2(148, 79), Vector2(166, 16))
	_pilula = _livre(_cartao)
	_icone_de(_pilula, Icone.Tipo.CORRIDA, Vector2(116, 102), 28)
	_barra_zoomies = _poe(_pilula, Kit.barra(Color("f4679f")), Vector2(148, 104), Vector2(166, 22))
	_texto_zoomies = Kit.rotulo_solto("", 15)
	_texto_zoomies.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_texto_zoomies.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	_poe(_pilula, _texto_zoomies, Vector2(148, 104), Vector2(166, 22))
	_pilula.visible = false


func _cria_parceira() -> void:
	_chip_parceira = Moldura.new()
	_chip_parceira.size = Vector2(256, 74)
	_area.add_child(_chip_parceira)
	_busto_parceira = _poe(_chip_parceira, Busto.new(62, "bilili"), Vector2(8, 7))
	_nome_parceira = _poe(_chip_parceira, Kit.rotulo("", 18, Kit.TINTA, true), Vector2(80, 10))
	_barra_parceira = _poe(_chip_parceira, Kit.barra(Color("e4515a"), 7), Vector2(80, 44), Vector2(108, 16))
	var selo := Panel.new()
	selo.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var disco := Kit.liso(Kit.OURO, 23)
	disco.border_color = Kit.OURO_ESCURO
	disco.set_border_width_all(3)
	selo.add_theme_stylebox_override("panel", disco)
	_poe(_chip_parceira, selo, Vector2(196, 14), Vector2(46, 46))
	_modo_parceira = Kit.rotulo("IA", 19, Kit.TINTA, true)
	_modo_parceira.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_modo_parceira.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	_poe(selo, _modo_parceira, Vector2.ZERO, Vector2(46, 46))


func _cria_topo() -> void:
	_chip_tempo = Moldura.new(Kit.MADEIRA, false, true)
	_chip_tempo.size = Vector2(160, 62)
	_area.add_child(_chip_tempo)
	_poe(_chip_tempo, Icone.new(Icone.Tipo.RELOGIO, 36), Vector2(18, 12))
	_tempo = _poe(_chip_tempo, Kit.rotulo_solto("", 28), Vector2(64, 10))

	_chip_baratas = Moldura.new(Kit.MADEIRA, false, true)
	_chip_baratas.size = Vector2(236, 72)
	_area.add_child(_chip_baratas)
	var medalha := Panel.new()
	medalha.mouse_filter = Control.MOUSE_FILTER_IGNORE
	medalha.add_theme_stylebox_override("panel", Kit.liso(Kit.CREME, 26))
	_poe(_chip_baratas, medalha, Vector2(12, 10), Vector2(52, 52))
	_icone_de(medalha, Icone.Tipo.BARATA, Vector2(5, 5), 42)
	_conta = _poe(_chip_baratas, Kit.rotulo_solto("", 34), Vector2(70, 10), Vector2(50, 50))
	_conta.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_poe(_chip_baratas, Kit.rotulo_solto("baratas", 16), Vector2(122, 24))
	var peixe := Icone.new(Icone.Tipo.PETISCO, 34)
	peixe.cheio = true
	_poe(_chip_baratas, peixe, Vector2(190, 19))

	_chip_faro = Panel.new()
	_chip_faro.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_chip_faro.add_theme_stylebox_override("panel", Kit.caixa(Color("2b79ae"), Kit.OURO, 3, 14, 4))
	_chip_faro.size = Vector2(220, 40)
	_area.add_child(_chip_faro)
	_texto_faro = Kit.rotulo_solto("", 17)
	_texto_faro.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_texto_faro.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	_poe(_chip_faro, _texto_faro, Vector2.ZERO, Vector2(220, 36))


func _cria_habilidades() -> void:
	_habilidades = _livre(_area)
	_especial = BotaoRedondo.new("", 116, Color("7d4fc0"), Icone.Tipo.PATA_BRILHO)
	_miado = BotaoRedondo.new("Miar e Faro", 104, Color("2b86c5"), Icone.Tipo.MIADO)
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
	_cartao.position = Vector2(20, 30)
	_chip_parceira.position = Vector2(20, 184)
	_chip_baratas.position = Vector2(t.x - _chip_baratas.size.x - 20, 20)
	_chip_faro.position = Vector2(t.x - _chip_faro.size.x - 20, 102)
	_chip_tempo.position = Vector2(t.x - _chip_tempo.size.x - 20, 20) if _chefao else Vector2((t.x - _chip_tempo.size.x) * 0.5, 20)
	_especial.position = t - Vector2(116 + 40, 116 + 26)
	_miado.position = t - Vector2(116 + 40 + 104 + 70, 104 + 26)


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
	_busto.mostra(gata_ativa, "animada" if _zoomies > 0.0 else "neutra")
	_busto_parceira.mostra(_parceira)


func _atualiza_zoomies() -> void:
	_pilula.visible = _zoomies > 0.0
	_barra_zoomies.value = _zoomies
	_texto_zoomies.text = "ZOOMIES %ds" % ceili(_zoomies)
	_busto.mostra(gata_ativa, "animada" if _zoomies > 0.0 else "neutra")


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


static func _icone_de(pai: Node, tipo: Icone.Tipo, pos: Vector2, lado: float) -> void:
	_poe(pai, Icone.new(tipo, lado), pos)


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
