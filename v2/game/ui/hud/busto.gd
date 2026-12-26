extends Control
## Busto 3D num medalhão: o corpo é recortado pelo aro e a cabeça salta por cima.
## O tamanho do nó é o do medalhão; o desenho passa da borda de propósito.

const Kit := preload("res://ui/hud/ui_kit.gd")

## ponto da cabeça no retrato (0 a 1), ampliação em raios, quanto sobe e expressão de repouso
const ENQUADRE := {
	"ziluzinha": [Vector2(0.48, 0.40), 3.6, 0.22, "neutra"],
	"bilili": [Vector2(0.49, 0.39), 3.6, 0.22, "neutra"],
	"dona_baratona": [Vector2(0.44, 0.55), 2.7, 0.16, "brava"],
}

var id := "ziluzinha"
var emocao := "neutra"
var orelhas := false  # orelhinhas de gato no aro da gata ativa
var textura: Texture2D


func _init(diametro := 100.0, personagem := "ziluzinha", com_orelhas := false) -> void:
	size = Vector2(diametro, diametro)
	orelhas = com_orelhas
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	mostra(personagem)


func mostra(personagem: String, expressao := "") -> void:
	id = personagem
	emocao = expressao if expressao != "" else ENQUADRE[id][3]
	textura = Kit.retrato(id, emocao)
	queue_redraw()


func _draw() -> void:
	var r := size.x * 0.5
	var c := size * 0.5
	var cor: Color = Kit.COR[id]
	if orelhas:
		for lado: float in [-1.0, 1.0]:
			# pontudas e abertas para fora, para não sumirem atrás da cabeça
			var orelha := PackedVector2Array()
			for q: Vector2 in [Vector2(0.9, -0.36), Vector2(1.08, -0.68), Vector2(1.2, -1.14), Vector2(0.8, -1.04), Vector2(0.46, -0.84)]:
				orelha.append(c + Vector2(q.x * lado, q.y) * r)
			draw_colored_polygon(orelha, Kit.OURO)
			var miolo := PackedVector2Array()
			var meio := c + Vector2(0.86 * lado, -0.8) * r
			for p in orelha:
				miolo.append(p.lerp(meio, 0.42))
			draw_colored_polygon(miolo, cor.lightened(0.35))
			orelha.append(orelha[0])
			draw_polyline(orelha, Kit.OURO_ESCURO, 2.5, true)
	draw_circle(c + Vector2(0, 4), r + 2, Color(0.2, 0.08, 0.02, 0.35), true, -1.0, true)
	draw_circle(c, r + 2, Kit.OURO_ESCURO, true, -1.0, true)
	draw_circle(c, r, Kit.OURO, true, -1.0, true)
	draw_circle(c, r - r * 0.1, cor, true, -1.0, true)
	draw_circle(c - Vector2(0, r * 0.2), r * 0.6, cor.lightened(0.18), true, -1.0, true)

	var quadro: Array = ENQUADRE[id]
	var lado_tex: float = r * quadro[1]
	var area := Rect2(c - quadro[0] * lado_tex - Vector2(0, r * quadro[2]), Vector2.ONE * lado_tex)
	var dentro := r * 0.92
	var forma := PackedVector2Array()
	for i in 25:  # meia-lua de baixo
		forma.append(c + Vector2.from_angle(PI * i / 24.0) * dentro)
	forma.append(c + Vector2(-dentro * 1.22, -r * 0.45))  # por cima a cabeça escapa do aro
	forma.append(c + Vector2(-dentro * 1.22, -r * 2.0))
	forma.append(c + Vector2(dentro * 1.22, -r * 2.0))
	forma.append(c + Vector2(dentro * 1.22, -r * 0.45))
	var moldura_tex := PackedVector2Array([area.position, Vector2(area.end.x, area.position.y), area.end, Vector2(area.position.x, area.end.y)])
	for parte: PackedVector2Array in Geometry2D.intersect_polygons(forma, moldura_tex):
		var uvs := PackedVector2Array()
		for p in parte:
			uvs.append((p - area.position) / area.size)
		draw_colored_polygon(parte, Color.WHITE, uvs, textura)
