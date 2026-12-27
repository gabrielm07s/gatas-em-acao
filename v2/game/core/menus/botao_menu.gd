extends Button
## Botão dos menus: peça colorida com borda dourada, texto no centro e ícone branco à esquerda.
## Em modo de alternar, o escolhido fica dourado e ganha um visto (muda a forma, não só a cor).

const Kit := preload("res://ui/hud/ui_kit.gd")
const Icone := preload("res://core/menus/icone_menu.gd")

var desenho := Icone.Tipo.NENHUM


func _init(texto := "", cor := Kit.MADEIRA, icone_do_botao := Icone.Tipo.NENHUM, corpo := 24, alternavel := false) -> void:
	text = texto
	desenho = icone_do_botao
	toggle_mode = alternavel
	add_theme_font_override("font", Kit.negrito())
	add_theme_font_size_override("font_size", corpo)
	for nome: String in ["font_color", "font_hover_color", "font_focus_color"]:
		add_theme_color_override(nome, Color.WHITE)
	var apertado := Kit.OURO if alternavel else cor.darkened(0.2)
	for nome: String in ["font_pressed_color", "font_hover_pressed_color"]:
		add_theme_color_override(nome, Kit.TINTA if alternavel else Color.WHITE)
	add_theme_color_override("font_disabled_color", Color(1, 1, 1, 0.75))
	add_theme_stylebox_override("normal", Kit.caixa(cor, Kit.OURO, 4, 22))
	add_theme_stylebox_override("hover", Kit.caixa(cor.lightened(0.12), Kit.OURO_CLARO, 4, 22))
	add_theme_stylebox_override("pressed", Kit.caixa(apertado, Kit.OURO_ESCURO if alternavel else Kit.OURO, 4, 22))
	add_theme_stylebox_override("hover_pressed", Kit.caixa(apertado.lightened(0.1), Kit.OURO_ESCURO, 4, 22))
	add_theme_stylebox_override("disabled", Kit.caixa(cor.lerp(Color(0.5, 0.47, 0.45), 0.7), Kit.OURO_ESCURO, 4, 22))
	var foco := Kit.caixa(Color.TRANSPARENT, Kit.OURO_CLARO, 5, 22)
	foco.draw_center = false
	foco.shadow_size = 0
	add_theme_stylebox_override("focus", foco)


## Lado do ícone e a faixa que ele ocupa em cada ponta (o texto não pode entrar nela).
func lado_do_icone() -> float:
	return minf(size.y * 0.42, 32.0 if toggle_mode else 40.0)


func faixa_do_icone() -> float:
	return lado_do_icone() + 20.0 if desenho != Icone.Tipo.NENHUM or toggle_mode else 12.0


func _draw() -> void:
	var marca := desenho
	var cor := Color.WHITE
	if toggle_mode and button_pressed:
		marca = Icone.Tipo.CHECK
		cor = Kit.TINTA
	if marca != Icone.Tipo.NENHUM:
		var lado := lado_do_icone()
		Icone.pinta(self, marca, Vector2(16, (size.y - 4.0 - lado) * 0.5), lado, Color(cor, 0.6) if disabled else cor)
