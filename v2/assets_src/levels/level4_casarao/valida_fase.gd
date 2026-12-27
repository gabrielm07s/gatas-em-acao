extends Node3D
# Confere a Fase 4 com a física ligada: ids do levels.json, tampos, apoios, spawns, navegação nos três pisos, interruptores, voos,
# vãos cooperativos (duto, gaiola, caixote, baú, barricada) e as duas gatas andando pelo casarão e pulando em todos os apoios.
const G := 12.5
const RAIZ := "res://levels/level4_casarao/"
const PY := -2.8
const SY := 3.4
# cadeias de pulo: [id, onde pular no apoio anterior, onde cair no alvo]. A altura vem do levels.json
const CADEIAS := [
	[["aparador_hall", Vector2(6.10, 1.40), Vector2(6.68, 1.40)], ["relogio_pendulo", Vector2(6.68, 1.03), Vector2(6.72, .54)]],
	[["mesa_leitura", Vector2(9.95, 4.95), Vector2(9.22, 4.92)], ["estante_antiga_media", Vector2(9.10, 4.92), Vector2(9.10, 5.77)], ["estante_antiga_topo", Vector2(9.25, 5.77), Vector2(9.95, 5.77)]],
	[["caixotes_porao", Vector2(3.10, 1.75), Vector2(3.10, .95)], ["cano_porao", Vector2(3.10, .82), Vector2(3.10, .40)]],
	[["barril", Vector2(10.30, 1.75), Vector2(10.30, 1.06)], ["prateleira_vinhos", Vector2(10.30, 1.08), Vector2(10.30, .27)]],
	[["bau_sotao", Vector2(5.20, 1.85), Vector2(5.20, 2.45)], ["viga_sotao", Vector2(5.20, 2.50), Vector2(5.20, 3.0)]],
]
# hall e biblioteca, a escada, porão e adega, e a escada baixada até o sótão, com a volta. Pontos com altura: a gata precisa pisar nela
const ROTA := [Vector3(3.0, 0, 2.0), Vector3(6.1, 0, 2.2), Vector3(6.1, 0, 4.1), Vector3(8.0, 0, 3.3), Vector3(10.4, 0, 3.2), Vector3(12.0, 0, 1.6), Vector3(13.2, 0, 3.6), Vector3(13.4, 0, 5.4), Vector3(13.2, 0, 3.6), Vector3(12.0, 0, 2.6), Vector3(8.0, 0, 3.3),
	Vector3(6.1, 0, 4.1), Vector3(6.1, 0, 5.46), Vector3(5.70, 0, 5.46), Vector3(1.7, PY, 5.46), Vector3(1.7, PY, 3.0), Vector3(2.0, PY, 1.9), Vector3(5.4, PY, 1.9), Vector3(5.6, PY, 4.0), Vector3(7.0, PY, 3.0), Vector3(9.4, PY, 3.0),
	Vector3(11.4, PY, 2.0), Vector3(12.4, PY, 4.4), Vector3(12.5, PY + .045, 5.4), Vector3(12.4, PY, 4.4), Vector3(9.4, PY, 3.2), Vector3(7.0, PY, 3.0), Vector3(5.6, PY, 4.0), Vector3(1.7, PY, 4.0), Vector3(1.7, PY, 5.46), Vector3(5.75, 0, 5.46),
	Vector3(6.1, 0, 4.3), Vector3(6.0, 0, 3.0), Vector3(2.40, 3.16, 3.0), Vector3(1.75, SY, 3.0), Vector3(2.4, SY, 3.9), Vector3(4.4, SY, 3.9), Vector3(6.6, SY, 2.95)]
# continua depois de o baú pesado sair do vão
const ROTA_LESTE := [Vector3(6.6, SY, 2.95), Vector3(8.6, SY, 2.95), Vector3(10.2, SY, 2.9), Vector3(11.0, SY, 1.8), Vector3(12.5, SY, 4.7), Vector3(12.5, SY, 3.0), Vector3(10.2, SY, 3.0), Vector3(8.6, SY, 2.95), Vector3(6.6, SY, 2.95)]
const DESTINOS := {"hall_escadaria": Vector3(5.8, 0, 2.2), "biblioteca": Vector3(12.0, 0, 1.6), "porao": Vector3(2.0, PY, 2.0), "adega": Vector3(12.0, PY, 3.0)}
const DESTINOS_SOTAO := {"sotao_oeste": Vector3(4.4, SY, 3.9), "sotao_leste": Vector3(11.0, SY, 1.8), "boca_do_monta_cargas": Vector3(12.5, SY, 4.7)}
var erros: Array[String] = []
var fase: Dictionary
var pisos := {}
var cena: Node3D

