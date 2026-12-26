@tool
extends EditorPlugin
# O Godot não expõe LightmapGI.bake() a scripts. Este plugin abre a cena no editor, aperta o botão "Gerar Lightmaps", salva e sai.
var prazo := float(OS.get_environment("ASSA_PRAZO")) if OS.has_environment("ASSA_PRAZO") else 300.0

func _enter_tree():
	if OS.has_environment("ASSA_CENA"): roda.call_deferred()

func espera(n: int):
	for i in n: await get_tree().process_frame

func sai(codigo: int, texto: String):
	print("ASSA ", texto)
	get_tree().quit(codigo)

func roda():
	get_tree().create_timer(prazo).timeout.connect(sai.bind(1, "ERRO prazo estourado"))
	while EditorInterface.get_resource_filesystem().is_scanning(): await get_tree().process_frame
	await espera(20)
	EditorInterface.open_scene_from_path(OS.get_environment("ASSA_CENA"))
	await espera(20)
	var lm: LightmapGI = EditorInterface.get_edited_scene_root().find_children("*", "LightmapGI", true, false).front()
	EditorInterface.edit_node(lm)
	await espera(20)
	var botao: Button
	for x in EditorInterface.get_base_control().find_children("*", "Button", true, false):
		for c in x.pressed.get_connections():
			if "LightmapGIEditorPlugin" in str(c.callable): botao = x
	if botao == null: return sai(1, "ERRO sem o botão de lightmap")
	var t := Time.get_ticks_msec()
	botao.pressed.emit()
	await espera(10)
	var n: int = lm.light_data.get_user_count() if lm.light_data else 0
	EditorInterface.save_scene()
	await espera(10)
	sai(0 if n else 1, "%s %.0f s, %d malhas" % ["OK" if n else "ERRO", (Time.get_ticks_msec() - t) / 1000.0, n])
