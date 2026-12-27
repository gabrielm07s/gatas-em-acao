extends SceneTree
# Teste da UI (HUD, diálogo, chefão e resultados) com os dados reais da spec.
# Teste:    godot_console --headless --path v2/game -s tests/test_ui.gd
# Capturas: godot_console --path v2/game -s tests/test_ui.gd -- --capture=C:/pasta   (abre janela)

const PC := Vector2i(1280, 720)
const CELULAR := Vector2i(1600, 720)  # 20:9 deitado, com stretch/aspect = expand

var _falhas := 0
var _problemas: Array = []
var _cenas: Dictionary = {}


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
	for nome: String in ["hud/game_hud", "dialogue/dialogue_box", "boss/boss_hud", "results/stage_results"]:
		_cenas[nome.get_slice("/", 1)] = load("res://ui/%s.tscn" % nome)
		_ok(_cenas[nome.get_slice("/", 1)] != null, "carrega " + nome)

	var pasta := ""
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--capture="):
			pasta = arg.trim_prefix("--capture=")
	if pasta != "":
		await _capturas(pasta)
	else:
		await _testa_dialogo()
		await _testa_chefao()
		await _testa_resultados()
		await _testa_hud()

	OS.remove_logger(coletor)
	_ok(_problemas.is_empty(), "0 erros e avisos do motor: %s" % [_problemas])
	print("RESULT: %s (%d failures)" % ["OK" if _falhas == 0 else "FAIL", _falhas])
	quit(1 if _falhas else 0)


## Todo aviso de GDScript ligado passa a impedir o carregamento do script.
func _avisos_viram_erros() -> void:
	for p: Dictionary in ProjectSettings.get_property_list():
		if p.name.begins_with("debug/gdscript/warnings/") and p.type == TYPE_INT and ProjectSettings.get_setting(p.name) == 1:
			ProjectSettings.set_setting(p.name, 2)


