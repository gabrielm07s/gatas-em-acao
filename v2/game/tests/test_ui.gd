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
			if l.get_visible_line_count() < l.get_line_count() or l.size.y > (88 if modo == "banter" else 122) + 0.5:
				cortadas.append("%s: %s" % [modo, linha.text])
			caixa.pular()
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
	_ok(chefe._nome_estagio.position.y + chefe._nome_estagio.size.y <= chefe.BARRA.y - 8, "nome do estágio acima da borda")
	var kit: GDScript = load("res://ui/hud/ui_kit.gd")
	var solta: WeakRef = weakref(kit.retrato("ziluzinha", "neutra"))
	_ok(solta.get_ref() != null, "retrato desenhado por draw_* fica em cache")
	chefe.mostra_barra(0.0)
	_ok(chefe.estagio == 1 and chefe.estado_defesa == "carapaca" and chefe._carapaca.visible, "estágio 1 com carapaça")
	chefe.define_golpes("slam", 1)
	_ok(chefe._texto_selo.text == "Carapaça · Barrigada 1/2", "progresso da carapaça: " + chefe._texto_selo.text)
	chefe.define_defesa("rachada")
	_ok(chefe._texto_selo.text == "Rachada! Ataque! 6s" and not chefe._carapaca.visible, "janela aberta")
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
	caixa.falas_no_topo = toque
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
	caixa.toca_bark("dica_barata_cascuda")
	await create_timer(0.5).timeout

	var areas: Array = hud.areas() + chefe.areas() + caixa.areas()
	if chefao:
		chefe.mostra_banner(60.0)
		var faixa: Rect2 = chefe._faixa.get_global_rect()
		var topo: Array = [hud._cartao, hud._chip_parceira, hud._chip_tempo, chefe._barra]
		_ok(topo.all(func(c: Control) -> bool: return c.get_global_rect().end.y <= faixa.position.y), "banner abaixo do topo (%s)" % tamanho)
	var onde := "%s toque=%s chefao=%s" % [tamanho, toque, chefao]
	var batidas: Array = []
	for i in areas.size():
		if not Rect2(Vector2.ZERO, tamanho).encloses(areas[i]):
			batidas.append(["fora", areas[i]])
		for j in range(i + 1, areas.size()):
			if _colidem(areas[i], areas[j]):
				batidas.append([areas[i], areas[j]])
	_ok(batidas.is_empty(), "sem sobreposição (%s): %s" % [onde, batidas])
	if toque:
		var meio := Rect2(Vector2(tamanho) * Vector2(0.34, 0.34), Vector2(tamanho) * Vector2(0.32, 0.4))
		_ok(hud.toque.areas().all(func(r: Rect2) -> bool: return not r.intersects(meio)), "centro livre (%s)" % onde)
		_ok(hud.toque.visuais.values().all(func(b: Control) -> bool: return b.size.x >= 96), "alvos de toque >= 96 px")
	_cabem(hud)
	_cabem(caixa)
	tela.queue_free()
	await process_frame