func espaco() -> PhysicsDirectSpaceState3D:
	return get_world_3d().direct_space_state

func raio(de: Vector3, ate: Vector3, fora: Array[RID] = []) -> Dictionary:
	return espaco().intersect_ray(PhysicsRayQueryParameters3D.create(de, ate, 0xFFFFFFFF, fora))

func quadros(n: int):
	for i in n: await get_tree().physics_frame

func _ready():
	var dados = JSON.parse_string(FileAccess.get_file_as_string("res://levels.json"))
	for f in dados.levels:
		if f.id == "fase4_casarao_antigo": fase = f
	for r in fase.rooms: pisos[r.id] = float(r.floor_y)
	var gatas = JSON.parse_string(FileAccess.get_file_as_string("res://characters.json")).characters
	cena = load(RAIZ + "level4_casarao.tscn").instantiate()
	add_child(cena)
	await quadros(4)
	ids()
	tampos()
	objetos()
	spawns()
	interruptores()
	await navegacao()
	rotas_de_voo()
	await vaos(gatas)
	var alturas := {}
	for c in fase.climbables: alturas[c.id] = pisos[c.room] + float(c.top_m)
	for g in gatas: await pula(g, alturas)
	# puzzles resolvidos: escada baixada e porta da adega aberta. O baú pesado ainda tapa a barricada
	mexe("escada_do_sotao", "rotation:z", mec("escada_do_sotao").get_meta("giro_z_baixada"))
	mexe("porta_da_adega", "rotation:y", mec("porta_da_adega").get_meta("giro_y_aberta"))
	await quadros(4)
	for g in gatas: await barricada(g, false)
	for g in gatas: await anda(g, ROTA)
	cena.get_node("objetos/bau_pesado").position = cena.get_node("marcadores/objetos/destino_bau_pesado").position + Vector3(0, 0, -1.0)
	await quadros(4)
	for g in gatas: await barricada(g, true)
	for g in gatas: await anda(g, ROTA_LESTE)
	for e in erros: print("ERRO ", e)
	print("VALIDA ", "OK" if erros.is_empty() else "%d erro(s)" % erros.size())
	get_tree().quit(0 if erros.is_empty() else 1)

func mec(nome: String) -> Node3D:
	return cena.get_node("mecanismos/" + nome)

func mexe(nome: String, prop: String, valor: float):
	mec(nome).sync_to_physics = false
	mec(nome).set_indexed(prop, valor)

func ids():
	for r in fase.rooms:
		if not cena.has_node("comodos/" + r.id): erros.append("sem cômodo " + r.id)
	for h in fase.hazards:
		if not cena.has_node("perigos/" + h.id): erros.append("sem perigo " + h.id)
	for c in fase.climbables:
		var n := cena.get_node_or_null("colisores/" + c.id)
		if n == null or n.get_meta("id", "") != c.id or absf(n.get_meta("top_m", -1.0) - c.top_m) > .001: erros.append("apoio sem id ou dados: " + c.id)
	for p in fase.props:
		var n := cena.get_node_or_null("objetos/" + p.id)
		if n == null or n.get_meta("id", "") != p.id: erros.append("sem objeto ou id " + p.id)
		elif not n.is_in_group("empurravel" if p.type == "movel_empurravel" else "derrubavel"): erros.append("objeto fora do grupo: " + p.id)
	for z in fase.puzzles:
		var achou := cena.get_node("marcadores/puzzles").get_children().filter(func(m): return String(m.name).begins_with(z.id))
		if achou.size() < 2: erros.append("puzzle sem marcadores: " + z.id)
	for corpo in cena.get_node("colisores").get_children():
		if corpo.get_meta("id", "") != String(corpo.name): erros.append("colisor sem id: %s" % corpo.name)
	print("VALIDA ids: %d cômodos, %d apoios, %d objetos, %d perigo, %d puzzles, %d colisores com id" % [fase.rooms.size(), fase.climbables.size(), fase.props.size(), fase.hazards.size(), fase.puzzles.size(), cena.get_node("colisores").get_child_count()])