func _testa_dialogo() -> void:
	var tela := _tela(PC)
	var caixa: Control = _cenas.dialogue_box.instantiate()
	tela.add_child(caixa)
	await process_frame
	var dados: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(
		ProjectSettings.globalize_path("res://").path_join("../../specs/data/dialogues.json")))

	var linhas: Array = []
	var fins: Array = []
	caixa.linha_iniciada.connect(func(chave: String, falante: String, _e: String) -> void: linhas.append([chave, falante]))
	caixa.terminada.connect(func(id: String) -> void: fins.append(id))

	_ok(caixa.toca_cena("fase1_abertura") and caixa.modo == "cutscene", "abertura vira cutscene")
	_ok(caixa.rotulo_da_fala().text == dados.scenes.fase1_abertura.lines[0].text, "texto da Zilu vem do JSON")
	_ok(caixa.rotulo_da_fala().visible_characters == 0, "digitação começa vazia")
	for i in 40:
		caixa.avancar()
	var falantes := linhas.map(func(l: Array) -> String: return l[1])
	_ok("ziluzinha" in falantes and "bilili" in falantes, "falam Zilu e Belinha")
	_ok(linhas[0][0] == "fase1_abertura.0" and fins == ["fase1_abertura"], "chave e fim da cena")

	linhas.clear()
	caixa.toca_cena("chefao_apresentacao")
	_ok(linhas[0] == ["chefao_apresentacao.0", "dona_baratona"], "Dona Baratona abre a apresentação: %s" % [linhas])
	_ok(not caixa.toca_bark("combo_da_dupla"), "bark não interrompe cutscene")

	var puladas: Array = []
	caixa.pulada.connect(func(id: String) -> void: puladas.append(id))
	_tecla(tela, true)
	_tecla(tela, false)
	_ok(caixa.rotulo_da_fala().visible_characters == -1, "toque curto completa a fala")
	_tecla(tela, true)
	await create_timer(1.3).timeout
	_ok(puladas == ["chefao_apresentacao"] and not caixa.esta_tocando(), "segurar 1 s pula a cena")

	_ok(caixa.toca_cena("fase1_porta_banheiro") and caixa.modo == "banter", "puzzle vira banter")
	caixa.pular()
	caixa.toca_bark("dica_barata_comum")
	_ok(caixa.modo == "banter" and not caixa.toca_bark("combo_da_dupla"), "um bark por vez")
	caixa.pular()
	var anterior := -1
	var repetiu := false
	for i in 30:
		caixa.toca_bark("troca_para_bilili")
		var atual: int = caixa._ultimo_bark.troca_para_bilili
		repetiu = repetiu or atual == anterior
		anterior = atual
		caixa.pular()
	_ok(not repetiu, "bark não repete a última variante")

	# todas as falas: retrato existe e o texto cabe inteiro nos dois formatos
	var todas: Array = []
	for bloco: Dictionary in dados.scenes.values():
		todas.append_array(bloco.lines)
	for bloco: Dictionary in dados.cutscenes.values():
		todas.append_array(bloco.steps.filter(func(p: Dictionary) -> bool: return p.type == "dialogue"))
	for bloco: Dictionary in dados.barks.values():
		for variante: Array in bloco.variants:
			todas.append_array(variante)
	var sem_retrato: Array = []
	var cortadas: Array = []
	for modo: String in ["banter", "cutscene"]:
		for linha: Dictionary in todas:
			caixa._toca("teste", [linha], ["teste.0"], modo)
			var l: Label = caixa.rotulo_da_fala()
			l.visible_characters = -1
			if not ResourceLoader.exists("res://portraits/retrato_%s_%s.webp" % [linha.speaker, linha.emotion]):
				sem_retrato.append(linha.text)
			if l.get_visible_line_count() < l.get_line_count() or l.size.y > (96 if modo == "banter" else 116) + 0.5:
				cortadas.append("%s: %s" % [modo, linha.text])
			caixa.pular()
	for modo: String in ["banter", "cutscene"]:  # fala centrada na altura da caixa
		caixa._toca("teste", [todas[0]], ["teste.0"], modo)
		var l: Label = caixa.rotulo_da_fala()
		var moldura := l.get_parent() as Control
		_ok(is_equal_approx(l.position.y + l.size.y * 0.5, moldura.size.y * 0.5), "%s: texto centrado na vertical" % modo)
		if modo == "banter":
			_ok(l.horizontal_alignment == HORIZONTAL_ALIGNMENT_CENTER, "banter curto centrado na horizontal")
		caixa.pular()
	var ponta: Image = load("res://ui/hud/ui_kit.gd").retrato("dona_baratona", "brava").get_image()
	_ok(ponta.get_region(Rect2i(0, 222, 37, 106)).is_invisible(), "ponta solta da antena apagada")
	_ok(sem_retrato.is_empty(), "%d falas com retrato: %s" % [todas.size(), sem_retrato])
	_ok(cortadas.is_empty(), "nenhuma fala cortada: %s" % [cortadas])
	tela.queue_free()


func _testa_chefao() -> void:
	var tela := _tela(PC)
	var chefe: Control = _cenas.boss_hud.instantiate()
	tela.add_child(chefe)
	await process_frame
	var quebras: Array = []
	var fim: Array = []
	chefe.estagio_quebrado.connect(func(n: int) -> void: quebras.append(n))
	chefe.derrotada.connect(func() -> void: fim.append(true))
	_ok(chefe.areas().is_empty(), "barra escondida antes da cutscene")
	var kit: GDScript = load("res://ui/hud/ui_kit.gd")
	var solta: WeakRef = weakref(kit.retrato("ziluzinha", "neutra"))
	_ok(solta.get_ref() != null, "retrato fica em cache (sem isso o medalhão sai branco)")
	chefe.mostra_barra(0.0)
	_ok(chefe.estagio == 1 and chefe.estado_defesa == "carapaca" and chefe._texto_selo.text == "Carapaça 0/2", "estágio 1 com carapaça")
	chefe.define_golpes("slam", 1)
	_ok(chefe._texto_selo.text == "Carapaça 1/2", "progresso da carapaça: " + chefe._texto_selo.text)
	chefe.define_defesa("rachada")
	_ok(chefe._texto_selo.text == "Aberta! 6s", "janela aberta")
	_cabem(chefe)
	chefe.define_vida(1651)
	_ok(chefe.estagio == 1 and quebras.is_empty(), "1651 ainda é estágio 1")
	chefe.define_vida(1650)
	_ok(chefe.estagio == 2 and chefe.estado_defesa == "voando" and quebras == [1], "estágio 2 voando")
	_cabem(chefe)
	chefe.define_vida(850)
	_ok(chefe.estagio == 3 and chefe.estado_defesa == "furiosa" and quebras == [1, 2], "estágio 3 furiosa")
	chefe.define_defesa("sem_folego")
	_cabem(chefe)
	chefe.define_vida(0)
	_ok(quebras == [1, 2, 3] and fim == [true], "derrota")
	chefe.mostra_barra(0.0)
	_ok(chefe.estagio == 1 and chefe.vida == 2400.0, "reinício enche de novo")
	chefe.mostra_banner(0.1)
	_ok(chefe._titulo.text == "DONA BARATONA" and chefe._subtitulo.text == "A Rainha do Ralo", "banner vem do roteiro")
	await chefe.apresentacao_terminada
	_ok(not chefe._faixa.visible, "banner sai sozinho")
	tela.queue_free()


