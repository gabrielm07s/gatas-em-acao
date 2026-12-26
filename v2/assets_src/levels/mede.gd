extends Node
# Roda a cena de inspeção em tempo real, sem vsync, e resume FPS, triângulos e chamadas de desenho do passeio inteiro.
func _ready():
	var raiz: Node = load(OS.get_environment("MEDE_CENA")).instantiate()
	add_child(raiz)
	for i in 60: await get_tree().process_frame
	raiz.t = 0.0
	var vp := get_viewport()
	var tempos: Array[float] = []
	var pior := {"tri": 0, "cham": 0, "tri_sombra": 0, "cham_sombra": 0}
	var quando := 0.0
	var ini := Time.get_ticks_usec()
	var ant := ini
	while Time.get_ticks_usec() - ini < 26e6:
		await get_tree().process_frame
		var agora := Time.get_ticks_usec()
		tempos.append((agora - ant) / 1000.0)
		ant = agora
		var v := vp.get_render_info(Viewport.RENDER_INFO_TYPE_VISIBLE, Viewport.RENDER_INFO_PRIMITIVES_IN_FRAME)
		if v > pior.tri: pior.tri = v; quando = raiz.t
		pior.cham = maxi(pior.cham, vp.get_render_info(Viewport.RENDER_INFO_TYPE_VISIBLE, Viewport.RENDER_INFO_DRAW_CALLS_IN_FRAME))
		pior.tri_sombra = maxi(pior.tri_sombra, vp.get_render_info(Viewport.RENDER_INFO_TYPE_SHADOW, Viewport.RENDER_INFO_PRIMITIVES_IN_FRAME))
		pior.cham_sombra = maxi(pior.cham_sombra, vp.get_render_info(Viewport.RENDER_INFO_TYPE_SHADOW, Viewport.RENDER_INFO_DRAW_CALLS_IN_FRAME))
	tempos.sort()
	var soma: float = tempos.reduce(func(a, b): return a + b, 0.0)
	print("MEDE %s em %s: média %.0f FPS, 1%% pior %.0f FPS" % [RenderingServer.get_video_adapter_name(), vp.get_visible_rect().size, 1000.0 * tempos.size() / soma, 1000.0 / tempos[int(tempos.size() * .99)]])
	print("MEDE pior vista: %d triângulos (aos %.1f s) e %d chamadas. Sombra: %d triângulos e %d chamadas" % [pior.tri, quando, pior.cham, pior.tri_sombra, pior.cham_sombra])
	get_tree().quit()
