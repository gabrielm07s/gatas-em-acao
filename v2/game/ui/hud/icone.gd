extends Control
## Ícones vetoriais. O estado muda a forma, não só a cor.
# shortcut: o peixinho do Petisco repete o de ui/world_map/icone.gd (outra branch); unificar depois do merge das duas.

const Kit := preload("res://ui/hud/ui_kit.gd")

enum Tipo { PETISCO, BARATA, RELOGIO, ESCUDO, ESCUDO_ABERTO, COROA }

var tipo := Tipo.PETISCO
var cheio := false:
	set(v):
		cheio = v
		queue_redraw()


func _init(t := Tipo.PETISCO, lado := 34.0) -> void:
	tipo = t
	custom_minimum_size = Vector2(lado, lado)
	size = custom_minimum_size
	mouse_filter = Control.MOUSE_FILTER_IGNORE


func troca(t: Tipo) -> void:
	tipo = t
	queue_redraw()


func _draw() -> void:
	var s := minf(size.x, size.y)
	var o := (size - Vector2(s, s)) * 0.5
	var p := func(x: float, y: float) -> Vector2: return o + Vector2(x, y) * s
	match tipo:
		Tipo.PETISCO:
			var corpo := PackedVector2Array()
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
					draw_dashed_line(fechado[i], fechado[i + 1], Color("8d7b6c"), s * 0.035, s * 0.09)
		Tipo.BARATA:
			var tinta := Color("5b2f08")
			for lado: float in [-1.0, 1.0]:
				draw_polyline(PackedVector2Array([p.call(0.5 + 0.08 * lado, 0.26), p.call(0.5 + 0.2 * lado, 0.08), p.call(0.5 + 0.4 * lado, 0.03)]), tinta, s * 0.05, true)
				for y: float in [0.45, 0.62, 0.78]:
					draw_polyline(PackedVector2Array([p.call(0.5 + 0.2 * lado, y), p.call(0.5 + 0.42 * lado, y + 0.07)]), tinta, s * 0.07, true)
			draw_set_transform(p.call(0.5, 0.62), 0.0, Vector2(0.72, 1.0))
			draw_circle(Vector2.ZERO, s * 0.33, tinta, true, -1.0, true)
			draw_set_transform(Vector2.ZERO)
			draw_circle(p.call(0.5, 0.27), s * 0.13, tinta, true, -1.0, true)
			draw_line(p.call(0.5, 0.45), p.call(0.5, 0.92), Color("c98a4b"), s * 0.04)
		Tipo.RELOGIO:
			draw_circle(p.call(0.5, 0.55), s * 0.4, Kit.CREME, true, -1.0, true)
			draw_arc(p.call(0.5, 0.55), s * 0.4, 0, TAU, 32, Kit.TINTA, s * 0.09, true)
			draw_line(p.call(0.5, 0.55), p.call(0.5, 0.3), Kit.TINTA, s * 0.08)
			draw_line(p.call(0.5, 0.55), p.call(0.68, 0.62), Kit.TINTA, s * 0.08)
			draw_line(p.call(0.4, 0.06), p.call(0.6, 0.06), Kit.TINTA, s * 0.1)
		Tipo.ESCUDO, Tipo.ESCUDO_ABERTO:
			var fechado := tipo == Tipo.ESCUDO
			var borda := PackedVector2Array([p.call(0.5, 0.04), p.call(0.92, 0.2), p.call(0.84, 0.68), p.call(0.5, 0.96), p.call(0.16, 0.68), p.call(0.08, 0.2)])
			draw_colored_polygon(borda, Color("c9d2e0") if fechado else Color("ffc53d"))
			borda.append(borda[0])
			draw_polyline(borda, Kit.TINTA, s * 0.08, true)
			if not fechado:  # rachadura: aberta para ataque
				draw_polyline(PackedVector2Array([p.call(0.56, 0.06), p.call(0.4, 0.36), p.call(0.62, 0.52), p.call(0.44, 0.92)]), Kit.BRASA, s * 0.1, true)
		Tipo.COROA:
			var c := PackedVector2Array([p.call(0.08, 0.8), p.call(0.08, 0.24), p.call(0.3, 0.5), p.call(0.5, 0.16),
				p.call(0.7, 0.5), p.call(0.92, 0.24), p.call(0.92, 0.8)])
			draw_colored_polygon(c, Color("ffc53d"))
			c.append(c[0])
			draw_polyline(c, Color("8a1f2b"), s * 0.07, true)