func _testa_resultados() -> void:
	for tamanho: Vector2i in [PC, CELULAR]:
		var tela := _tela(tamanho)
		var fim: Control = _cenas.stage_results.instantiate()
		tela.add_child(fim)
		await process_frame
		var revelados: Array = []
		fim.petisco_revelado.connect(func(slot: int, ganho: bool) -> void: revelados.append([slot, ganho]))
		var fases: Array = JSON.parse_string(FileAccess.get_file_as_string(
			ProjectSettings.globalize_path("res://").path_join("../../specs/data/levels.json"))).levels
		for fase: Dictionary in fases:
			revelados.clear()
			fim.mostra(fase.id, {"tempo_s": 272, "dano": 48, "baratas": fase.enemy_total}, [true, true, false])
			_ok(fim.botao_proxima.disabled, "botões travados durante a animação")
			if fase.kind == "chefao":
				_ok(fim._slots[0].nome.text == "Rainha derrotada", "medalha de conclusão da campanha")
				_ok(fim.botao_proxima.text == "Voltar ao Mapa da Vizinhança", "destino após a Fase 5")
			fim.pula_animacao()
			_ok(revelados == [[1, true], [2, true], [3, false]] and fim._placar.text == "2 de 3 Petiscos", "%s: %s" % [fase.id, revelados])
			_ok(not fim.botao_proxima.disabled and not fim.botao_repetir.disabled, "botões liberados")
			_cabem(fim)
		var pedidos: Array = []
		fim.proxima_pedida.connect(func() -> void: pedidos.append("proxima"))
		fim.repetir_pedido.connect(func() -> void: pedidos.append("repetir"))
		fim.botao_proxima.pressed.emit()
		fim.botao_repetir.pressed.emit()
		_ok(pedidos == ["proxima", "repetir"], "sinais dos botões")
		_ok(Rect2(Vector2.ZERO, tamanho).encloses(fim._painel.get_global_rect()), "painel dentro da tela %s" % tamanho)
		tela.queue_free()


