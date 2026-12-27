extends Control
## Falas de specs/data/dialogues.json. "banter": balão compacto que anda sozinho e não bloqueia.
## "cutscene": caixa grande; toque ou pulo avança, segurar 1 s pula.

signal cena_iniciada(id: String, modo: String)
signal linha_iniciada(chave: String, falante: String, emocao: String)
signal terminada(id: String)
signal pulada(id: String)

const Kit := preload("res://ui/hud/ui_kit.gd")
const Moldura := preload("res://ui/hud/moldura.gd")

const LETRAS_POR_SEGUNDO := 45.0
const SEGURAR_PARA_PULAR := 1.0
const BALAO := Vector2(560, 146)
const BUSTO := 164.0  # no banter o busto salta por cima da moldura
const CAIXA_ALTURA := 236.0
const RETRATO := 330.0

var modo := ""
var _id := ""
var _linhas: Array = []
var _chaves: Array = []
var _indice := -1
var _letras := 0.0
var _espera := 0.0
var _segurando := false
var _segurado := 0.0
var _ultimo_bark: Dictionary = {}  # grupo -> variante

var _balao: Control
var _balao_retrato: TextureRect
var _balao_placa: PanelContainer
var _balao_nome: Label
var _area_balao := Rect2()
var _balao_texto: Label
var _cena: Control
var _faixas: Array = []
var _caixa: Control
var _retrato: TextureRect
var _placa: PanelContainer
var _placa_nome: Label
var _texto: Label
var _dica: Label
var _barra_pular: ProgressBar
var _falante: Dictionary = {}
var _emocao := ""
var _anim: Tween


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_cria_balao()
	_cria_cena()
	resized.connect(_ajusta)
	_ajusta()
	_esconde()


# ---- API para o jogo ---------------------------------------------------------

## id de "scenes" ou de "cutscenes". Sem modo_pedido, o gatilho decide.
func toca_cena(id: String, modo_pedido := "") -> bool:
	var dados := Kit.spec("dialogues.json")
	var linhas: Array
	var gatilho: String
	if dados.scenes.has(id):
		linhas = dados.scenes[id].lines
		gatilho = dados.scenes[id].trigger
	elif dados.cutscenes.has(id):
		linhas = dados.cutscenes[id].steps.filter(func(p: Dictionary) -> bool: return p.type == "dialogue")
		gatilho = "chefao"
		modo_pedido = "cutscene"
	else:
		push_error("UI: cena desconhecida " + id)
		return false
	if modo_pedido == "":
		var cinema := gatilho.begins_with("inicio_da_fase") or gatilho.begins_with("fase_concluida") or gatilho.begins_with("chefao")
		modo_pedido = "cutscene" if cinema else "banter"
	var chaves: Array = range(linhas.size()).map(func(i: int) -> String: return "%s.%d" % [id, i])
	return _toca(id, linhas, chaves, modo_pedido)


## Fala curta. Só uma na tela e nunca a mesma variante duas vezes seguidas.
func toca_bark(grupo: String, variante := -1) -> bool:
	var barks: Dictionary = Kit.spec("dialogues.json").barks
	if not barks.has(grupo):
		push_error("UI: bark desconhecido " + grupo)
		return false
	if esta_tocando():
		return false
	var variantes: Array = barks[grupo].variants
	if variante < 0:
		variante = randi() % variantes.size()
		if variantes.size() > 1 and variante == _ultimo_bark.get(grupo, -1):
			variante = (variante + 1) % variantes.size()
	_ultimo_bark[grupo] = variante
	# a chave conta as linhas de todas as variantes em sequência, como no validador
	var antes := 0
	for i in variante:
		antes += variantes[i].size()
	var linhas: Array = variantes[variante]
	var chaves: Array = range(linhas.size()).map(func(i: int) -> String: return "%s.%d" % [grupo, antes + i])
	return _toca(grupo, linhas, chaves, "banter")


func esta_tocando() -> bool:
	return _indice >= 0


## Completa a digitação; se já completou, passa para a próxima fala.
func avancar() -> void:
	if not esta_tocando():
		return
	var alvo := _rotulo_ativo()
	if _letras < alvo.get_total_character_count():
		_letras = alvo.get_total_character_count()
		alvo.visible_characters = -1
	elif _indice + 1 < _linhas.size():
		_mostra(_indice + 1)
	else:
		var id := _id
		_esconde()
		terminada.emit(id)


func pular() -> void:
	if not esta_tocando():
		return
	var id := _id
	_esconde()
	pulada.emit(id)
	terminada.emit(id)


## Áreas ocupadas (globais), para conferir sobreposição.
func areas() -> Array[Rect2]:
	var lista: Array[Rect2] = []
	if _balao.visible:
		lista.append_array([_balao.get_global_rect(), _balao_retrato.get_global_rect(), _balao_placa.get_global_rect()])
	if _cena.visible:
		lista.append(_caixa.get_global_rect())
	return lista