func tampos():
	var certos := 0
	var pior := 0.0
	for c in fase.climbables:
		var corpo := cena.get_node_or_null("colisores/" + c.id)
		if corpo == null: continue
		var alvo: float = pisos[c.room] + float(c.top_m)
		var melhor := 99.0
		for f: CollisionShape3D in corpo.get_children():  # desce um raio em vários pontos do tampo
			var caixa: AABB = f.global_transform * AABB(-f.shape.size / 2, f.shape.size)
			if caixa.end.y < alvo - .05: continue
			var m := caixa.get_center()
			for d in [Vector2(0, 0), Vector2(.3, .3), Vector2(-.3, -.3), Vector2(.4, 0), Vector2(0, .4), Vector2(-.4, 0), Vector2(0, -.4)]:
				var q := Vector3(m.x + d.x * caixa.size.x, caixa.end.y + .06, m.z + d.y * caixa.size.z)
				var r := raio(q, q - Vector3(0, .5, 0))
				if r and r.collider == corpo: melhor = minf(melhor, absf(r.position.y - alvo))
		if melhor <= .01:
			certos += 1
			pior = maxf(pior, melhor)
		else: erros.append("tampo fora da altura: %s (erro %.3f m)" % [c.id, melhor])
	print("VALIDA tampos na altura: %d de %d, maior erro %.4f m" % [certos, fase.climbables.size(), pior])

func corpos_dos_objetos() -> Array[RID]:
	var out: Array[RID] = []
	for c: RigidBody3D in cena.get_node("objetos").get_children(): out.append(c.get_rid())
	out.append(mec("barril_do_contrapeso").get_rid())
	return out

func objetos():
	var apoiados := 0
	var soltos: Array = cena.get_node("objetos").get_children() + [mec("barril_do_contrapeso"), mec("trava_do_monta_cargas")]
	for corpo: RigidBody3D in soltos:
		var o := corpo.global_position + Vector3(0, .03, 0)
		var r := raio(o, o - Vector3(0, .08, 0), [corpo.get_rid()])
		if r and absf(r.position.y - corpo.global_position.y) <= .02 and corpo.freeze: apoiados += 1
		else: erros.append("objeto sem apoio: %s (%s)" % [corpo.name, r.get("position", "vazio")])
		# e não pode nascer dentro de um móvel: a forma encolhida 1 cm precisa estar livre
		var f: CollisionShape3D = corpo.get_node("forma")
		var q := PhysicsShapeQueryParameters3D.new()
		q.shape = f.shape.duplicate()
		if q.shape is BoxShape3D: q.shape.size -= Vector3.ONE * .02
		else:
			q.shape.radius -= .01
			q.shape.height -= .02
		q.transform = f.global_transform
		q.exclude = [corpo.get_rid()]
		var bate := espaco().intersect_shape(q, 4)
		if bate: erros.append("objeto dentro de outro: %s em %s" % [corpo.name, bate.map(func(h): return String(h.collider.name))])
	print("VALIDA objetos apoiados, congelados e livres: %d de %d" % [apoiados, soltos.size()])

# nenhum marcador dentro de colisor nem abaixo do apoio; os de chão e de móvel encostam nele
func spawns():
	var m := cena.get_node("marcadores")
	var contagem := {"baratas": int(fase.enemy_total), "itens": fase.items.caixa_de_areia.size() + fase.items.tigelas.size() + 1 + int(fase.items.petisquinhos), "objetos": fase.props.size() + 4, "gatas": 4, "checkpoints": 3, "puzzles": 8}
	for k in contagem:
		var n := m.get_node(k).get_child_count()
		if n != contagem[k]: erros.append("marcadores de %s: %d, esperado %d" % [k, n, contagem[k]])
	var tipos := {}
	var fora := corpos_dos_objetos()
	var total := 0
	var no_ar := 0
	var enterrados := 0
	for p: Marker3D in m.find_children("*", "Marker3D", true, false):
		total += 1
		var pos := p.global_position
		var e := String(p.get_meta("enemy_id", ""))
		if e: tipos[e] = tipos.get(e, 0) + 1
		var q := PhysicsPointQueryParameters3D.new()
		q.position = pos + Vector3(0, .02, 0)
		q.exclude = fora
		var dentro := espaco().intersect_point(q, 4)
		var r := raio(pos + Vector3(0, .03, 0), pos - Vector3(0, 4, 0), fora)
		if not dentro.is_empty() or not r or r.position.y > pos.y + .002:
			enterrados += 1
			erros.append("spawn enterrado: %s em %s (%s)" % [p.name, pos, dentro.map(func(h): return String(h.collider.name))])
		elif e == "barata_voadora": no_ar += 1
		elif pos.y - r.position.y > .012: erros.append("spawn solto no ar: %s em %s, apoio em %.3f" % [p.name, pos, r.position.y])
	if tipos.size() != 5: erros.append("faltam tipos de barata: %s" % [tipos])
	print("VALIDA spawns: %d marcadores, %d no ar de propósito, %d enterrados. Baratas %s" % [total, no_ar, enterrados, tipos])

