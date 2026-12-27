extends Control
## Lobby do co-op na rede local (specs/MULTIPLAYER_SYNC.md). Só mostra estados e avisa pedidos:
## rede, código de sala e descoberta são do LanSession. P1 é o host, P2 o convidado.
## Trocar de aba encerra o que a outra abriu: o LanSession reage a criar_sala_pedido / procurar_salas_pedido.

signal voltar_pedido
signal criar_sala_pedido
signal procurar_salas_pedido
signal entrar_na_sala_pedido(sala: Dictionary)
signal entrar_por_codigo_pedido(codigo: String)
signal entrar_por_ip_pedido(ip: String)
signal remover_convidado_pedido
signal gata_pedida(id: String)  ## com convidado na sala, a troca só vale após define_gata_p1
signal comecar_pedido(gata_p1: String)

const Kit := preload("res://ui/hud/ui_kit.gd")
const Moldura := preload("res://ui/hud/moldura.gd")
const Busto := preload("res://ui/hud/busto.gd")
const Icone := preload("res://core/menus/icone_menu.gd")
const Botao := preload("res://core/menus/botao_menu.gd")
const Comum := preload("res://core/menus/comum.gd")

const PALCO := Vector2(1240, 690)
const PORTA := 24560
const BASE32 := "0123456789ABCDEFGHJKMNPQRSTVWXYZ"  # Crockford, sem I, L, O e U
const GATAS := ["ziluzinha", "bilili"]
const RESUMO := {
	"ziluzinha": "Ágil e mandona: pula alto, arranha rápido e passa por frestas.",
	"bilili": "Forte e curiosa: empurra o que é pesado e usa a Barrigada Sísmica.",
}

var aba_criar: Botao
var aba_entrar: Botao
var botao_voltar: Botao
var botao_comecar: Botao
var botao_remover: Botao
var botao_codigo: Botao
var botao_ip: Botao
var campo_codigo: LineEdit
var campo_ip: LineEdit
var cartoes: Dictionary = {}  # id -> Button
var selos: Dictionary = {}  # id -> Label

var _anfitriao := true
var _sala_aberta := false
var _conectado := false  # convidado dentro de uma sala
var _tem_p2 := false
var _gata_p1 := "ziluzinha"

var _salas: Array = []
var _palco: Control
var _vista_criar: Control
var _vista_entrar: Control
var _codigo: Label
var _endereco: Label
var _status: Label
var _lista: VBoxContainer
var _aviso: Label


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_STOP
	Comum.fundo(self)
	_palco = Comum.palco(self, PALCO)
	botao_voltar = Botao.new("Voltar", Kit.MADEIRA, Icone.Tipo.VOLTAR, 24)
	Comum.poe(_palco, botao_voltar, Rect2(0, 0, 190, 80))
	botao_voltar.pressed.connect(func() -> void: voltar_pedido.emit())
	Comum.fita(_palco, "Jogar em Dupla", Rect2(390, 0, 460, 80), 40)
	_cria_painel_da_sala()
	for i in 2:
		_cria_cartao(GATAS[i], Rect2(628 + i * 312, 100, 300, 468))
	botao_comecar = Botao.new("", Color("3f9e5a"), Icone.Tipo.JOGAR, 30)
	Comum.poe(_palco, botao_comecar, Rect2(628, 586, 612, 100))
	botao_comecar.pressed.connect(func() -> void: comecar_pedido.emit(_gata_p1))
	set_process(false)
	visibility_changed.connect(_foca)
	_atualiza()
	_foca()


# ---- o que o jogo informa --------------------------------------------------------

## Volta ao começo (aba Criar Sala, sem sala) e pede a sala. Chamar ao abrir a tela.
func abre() -> void:
	_sala_aberta = false
	_conectado = false
	_tem_p2 = false
	campo_codigo.clear()
	campo_ip.clear()
	_codigo.text = "····"
	_endereco.text = "Abrindo a sala…"
	_aviso.text = ""
	mostra_salas([])
	aba_criar.button_pressed = true
	_mostra_aba(true)


func mostra_sala(codigo: String, ip: String, porta := PORTA) -> void:
	_sala_aberta = true
	_codigo.text = codigo
	_endereco.text = "IP local %s  ·  porta %d" % [ip, porta]
	_atualiza()


func falha_ao_criar(motivo: String) -> void:
	_sala_aberta = false
	_endereco.text = motivo
	_atualiza()