## Quadrados são botões redondos; o resto é retângulo.
func _colidem(a: Rect2, b: Rect2) -> bool:
	var ra := is_equal_approx(a.size.x, a.size.y)
	var rb := is_equal_approx(b.size.x, b.size.y)
	if ra and rb:
		return a.get_center().distance_to(b.get_center()) < (a.size.x + b.size.x) * 0.5
	if ra or rb:
		var circulo := a if ra else b
		var ret := b if ra else a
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
	var fotos: Array = []
	fotos.append(await _foto(pasta, "1_hud_pc_dialogo", PC, Vector2i(1920, 1080), func(tela: SubViewport) -> void:
		var hud := _monta_hud(tela, false)
		hud.define_vida("ziluzinha", 64)
		hud.define_vida("bilili", 96)
		hud.define_baratas(11)
		hud.define_tempo(134)
		hud.inicia_zoomies()
		hud.inicia_recarga(&"special")
		hud.ativa_faro()
		var caixa := _poe(tela, "dialogue_box")
		caixa.toca_cena("fase1_porta_banheiro")
		caixa.avancar()
		caixa.avancar()
		caixa.avancar()))
	fotos.append(await _foto(pasta, "2_hud_celular_toque", CELULAR, Vector2i(2400, 1080), func(tela: SubViewport) -> void:
		var hud := _monta_hud(tela, true)
		hud.define_gata_ativa("bilili")
		hud.define_modo_parceira("P2")
		hud.define_vida("bilili", 72)
		hud.define_baratas(3)
		hud.define_tempo(247)
		hud.inicia_zoomies()
		hud.inicia_recarga(&"meow")
		hud.toque.mostra_interagir(true)
		var caixa := _poe(tela, "dialogue_box")
		caixa.falas_no_topo = true
		caixa.toca_bark("troca_para_bilili", 0)
		caixa.avancar()))
	fotos.append(await _foto(pasta, "3_chefao_banner_barra", PC, Vector2i(1920, 1080), func(tela: SubViewport) -> void:
		var hud := _monta_hud(tela, false)
		hud.modo_chefao(true)
		hud.define_tempo(12)
		var chefe := _poe(tela, "boss_hud")
		chefe.mostra_barra(0.0)
		chefe.define_golpes("slam", 1)
		chefe.define_vida(2040)
		chefe.mostra_banner(60.0)))
	fotos.append(await _foto(pasta, "4_resultados", PC, Vector2i(1920, 1080), func(tela: SubViewport) -> void:
		var fim := _poe(tela, "stage_results")
		fim.mostra("fase1_casa_araxa", {"tempo_s": 272, "dano": 74, "baratas": 15}, [true, true, false])
		fim.pula_animacao()))
	fotos.append(await _foto(pasta, "5_cutscene_chefao", PC, Vector2i(1920, 1080), func(tela: SubViewport) -> void:
		var caixa := _poe(tela, "dialogue_box")
		caixa.toca_cena("chefao_apresentacao")
		for i in 7:
			caixa.avancar()))
	fotos.append(await _foto(pasta, "6_celular_chefao_estagio2", CELULAR, Vector2i(2400, 1080), func(tela: SubViewport) -> void:
		var hud := _monta_hud(tela, true)
		hud.modo_chefao(true)
		hud.define_tempo(158)
		var chefe := _poe(tela, "boss_hud")
		chefe.mostra_barra(0.0)
		chefe.define_vida(1310)
		chefe.define_defesa("caida")
		var caixa := _poe(tela, "dialogue_box")
		caixa.falas_no_topo = true
		caixa.toca_cena("chefao_estagio_2", "banter")
		caixa.avancar()))
	fotos.append(await _foto(pasta, "7_cutscene_zilu_celular", CELULAR, Vector2i(2400, 1080), func(tela: SubViewport) -> void:
		var caixa := _poe(tela, "dialogue_box")
		caixa.toca_cena("fase1_abertura")
		caixa.avancar()))
	fotos.append(await _foto(pasta, "8_resultados_celular", CELULAR, Vector2i(2400, 1080), func(tela: SubViewport) -> void:
		var fim := _poe(tela, "stage_results")
		fim.mostra("fase5_covil_da_rainha", {"tempo_s": 318, "dano": 96, "baratas": 1}, [true, true, true])
		fim.pula_animacao()))
	# na folha, PC à esquerda e celular à direita
	var ordem: Array = [0, 1, 2, 5, 3, 6, 4, 7]
	_folha(pasta, ordem.map(func(i: int) -> Image: return fotos[i]))


func _poe(tela: SubViewport, cena: String) -> Control:
	var no: Control = _cenas[cena].instantiate()
	tela.add_child(no)
	return no


func _monta_hud(tela: SubViewport, toque: bool) -> Control:
	var hud: Control = _cenas.game_hud.instantiate()
	hud.toque_ativo = toque
	tela.add_child(hud)
	return hud


func _foto(pasta: String, nome: String, logico: Vector2i, pixels: Vector2i, monta: Callable) -> Image:
	var tela := _tela(logico, pixels)
	_cenario(tela, logico)
	monta.call(tela)
	await create_timer(0.9).timeout
	await RenderingServer.frame_post_draw
	var imagem := tela.get_texture().get_image()
	_ok(imagem.save_png(pasta.path_join(nome + ".png")) == OK, "captura " + nome)
	tela.queue_free()
	return imagem


## Fundo neutro só para a captura: parede, rodapé e piso.
func _cenario(tela: SubViewport, tam: Vector2i) -> void:
	for faixa: Array in [[0.0, 0.62, Color("8fa9a3")], [0.62, 0.03, Color("e9dcc3")], [0.65, 0.35, Color("a8754c")]]:
		var r := ColorRect.new()
		r.color = faixa[2]
		r.position = Vector2(0, tam.y * faixa[0])
		r.size = Vector2(tam.x, tam.y * faixa[1])
		tela.add_child(r)


## Junta as capturas em duas colunas, todas com 540 px de altura.
func _folha(pasta: String, fotos: Array) -> void:
	var colunas := [0, 0]
	for i in fotos.size():
		var f: Image = fotos[i]
		f.convert(Image.FORMAT_RGBA8)
		f.resize(int(f.get_width() * 540.0 / f.get_height()), 540, Image.INTERPOLATE_LANCZOS)
		colunas[i % 2] = maxi(colunas[i % 2], f.get_width())
	var folha := Image.create_empty(colunas[0] + colunas[1] + 36, ceili(fotos.size() / 2.0) * 552 + 12, false, Image.FORMAT_RGBA8)
	folha.fill(Color("1d1519"))
	for i in fotos.size():
		var x: int = 12 + (i % 2) * (colunas[0] + 12)
		folha.blit_rect(fotos[i], Rect2i(Vector2i.ZERO, fotos[i].get_size()), Vector2i(x, 12 + floori(i / 2.0) * 552))
	_ok(folha.save_png(pasta.path_join("folha_ui.png")) == OK, "folha de capturas")