func interruptores():
	var luzes := 0
	for s in fase.lighting.switches:
		var a: Area3D = cena.get_node_or_null("interruptores/" + s.id)
		if a == null:
			erros.append("sem interruptor " + s.id)
			continue
		var grupo := get_tree().get_nodes_in_group(a.get_meta("grupo_de_luz"))
		var lampadas := cena.get_node("iluminacao/lampadas_" + s.id).find_children("*", "OmniLight3D", true, false)
		luzes += lampadas.size()
		if grupo.is_empty() or lampadas.is_empty(): erros.append("interruptor sem luz: " + s.id)
		for n in grupo:
			if n.visible != s.starts_on: erros.append("%s começa no estado errado" % s.id)
		get_tree().set_group(a.get_meta("grupo_de_luz"), "visible", not s.starts_on)
		for l in lampadas:
			if l.is_visible_in_tree() == s.starts_on: erros.append("%s não alterna %s" % [s.id, l.name])
			if l.shadow_enabled or l.light_bake_mode != Light3D.BAKE_DISABLED: erros.append("%s precisa ser dinâmica e sem sombra" % l.name)
		get_tree().set_group(a.get_meta("grupo_de_luz"), "visible", s.starts_on)
		if a.get_meta("lights") != s.lights: erros.append("%s controla outros cômodos" % s.id)
	# alcance: o do hall em cima do relógio, o da biblioteca em cima da estante, a chave geral dentro da gaiola e a cordinha ao lado da viga
	for q in [["interruptor_hall", Vector3(6.72, 1.95, .52)], ["interruptor_biblioteca", Vector3(11.0, 2.5, 5.75)], ["chave_geral", Vector3(7.74, PY + .9, .46)], ["cordinha_sotao", Vector3(7.0, SY + 1.95, 3.0)]]:
		var d: float = cena.get_node("interruptores/" + q[0]).global_position.distance_to(q[1] + Vector3(0, .19, 0))
		if d > .62: erros.append("%s fora do alcance da pata: %.2f m" % [q[0], d])
	print("VALIDA interruptores: %d, com %d lâmpadas dinâmicas que acendem e apagam" % [fase.lighting.switches.size(), luzes])

func chega(mapa: RID, de: Vector3, ate: Vector3, camada := 1) -> bool:
	var caminho := NavigationServer3D.map_get_path(mapa, de, ate, true, camada)
	return caminho.size() > 0 and caminho[-1].distance_to(ate) < .16

# o mapa de navegação se refaz em outra linha de execução: espera a pergunta dar a resposta pedida, até 10 s
func espera(pergunta: Callable, resposta := true) -> bool:
	for i in 600:
		if pergunta.call() == resposta: return resposta
		await quadros(1)
	return not resposta