func define_jogador2(conectado: bool) -> void:
	_tem_p2 = conectado
	_atualiza()


## salas: [{host, code, level, compativel}]. Vem da rede: texto é tratado como não confiável.
func mostra_salas(salas: Array) -> void:
	# o anúncio repete a cada segundo: recriar os botões engoliria o toque
	if _lista.get_child_count() > 0 and salas == _salas:
		return
	_salas = salas.duplicate(true)
	for velho in _lista.get_children():
		_lista.remove_child(velho)
		velho.queue_free()
	for sala: Dictionary in salas:
		var serve: bool = sala.get("compativel", true)
		var partes := [str(sala.get("host", "Sala")).left(18), str(sala.get("code", "")).left(4),
			_nome_da_fase(str(sala.get("level", ""))) if serve else "Atualize o jogo"]
		var b := Botao.new("  ·  ".join(partes.filter(func(t: String) -> bool: return t != "")), Color("2f86b5"), Icone.Tipo.NENHUM, 21)
		b.custom_minimum_size = Vector2(0, 84)
		b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		b.clip_text = true
		b.disabled = not serve
		b.pressed.connect(func() -> void: entrar_na_sala_pedido.emit(sala))
		_lista.add_child(b)
	if salas.is_empty():
		var vazio := Kit.rotulo("Procurando salas na sua Wi-Fi…", 22, Kit.SUAVE)
		vazio.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		vazio.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
		vazio.custom_minimum_size = Vector2(0, 150)
		vazio.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		_lista.add_child(vazio)


func entrou_na_sala(gata_p1: String) -> void:
	_conectado = true
	_tem_p2 = true
	_aviso.text = "Você entrou como Jogador 2."
	_aviso.add_theme_color_override("font_color", Color("2f7d46"))
	define_gata_p1(gata_p1)


func saiu_da_sala(motivo: String) -> void:
	_conectado = false
	_tem_p2 = false
	mostra_erro(motivo)
	_atualiza()


func mostra_erro(motivo: String) -> void:
	_aviso.text = motivo
	_aviso.add_theme_color_override("font_color", Kit.BRASA)


func mostra_aviso(texto: String) -> void:
	_aviso.text = texto
	_aviso.add_theme_color_override("font_color", Kit.TINTA)


func define_gata_p1(id: String) -> void:
	assert(id in GATAS)
	_gata_p1 = id
	_atualiza()


## Maiúsculas, I e L valem 1, O vale 0; o resto fora do Base32 de Crockford sai.
static func limpa_codigo(bruto: String) -> String:
	var saida := ""
	for c in bruto.to_upper().replace("I", "1").replace("L", "1").replace("O", "0"):
		if BASE32.contains(c):
			saida += c
	return saida.left(4)


static func ip_valido(ip: String) -> bool:
	return ip.count(".") == 3 and ip.is_valid_ip_address()


# ---- montagem --------------------------------------------------------------------

