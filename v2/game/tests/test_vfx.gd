extends SceneTree
# Teste do pacote de VFX: manifest, raios e durações contra a spec, play/stop e auto-limpeza.
# Teste:  godot_console --headless --path v2/game -s tests/test_vfx.gd
# Folha:  godot_console --path v2/game -s tests/test_vfx.gd -- --capture=C:/pasta   (abre janela e compila os shaders)

const MANIFEST := "res://vfx/vfx_manifest.json"
# efeito -> instante (s) da foto na folha de capturas
const FOTOS := {
	"barrigada": 0.22, "arranhao": 0.13, "coelhinho": 0.69, "bloqueio_carapaca": 0.1,
	"zoomies_aura": 0.9, "areia_cavar": 0.75, "miado_sonico": 0.42, "faro_bigodes": 0.7,
	"nuvem_toxica": 1.2, "barata_abate": 0.16, "baratona_quebra_estagio": 0.35, "petisco_coleta": 0.25,
}

var _falhas := 0
var _problemas: Array = []
var _efeitos: Dictionary = {}


class Coletor extends Logger:
	var lista: Array

	func _init(destino: Array) -> void:
		lista = destino

	func _log_error(_funcao: String, arquivo: String, linha: int, codigo: String, motivo: String, _editor: bool, _tipo: int, _pilha: Array[ScriptBacktrace]) -> void:
		lista.append("%s:%d %s %s" % [arquivo, linha, codigo, motivo])


func _initialize() -> void:
	_roda.call_deferred()


func _roda() -> void:
	var coletor := Coletor.new(_problemas)
	OS.add_logger(coletor)
	_avisos_viram_erros()
	await process_frame

	_efeitos = _json(MANIFEST).get("effects", {})
	_ok(not _efeitos.is_empty(), "manifest carrega")

	var pasta := ""
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--capture="):
			pasta = arg.trim_prefix("--capture=")
	if pasta != "":
		await _folha(pasta)
	elif not _efeitos.is_empty():
		_testa_manifest()
		_testa_spec()
		_testa_opcoes()
		await _testa_interpolacao()
		await _testa_ciclo_de_vida()
		var vitrine: PackedScene = load("res://vfx/vfx_showcase.tscn")
		_ok(vitrine != null and vitrine.can_instantiate(), "vitrine carrega")
		await _testa_vitrine(vitrine)

	OS.remove_logger(coletor)
	_ok(_problemas.is_empty(), "0 erros e avisos do motor: %s" % [_problemas])
	print("RESULT: %s (%d failures)" % ["OK" if _falhas == 0 else "FAIL", _falhas])
	quit(1 if _falhas else 0)


func _avisos_viram_erros() -> void:
	for p: Dictionary in ProjectSettings.get_property_list():
		if p.name.begins_with("debug/gdscript/warnings/") and p.type == TYPE_INT and ProjectSettings.get_setting(p.name) == 1:
			ProjectSettings.set_setting(p.name, 2)


func _testa_manifest() -> void:
	var cenas := {}
	for id: String in FOTOS:
		_ok(_efeitos.has(id), "manifest tem " + id)
	for id: String in _efeitos:
		var e: Dictionary = _efeitos[id]
		cenas[e.scene] = true
		var no := _cria(id)
		if no == null:
			_ok(false, "%s instancia %s" % [id, e.scene])
			continue
		_ok(no.has_method("play") and no.has_method("stop") and no.has_method("configura") and no.has_signal("terminado"), id + " tem a API")
		_ok(e.mode in ["one_shot", "loop"] and (e.mode == "loop") == no.em_loop, "%s: modo %s bate com a cena" % [id, e.mode])
		_ok(is_equal_approx(e.duration_s, no.duracao), "%s: duração %s bate com a cena (%s)" % [id, e.duration_s, no.duracao])
		var particulas := 0
		for p: CPUParticles3D in no.find_children("*", "CPUParticles3D", true, false):
			particulas += p.amount
		_ok(particulas <= 80, "%s cabe no orçamento de celular (%d partículas)" % [id, particulas])
		no.free()
	_ok(cenas.size() == 12, "12 cenas (%d)" % cenas.size())


