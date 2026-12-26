extends Panel
## Moldura quente com borda dourada em bisel. A face pode ser creme, madeira ou roxo real.

const Kit := preload("res://ui/hud/ui_kit.gd")

var face := Kit.CREME:
	set(v):
		face = v
		queue_redraw()
var cantos := false  # cantoneiras douradas (diálogo, resultados e chefão)
var veios := false  # riscos de madeira


func _init(cor_face := Kit.CREME, com_cantos := false, madeira := false) -> void:
	face = cor_face
	cantos = com_cantos
	veios = madeira
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_theme_stylebox_override("panel", StyleBoxEmpty.new())


func _draw() -> void:
	var r := Rect2(Vector2.ZERO, size)
	var raio := minf(24.0, size.y * 0.34)
	var fora := Kit.liso(Kit.OURO_ESCURO, raio)
	fora.shadow_color = Color(0.2, 0.08, 0.02, 0.35)
	fora.shadow_size = 10
	fora.shadow_offset = Vector2(0, 5)
	draw_style_box(fora, r)
	draw_style_box(Kit.liso(Kit.OURO, raio - 2), r.grow(-2))
	draw_style_box(Kit.liso(Kit.OURO_CLARO, raio - 3), Rect2(3, 3, size.x - 6, size.y * 0.5))
	draw_style_box(Kit.liso(Kit.OURO_ESCURO, raio - 5), r.grow(-6))
	draw_style_box(Kit.liso(face, raio - 6), r.grow(-8))
	# luz suave no alto da face
	draw_style_box(Kit.liso(Color(1, 1, 1, 0.10), raio - 8), Rect2(12, 11, size.x - 24, size.y * 0.3))
	if veios:
		for i in 3:
			var y := size.y * (0.36 + i * 0.2)
			var linha := PackedVector2Array()
			for k in 13:
				linha.append(Vector2(14 + (size.x - 28) * k / 12.0, y + sin(k * 1.3 + i * 2.1) * 2.0))
			draw_polyline(linha, Color(0.25, 0.12, 0.04, 0.28), 2.0, true)
	if cantos:
		for c: Vector2 in [Vector2(0, 0), Vector2(1, 0), Vector2(0, 1), Vector2(1, 1)]:
			var dir := Vector2(1, 1) - c * 2.0
			var p := c * size + dir * 11.0
			var forma := PackedVector2Array([p, p + Vector2(26 * dir.x, 0), p + Vector2(9 * dir.x, 9 * dir.y), p + Vector2(0, 26 * dir.y)])
			draw_colored_polygon(forma, Kit.OURO)
			forma.append(p)
			draw_polyline(forma, Kit.OURO_ESCURO, 1.5, true)