func _testa_hud() -> void:
	for tamanho: Vector2i in [PC, CELULAR]:
		for toque: bool in [false, true]:
			for chefao: bool in [false, true]:
				await _confere_layout(tamanho, toque, chefao)

	var tela := _tela(PC)
	var hud: Control = _cenas.game_hud.instantiate()
	hud.toque_ativo = true
	tela.add_child(hud)
	await process_frame
	hud.define_vida("ziluzinha", 500)
	_ok(hud._texto_vida.text == "90 / 90", "vida limitada à ficha")
	hud.define_gata_ativa("bilili")
	_ok(hud._nome.text == "Belinha" and hud._especial.texto == "Barrigada Sísmica" and hud._texto_vida.text == "120 / 120", "troca de gata")
	hud.define_baratas(4)
	_ok(not hud._chip_faro.visible, "Faro apagado com 4 baratas")
	hud.define_baratas(3)
	_ok(hud._chip_faro.visible and hud._texto_faro.text == "Faro sempre ativo", "Faro sempre ativo com 3")
	hud.inicia_recarga(&"special")
	_ok(hud._especial.recarga == 4.0 and hud.toque.visuais[&"special"].recarga == 4.0, "recarga da Barrigada vem da ficha")
	var fim: Array = []
	hud.zoomies_acabou.connect(func() -> void: fim.append(true))
	hud.inicia_zoomies()
	_ok(hud._texto_zoomies.text == "ZOOMIES 10s", "Zoomies dura 10 s")
	hud._process(11.0)
	_ok(fim == [true] and not hud._pilula.visible, "Zoomies acaba")

	# toque real: dois dedos ao mesmo tempo, analógico e pulo
	var acoes: Array = []
	hud.acao_tocada.connect(func(a: StringName, p: bool) -> void: acoes.append([a, p]))
	var pular: Vector2 = hud.toque.visuais[&"jump"].get_global_rect().get_center()
	_dedo(tela, 0, Vector2(200, 560), true)
	var arrasto := InputEventScreenDrag.new()
	arrasto.index = 0
	arrasto.position = Vector2(300, 560)
	tela.push_input(arrasto, true)
	_dedo(tela, 1, pular, true)
	await process_frame
	await process_frame
	_ok(Input.is_action_pressed(&"move_right"), "analógico move para a direita")
	_ok(Input.is_action_pressed(&"jump") and acoes == [[&"jump", true]], "pulo com o outro dedo: %s" % [acoes])
	_dedo(tela, 1, pular, false)
	_dedo(tela, 0, Vector2(300, 560), false)
	await process_frame
	await process_frame
	_ok(not Input.is_action_pressed(&"jump") and not Input.is_action_pressed(&"move_right"), "soltar libera as ações")
	tela.queue_free()


## Nada se sobrepõe, nada sai da tela, o centro fica livre e os rótulos cabem.
func _confere_layout(tamanho: Vector2i, toque: bool, chefao: bool) -> void:
	var tela := _tela(tamanho)
	var hud: Control = _cenas.game_hud.instantiate()
	var caixa: Control = _cenas.dialogue_box.instantiate()
	var chefe: Control = _cenas.boss_hud.instantiate()
	hud.toque_ativo = toque
	for c: Control in [hud, chefe, caixa]:
		tela.add_child(c)
	await process_frame
	hud.define_baratas(2)
	hud.inicia_zoomies()
	hud.modo_chefao(chefao)
	if toque:
		hud.toque.mostra_interagir(true)
	if chefao:
		chefe.mostra_barra(0.0)

	var onde := "%s toque=%s chefao=%s" % [tamanho, toque, chefao]
	var botoes: Array = hud.toque.visuais.values() if toque else [hud._especial, hud._miado]
	var redondos: Array = hud.toque.areas() if toque else botoes.map(func(b: Control) -> Rect2: return b.get_global_rect())
	for gata: String in ["ziluzinha", "bilili"]:
		hud.define_gata_ativa(gata)
		for falante in ["dica_barata_cascuda", "dica_barata_comum"]:  # retrato à esquerda e à direita
			caixa.pular()
			caixa.toca_bark(falante)
			await create_timer(0.5).timeout
			# cada item é [área, dono]; partes do mesmo dono podem se encostar
			var itens: Array = []
			for r: Rect2 in hud.areas():
				itens.append([r, itens.size()])
			for r: Rect2 in chefe.areas():
				itens.append([r, -1])
			for r: Rect2 in caixa.areas():
				itens.append([r, -2])
			var batidas: Array = []
			for i in itens.size():
				var a: Rect2 = itens[i][0]
				if not Rect2(Vector2.ZERO, tamanho).encloses(a):
					batidas.append(["fora", a])
				for j in range(i + 1, itens.size()):
					var b: Rect2 = itens[j][0]
					if itens[i][1] != itens[j][1] and _colidem(a, b, a in redondos, b in redondos):
						batidas.append([a, b])
			_ok(batidas.is_empty(), "sem sobreposição (%s %s %s): %s" % [onde, gata, falante, batidas])
		var cobertos: Array = []  # nenhum botão tapa o rótulo do vizinho
		for dono: Control in botoes:
			var placa: Rect2 = dono.area_da_plaquinha()
			placa.position += dono.global_position
			for outro: Control in botoes:
				if outro != dono and outro.is_visible_in_tree() and dono.is_visible_in_tree():
					if _colidem(outro.get_global_rect(), placa, true, false):
						cobertos.append([dono.texto, outro.texto])
		_ok(cobertos.is_empty(), "rótulos dos botões livres (%s %s): %s" % [onde, gata, cobertos])
	if toque:
		var meio := Rect2(Vector2(tamanho) * Vector2(0.34, 0.34), Vector2(tamanho) * Vector2(0.32, 0.4))
		_ok(hud.toque.areas().all(func(r: Rect2) -> bool: return not r.intersects(meio)), "centro livre (%s)" % onde)
		_ok(botoes.all(func(b: Control) -> bool: return b.size.x >= 96), "alvos de toque >= 96 px")
	_cabem(hud)
	_cabem(caixa)
	if chefao:
		chefe.mostra_banner(60.0)
		_ok(not hud._area.visible, "banner esconde o HUD inteiro (%s)" % onde)
		chefe.free()
		_ok(hud._area.visible, "HUD volta quando o banner sai")
	tela.queue_free()
	await process_frame