func _testa_spec() -> void:
	var spec := ProjectSettings.globalize_path("res://").path_join("../../specs/data/")
	var gatas := _json(spec + "characters.json")
	var baratas := _json(spec + "enemies.json")
	var golpes: Dictionary = gatas.abilities

	var barrigada := _cria("barrigada")
	var choque: MeshInstance3D = barrigada.get_node("choque")
	_ok(is_equal_approx(choque.ate, golpes.barrigada_sismica.params.radius_m), "onda da Barrigada para em %s m" % choque.ate)
	barrigada.free()

	var nuvem: Dictionary
	for r: Dictionary in baratas.enemies.filter(func(i: Dictionary) -> bool: return i.id == "barata_toxica")[0].retaliation:
		if r.effect == "nuvem_toxica":
			nuvem = r
	var toxica := _cria("nuvem_toxica")
	_ok(is_equal_approx(toxica.raio_base, nuvem.radius_m), "nuvem tóxica tem raio %s m" % toxica.raio_base)
	_ok(is_equal_approx((toxica.get_node("borda") as MeshInstance3D).ate, nuvem.radius_m), "borda da nuvem marca o raio")
	_ok(is_equal_approx(toxica.duracao, 4.0), "nuvem dura 4 s")
	toxica.free()

	for par: Array in [["miado_sonico", "miado_sonico_agudo"], ["miado_sonico_grave", "miado_sonico_grave"]]:
		var miado := _cria(par[0])
		var onda: MeshInstance3D = miado.get_node("onda1")
		var p: Dictionary = golpes[par[1]].params
		_ok(is_equal_approx(onda.ate, p.range_m), "%s alcança %s m" % [par[0], onda.ate])
		_ok(is_equal_approx(_param(onda, "arco_deg"), p.arc_deg), "%s abre %s graus" % [par[0], _param(onda, "arco_deg")])
		miado.free()

	var dueto := _cria("dueto_sonico")
	_ok(is_equal_approx((dueto.get_node("onda1") as MeshInstance3D).ate, gatas.status_effects.dueto_sonico.radius_m), "dueto limpa o raio da spec")
	dueto.free()

	_ok(is_equal_approx(_efeitos.zoomies_aura.duration_s, gatas.status_effects.zoomies.duration_s), "zoomies dura o buff")
	_ok(is_equal_approx(_efeitos.areia_cavar.duration_s, golpes.cavar_areia.params.duration_s), "areia dura a cavada")
	_ok(is_equal_approx(_efeitos.faro_bigodes.duration_s, gatas.status_effects.faro_de_bigodes.duration_s), "faro dura o da spec")


func _testa_opcoes() -> void:
	var a := _cria("arranhao")
	var b := _cria("arranhao")
	a.configura({"espelhado": true})
	_ok(_param(a.get_node("garras"), "espelho") == true and _param(b.get_node("garras"), "espelho") != true, "espelhar uma garra não mexe na outra")
	a.free()
	b.free()

	var faro := _cria("faro_bigodes")
	faro.configura({"direcao": Vector3(1, 0.5, 0)})
	_ok(faro.basis.z.is_equal_approx(Vector3(1, 0, 0)), "faro aponta o +Z para o rumo, sem inclinar")
	faro.free()

	var comum := _cria("petisco_coleta")
	var dourado := _cria("petisco_dourado")
	_ok(not comum.get_node("extra_anel").ligada and dourado.get_node("extra_anel").ligada, "só o dourado liga o extra")
	comum.free()
	dourado.free()


func _testa_ciclo_de_vida() -> void:
	var vivos := {}
	var fins := {}
	var maior := 0.0
	for id: String in _efeitos:
		var no := _cria(id)
		root.add_child(no)
		no.terminado.connect(func() -> void: fins[id] = fins.get(id, 0) + 1)
		no.play()
		vivos[id] = no
		if _efeitos[id].mode == "one_shot":
			maior = maxf(maior, _efeitos[id].duration_s)

	await create_timer(0.1).timeout
	for id: String in vivos:
		_ok(is_instance_valid(vivos[id]) and _mostra(vivos[id]), id + " mostra algo em 0,1 s")

	await create_timer(maior + 0.4).timeout
	for id: String in vivos:
		if _efeitos[id].mode == "one_shot":
			_ok(not is_instance_valid(vivos[id]) and fins.get(id) == 1, id + " se limpa sozinho")
		else:
			_ok(is_instance_valid(vivos[id]) and vivos[id].tocando and not fins.has(id), id + " continua em loop")
			vivos[id].stop()

	await create_timer(2.0).timeout
	for id: String in vivos:
		_ok(not is_instance_valid(vivos[id]) and fins.get(id) == 1, id + " termina e limpa depois do stop")

	var cortado := _cria("nuvem_toxica")
	root.add_child(cortado)
	cortado.play()
	await create_timer(0.3).timeout
	cortado.stop()
	await create_timer(2.0).timeout
	_ok(not is_instance_valid(cortado), "stop() encerra a nuvem antes da hora (Dueto)")

	var pool := _cria("barata_abate")
	pool.auto_limpa = false
	root.add_child(pool)
	for volta in 2:
		pool.play()
		_ok(pool.tocando and pool.visible, "reuso: toca na volta %d" % volta)
		await create_timer(pool.duracao + 0.3).timeout
		_ok(is_instance_valid(pool) and not pool.tocando and not pool.visible, "reuso: fica escondido na volta %d" % volta)
	pool.queue_free()