func navegacao():
	var mapa := get_world_3d().navigation_map
	var baixo := NavigationServer3D.map_create()  # a malha das baratas ganha um mapa só dela
	NavigationServer3D.map_set_cell_size(baixo, .05)
	NavigationServer3D.map_set_cell_height(baixo, .05)
	NavigationServer3D.map_set_active(baixo, true)
	var reg: NavigationRegion3D = cena.get_node("navegacao/navegacao_baratas")
	reg.set_navigation_map(baixo)
	reg.enabled = true
	var ini := Vector3(fase.start.position[0], 0, fase.start.position[2])
	var chegou := 0
	for k in DESTINOS:
		if await espera(chega.bind(mapa, ini, DESTINOS[k])): chegou += 1
		else: erros.append("navegação das gatas não chega em " + k)
	# o sótão só entra no mapa quando a ligação da escada abre
	var alto := Vector3(1.75, SY, 3.0)
	if chega(mapa, ini, DESTINOS_SOTAO.sotao_oeste): erros.append("a navegação chega ao sótão com a escada recolhida")
	var liga: NavigationLink3D = cena.get_node("navegacao/ligacao_escada_do_sotao")
	liga.enabled = true
	for k in DESTINOS_SOTAO:
		if await espera(chega.bind(mapa, ini, DESTINOS_SOTAO[k])): chegou += 1
		else: erros.append("navegação das gatas não chega em %s pela escada baixada" % k)
	liga.enabled = false
	var no_chao := 0
	var alcancadas := 0
	for p: Marker3D in cena.get_node("marcadores/baratas").get_children():
		if p.get_meta("enemy_id") == "barata_voadora": continue
		no_chao += 1
		if await espera(chega.bind(baixo, alto if p.get_meta("room") == "sotao" else ini, p.global_position, 2)): alcancadas += 1  # camada das baratas
		else: erros.append("navegação das baratas não chega em %s" % p.name)
	print("VALIDA navegação: gatas em %d de %d destinos nos três pisos, baratas em %d de %d spawns de chão" % [chegou, DESTINOS.size() + DESTINOS_SOTAO.size(), alcancadas, no_chao])
	reg.enabled = false
	NavigationServer3D.free_rid(baixo)

func rotas_de_voo():
	var q := PhysicsShapeQueryParameters3D.new()
	q.shape = SphereShape3D.new()
	q.shape.radius = .18
	var rotas := cena.get_node("marcadores/rotas").get_children()
	var livres := 0
	for r: Path3D in rotas:
		var bate := {}
		var s := 0.0
		while s < r.curve.get_baked_length():
			q.transform.origin = r.curve.sample_baked(s)
			for h in espaco().intersect_shape(q, 4): bate[String(h.collider.name)] = true
			s += .08
		if bate: erros.append("%s bate em %s" % [r.name, bate.keys()])
		else: livres += 1
		var spawn: Marker3D = cena.get_node("marcadores/baratas/" + r.get_meta("barata"))
		if r.curve.get_point_position(0).distance_to(spawn.position) > .05: erros.append("%s não começa no spawn" % r.name)
	var voadoras := 0
	for e in fase.enemies:
		if e.enemy_id == "barata_voadora": voadoras += int(e.count)
	if rotas.size() != voadoras: erros.append("rotas de voo: %d de %d" % [rotas.size(), voadoras])
	print("VALIDA rotas de voo livres: %d de %d" % [livres, voadoras])

func cabe(pos: Vector3, tam: Vector3, fora: Array[RID] = []) -> bool:
	var q := PhysicsShapeQueryParameters3D.new()
	q.shape = BoxShape3D.new()
	q.shape.size = tam
	q.transform.origin = pos
	q.exclude = fora
	return espaco().intersect_shape(q).is_empty()

