extends Node
# Fotografa a cena com as câmeras de res://fotos.json e mede o custo de cada vista.
func _ready():
	var d = JSON.parse_string(FileAccess.get_file_as_string("res://fotos.json"))
	var raiz: Node = load(d.cena).instantiate()
	add_child(raiz)
	for c in raiz.find_children("*", "Camera3D", true, false): c.current = false
	if raiz.has_method("parado"): raiz.parado()
	var cam := Camera3D.new()
	cam.near = .03
	cam.far = 60
	add_child(cam)
	cam.make_current()
	var legenda := Label.new()
	legenda.position = Vector2(24, 660)
	legenda.add_theme_font_size_override("font_size", 30)
	legenda.add_theme_color_override("font_outline_color", Color(.12, .08, .05, .9))
	legenda.add_theme_constant_override("outline_size", 10)
	add_child(legenda)
	for i in 60: await get_tree().process_frame  # cada sonda de reflexo desenha uma face por quadro
	for f in d.fotos:
		cam.fov = f[7]
		legenda.text = f[8]
		cam.look_at_from_position(Vector3(f[1], f[2], f[3]), Vector3(f[4], f[5], f[6]))
		if raiz.has_method("na_foto"): raiz.na_foto(f[0])
		for i in 4: await get_tree().process_frame
		await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_png("res://fotos/%s.png" % f[0])
		var rs := RenderingServer
		var vp := get_viewport()
		print("FOTO %s: visível %d triângulos em %d chamadas, sombra %d em %d, textura %.0f MB" % [f[0],
			vp.get_render_info(Viewport.RENDER_INFO_TYPE_VISIBLE, Viewport.RENDER_INFO_PRIMITIVES_IN_FRAME), vp.get_render_info(Viewport.RENDER_INFO_TYPE_VISIBLE, Viewport.RENDER_INFO_DRAW_CALLS_IN_FRAME),
			vp.get_render_info(Viewport.RENDER_INFO_TYPE_SHADOW, Viewport.RENDER_INFO_PRIMITIVES_IN_FRAME), vp.get_render_info(Viewport.RENDER_INFO_TYPE_SHADOW, Viewport.RENDER_INFO_DRAW_CALLS_IN_FRAME),
			rs.get_rendering_info(rs.RENDERING_INFO_TEXTURE_MEM_USED) / 1e6])
	get_tree().quit()
