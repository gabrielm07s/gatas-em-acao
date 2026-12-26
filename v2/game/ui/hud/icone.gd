extends Control
## Ícones vetoriais. O estado muda a forma, não só a cor.
# shortcut: o peixinho do Petisco repete o de ui/world_map/icone.gd (outra branch); unificar depois do merge das duas.

const Kit := preload("res://ui/hud/ui_kit.gd")

enum Tipo { PETISCO, BARATA, RELOGIO, ESCUDO, ESCUDO_ABERTO, COROA, CORACAO, PATA, CORRIDA, PULO, GARRAS, PATA_BRILHO, MIADO, TROCA }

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
	pinta(self, tipo, (size - Vector2(s, s)) * 0.5, s, cheio)


## Desenha o ícone em qualquer nó, num quadrado de lado s a partir de o.
## Com mono (botões): uma cor só com sombra, sem contorno.
static func pinta(no: CanvasItem, t: Tipo, o: Vector2, s: float, esta_cheio := false, mono := Color.TRANSPARENT, sombra := Color.TRANSPARENT) -> void:
	if mono.a > 0.0:
		_glifo(no, t, o + Vector2(0, s * 0.045), s, sombra, 0.0)
		_glifo(no, t, o, s, mono, 0.0)
		return
	var p := func(x: float, y: float) -> Vector2: return o + Vector2(x, y) * s
	match t:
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
			if esta_cheio:
				no.draw_colored_polygon(corpo, Color("ffc53d"))
				no.draw_polyline(fechado, Color("8a4b10"), s * 0.07, true)
				no.draw_circle(p.call(0.23, 0.43), s * 0.055, Color("5b2f08"))
				var brilho := PackedVector2Array()
				for i in 8:
					var r := 0.17 if i % 2 == 0 else 0.05
					brilho.append(p.call(0.52, 0.34) + Vector2.from_angle(TAU * i / 8.0 - PI / 2) * r * s)
				no.draw_colored_polygon(brilho, Color.WHITE)
			else:  # mesma silhueta, fosca e sem brilho
				no.draw_colored_polygon(corpo, Color(0.62, 0.55, 0.47, 0.55))
				no.draw_polyline(fechado, Color(0.52, 0.45, 0.38, 0.9), s * 0.07, true)
				no.draw_circle(p.call(0.23, 0.43), s * 0.055, Color(0.45, 0.38, 0.32, 0.8))
		Tipo.BARATA:
			var tinta := Color("5b2f08")
			for lado: float in [-1.0, 1.0]:
				no.draw_polyline(PackedVector2Array([p.call(0.5 + 0.08 * lado, 0.26), p.call(0.5 + 0.2 * lado, 0.08), p.call(0.5 + 0.4 * lado, 0.03)]), tinta, s * 0.05, true)
				for y: float in [0.45, 0.62, 0.78]:
					no.draw_polyline(PackedVector2Array([p.call(0.5 + 0.2 * lado, y), p.call(0.5 + 0.42 * lado, y + 0.07)]), tinta, s * 0.07, true)
			no.draw_set_transform(p.call(0.5, 0.62), 0.0, Vector2(0.72, 1.0))
			no.draw_circle(Vector2.ZERO, s * 0.33, tinta, true, -1.0, true)
			no.draw_set_transform(Vector2.ZERO)
			no.draw_circle(p.call(0.5, 0.27), s * 0.13, tinta, true, -1.0, true)
			no.draw_line(p.call(0.5, 0.45), p.call(0.5, 0.92), Color("c98a4b"), s * 0.04)
		Tipo.RELOGIO:
			no.draw_circle(p.call(0.5, 0.55), s * 0.4, Kit.CREME, true, -1.0, true)
			no.draw_arc(p.call(0.5, 0.55), s * 0.4, 0, TAU, 32, Kit.TINTA, s * 0.09, true)
			no.draw_line(p.call(0.5, 0.55), p.call(0.5, 0.3), Kit.TINTA, s * 0.08)
			no.draw_line(p.call(0.5, 0.55), p.call(0.68, 0.62), Kit.TINTA, s * 0.08)
			no.draw_line(p.call(0.4, 0.06), p.call(0.6, 0.06), Kit.TINTA, s * 0.1)
		Tipo.ESCUDO, Tipo.ESCUDO_ABERTO:
			var fechado := t == Tipo.ESCUDO
			var borda := PackedVector2Array([p.call(0.5, 0.04), p.call(0.92, 0.2), p.call(0.84, 0.68), p.call(0.5, 0.96), p.call(0.16, 0.68), p.call(0.08, 0.2)])
			no.draw_colored_polygon(borda, Color("c9d2e0") if fechado else Color("ffc53d"))
			borda.append(borda[0])
			no.draw_polyline(borda, Kit.OURO_ESCURO, s * 0.11, true)
			no.draw_polyline(borda, Kit.OURO_CLARO, s * 0.045, true)
			if fechado:  # placa da carapaça
				no.draw_arc(p.call(0.5, 0.34), s * 0.24, 0.35, PI - 0.35, 12, Color("8a95ab"), s * 0.06, true)
				no.draw_arc(p.call(0.5, 0.52), s * 0.2, 0.35, PI - 0.35, 12, Color("8a95ab"), s * 0.06, true)
			else:  # rachadura: aberta para ataque
				no.draw_polyline(PackedVector2Array([p.call(0.56, 0.08), p.call(0.4, 0.36), p.call(0.62, 0.52), p.call(0.44, 0.9)]), Kit.BRASA, s * 0.1, true)
		Tipo.COROA:
			var c := PackedVector2Array([p.call(0.08, 0.82), p.call(0.06, 0.24), p.call(0.3, 0.5), p.call(0.5, 0.12),
				p.call(0.7, 0.5), p.call(0.94, 0.24), p.call(0.92, 0.82)])
			no.draw_colored_polygon(c, Color("ffc53d"))
			c.append(c[0])
			no.draw_polyline(c, Kit.OURO_ESCURO, s * 0.07, true)
			for ponta: Vector2 in [p.call(0.06, 0.22), p.call(0.5, 0.1), p.call(0.94, 0.22)]:
				no.draw_circle(ponta, s * 0.07, Kit.OURO_CLARO, true, -1.0, true)
			no.draw_circle(p.call(0.5, 0.64), s * 0.085, Color("c4305f"), true, -1.0, true)
		_:
			_glifo(no, t, o, s, Kit.TINTA, s * 0.055)  # contorno
			var cor := Color.WHITE
			if t == Tipo.CORACAO:
				cor = Color("ef4d55")
			elif t == Tipo.PATA or t == Tipo.CORRIDA:
				cor = Kit.OURO_CLARO
			_glifo(no, t, o, s, cor, 0.0)