func vaos(gatas: Array):
	var mv: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://medidas.json")).vaos
	var ld: float = mv.duto[1] - mv.duto[0]
	var ad: float = mv.duto[3] - mv.duto[2]
	if absf(ld - .26) > .005 or absf(ad - .22) > .005: erros.append("duto com %.3f x %.3f m, esperado 0,26 x 0,22" % [ld, ad])
	for g in gatas:
		var l: float = g.stats.collider_half_width_m * 2
		# duto por onde o cano entra na gaiola: corpo rastejante, 19 cm de altura
		var passa := cabe(Vector3(7.05, PY + 2.2 + .11, .40), Vector3(.30, .19, l))
		print("VALIDA duto da gaiola: ", g.name, " ", "passa" if passa else "não passa")
		if passa != (g.id == "ziluzinha"): erros.append("duto errado para " + g.id)
		# o vão da alavanca é da largura da Belinha, mas o caixote tapa
		var livre := cabe(Vector3(7.05, PY + .21, 1.45), Vector3(.3, .38, l), [cena.get_node("objetos/caixote_pesado").get_rid()])
		if not livre: erros.append("vão da alavanca apertado para " + g.id)
	# com o caixote no lugar nenhuma das duas entra; depois do empurrão, as duas chegam à alavanca
	for g in gatas:
		var c := capsula(g.stats)
		c.global_position = Vector3(5.9, PY + .03, 1.45)
		await vai(c, g.stats, Vector2(7.45, 1.45), 90)
		if c.position.x > 6.6: erros.append("%s passou pelo caixote" % g.name)
		c.queue_free()
	var cx: Node3D = cena.get_node("objetos/caixote_pesado")
	var antes := cx.position
	# varre o caminho do empurrão com a caixa do caixote
	for i in 21:
		var q := antes.lerp(cena.get_node("marcadores/objetos/destino_caixote_pesado").position, i / 20.0)
		if not cabe(q + Vector3(0, .37, 0), Vector3(.70, .66, .76), [cx.get_rid()]): erros.append("caminho do caixote obstruído em %s" % q.snappedf(.01)); break
	cx.position = cena.get_node("marcadores/objetos/destino_caixote_pesado").position
	await quadros(3)
	for g in gatas:
		var c := capsula(g.stats)
		c.global_position = Vector3(5.9, PY + .03, 1.45)
		if not await vai(c, g.stats, Vector2(7.45, 1.45)): erros.append("%s não chega à alavanca depois do empurrão (parou em %s)" % [g.name, c.position.snappedf(.01)])
		c.queue_free()
	cx.position = antes
	# barril até a prancha do contrapeso e baú para fora do vão
	for p in [[mec("barril_do_contrapeso"), "destino_barril_do_contrapeso", Vector3(.50, .60, .50), .45], [cena.get_node("objetos/bau_pesado"), "destino_bau_pesado", Vector3(.50, .62, .80), .36]]:
		var ate: Vector3 = cena.get_node("marcadores/objetos/" + p[1]).position
		for i in 21:
			var q: Vector3 = p[0].position.lerp(ate, i / 20.0)
			if not cabe(q + Vector3(0, p[3], 0), p[2], [p[0].get_rid()]): erros.append("caminho de %s obstruído em %s" % [p[0].name, q.snappedf(.01)]); break
	# a escada baixada encosta no piso e não atravessa nada no caminho
	var esc := mec("escada_do_sotao")
	esc.sync_to_physics = false
	var g0: float = esc.get_meta("giro_z_baixada")
	for i in 11:
		esc.rotation.z = g0 * i / 10.0
		await quadros(2)
		var f: CollisionShape3D = esc.get_node("forma_1")
		var q := PhysicsShapeQueryParameters3D.new()
		q.shape = BoxShape3D.new()
		q.shape.size = f.shape.size - Vector3(.60, .02, .02)
		q.transform = f.global_transform
		q.exclude = [esc.get_rid()]
		var bate := espaco().intersect_shape(q, 4).filter(func(h): return h.collider.name != "pisos")
		if bate: erros.append("escada do sótão bate em %s a %.0f graus" % [bate.map(func(h): return String(h.collider.name)), rad_to_deg(-esc.rotation.z)]); break
	var r := raio(Vector3(5.33, .5, 3.0), Vector3(5.33, -.2, 3.0))
	if not r or r.position.y > .10: erros.append("pé da escada do sótão fora do piso: %s" % [r.get("position", "vazio")])
	esc.rotation.z = 0
	await quadros(3)
	print("VALIDA vãos: duto só da Zilu, caixote e baú tapam a passagem e saem com o empurrão, barril chega ao contrapeso, escada baixa livre")

func capsula(s: Dictionary) -> CharacterBody3D:
	var c := CharacterBody3D.new()
	var f := CollisionShape3D.new()
	f.shape = CapsuleShape3D.new()
	f.shape.radius = s.collider_half_width_m
	f.shape.height = s.collider_height_m
	f.position.y = s.collider_height_m / 2
	c.add_child(f)
	c.floor_max_angle = deg_to_rad(50)
	c.floor_snap_length = .12
	add_child(c)
	return c

# anda em linha reta até o ponto. Devolve falso se travar no caminho
func vai(c: CharacterBody3D, s: Dictionary, alvo: Vector2, limite := 500) -> bool:
	var n := 0
	while Vector2(c.position.x, c.position.z).distance_to(alvo) > .07:
		var d: Vector2 = (alvo - Vector2(c.position.x, c.position.z)).normalized() * minf(s.speed_mps, Vector2(c.position.x, c.position.z).distance_to(alvo) * 30)
		c.velocity = Vector3(d.x, -.1 if c.is_on_floor() else c.velocity.y - G / 60, d.y)
		c.move_and_slide()
		await get_tree().physics_frame
		n += 1
		if n > limite: return false
	return true