func _colidem(a: Rect2, b: Rect2, a_redondo: bool, b_redondo: bool) -> bool:
	if a_redondo and b_redondo:
		return a.get_center().distance_to(b.get_center()) < (a.size.x + b.size.x) * 0.5
	if a_redondo or b_redondo:
		var circulo := a if a_redondo else b
		var ret := b if a_redondo else a
		var c := circulo.get_center()
		return c.distance_to(c.clamp(ret.position, ret.end)) < circulo.size.x * 0.5
	return a.intersects(b)


## Todo rótulo visível fica dentro da peça que o contém.
func _cabem(raiz: Control) -> void:
	var fora: Array = []
	for no: Node in raiz.find_children("*", "Label", true, false):
		var l := no as Label
		var pai := l.get_parent() as Control
		if l.is_visible_in_tree() and l.text != "" and pai.size != Vector2.ZERO:
			if not Rect2(Vector2.ZERO, pai.size).grow(1.0).encloses(Rect2(l.position, l.size)):
				fora.append("%s %s em %s" % [l.text, Rect2(l.position, l.size), pai.size])
	_ok(fora.is_empty(), "rótulos cabem em %s: %s" % [raiz.name, fora])


func _tela(logico: Vector2i, pixels := Vector2i.ZERO) -> SubViewport:
	var v := SubViewport.new()
	v.size = logico if pixels == Vector2i.ZERO else pixels
	v.size_2d_override = logico
	v.size_2d_override_stretch = true
	v.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(v)
	return v


func _tecla(tela: SubViewport, apertada: bool) -> void:
	var e := InputEventAction.new()
	e.action = &"ui_accept"
	e.pressed = apertada
	tela.push_input(e, true)


func _dedo(tela: SubViewport, indice: int, pos: Vector2, apertado: bool) -> void:
	var e := InputEventScreenTouch.new()
	e.index = indice
	e.position = pos
	e.pressed = apertado
	tela.push_input(e, true)


func _ok(condicao: bool, texto: String) -> void:
	print(("ok   " if condicao else "FAIL ") + texto)
	if not condicao:
		_falhas += 1


# ---- capturas ------------------------------------------------------------------

func _capturas(pasta: String) -> void:
	DirAccess.make_dir_recursive_absolute(pasta)
	await _foto(pasta, "1_celular_chefao_banter_toque", CELULAR, Vector2i(2400, 1080), func(tela: SubViewport) -> void:
		var hud := _monta_hud(tela, true)
		hud.modo_chefao(true)
		hud.define_vida("ziluzinha", 68)
		hud.define_vida("bilili", 96)
		hud.define_tempo(158)
		hud.inicia_recarga(&"meow")
		var chefe := _poe(tela, "boss_hud")
		chefe.mostra_barra(0.0)
		chefe.define_vida(2040)
		chefe.define_golpes("slam", 1)
		var caixa := _poe(tela, "dialogue_box")
		caixa.toca_bark("troca_para_ziluzinha", 1)
		caixa.avancar())
	await _foto(pasta, "2_pc_belinha_zoomies_p2", PC, Vector2i(1920, 1080), func(tela: SubViewport) -> void:
		var hud := _monta_hud(tela, false)
		hud.define_gata_ativa("bilili")
		hud.define_modo_parceira("P2")
		hud.define_vida("bilili", 84)
		hud.define_vida("ziluzinha", 55)
		hud.define_baratas(11)
		hud.define_tempo(134)
		hud.inicia_zoomies()
		hud.inicia_recarga(&"special")
		var caixa := _poe(tela, "dialogue_box")
		caixa.toca_bark("caixa_de_areia_bilili", 0)
		caixa.avancar())
	await _foto(pasta, "3_banner_dona_baratona", CELULAR, Vector2i(2400, 1080), func(tela: SubViewport) -> void:
		_monta_hud(tela, true)
		var chefe := _poe(tela, "boss_hud")
		chefe.mostra_banner(60.0))
	await _foto(pasta, "4_resultados_3_petiscos", PC, Vector2i(1920, 1080), func(tela: SubViewport) -> void:
		var fim := _poe(tela, "stage_results")
		fim.mostra("fase1_casa_araxa", {"tempo_s": 272, "dano": 74, "baratas": 15}, [true, true, false])
		fim.pula_animacao())
	await _foto(pasta, "5_cutscene_dona_baratona", CELULAR, Vector2i(2400, 1080), func(tela: SubViewport) -> void:
		var caixa := _poe(tela, "dialogue_box")
		caixa.toca_cena("chefao_apresentacao")
		for i in 7:
			caixa.avancar())