func _cria_painel_da_sala() -> void:
	var painel := Moldura.new(Kit.CREME, true)
	Comum.poe(_palco, painel, Rect2(0, 100, 610, 590))
	var grupo := ButtonGroup.new()
	aba_criar = Botao.new("Criar Sala", Kit.MADEIRA, Icone.Tipo.NENHUM, 24, true)
	aba_entrar = Botao.new("Entrar na Sala", Kit.MADEIRA, Icone.Tipo.NENHUM, 24, true)
	for par: Array in [[aba_criar, 24.0], [aba_entrar, 309.0]]:
		var aba: Botao = par[0]
		aba.button_group = grupo
		Comum.poe(painel, aba, Rect2(par[1], 22, 277, 84))
	aba_criar.button_pressed = true
	aba_criar.pressed.connect(_mostra_aba.bind(true))
	aba_entrar.pressed.connect(_mostra_aba.bind(false))

	_vista_criar = Control.new()
	_vista_criar.mouse_filter = Control.MOUSE_FILTER_IGNORE
	Comum.poe(painel, _vista_criar, Rect2(0, 116, 610, 464))
	Comum.texto(_vista_criar, Kit.rotulo("Código da sala", 24, Kit.SUAVE), Rect2(24, 8, 562, 32))
	_codigo = Comum.texto(_vista_criar, Kit.rotulo("····", 110, Color("8a4b10"), true), Rect2(24, 40, 562, 140))
	_endereco = Comum.texto(_vista_criar, Kit.rotulo("Abrindo a sala…", 24, Kit.TINTA), Rect2(24, 182, 562, 34))
	_status = Comum.texto(_vista_criar, Kit.rotulo("", 28, Kit.TINTA, true), Rect2(24, 236, 562, 44))
	Comum.texto(_vista_criar, Kit.rotulo("No outro aparelho, na mesma Wi-Fi: Jogar em Dupla, depois Entrar na Sala.", 20, Kit.SUAVE),
		Rect2(60, 286, 490, 62), true)
	botao_remover = Botao.new("Remover convidado", Color("a2463a"), Icone.Tipo.SAIR, 22)
	Comum.poe(_vista_criar, botao_remover, Rect2(115, 362, 380, 80))
	botao_remover.pressed.connect(func() -> void: remover_convidado_pedido.emit())

	_vista_entrar = Control.new()
	_vista_entrar.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_vista_entrar.visible = false
	Comum.poe(painel, _vista_entrar, Rect2(0, 116, 610, 464))
	var rolagem := ScrollContainer.new()
	rolagem.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	Comum.poe(_vista_entrar, rolagem, Rect2(24, 4, 562, 208))
	_lista = VBoxContainer.new()
	_lista.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_lista.add_theme_constant_override("separation", 10)
	rolagem.add_child(_lista)

	campo_codigo = _campo("Código da sala", 4, 222)
	botao_codigo = _botao_entrar(222)
	campo_codigo.text_changed.connect(func(t: String) -> void:
		campo_codigo.text = limpa_codigo(t)
		campo_codigo.caret_column = campo_codigo.text.length()
		botao_codigo.disabled = campo_codigo.text.length() != 4)
	botao_codigo.pressed.connect(func() -> void: entrar_por_codigo_pedido.emit(campo_codigo.text))
	campo_codigo.text_submitted.connect(func(_t: String) -> void:
		if not botao_codigo.disabled:
			botao_codigo.pressed.emit())

	campo_ip = _campo("ou o IP completo", 15, 312)
	campo_ip.virtual_keyboard_type = LineEdit.KEYBOARD_TYPE_NUMBER_DECIMAL
	botao_ip = _botao_entrar(312)
	campo_ip.text_changed.connect(func(t: String) -> void: botao_ip.disabled = not ip_valido(t))
	botao_ip.pressed.connect(func() -> void: entrar_por_ip_pedido.emit(campo_ip.text))
	campo_ip.text_submitted.connect(func(_t: String) -> void:
		if not botao_ip.disabled:
			botao_ip.pressed.emit())

	_aviso = Comum.texto(_vista_entrar, Kit.rotulo("", 19, Kit.BRASA, true), Rect2(24, 400, 562, 56), true)
	mostra_salas([])


func _campo(dica: String, limite: int, y: float) -> LineEdit:
	var c := LineEdit.new()
	c.placeholder_text = dica
	c.max_length = limite
	c.alignment = HORIZONTAL_ALIGNMENT_CENTER
	c.add_theme_font_override("font", Kit.negrito())
	c.add_theme_font_size_override("font_size", 28)
	c.add_theme_color_override("font_color", Kit.TINTA)
	c.add_theme_color_override("font_placeholder_color", Color(Kit.SUAVE, 0.75))
	c.add_theme_color_override("caret_color", Kit.TINTA)
	c.add_theme_stylebox_override("normal", Kit.caixa(Color.WHITE, Kit.OURO_ESCURO, 3, 18))
	var foco := Kit.caixa(Color.TRANSPARENT, Kit.OURO, 5, 18)
	foco.draw_center = false
	c.add_theme_stylebox_override("focus", foco)
	# o teclado do celular cobre a metade de baixo: enquanto o campo tem foco, o palco sobe
	c.focus_entered.connect(set_process.bind(true))
	c.focus_exited.connect(set_process.bind(true))
	Comum.poe(_vista_entrar, c, Rect2(24, y, 372, 80))
	return c


func _botao_entrar(y: float) -> Botao:
	var b := Botao.new("Entrar", Color("3f9e5a"), Icone.Tipo.NENHUM, 24)
	b.disabled = true
	Comum.poe(_vista_entrar, b, Rect2(410, y, 176, 80))
	return b


