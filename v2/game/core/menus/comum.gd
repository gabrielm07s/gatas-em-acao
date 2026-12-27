extends RefCounted
## Peças repetidas entre os menus: fundo, palco central, texto em retângulo e fita de título.

const Kit := preload("res://ui/hud/ui_kit.gd")


## Fundo quente opaco, do mel no centro à madeira nas bordas.
static func fundo(pai: Control) -> void:
	var degrade := Gradient.new()
	degrade.offsets = PackedFloat32Array([0.0, 0.6, 1.0])
	degrade.colors = PackedColorArray([Color("c98a4a"), Color("7d4a2a"), Color("3d2216")])
	var textura := GradientTexture2D.new()
	textura.gradient = degrade
	textura.fill = GradientTexture2D.FILL_RADIAL
	textura.fill_from = Vector2(0.5, 0.45)
	textura.fill_to = Vector2(1.05, 0.95)
	var quadro := TextureRect.new()
	quadro.texture = textura
	quadro.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	quadro.mouse_filter = Control.MOUSE_FILTER_IGNORE
	quadro.set_anchors_preset(Control.PRESET_FULL_RECT)
	pai.add_child(quadro)


## Área de tamanho fixo, sempre no centro: cabe em 1280x720 e sobra margem em 20:9.
static func palco(pai: Control, tamanho: Vector2) -> Control:
	var p := Control.new()
	p.size = tamanho
	p.mouse_filter = Control.MOUSE_FILTER_IGNORE
	pai.add_child(p)
	var centra := func() -> void: p.position = ((pai.size - tamanho) * 0.5).floor()
	pai.resized.connect(centra)
	centra.call()
	return p


static func poe(pai: Control, no: Control, area: Rect2) -> Control:
	no.position = area.position
	no.size = area.size
	pai.add_child(no)
	return no


static func texto(pai: Control, l: Label, area: Rect2, quebra := false) -> Label:
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	l.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	if quebra:
		l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	poe(pai, l, area)
	return l


## Fita roxa com o título dourado.
static func fita(pai: Control, titulo: String, area: Rect2, corpo := 44) -> Label:
	var peca := Panel.new()
	peca.mouse_filter = Control.MOUSE_FILTER_IGNORE
	peca.add_theme_stylebox_override("panel", Kit.caixa(Kit.ROXO_REAL, Kit.OURO, 5, 22, 0))
	poe(pai, peca, area)
	return texto(peca, Kit.rotulo_solto(titulo, corpo, Kit.OURO_CLARO), Rect2(0, 0, area.size.x, area.size.y - 6))