## Silhuetas de uma cor só; com folga > 0 viram o contorno.
static func _glifo(no: CanvasItem, t: Tipo, o: Vector2, s: float, cor: Color, folga: float) -> void:
	var p := func(x: float, y: float) -> Vector2: return o + Vector2(x, y) * s
	var bola := func(x: float, y: float, r: float) -> void:
		no.draw_circle(p.call(x, y), r * s + folga, cor, true, -1.0, true)
	var traco := func(pontos: Array, grossura: float) -> void:
		var linha := PackedVector2Array()
		for q: Vector2 in pontos:
			linha.append(o + q * s)
		no.draw_polyline(linha, cor, grossura * s + folga * 2.0, true)
		for ponta: Vector2 in [linha[0], linha[-1]]:
			no.draw_circle(ponta, grossura * s * 0.5 + folga, cor, true, -1.0, true)
	var forma := func(pontos: Array) -> void:
		var poli := PackedVector2Array()
		for q: Vector2 in pontos:
			poli.append(o + q * s)
		no.draw_colored_polygon(poli, cor)
		poli.append(poli[0])
		no.draw_polyline(poli, cor, maxf(folga * 2.0, 1.2), true)
	var pata := func(cx: float, cy: float, e: float) -> void:
		forma.call(_suave([Vector2(cx, cy - 0.04 * e), Vector2(cx + 0.17 * e, cy + 0.04 * e), Vector2(cx + 0.27 * e, cy + 0.23 * e),
			Vector2(cx + 0.15 * e, cy + 0.33 * e), Vector2(cx, cy + 0.28 * e), Vector2(cx - 0.15 * e, cy + 0.33 * e),
			Vector2(cx - 0.27 * e, cy + 0.23 * e), Vector2(cx - 0.17 * e, cy + 0.04 * e)], []))
		for d: Array in [[-0.31, -0.06], [-0.12, -0.24], [0.12, -0.24], [0.31, -0.06]]:
			bola.call(cx + d[0] * e, cy + d[1] * e, 0.095 * e)

	match t:
		Tipo.CORACAO:
			var pontos: Array = []
			for i in 32:
				var a := TAU * i / 32.0
				var x := pow(sin(a), 3.0)
				var y := -(13.0 * cos(a) - 5.0 * cos(2.0 * a) - 2.0 * cos(3.0 * a) - cos(4.0 * a)) / 16.0
				pontos.append(Vector2(0.5 + x * 0.44, 0.47 + y * 0.42))
			forma.call(pontos)
		Tipo.PATA:
			pata.call(0.5, 0.52, 1.15)
		Tipo.CORRIDA:
			pata.call(0.66, 0.5, 0.82)
			for linha: Array in [[0.04, 0.26, 0.3], [0.02, 0.52, 0.26], [0.1, 0.78, 0.36]]:
				traco.call([Vector2(linha[0], linha[1]), Vector2(linha[2], linha[1])], 0.085)
		Tipo.PULO:  # silhueta de gato no salto, subindo para a direita
			forma.call(_suave([Vector2(0.07, 0.31), Vector2(0.14, 0.28), Vector2(0.18, 0.42), Vector2(0.27, 0.49), Vector2(0.42, 0.38),
				Vector2(0.58, 0.31), Vector2(0.62, 0.09), Vector2(0.73, 0.2), Vector2(0.87, 0.09), Vector2(0.88, 0.31), Vector2(0.81, 0.43),
				Vector2(0.95, 0.47), Vector2(0.94, 0.56), Vector2(0.82, 0.57), Vector2(0.66, 0.54), Vector2(0.5, 0.62), Vector2(0.43, 0.77),
				Vector2(0.3, 0.91), Vector2(0.21, 0.87), Vector2(0.28, 0.73), Vector2(0.23, 0.62), Vector2(0.11, 0.52), Vector2(0.05, 0.4)],
				[6, 7, 8]))
		Tipo.GARRAS:
			for i in 3:
				var dx := (i - 1) * 0.26
				var meio: Array = []
				var volta: Array = []
				for k in 1 + 10:
					var u := k / 10.0
					var centro := Vector2(0.66 + dx - 0.32 * u + 0.12 * sin(PI * u), 0.12 + 0.76 * u)
					var meia := 0.062 * sin(PI * u)
					if k > 0 and k < 10:
						volta.append(centro - Vector2(meia, meia * 0.35))
					meio.append(centro + Vector2(meia, meia * 0.35))
				volta.reverse()
				forma.call(meio + volta)
		Tipo.PATA_BRILHO:
			pata.call(0.43, 0.6, 0.98)
			for estrela: Array in [[0.82, 0.2, 0.17], [0.9, 0.55, 0.085]]:
				var pontas: Array = []
				for i in 8:
					var r: float = estrela[2] * (1.0 if i % 2 == 0 else 0.24)
					pontas.append(Vector2(estrela[0], estrela[1]) + Vector2.from_angle(TAU * i / 8.0 - PI / 2) * r)
				forma.call(pontas)
		Tipo.MIADO:  # ondas sonoras saindo de um ponto com orelhinhas
			bola.call(0.24, 0.57, 0.165)
			forma.call([Vector2(0.078, 0.54), Vector2(0.085, 0.29), Vector2(0.23, 0.42)])
			forma.call([Vector2(0.25, 0.42), Vector2(0.395, 0.29), Vector2(0.402, 0.54)])
			for raio: float in [0.31, 0.46, 0.61]:
				var arco: Array = []
				for i in 11:
					arco.append(Vector2(0.24, 0.57) + Vector2.from_angle(-0.6 + 1.2 * i / 10.0) * raio)
				traco.call(arco, 0.062)
		Tipo.TROCA:
			for giro: float in [0.0, PI]:
				var arco: Array = []
				for i in 17:
					arco.append(Vector2(0.5, 0.5) + Vector2.from_angle(giro + PI * 1.1 + 2.25 * i / 16.0) * 0.32)
				traco.call(arco, 0.075)
				var fim: float = giro + PI * 1.1 + 2.25
				var base := Vector2(0.5, 0.5) + Vector2.from_angle(fim) * 0.32
				var fora := Vector2.from_angle(fim) * 0.12
				var frente := Vector2.from_angle(fim + PI / 2) * 0.17
				forma.call([base + fora, base + frente, base - fora])


## Curva suave pelos pontos; os índices em quinas ficam pontudos.
static func _suave(pontos: Array, quinas: Array) -> Array:
	var saida: Array = []
	var n := pontos.size()
	for i in n:
		var b: Vector2 = pontos[i]
		var c: Vector2 = pontos[(i + 1) % n]
		var a: Vector2 = b if i in quinas else pontos[(i - 1 + n) % n]
		var d: Vector2 = c if (i + 1) % n in quinas else pontos[(i + 2) % n]
		for k in 5:
			saida.append(b.cubic_interpolate(c, a, d, k / 5.0))
	return saida