func _poe(tela: SubViewport, cena: String) -> Control:
	var no: Control = _cenas[cena].instantiate()
	tela.add_child(no)
	return no


func _monta_hud(tela: SubViewport, toque: bool) -> Control:
	var hud: Control = _cenas.game_hud.instantiate()
	hud.toque_ativo = toque
	tela.add_child(hud)
	return hud


func _foto(pasta: String, nome: String, logico: Vector2i, pixels: Vector2i, monta: Callable) -> void:
	var tela := _tela(logico, pixels)
	_cenario(tela)
	monta.call(tela)
	await create_timer(2.0).timeout  # as sondas de reflexo da sala levam alguns quadros
	await RenderingServer.frame_post_draw
	var imagem := tela.get_texture().get_image()
	_ok(imagem.save_png(pasta.path_join(nome + ".png")) == OK, "captura " + nome)
	_confere_bustos(tela, imagem, float(pixels.x) / logico.x, nome)
	tela.queue_free()


## Fundo das capturas: a sala da Fase 1 com as duas gatas, para julgar o contraste de verdade.
func _cenario(tela: SubViewport) -> void:
	tela.own_world_3d = true
	tela.msaa_3d = Viewport.MSAA_4X
	var mundo := Node3D.new()
	tela.add_child(mundo)
	mundo.add_child(load("res://levels/level1_casa_araxa/level1_casa_araxa.tscn").instantiate())
	for gata: Array in [["ziluzinha", Vector3(3.3, 0.013, 4.75), 1.2], ["bilili", Vector3(3.15, 0.013, 3.85), 0.9]]:
		var no: Node3D = load("res://characters/%s/%s.glb" % [gata[0], gata[0]]).instantiate()
		no.position = gata[1]
		no.rotation.y = gata[2]
		mundo.add_child(no)
		var anim: AnimationPlayer = no.find_children("*", "AnimationPlayer", true, false).front()
		anim.play("idle")
	var camera := Camera3D.new()
	camera.fov = 68.0
	camera.near = 0.03
	mundo.add_child(camera)
	camera.look_at_from_position(Vector3(5.75, 1.05, 5.9), Vector3(2.2, 0.75, 4.2))
	camera.current = true


## Medalhão visível nunca pode sair branco.
func _confere_bustos(tela: SubViewport, imagem: Image, escala: float, nome: String) -> void:
	var busto: GDScript = load("res://ui/hud/busto.gd")
	for no: Node in tela.find_children("*", "Control", true, false):
		if no.get_script() != busto or not (no as Control).is_visible_in_tree():
			continue
		var r: Rect2 = (no as Control).get_global_rect()
		var meio := Rect2i((r.get_center() - r.size * 0.25) * escala, r.size * 0.5 * escala)
		var brancos := 0
		for y in range(meio.position.y, meio.end.y):
			for x in range(meio.position.x, meio.end.x):
				var c := imagem.get_pixel(x, y)
				if c.r > 0.98 and c.g > 0.98 and c.b > 0.98:
					brancos += 1
		_ok(brancos < meio.get_area() * 0.25, "retrato de %s visível em %s" % [no.id, nome])
