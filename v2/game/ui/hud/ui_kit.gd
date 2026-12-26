extends RefCounted
## Visual e leitura de dados compartilhados pela UI (estilo pecinha de montar).

const CREME := Color("fff6e6")
const TINTA := Color("3b2a22")
const SUAVE := Color("7a6357")
const OURO := Color("e8a21c")
const BRASA := Color("b4232f")
const COR := {"ziluzinha": Color("7a55b5"), "bilili": Color("e0507f"), "dona_baratona": Color("8a1f6b")}

static var _cache: Dictionary = {}
static var _negrito: FontVariation
static var _retratos: Dictionary = {}


## Lê um JSON da spec: a cópia em res://data (exportado) ou specs/data do repositório (editor e testes).
static func spec(arquivo: String) -> Dictionary:
	if not _cache.has(arquivo):
		var caminho := "res://data/" + arquivo
		if not FileAccess.file_exists(caminho):
			caminho = ProjectSettings.globalize_path("res://").path_join("../../specs/data").path_join(arquivo).simplify_path()
		var dado: Variant = JSON.parse_string(FileAccess.get_file_as_string(caminho))
		if not dado is Dictionary:
			push_error("UI: não foi possível ler " + caminho)
			return {}
		_cache[arquivo] = dado
	return _cache[arquivo]


static func por_id(lista: Array, id: String) -> Dictionary:
	for item: Dictionary in lista:
		if item.id == id:
			return item
	push_error("UI: id desconhecido " + id)
	return {}


static func gata(id: String) -> Dictionary:
	return por_id(spec("characters.json").characters, id)


static func retrato(id: String, emocao: String) -> Texture2D:
	var chave := id + "_" + emocao
	if not _retratos.has(chave):  # quem desenha por draw_* não segura a textura: sem cache ela sai branca
		_retratos[chave] = load("res://portraits/retrato_%s.webp" % chave)
	return _retratos[chave]


static func negrito() -> FontVariation:
	if _negrito == null:
		_negrito = FontVariation.new()
		_negrito.base_font = ThemeDB.fallback_font
		_negrito.variation_embolden = 0.9
	return _negrito


static func caixa(fundo: Color, borda := TINTA, largura := 4, raio := 18, margem := 10.0) -> StyleBoxFlat:
	var s := StyleBoxFlat.new()
	s.bg_color = fundo
	s.border_color = borda
	s.set_border_width_all(largura)
	s.border_width_bottom = largura + 4  # o "degrau" que dá volume de peça
	s.set_corner_radius_all(raio)
	s.set_content_margin_all(margem)
	s.content_margin_bottom = margem + 4
	s.shadow_color = Color(0, 0, 0, 0.28)
	s.shadow_size = 6
	s.shadow_offset = Vector2(0, 4)
	return s


static func rotulo(texto: String, tamanho: int, cor := TINTA, forte := false) -> Label:
	var l := Label.new()
	l.text = texto
	l.add_theme_font_size_override("font_size", tamanho)
	l.add_theme_color_override("font_color", cor)
	if forte:
		l.add_theme_font_override("font", negrito())
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return l


## Rótulo claro com contorno escuro, para texto solto sobre o cenário.
static func rotulo_solto(texto: String, tamanho: int, cor := CREME) -> Label:
	var l := rotulo(texto, tamanho, cor, true)
	l.add_theme_color_override("font_outline_color", TINTA)
	l.add_theme_constant_override("outline_size", maxi(6, int(tamanho * 0.25)))
	return l


static func tempo(segundos: float) -> String:
	var s := int(segundos)
	return "%d:%02d" % [floori(s / 60.0), s % 60]


## Retrato recortado em círculo com aro da cor da personagem.
static func desenha_retrato(no: CanvasItem, textura: Texture2D, centro: Vector2, raio: float, cor: Color) -> void:
	no.draw_circle(centro + Vector2(0, 3), raio + 5, Color(0, 0, 0, 0.28), true, -1.0, true)
	no.draw_circle(centro, raio + 5, TINTA, true, -1.0, true)
	no.draw_circle(centro, raio + 2, cor, true, -1.0, true)
	if textura == null:
		return
	var pontos := PackedVector2Array()
	var uvs := PackedVector2Array()
	for i in 48:
		var d := Vector2.from_angle(TAU * i / 48.0)
		pontos.append(centro + d * raio)
		uvs.append(Vector2(0.5, 0.5) + d * 0.5)
	no.draw_colored_polygon(pontos, Color.WHITE, uvs, textura)


## Barra de valor arredondada, sem o texto de porcentagem.
static func barra(cor: Color, raio := 8) -> ProgressBar:
	var b := ProgressBar.new()
	b.show_percentage = false
	b.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var fundo := StyleBoxFlat.new()
	fundo.bg_color = TINTA
	fundo.set_corner_radius_all(raio)
	var frente := StyleBoxFlat.new()
	frente.bg_color = cor
	frente.set_corner_radius_all(raio)
	frente.set_border_width_all(3)
	frente.border_color = TINTA
	b.add_theme_stylebox_override("background", fundo)
	b.add_theme_stylebox_override("fill", frente)
	return b


## Margens do entalhe/cantos do celular, em pixels lógicos: x = esquerda, y = direita.
static func margens_seguras(largura_logica: float) -> Vector2:
	if not OS.has_feature("mobile"):
		return Vector2.ZERO
	var area := DisplayServer.get_display_safe_area()
	var janela := DisplayServer.window_get_size()
	if janela.x <= 0 or area.size.x <= 0:
		return Vector2.ZERO
	var escala := largura_logica / janela.x
	return Vector2(maxf(0.0, area.position.x), maxf(0.0, janela.x - area.end.x)) * escala