## Rótulo da fala atual.
func rotulo_da_fala() -> Label:
	return _rotulo_ativo()


# ---- interno -----------------------------------------------------------------

func _toca(id: String, linhas: Array, chaves: Array, modo_pedido: String) -> bool:
	if esta_tocando() and modo == "cutscene" and modo_pedido == "banter":
		return false
	_esconde()
	_id = id
	_linhas = linhas
	_chaves = chaves
	modo = modo_pedido
	_balao.visible = modo == "banter"
	_cena.visible = modo == "cutscene"
	set_process(true)
	cena_iniciada.emit(id, modo)
	_mostra(0)
	return true


func _esconde() -> void:
	_indice = -1
	_segurando = false
	_segurado = 0.0
	_barra_pular.visible = false
	_balao.visible = false
	_cena.visible = false
	set_process(false)


func _mostra(i: int) -> void:
	_indice = i
	var linha: Dictionary = _linhas[i]
	_falante = Kit.por_id(Kit.spec("dialogues.json").speakers, linha.speaker)
	_emocao = linha.emotion
	_letras = 0.0
	_espera = 1.2 + 0.035 * String(linha.text).length()
	var textura := Kit.retrato(String(_falante.portrait_set).trim_prefix("retrato_"), _emocao)
	var cor: Color = Kit.COR[_falante.id]
	var placa := Kit.caixa(cor, Kit.OURO, 4, 16, 6)
	placa.content_margin_left = 18
	placa.content_margin_right = 18
	if modo == "banter":
		_balao_retrato.texture = textura
		_balao_nome.text = _falante.name
		_balao_placa.add_theme_stylebox_override("panel", placa)
		_balao_placa.reset_size()
	else:
		_retrato.texture = textura
		_placa_nome.text = _falante.name
		_placa.add_theme_stylebox_override("panel", placa)
	var alvo := _rotulo_ativo()
	alvo.text = linha.text
	alvo.visible_characters = 0
	_ajusta()
	if modo == "banter":
		_acomoda()
	_entrada()
	linha_iniciada.emit(_chaves[i], _falante.id, _emocao)


## Fala longa encolhe um ponto até caber; curta (1 ou 2 linhas) vai para o meio da área livre.
func _acomoda() -> void:
	for corpo: int in [20, 19, 18, 17]:
		_balao_texto.add_theme_font_size_override("font_size", corpo)
		_balao_texto.reset_size()
		_balao_texto.size = _area_balao.size
		if _balao_texto.get_line_count() <= 3 and _balao_texto.get_minimum_size().y <= _area_balao.size.y:
			break
	var curta := _balao_texto.get_line_count() <= 2
	_balao_texto.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER if curta else HORIZONTAL_ALIGNMENT_LEFT


func _rotulo_ativo() -> Label:
	return _balao_texto if modo == "banter" else _texto


## Cada personagem chega do seu jeito: Zilu desfila, Belinha quica, Baratona treme.
func _entrada() -> void:
	if _anim:
		_anim.kill()
	var no: Control = _balao if modo == "banter" else _retrato
	var base := no.position
	_anim = create_tween()
	match _falante.id:
		"ziluzinha":
			no.position = base + Vector2(-36, 0)
			_anim.tween_property(no, "position", base, 0.35).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_OUT)
		"bilili":
			no.position = base + Vector2(0, 34)
			_anim.tween_property(no, "position", base, 0.3).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
		_:
			for dx: float in [16.0, -13.0, 9.0, -5.0, 0.0]:
				_anim.tween_property(no, "position", base + Vector2(dx, 0), 0.05)


func _process(delta: float) -> void:
	var alvo := _rotulo_ativo()
	var total := alvo.get_total_character_count()
	if _letras < total:
		_letras += LETRAS_POR_SEGUNDO * delta
		alvo.visible_characters = int(_letras) if _letras < total else -1
	elif modo == "banter":
		_espera -= delta
		if _espera <= 0.0:
			avancar()
	if _segurando:
		_segurado += delta
		if _segurado >= SEGURAR_PARA_PULAR:
			pular()
	_barra_pular.value = _segurado / SEGURAR_PARA_PULAR
	_barra_pular.visible = _segurando


## Só a cutscene captura entrada. O toque chega como clique (emulação padrão do Godot).
func _input(event: InputEvent) -> void:
	if not esta_tocando() or modo != "cutscene":
		return
	if event is InputEventScreenTouch or event is InputEventScreenDrag:
		get_viewport().set_input_as_handled()
		return
	var botao := event is InputEventMouseButton and (event as InputEventMouseButton).button_index == MOUSE_BUTTON_LEFT
	var tecla := event.is_action("ui_accept") or (InputMap.has_action(&"jump") and event.is_action(&"jump"))
	if not (botao or tecla):
		return
	get_viewport().set_input_as_handled()
	if event.is_echo():
		return
	if event.is_pressed():
		_segurando = true
		_segurado = 0.0
	elif _segurando:
		_segurando = false
		_segurado = 0.0
		avancar()