func anda(g: Dictionary, rota: Array):
	var c := capsula(g.stats)
	c.global_position = Vector3(fase.start.position[0], .05, fase.start.position[2]) if rota == ROTA else rota[0] + Vector3(0, .05, 0)
	var chegou := 0
	for p: Vector3 in rota:
		var ok := await vai(c, g.stats, Vector2(p.x, p.z))
		await assenta(c)
		if ok and absf(c.position.y - p.y) < .09: chegou += 1
		else:
			erros.append("%s parou em %s a caminho de %s" % [g.name, c.position.snappedf(.01), p])
			c.position = p + Vector3(0, .05, 0)
	print("VALIDA %s percorreu %d de %d pontos%s" % [g.name, chegou, rota.size(), ", dos três pisos" if rota == ROTA else ", no leste do sótão"])
	c.queue_free()

func assenta(c: CharacterBody3D):
	for i in 8:
		c.velocity = Vector3(0, -1, 0)
		c.move_and_slide()
		await get_tree().physics_frame

# a barricada do sótão: por cima só a Zilu; pelo vão, as duas depois de o baú sair
func barricada(g: Dictionary, aberta: bool):
	var c := capsula(g.stats)
	c.global_position = Vector3(7.2, SY + .03, 2.95)
	await assenta(c)
	var passou := await vai(c, g.stats, Vector2(9.6, 2.95), 160)
	if passou != aberta: erros.append("%s %s pelo vão da barricada" % [g.name, "não passou" if aberta else "passou"])
	if not aberta:
		c.global_position = Vector3(8.0, SY + .03, 1.6)
		await assenta(c)
		var subiu := await salta(c, g.stats, Vector2(8.45, 1.6), SY + 1.30)
		if subiu != (g.id == "ziluzinha"): erros.append("%s %s na barricada" % [g.name, "não subiu" if g.id == "ziluzinha" else "subiu"])
		print("VALIDA barricada fechada: %s %s" % [g.name, "sobe" if subiu else "não sobe"])
	c.queue_free()

# pula de verdade: sobe na vertical e só avança depois de passar da altura do alvo
func salta(c: CharacterBody3D, s: Dictionary, alvo: Vector2, topo: float) -> bool:
	c.velocity = Vector3(0, sqrt(2 * G * s.jump_height_m), 0)
	var passou := false
	for n in 240:
		c.velocity.y -= G / 60
		passou = passou or c.position.y >= topo + .004
		var falta := alvo - Vector2(c.position.x, c.position.z)
		var d := falta.normalized() * minf(s.speed_mps, falta.length() * 30) if passou else Vector2.ZERO
		c.velocity.x = d.x
		c.velocity.z = d.y
		c.move_and_slide()
		await get_tree().physics_frame
		if n > 5 and c.is_on_floor():
			return absf(c.position.y - topo) <= .025 and Vector2(c.position.x, c.position.z).distance_to(alvo) < .14
	return false

func pula(g: Dictionary, alturas: Dictionary):
	var feitos := 0
	var barrados: Array[String] = []
	for cadeia in CADEIAS:
		var item0 = fase.climbables.filter(func(x): return x.id == cadeia[0][0])[0]
		var c := capsula(g.stats)
		c.global_position = Vector3(cadeia[0][1].x, pisos[item0.room] + .03, cadeia[0][1].y)
		await assenta(c)
		for passo in cadeia:
			var id: String = passo[0]
			var item = fase.climbables.filter(func(x): return x.id == id)[0]
			if not await vai(c, g.stats, passo[1]):
				erros.append("%s não chegou ao ponto de pulo para %s (parou em %s)" % [g.name, id, c.position.snappedf(.01)])
				break
			var ok: bool = await salta(c, g.stats, passo[2], alturas[id])
			var deve: bool = item.access == "ambas" or item.access == g.id
			if ok != deve:
				erros.append("%s %s %s (parou em %s)" % [g.name, "não alcançou" if deve else "alcançou", id, c.position.snappedf(.01)])
			if ok: feitos += 1
			else:
				barrados.append(id)
				break
		c.queue_free()
	print("VALIDA %s pulou em %d de %d apoios%s" % [g.name, feitos, fase.climbables.size(), "" if barrados.is_empty() else ", barrada em %s" % [barrados]])
