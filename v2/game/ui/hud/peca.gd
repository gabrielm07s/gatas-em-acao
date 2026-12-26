extends Panel
## Painel com pinos de pecinha na borda de cima.

const Kit := preload("res://ui/hud/ui_kit.gd")

var cor_pino := Kit.OURO


func _init(fundo := Kit.CREME, pino := Kit.OURO, borda := Kit.TINTA) -> void:
	cor_pino = pino
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_theme_stylebox_override("panel", Kit.caixa(fundo, borda))


func _draw() -> void:
	var n := clampi(int(size.x / 64.0), 2, 14)
	var pino := StyleBoxFlat.new()
	pino.bg_color = cor_pino
	pino.border_color = Kit.TINTA
	pino.set_border_width_all(3)
	pino.border_width_bottom = 0
	pino.corner_radius_top_left = 6
	pino.corner_radius_top_right = 6
	for i in n:
		draw_style_box(pino, Rect2((i + 0.5) * size.x / n - 13, -7, 26, 9))
