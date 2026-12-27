extends RefCounted
## Ícones brancos dos menus, traço único. Complementa ui/hud/icone.gd (que é do HUD).

enum Tipo { NENHUM, JOGAR, WIFI, ENGRENAGEM, SAIR, REINICIAR, MAPA, VOLTAR, CHECK }


## Desenha num quadrado de lado s a partir de o, com uma sombra curta.
static func pinta(no: CanvasItem, t: Tipo, o: Vector2, s: float, cor := Color.WHITE) -> void:
	_glifo(no, t, o + Vector2(0, s * 0.06), s, Color(0.2, 0.08, 0.02, 0.35 * cor.a))
	_glifo(no, t, o, s, cor)


static func _glifo(no: CanvasItem, t: Tipo, o: Vector2, s: float, cor: Color) -> void:
	var p := func(x: float, y: float) -> Vector2: return o + Vector2(x, y) * s
	var traco := func(pontos: Array) -> void:
		var linha := PackedVector2Array()
		for q: Vector2 in pontos:
			linha.append(o + q * s)
		no.draw_polyline(linha, cor, s * 0.11, true)
		for ponta: Vector2 in [linha[0], linha[-1]]:
			no.draw_circle(ponta, s * 0.055, cor, true, -1.0, true)
	var arco := func(centro: Vector2, raio: float, de: float, ate: float) -> void:
		var pontos: Array = []
		for i in 25:
			pontos.append(centro + Vector2.from_angle(lerpf(de, ate, i / 24.0)) * raio)
		traco.call(pontos)

	match t:
		Tipo.JOGAR:
			no.draw_colored_polygon(PackedVector2Array([p.call(0.24, 0.12), p.call(0.88, 0.5), p.call(0.24, 0.88)]), cor)
			traco.call([Vector2(0.24, 0.12), Vector2(0.88, 0.5), Vector2(0.24, 0.88), Vector2(0.24, 0.12)])
		Tipo.WIFI:
			for raio: float in [0.28, 0.52, 0.76]:
				arco.call(Vector2(0.5, 0.86), raio, -PI * 0.76, -PI * 0.24)
			no.draw_circle(p.call(0.5, 0.84), s * 0.085, cor, true, -1.0, true)
		Tipo.ENGRENAGEM:
			arco.call(Vector2(0.5, 0.5), 0.27, 0.0, TAU)
			for i in 8:
				var dir := Vector2.from_angle(TAU * i / 8.0)
				no.draw_line(p.call(0.5 + dir.x * 0.28, 0.5 + dir.y * 0.28), p.call(0.5 + dir.x * 0.46, 0.5 + dir.y * 0.46), cor, s * 0.14, true)
		Tipo.SAIR:
			traco.call([Vector2(0.46, 0.1), Vector2(0.12, 0.1), Vector2(0.12, 0.9), Vector2(0.46, 0.9)])
			traco.call([Vector2(0.4, 0.5), Vector2(0.9, 0.5)])
			traco.call([Vector2(0.69, 0.29), Vector2(0.9, 0.5), Vector2(0.69, 0.71)])
		Tipo.REINICIAR:
			arco.call(Vector2(0.5, 0.54), 0.36, -PI * 0.08, PI * 1.5)
			no.draw_colored_polygon(PackedVector2Array([p.call(0.46, -0.02), p.call(0.8, 0.18), p.call(0.46, 0.38)]), cor)
		Tipo.MAPA:
			traco.call([Vector2(0.08, 0.22), Vector2(0.36, 0.1), Vector2(0.64, 0.22), Vector2(0.92, 0.1), Vector2(0.92, 0.78),
				Vector2(0.64, 0.9), Vector2(0.36, 0.78), Vector2(0.08, 0.9), Vector2(0.08, 0.22)])
			traco.call([Vector2(0.36, 0.1), Vector2(0.36, 0.78)])
			traco.call([Vector2(0.64, 0.22), Vector2(0.64, 0.9)])
		Tipo.VOLTAR:
			traco.call([Vector2(0.62, 0.16), Vector2(0.28, 0.5), Vector2(0.62, 0.84)])
		Tipo.CHECK:
			traco.call([Vector2(0.14, 0.54), Vector2(0.4, 0.78), Vector2(0.86, 0.24)])