func _cria_balao() -> void:
	_balao = Moldura.new(Kit.CREME, true)
	_balao.size = BALAO
	add_child(_balao)
	_balao_texto = _fala(20)
	_balao_texto.add_theme_constant_override("line_spacing", 0)
	_balao.add_child(_balao_texto)
	_balao_retrato = _busto(BUSTO)
	_balao.add_child(_balao_retrato)
	_balao_placa = PanelContainer.new()
	_balao_placa.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_balao.add_child(_balao_placa)
	_balao_nome = Kit.rotulo_solto("", 19)
	_balao_placa.add_child(_balao_nome)


func _busto(lado: float) -> TextureRect:
	var t := TextureRect.new()
	t.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	t.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	t.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	t.size = Vector2(lado, lado)
	t.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return t


func _cria_cena() -> void:
	_cena = Control.new()
	_cena.mouse_filter = Control.MOUSE_FILTER_STOP
	_cena.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(_cena)
	for i in 2:
		var faixa := ColorRect.new()
		faixa.color = Color(0.07, 0.04, 0.07, 0.9)
		faixa.mouse_filter = Control.MOUSE_FILTER_IGNORE
		_cena.add_child(faixa)
		_faixas.append(faixa)
	_caixa = Moldura.new(Kit.CREME, true)
	_cena.add_child(_caixa)
	_texto = _fala(31)
	_caixa.add_child(_texto)
	_dica = Kit.rotulo("Toque ou pulo: avançar    Segure: pular cena", 17, Kit.SUAVE)
	_caixa.add_child(_dica)
	_barra_pular = Kit.barra(Kit.OURO, 5)
	_barra_pular.max_value = 1.0
	_barra_pular.step = 0.0
	_caixa.add_child(_barra_pular)
	_retrato = _busto(RETRATO)
	_cena.add_child(_retrato)
	_placa = PanelContainer.new()
	_placa.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_cena.add_child(_placa)
	_placa_nome = Kit.rotulo_solto("", 26)
	_placa_nome.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_placa.add_child(_placa_nome)


func _fala(tamanho: int) -> Label:
	var l := Kit.rotulo("", tamanho)
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	l.add_theme_font_override("font", Kit.medio())
	l.visible_characters_behavior = TextServer.VC_CHARS_AFTER_SHAPING
	l.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	return l


func _ajusta() -> void:
	if _anim:
		_anim.kill()
	var margem := Kit.margens_seguras(size.x)
	var largura := size.x - margem.x - margem.y
	var esquerda: bool = _falante.get("side", "esquerda") == "esquerda"

	_balao.position = Vector2(margem.x + (largura - BALAO.x) * 0.5, size.y - BALAO.y - 14)
	_balao_retrato.position = Vector2(10.0 if esquerda else BALAO.x - BUSTO - 10.0, BALAO.y - BUSTO - 10.0)
	_balao_placa.position = Vector2(BUSTO - 30.0 if esquerda else BALAO.x - BUSTO + 30.0 - _balao_placa.size.x, -30)
	# área livre ao lado do busto, centrada na altura da caixa
	_area_balao = Rect2(BUSTO + 12.0 if esquerda else 26.0, 26, BALAO.x - BUSTO - 38.0, BALAO.y - 52.0)
	_balao_texto.position = _area_balao.position
	_balao_texto.size = _area_balao.size
	_balao.queue_redraw()

	_faixas[0].position = Vector2.ZERO
	_faixas[0].size = Vector2(size.x, 54)
	_faixas[1].position = Vector2(0, size.y - 54)
	_faixas[1].size = Vector2(size.x, 54)
	_caixa.position = Vector2(margem.x + 24, size.y - CAIXA_ALTURA - 24)
	_caixa.size = Vector2(largura - 48, CAIXA_ALTURA)
	var recuo := RETRATO - 6  # espaço da caixa coberto pelo retrato, mais a folga
	_texto.position = Vector2(recuo if esquerda else 35.0, 60)
	_texto.size = Vector2(_caixa.size.x - recuo - 35, CAIXA_ALTURA - 120)
	_dica.position = Vector2(_texto.position.x, CAIXA_ALTURA - 54)
	_barra_pular.position = Vector2(_texto.position.x + _texto.size.x - 160, CAIXA_ALTURA - 48)
	_barra_pular.size = Vector2(160, 12)
	_retrato.position = Vector2(margem.x if esquerda else size.x - margem.y - RETRATO, size.y - RETRATO - 24)
	_placa.size = Vector2(250, 0)
	_placa.position = Vector2(
		_caixa.position.x + recuo if esquerda else _caixa.position.x + _caixa.size.x - recuo - 250,
		_caixa.position.y - 40)
	_caixa.queue_redraw()
