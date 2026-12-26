extends Control
## Ícones do mapa desenhados em vetor. O estado muda a forma, não só a cor:
## petisco conquistado é um peixinho cheio e brilhando; o vazio é só o contorno tracejado.

enum Tipo { PETISCO, CADEADO, COROA }

var tipo := Tipo.PETISCO
var cheio := false:
	set(v):
		cheio = v
		queue_redraw()


func _init(t := Tipo.PETISCO, lado := 34.0) -> void:
	tipo = t
	custom_minimum_size = Vector2(lado, lado)
	mouse_filter = Control.MOUSE_FILTER_IGNORE


func _draw() -> void:
	var s := minf(size.x, size.y)
	var o := (size - Vector2(s, s)) * 0.5
	var p := func(x: float, y: float) -> Vector2: return o + Vector2(x, y) * s
	match tipo:
		Tipo.PETISCO:
			var corpo := PackedVector2Array()
			# peixinho: corpo oval com o rabo à direita
			for i in range(3, 30):
				var a := TAU * i / 32.0
				corpo.append(p.call(0.40 + cos(a) * 0.36, 0.5 + sin(a) * 0.29))
			corpo.append(p.call(0.97, 0.18))
			corpo.append(p.call(0.88, 0.5))
			corpo.append(p.call(0.97, 0.82))
			var fechado := corpo.duplicate()
			fechado.append(corpo[0])
			if cheio:
				draw_colored_polygon(corpo, Color("ffc53d"))
				draw_polyline(fechado, Color("8a4b10"), s * 0.07, true)
				draw_circle(p.call(0.23, 0.43), s * 0.055, Color("5b2f08"))
				var brilho := PackedVector2Array()
				for i in 8:
					var r := 0.17 if i % 2 == 0 else 0.05
					brilho.append(p.call(0.52, 0.34) + Vector2.from_angle(TAU * i / 8.0 - PI / 2) * r * s)
				draw_colored_polygon(brilho, Color.WHITE)
			else:
				draw_colored_polygon(corpo, Color(0.35, 0.27, 0.22, 0.12))
				for i in fechado.size() - 1:
					draw_dashed_line(fechado[i], fechado[i + 1], Color("8d7b6c"), s * 0.055, s * 0.09)
		Tipo.CADEADO:
			draw_arc(p.call(0.5, 0.42), s * 0.21, PI, TAU, 16, Color("6d6470"), s * 0.11, true)
			draw_rect(Rect2(p.call(0.2, 0.42), Vector2(0.6, 0.46) * s), Color("6d6470"))
			draw_circle(p.call(0.5, 0.60), s * 0.07, Color("f3eadc"))
			draw_rect(Rect2(p.call(0.47, 0.62), Vector2(0.06, 0.14) * s), Color("f3eadc"))
		Tipo.COROA:
			var c := PackedVector2Array([p.call(0.08, 0.8), p.call(0.08, 0.24), p.call(0.3, 0.5), p.call(0.5, 0.16),
				p.call(0.7, 0.5), p.call(0.92, 0.24), p.call(0.92, 0.8)])
			draw_colored_polygon(c, Color("ffc53d"))
			c.append(c[0])
			draw_polyline(c, Color("8a1f2b"), s * 0.07, true)
