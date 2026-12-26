extends Control
## Botão tátil com brilho, ícone vetorial e rótulo numa plaquinha. Serve ao toque e ao PC.
## A recarga escurece a face em leque; o ícone e o rótulo nunca são cobertos.

const Kit := preload("res://ui/hud/ui_kit.gd")
const Icone := preload("res://ui/hud/icone.gd")

var texto := "":
	set(v):
		texto = v
		queue_redraw()
var cor := Kit.OURO:
	set(v):
		cor = v
		queue_redraw()
var icone := Icone.Tipo.PATA
var apertado := false:
	set(v):
		apertado = v
		queue_redraw()
var disponivel := true:  # falso quando falta energia
	set(v):
		disponivel = v
		queue_redraw()
var recarga := 0.0
var recarga_total := 0.0


func _init(rotulo_texto := "", diametro := 100.0, cor_base := Kit.OURO, desenho := Icone.Tipo.PATA) -> void:
	texto = rotulo_texto
	cor = cor_base
	icone = desenho
	size = Vector2(diametro, diametro)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	set_process(false)


func inicia_recarga(segundos: float) -> void:
	recarga = segundos
	recarga_total = segundos
	set_process(segundos > 0.0)
	queue_redraw()


func _process(delta: float) -> void:
	recarga = maxf(0.0, recarga - delta)
	set_process(recarga > 0.0)
	queue_redraw()


func _draw() -> void:
	var r := size.x * 0.5
	var c := Vector2(r, r + (3.0 if apertado else 0.0))
	var base := cor if disponivel else cor.lerp(Color(0.5, 0.47, 0.45), 0.75)
	if apertado:
		base = base.darkened(0.18)
	for i in 4:  # halo
		draw_circle(c, r + 12 - i * 3, Color(base.lightened(0.45), 0.08), true, -1.0, true)
	draw_circle(Vector2(r, r + 6), r, Color(0.2, 0.08, 0.02, 0.35), true, -1.0, true)
	draw_circle(c, r, Kit.OURO_ESCURO, true, -1.0, true)
	draw_circle(c, r - 2, Kit.OURO_CLARO, true, -1.0, true)
	draw_circle(c, r - 6, base.darkened(0.22), true, -1.0, true)
	for i in 4:  # volume: cada passo mais claro e mais alto
		draw_circle(c - Vector2(0, r * 0.06 * i), r - 8 - r * 0.13 * i, base.lightened(0.07 * i), true, -1.0, true)
	draw_arc(c, r - 11, PI * 1.15, PI * 1.62, 20, Color(1, 1, 1, 0.55), 4.0, true)
	# a recarga escurece a face em leque por baixo do ícone, que fica sempre inteiro
	var carregando := recarga > 0.0 and recarga_total > 0.0
	var fim := recarga / recarga_total if carregando else 0.0
	if fim > 0.005:
		var fatia := PackedVector2Array([c])
		for i in 49:
			fatia.append(c + Vector2.from_angle(-PI / 2 - TAU * fim * (1.0 - i / 48.0)) * (r - 6))
		draw_colored_polygon(fatia, Color(0.1, 0.05, 0.03, 0.45))
	if carregando:
		draw_arc(c, r - 4, -PI / 2, -PI / 2 + TAU * (1.0 - fim), 64, Color.WHITE, 5.0, true)
	var lado := size.x * 0.56
	var tinta := base.lerp(Color.WHITE, 0.62) if carregando or not disponivel else Color.WHITE
	Icone.pinta(self, icone, c - Vector2(lado * 0.5, lado * 0.5 + r * 0.17), lado, false, tinta, base.darkened(0.45))
	_plaquinha(c)


## Onde o rótulo fica, em coordenadas do botão.
func area_da_plaquinha() -> Rect2:
	var corpo := _corpo()
	var largura := Kit.negrito().get_string_size(texto, HORIZONTAL_ALIGNMENT_CENTER, -1, corpo).x + 18.0
	return Rect2((size.x - largura) * 0.5, size.y - corpo - 8.0, largura, corpo + 10.0)


func _corpo() -> int:
	return maxi(17, int(size.x * 0.15))


func _plaquinha(c: Vector2) -> void:
	var area := area_da_plaquinha()
	area.position += c - size * 0.5
	var placa := Kit.liso(Color(0.16, 0.08, 0.05, 0.92), area.size.y * 0.5)
	placa.border_color = Kit.OURO
	placa.set_border_width_all(2)
	draw_style_box(placa, area)
	draw_string(Kit.negrito(), Vector2(area.position.x, area.position.y + area.size.y * 0.5 + _corpo() * 0.36), texto,
		HORIZONTAL_ALIGNMENT_CENTER, area.size.x, _corpo(), Kit.CREME)
