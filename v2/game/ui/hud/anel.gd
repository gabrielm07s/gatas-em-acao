extends StyleBox
## Aparência do analógico: anel quente translúcido com setas discretas, ou o botão central.

const Kit := preload("res://ui/hud/ui_kit.gd")

var centro := false  # verdadeiro: é a bolinha que o dedo arrasta


func _init(e_centro := false) -> void:
	centro = e_centro


func _draw(item: RID, area: Rect2) -> void:
	var c := area.get_center()
	var r := area.size.x * 0.5
	if centro:
		RenderingServer.canvas_item_add_circle(item, c + Vector2(0, 4), r, Color(0.2, 0.08, 0.02, 0.3), true)
		RenderingServer.canvas_item_add_circle(item, c, r, Color(Kit.OURO, 0.92), true)
		RenderingServer.canvas_item_add_circle(item, c, r * 0.84, Color(Kit.CREME, 0.92), true)
		RenderingServer.canvas_item_add_circle(item, c, r * 0.36, Color(Kit.OURO_CLARO, 0.8), true)
		return
	RenderingServer.canvas_item_add_circle(item, c, r, Color(0.45, 0.22, 0.08, 0.30), true)
	RenderingServer.canvas_item_add_circle(item, c, r * 0.72, Color(1.0, 0.8, 0.5, 0.12), true)
	var aro := PackedVector2Array()
	for i in 65:
		aro.append(c + Vector2.from_angle(TAU * i / 64.0) * (r - 3))
	RenderingServer.canvas_item_add_polyline(item, aro, PackedColorArray([Color(Kit.OURO_CLARO, 0.85)]), 5.0, true)
	for i in 4:
		var d := Vector2.from_angle(TAU * i / 4.0)
		var lado := d.orthogonal() * r * 0.1
		var seta := PackedVector2Array([c + d * r * 0.88, c + d * r * 0.72 + lado, c + d * r * 0.72 - lado])
		RenderingServer.canvas_item_add_polygon(item, seta, PackedColorArray([Color(Kit.CREME, 0.75)]))
