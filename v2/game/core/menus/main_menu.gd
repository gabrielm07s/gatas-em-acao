extends Control
## Menu principal. Só avisa o que foi escolhido; quem troca de cena é o jogo.

signal jogar_solo_pedido
signal jogar_dupla_pedido
signal opcoes_pedidas
signal sair_pedido

const Kit := preload("res://ui/hud/ui_kit.gd")
const Busto := preload("res://ui/hud/busto.gd")
const Icone := preload("res://core/menus/icone_menu.gd")
const Botao := preload("res://core/menus/botao_menu.gd")
const Comum := preload("res://core/menus/comum.gd")

const PALCO := Vector2(1240, 680)

var botao_solo: Botao
var botao_dupla: Botao
var botao_opcoes: Botao
var botao_sair: Botao


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_STOP
	Comum.fundo(self)
	var palco := Comum.palco(self, PALCO)
	Comum.texto(palco, Kit.rotulo_solto("Gatas em Ação", 92, Kit.OURO_CLARO), Rect2(0, 8, PALCO.x, 130))
	for gata: Array in [["bilili", 150.0], ["ziluzinha", 1090.0]]:
		var busto := Busto.new(264.0, gata[0])
		busto.position = Vector2(gata[1] - 132.0, 270)
		palco.add_child(busto)
		var placa := Panel.new()
		placa.mouse_filter = Control.MOUSE_FILTER_IGNORE
		placa.add_theme_stylebox_override("panel", Kit.caixa(Kit.CREME, Kit.OURO, 4, 20, 0))
		Comum.poe(palco, placa, Rect2(gata[1] - 110.0, 556, 220, 58))
		Comum.texto(placa, Kit.rotulo(Kit.gata(gata[0]).name, 28, Kit.TINTA, true), Rect2(0, 0, 220, 54))

	botao_solo = _botao(palco, 0, "Jogar (Solo + IA)", Color("3f9e5a"), Icone.Tipo.JOGAR, jogar_solo_pedido)
	botao_dupla = _botao(palco, 1, "Jogar em Dupla (Wi-Fi / 2 Celulares)", Color("2f86b5"), Icone.Tipo.WIFI, jogar_dupla_pedido)
	botao_opcoes = _botao(palco, 2, "Opções", Kit.MADEIRA, Icone.Tipo.ENGRENAGEM, opcoes_pedidas)
	botao_sair = _botao(palco, 3, "Sair", Color("a2463a"), Icone.Tipo.SAIR, sair_pedido)
	visibility_changed.connect(_foca)
	_foca()


func _botao(palco: Control, i: int, texto: String, cor: Color, desenho: Icone.Tipo, aviso: Signal) -> Botao:
	var b := Botao.new(texto, cor, desenho, 24)
	Comum.poe(palco, b, Rect2(310, 172 + i * 116, 620, 96))
	b.pressed.connect(func() -> void: aviso.emit())
	return b


func _foca() -> void:
	if is_visible_in_tree():
		botao_solo.grab_focus()