## O projeto liga a interpolação de física: a escala desenhada tem de ser a escala da peça, desde o primeiro quadro.
func _testa_interpolacao() -> void:
	var no := _cria("coelhinho")
	root.add_child(no)
	no.play()
	no.auto_limpa = false
	var sobra := 0.0
	while no.tocando:
		await process_frame
		for m: MeshInstance3D in no.find_children("*", "MeshInstance3D", false, false):
			if m.visible:
				sobra = maxf(sobra, m.get_global_transform_interpolated().basis.get_scale().x - m.ate)
	_ok(sobra <= 0.001, "nenhuma peça desenhada maior que o raio dela (sobra %.3f m)" % sobra)
	no.free()


## Troca de efeito depois que o anterior já se limpou sozinho: não pode dar erro.
func _testa_vitrine(cena: PackedScene) -> void:
	var palco: Node3D = cena.instantiate()
	palco.automatico = false
	root.add_child(palco)
	var primeiro: Node3D = palco.dispara("petisco_coleta")
	await create_timer(primeiro.duracao + 0.3).timeout
	_ok(not is_instance_valid(primeiro), "vitrine: o efeito anterior já se limpou")
	_ok(palco.dispara("barata_abate") != null, "vitrine: dispara o seguinte")
	palco.queue_free()


## Folha de capturas: um quadro por efeito, numa grade.
func _folha(pasta: String) -> void:
	const CEL := Vector2i(480, 360)
	const COLUNAS := 4
	var vitrine: GDScript = load("res://vfx/vfx_showcase.gd")
	var folha := Image.create(CEL.x * COLUNAS, CEL.y * ceili(FOTOS.size() / float(COLUNAS)), false, Image.FORMAT_RGBA8)
	var i := 0
	for id: String in FOTOS:
		var tela := SubViewport.new()
		tela.size = CEL
		tela.own_world_3d = true
		tela.msaa_3d = Viewport.MSAA_2X
		tela.render_target_update_mode = SubViewport.UPDATE_ALWAYS
		root.add_child(tela)
		var palco: Node3D = vitrine.new()
		palco.automatico = false
		tela.add_child(palco)
		for quadro in 8:  # aquece os pipelines antes de contar o tempo
			await process_frame
		var no: Node3D = palco.dispara(id)
		no.auto_limpa = false
		await create_timer(FOTOS[id]).timeout
		await RenderingServer.frame_post_draw
		var foto := tela.get_texture().get_image()
		foto.convert(Image.FORMAT_RGBA8)
		folha.blit_rect(foto, Rect2i(Vector2i.ZERO, CEL), Vector2i(i % COLUNAS, i / COLUNAS) * CEL)
		tela.queue_free()
		i += 1
	var caminho := pasta.path_join("vfx_folha.png")
	_ok(folha.save_png(caminho) == OK, "folha salva em " + caminho)


func _mostra(no: Node) -> bool:
	for p: CPUParticles3D in no.find_children("*", "CPUParticles3D", true, false):
		if p.emitting:
			return true
	for m: MeshInstance3D in no.find_children("*", "MeshInstance3D", true, false):
		if m.visible:
			return true
	return false


func _cria(id: String) -> Node3D:
	if not _efeitos.has(id) or not ResourceLoader.exists(_efeitos[id].scene):
		return null
	var no: Node3D = load(_efeitos[id].scene).instantiate()
	no.auto_play = false
	no.configura(_efeitos[id].get("config", {}))
	return no


func _param(peca: Node, nome: String) -> Variant:
	return (peca as MeshInstance3D).material_override.get_shader_parameter(nome)


func _json(caminho: String) -> Dictionary:
	var dados: Variant = JSON.parse_string(FileAccess.get_file_as_string(caminho))
	return dados if dados is Dictionary else {}


func _ok(passou: bool, o_que: String) -> void:
	if not passou:
		_falhas += 1
	print("%s  %s" % ["ok  " if passou else "FAIL", o_que])
