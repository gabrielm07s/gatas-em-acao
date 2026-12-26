extends Control
## Visual de botão redondo com recarga. Serve ao toque e aos indicadores do PC.

const Kit := preload("res://ui/hud/ui_kit.gd")

var texto := "":
	set(v):
		texto = v
		queue_redraw()
var cor := Kit.OURO:
	set(v):
		cor = v
		queue_redraw()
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


func _init(rotulo_texto := "", diametro := 100.0, cor_base := Kit.OURO) -> void:
	texto = rotulo_texto
	cor = cor_base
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
	draw_circle(Vector2(r, r + 6), r, Color(0, 0, 0, 0.3), true, -1.0, true)
	draw_circle(c, r, Kit.TINTA, true, -1.0, true)
	var base := cor if disponivel else cor.lerp(Color(0.5, 0.5, 0.5), 0.75)
	draw_circle(c, r - 5, base.darkened(0.25) if apertado else base, true, -1.0, true)
	draw_arc(c, r - 12, PI * 1.1, PI * 1.6, 20, Color(1, 1, 1, 0.45), 6.0, true)
	var fonte := Kit.negrito()
	if recarga > 0.0 and recarga_total > 0.0:
		var fatia := PackedVector2Array([c])
		var fim := recarga / recarga_total
		for i in 33:
			fatia.append(c + Vector2.from_angle(-PI / 2 - TAU * fim * (1.0 - i / 32.0)) * (r - 5))
		if fim > 0.005:
			draw_colored_polygon(fatia, Color(0.1, 0.07, 0.06, 0.66))
		var n := "%d" % ceili(recarga)
		var tam := int(size.x * 0.34)
		var p := Vector2(c.x - r, c.y + tam * 0.6)
		draw_string_outline(fonte, p, n, HORIZONTAL_ALIGNMENT_CENTER, size.x, tam, 8, Kit.TINTA)
		draw_string(fonte, p, n, HORIZONTAL_ALIGNMENT_CENTER, size.x, tam, Color.WHITE)
		_escreve(fonte, texto, Vector2(c.x, c.y - r * 0.45), 14)
	else:
		_escreve(fonte, texto, c, maxi(15, int(size.x * 0.17)))


## Texto centrado no ponto, quebrando em linhas se for preciso.
func _escreve(fonte: Font, frase: String, centro: Vector2, corpo: int) -> void:
	var largura := size.x - 12
	var quebra := TextServer.BREAK_WORD_BOUND
	var bloco := fonte.get_multiline_string_size(frase, HORIZONTAL_ALIGNMENT_CENTER, largura, corpo, -1, quebra)
	var pos := Vector2(centro.x - largura * 0.5, centro.y - bloco.y * 0.5 + fonte.get_ascent(corpo))
	draw_multiline_string_outline(fonte, pos, frase, HORIZONTAL_ALIGNMENT_CENTER, largura, corpo, -1, 6, Kit.TINTA, quebra)
	draw_multiline_string(fonte, pos, frase, HORIZONTAL_ALIGNMENT_CENTER, largura, corpo, -1, Color.WHITE, quebra)