func _cria_cartao(id: String, area: Rect2) -> void:
	var cartao := Button.new()
	for nome: String in ["normal", "hover", "pressed", "disabled"]:
		cartao.add_theme_stylebox_override(nome, StyleBoxEmpty.new())
	var foco := Kit.caixa(Color.TRANSPARENT, Color.WHITE, 5, 24)
	foco.draw_center = false
	cartao.add_theme_stylebox_override("focus", foco)
	Comum.poe(_palco, cartao, area)
	var moldura := Moldura.new(Kit.CREME)
	moldura.show_behind_parent = true
	Comum.poe(cartao, moldura, Rect2(Vector2.ZERO, area.size))
	var busto := Busto.new(176.0, id)
	busto.position = Vector2(area.size.x * 0.5 - 88, 92)
	cartao.add_child(busto)
	Comum.texto(cartao, Kit.rotulo(Kit.gata(id).name, 32, Kit.TINTA, true), Rect2(12, 268, 276, 42))
	Comum.texto(cartao, Kit.rotulo(RESUMO[id], 19, Kit.SUAVE), Rect2(22, 310, 256, 82), true)
	var selo := Comum.texto(cartao, Kit.rotulo("", 26, Color.WHITE, true), Rect2(90, 408, 120, 46))
	cartao.pressed.connect(_pede_gata.bind(id))
	cartoes[id] = cartao
	selos[id] = selo


# ---- estado ----------------------------------------------------------------------

func _pede_gata(id: String) -> void:
	gata_pedida.emit(id)
	if _anfitriao and not _tem_p2:  # sem convidado não há a quem pedir
		define_gata_p1(id)


func _mostra_aba(criar: bool) -> void:
	if criar == _anfitriao and (_sala_aberta or _conectado):
		return  # tocar de novo na aba atual não derruba a sala
	_anfitriao = criar
	_sala_aberta = false
	_conectado = false
	_tem_p2 = false
	_codigo.text = "····"
	_endereco.text = "Abrindo a sala…"
	_aviso.text = ""
	_vista_criar.visible = criar
	_vista_entrar.visible = not criar
	_atualiza()
	if criar:
		criar_sala_pedido.emit()
	else:
		procurar_salas_pedido.emit()


func _atualiza() -> void:
	for id: String in GATAS:
		var quem := "P1" if id == _gata_p1 else ("P2" if _tem_p2 else "IA")
		var selo: Label = selos[id]
		selo.text = quem
		var cor: Color = {"P1": Color("2f7d46"), "P2": Color("2f86b5"), "IA": Color("7a6357")}[quem]
		var fundo := Kit.liso(cor, 23)
		fundo.border_color = Kit.OURO
		fundo.set_border_width_all(3)
		selo.add_theme_stylebox_override("normal", fundo)
		selo.visible = _anfitriao or _conectado
	botao_remover.visible = _tem_p2
	_status.text = "Jogador 2 entrou!" if _tem_p2 else ("Aguardando o Jogador 2…" if _sala_aberta else "")
	_status.add_theme_color_override("font_color", Color("2f7d46") if _tem_p2 else Kit.TINTA)
	botao_comecar.disabled = not (_anfitriao and _sala_aberta)
	if _anfitriao:
		botao_comecar.text = "Começar"
	else:
		botao_comecar.text = "Aguardando o P1 começar" if _conectado else "Entre em uma sala"


func _nome_da_fase(id: String) -> String:
	for fase: Dictionary in Kit.spec("levels.json").levels:
		if fase.id == id:
			return fase.name
	return ""


func _foca() -> void:
	if is_visible_in_tree():
		(aba_criar if _anfitriao else aba_entrar).grab_focus()


# shortcut: altura do teclado virtual não testada em aparelho real; conferir no primeiro APK.
func _process(_delta: float) -> void:
	var digitando := campo_codigo.has_focus() or campo_ip.has_focus()
	var teclado := 0.0
	if digitando and DisplayServer.has_feature(DisplayServer.FEATURE_VIRTUAL_KEYBOARD):
		teclado = DisplayServer.virtual_keyboard_get_height() * size.y / maxf(1.0, DisplayServer.window_get_size().y)
	_palco.position = ((size - PALCO) * 0.5).floor() - Vector2(0, minf(teclado, 310.0))
	set_process(digitando)


func _unhandled_input(event: InputEvent) -> void:
	if is_visible_in_tree() and event.is_action_pressed("ui_cancel"):
		get_viewport().set_input_as_handled()
		voltar_pedido.emit()
