extends Node3D
# Confere a Fase 5 com a física ligada: ids do levels.json, tampos, objetos, spawns por raycast, o anel de combate, o espaço aéreo, a navegação
# das duas gatas, das crias e da Dona Baratona, as investidas nos caixotes, as câmeras e as gatas andando e pulando em todos os apoios.
const G := 12.5
const RAIZ := "res://levels/level5_covil/"
const RALO := Vector3(11, 0, 6)
const RAIO_LIVRE := 3.25  # anel de combate sem nada no chão
# cadeias de pulo: [id, onde pular no apoio anterior, onde cair no alvo]. A altura vem do levels.json ou do próprio colisor
const CADEIAS := [
	[["cano_tunel", Vector2(3.0, 5.25), Vector2(3.0, 4.80)], ["nicho_tunel", Vector2(2.80, 4.80), Vector2(2.80, 4.28)]],
	[["caixote_norte", Vector2(9.28, 2.60), Vector2(9.28, 1.90)], ["trono_de_latas", Vector2(9.50, 1.98), Vector2(10.35, 1.45)]],
	[["caixote_sul", Vector2(12.35, 10.0), Vector2(13.0, 10.0)], ["pilha_de_pratos", Vector2(13.35, 9.90), Vector2(14.05, 9.75)], ["lustre_de_talheres", Vector2(13.99, 9.31), Vector2(13.62, 8.92)]],
	[["cano_baixo", Vector2(5.90, 2.55), Vector2(5.40, 2.55)], ["prateleira_noroeste", Vector2(5.40, 1.10), Vector2(5.92, .45)]],
	[["engradados_nordeste", Vector2(13.20, 1.55), Vector2(13.20, 1.05)], ["prateleira_nordeste", Vector2(13.20, .98), Vector2(13.20, .45)], ["prateleira_alta", Vector2(14.55, .45), Vector2(15.15, .45)]],
	[["engradados_sul", Vector2(11.28, 10.95), Vector2(11.28, 11.48)], ["prateleira_sul", Vector2(10.98, 11.48), Vector2(10.40, 11.55)], ["cano_alto", Vector2(10.55, 11.65), Vector2(11.60, 11.70)]],
	[["bancada_leste", Vector2(15.95, 9.0), Vector2(16.60, 9.0)]], [["tambores_leste", Vector2(15.90, 1.42), Vector2(16.45, 1.42)]],
]
# do túnel ao salão, o anel, as poças, a caixa de areia, as crias e a volta
const ROTA := [Vector3(3.4, 0, 6.3), Vector3(6.3, 0, 6.0), Vector3(8.2, 0, 6.2), Vector3(11.0, 0, 6.0), Vector3(11.0, 0, 3.0), Vector3(8.2, 0, 3.6), Vector3(7.1, 0, 1.95), Vector3(6.2, 0, 3.6), Vector3(6.4, 0, 9.4), Vector3(8.35, 0, 10.35), Vector3(11.6, 0, 10.5),
	Vector3(11.4, 0, 9.0), Vector3(14.4, 0, 6.2), Vector3(15.75, 0, 4.55), Vector3(15.6, 0, 2.2), Vector3(12.4, 0, 2.2), Vector3(14.2, 0, 5.6), Vector3(16.1, 0, 6.9), Vector3(15.95, 0, 10.6), Vector3(14.6, 0, 11.2), Vector3(12.0, 0, 11.0), Vector3(11.0, 0, 8.6), Vector3(6.3, 0, 6.0), Vector3(1.2, 0, 6.6)]
const PASSARELA := [Vector3(15.15, 3.1, .45), Vector3(16.35, 3.1, .45), Vector3(16.70, 3.1, .70), Vector3(16.70, 3.1, 6.0), Vector3(16.70, 3.1, 11.60), Vector3(11.70, 3.1, 11.70)]
const DESTINOS := {"tunel": Vector3(1.0, 0, 7.0), "ralo": Vector3(11.0, 0, 6.0), "norte": Vector3(12.6, 0, 2.4), "leste": Vector3(16.0, 0, 6.0), "sudeste": Vector3(15.6, 0, 10.9), "sul": Vector3(9.6, 0, 10.6), "caixa_de_areia": Vector3(6.9, 0, 10.6), "noroeste": Vector3(6.4, 0, 1.4)}
# onde a Dona Baratona precisa chegar com o corpo inteiro
const DESTINOS_CHEFE := {"norte": Vector3(11.0, 0, 3.0), "caixote_norte": Vector3(9.3, 0, 3.0), "caixote_sul": Vector3(12.0, 0, 9.0), "leste": Vector3(15.2, 0, 5.6), "oeste": Vector3(6.4, 0, 6.0), "sudoeste": Vector3(7.6, 0, 9.4), "nordeste": Vector3(14.6, 0, 2.4), "sul": Vector3(11.0, 0, 10.2)}
var erros: Array[String] = []
var fase: Dictionary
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
		if f.id == "fase5_covil_da_rainha": fase = f
	var gatas = JSON.parse_string(FileAccess.get_file_as_string("res://characters.json")).characters
	cena = load(RAIZ + "level5_covil.tscn").instantiate()
	add_child(cena)
	await quadros(4)
	ids()
	contrato()
	tampos()
	objetos()
	spawns()
	anel_e_ar()
	cameras()
	await navegacao()
	await investidas()
	await empurrao()
	for g in gatas: await pula(g)
	for g in gatas: await anda(g, ROTA)
	for g in gatas:
		if g.id == "ziluzinha": await anda(g, PASSARELA)
	for g in gatas: await portao(g)
	for e in erros: print("ERRO ", e)
	print("VALIDA ", "OK" if erros.is_empty() else "%d erro(s)" % erros.size())
	get_tree().quit(0 if erros.is_empty() else 1)

func ids():
	for r in fase.rooms:
		if not cena.has_node("comodos/" + r.id): erros.append("sem cômodo " + r.id)
	for h in fase.hazards:
		var a := cena.get_node_or_null("perigos/" + h.id)
		if a == null or a.get_child_count() != h.positions.size(): erros.append("perigo faltando ou incompleto: " + h.id)
	for c in fase.climbables:
		var n := cena.get_node_or_null("colisores/" + c.id)
		if n == null or n.get_meta("id", "") != c.id or absf(n.get_meta("top_m", -1.0) - c.top_m) > .001 or n.get_meta("access") != c.access or n.get_meta("from") != c.from: erros.append("apoio sem id ou dados: " + c.id)
	for p in fase.props:
		var n := cena.get_node_or_null("objetos/" + p.id)
		if n == null or n.get_meta("id", "") != p.id or n.get_meta("prop_type", "") != p.type: erros.append("sem objeto ou id " + p.id)
		elif not n.is_in_group("empurravel" if p.type == "movel_empurravel" else "derrubavel"): erros.append("objeto fora do grupo: " + p.id)
	if cena.get_node("objetos").get_child_count() != fase.props.size(): erros.append("objetos a mais em cena")
	for z in fase.puzzles:
		if cena.get_node("marcadores/puzzles").get_children().filter(func(m): return String(m.name).begins_with(z.id)).size() < 2: erros.append("puzzle sem marcadores: " + z.id)
	for corpo in cena.get_node("colisores").get_children():
		if corpo.get_meta("id", "") != String(corpo.name): erros.append("colisor sem id: %s" % corpo.name)
	print("VALIDA ids: %d cômodos, %d apoios, %d objetos, %d perigo, %d puzzle, %d colisores com id" % [fase.rooms.size(), fase.climbables.size(), fase.props.size(), fase.hazards.size(), fase.puzzles.size(), cena.get_node("colisores").get_child_count()])

# os nomes que o gameplay da Etapa D2 procura na cena
func contrato():
	for n in ["marcadores/gatas/spawn_bilili", "marcadores/gatas/spawn_ziluzinha", "marcadores/gatas/vitoria_bilili", "marcadores/gatas/vitoria_ziluzinha", "marcadores/baratas/dona_baratona", "marcadores/itens/caixa_de_areia", "marcadores/itens/tigela_1", "marcadores/itens/petisco_dourado", "colisores", "objetos"]:
		if not cena.has_node(n): erros.append("o gameplay espera o nó " + n)
	for c in ["caixote_norte", "caixote_sul"]:
		if not cena.get_node("colisores/" + c).is_in_group("boss_crate"): erros.append("%s fora do grupo boss_crate" % c)
	for c in fase.climbables:
		if c.access != "ambas" and not (cena.get_node("colisores/" + c.id).get_child(0) is CollisionShape3D): erros.append("%s precisa ter a forma como primeiro filho" % c.id)

func tampos():
	var certos := 0
	var pior := 0.0
	var lista := get_tree().get_nodes_in_group("climbable") + get_tree().get_nodes_in_group("apoio_de_cenario")
	for corpo in lista:
		var alvo: float = corpo.get_meta("top_m")
		var melhor := 99.0
		for f: CollisionShape3D in corpo.find_children("*", "CollisionShape3D", false, false):  # desce um raio em vários pontos do tampo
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
		else: erros.append("tampo fora da altura: %s (erro %.3f m)" % [corpo.name, melhor])
	print("VALIDA tampos na altura: %d de %d (7 do levels.json e 10 de cenário), maior erro %.4f m" % [certos, lista.size(), pior])

func corpos_dos_objetos() -> Array[RID]:
	var out: Array[RID] = []
	for c: RigidBody3D in cena.get_node("objetos").get_children(): out.append(c.get_rid())
	return out

func objetos():
	var apoiados := 0
	var soltos: Array = cena.get_node("objetos").get_children()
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

# nenhum marcador dentro de colisor nem abaixo do apoio; os de chão e de móvel encostam nele. Os aéreos e as câmeras só precisam estar livres
func spawns():
	var m := cena.get_node("marcadores")
	var contagem := {"baratas": 1, "itens": 3 + int(fase.items.petisquinhos), "objetos": fase.props.size() + 1, "gatas": 6, "checkpoints": fase.checkpoints.size(), "puzzles": 3, "invocacoes": 6, "cutscene": 6}
	for k in contagem:
		var n := m.get_node(k).get_child_count()
		if n != contagem[k]: erros.append("marcadores de %s: %d, esperado %d" % [k, n, contagem[k]])
	var fora := corpos_dos_objetos()
	var total := 0
	var no_ar := 0
	var enterrados := 0
	var folga := 0.0
	for p: Marker3D in m.find_children("*", "Marker3D", true, false):
		total += 1
		var pos := p.global_position
		var q := PhysicsPointQueryParameters3D.new()
		q.position = pos + Vector3(0, .02, 0)
		q.exclude = fora
		var dentro := espaco().intersect_point(q, 4)
		var r := raio(pos + Vector3(0, .03, 0), pos - Vector3(0, 6, 0), fora)
		if not dentro.is_empty() or not r or r.position.y > pos.y + .002:
			enterrados += 1
			erros.append("spawn enterrado: %s em %s (%s)" % [p.name, pos, dentro.map(func(h): return String(h.collider.name))])
		elif p.get_parent().name == "cutscene" or String(p.name).begins_with("cria_ar"): no_ar += 1
		else:
			folga = maxf(folga, pos.y - r.position.y)
			if pos.y - r.position.y > .015: erros.append("spawn solto no ar: %s em %s, apoio em %.3f" % [p.name, pos, r.position.y])
	print("VALIDA spawns: %d marcadores, %d no ar de propósito, %d enterrados, maior folga até o apoio %.3f m" % [total, no_ar, enterrados, folga])

func bate(forma: Shape3D, t: Transform3D, fora: Array[RID] = []) -> Array:
	var q := PhysicsShapeQueryParameters3D.new()
	q.shape = forma
	q.transform = t
	q.exclude = fora
	return espaco().intersect_shape(q, 8).map(func(h): return String(h.collider.name))

func anel_e_ar():
	var disco := CylinderShape3D.new()
	disco.radius = RAIO_LIVRE
	disco.height = 1.6
	var achou := bate(disco, Transform3D(Basis(), RALO + Vector3(0, .83, 0)))
	if achou: erros.append("anel de combate obstruído por %s" % [achou])
	# o corpo inteiro (1,30 x 0,85 x 0,80 m) gira no ralo e avança até a borda do anel em 24 direções
	var corpo := BoxShape3D.new()
	corpo.size = Vector3(.85, .80, 1.30)
	for i in 24:
		var b := Basis(Vector3.UP, TAU * i / 24)
		for k in 8:
			achou = bate(corpo, Transform3D(b, RALO + b.z * (.36 * k) + Vector3(0, .43, 0)))
			if achou: erros.append("investida a %d graus bate em %s" % [i * 15, achou]); break
	# coluna de ar sobre o ralo, até o teto, e a volta de voo com as asas abertas. No lustre ela encosta de propósito
	disco.radius = 2.35
	disco.height = 4.9
	achou = bate(disco, Transform3D(Basis(), RALO + Vector3(0, 2.5, 0)))
	if achou: erros.append("coluna de ar obstruída por %s" % [achou])
	var asas := BoxShape3D.new()
	asas.size = Vector3(1.30, .80, 1.30)
	var rota: Path3D = cena.get_node("marcadores/rotas/rota_voo_dona_baratona")
	var pouso: Vector3 = cena.get_node("marcadores/puzzles/derrubar_o_lustre_pouso").global_position
	var s := 0.0
	var perto := 99.0
	var livre := true
	while s < rota.curve.get_baked_length():
		var p := rota.curve.sample_baked(s)
		perto = minf(perto, p.distance_to(pouso))
		achou = bate(asas, Transform3D(Basis(), p))
		if achou: erros.append("voo bate em %s, em %s" % [achou, p.snappedf(.01)]); livre = false; break
		s += .10
	if perto > 1.0: erros.append("a volta de voo passa a %.2f m do lustre" % perto)
	# pousada no lustre, com 1 cm de folga
	achou = bate(asas, Transform3D(Basis(Vector3.UP, .6), pouso + Vector3(0, .41, 0)))
	if achou: erros.append("pouso no lustre obstruído por %s" % [achou])
	print("VALIDA arena: anel de %.2f m livre, giro e investida em 24 direções, volta de voo de %.1f m %s, pouso no lustre livre" % [RAIO_LIVRE, rota.curve.get_baked_length(), "livre" if livre else "OBSTRUÍDA"])

# cada câmera fora dos colisores e com o alvo à vista
func cameras():
	var n := 0
	var ponto := SphereShape3D.new()
	ponto.radius = .10
	for c: Marker3D in cena.get_node("marcadores/cutscene").get_children():
		var alvo: Vector3 = c.get_meta("alvo")
		var r := raio(c.global_position, alvo)
		if bate(ponto, c.global_transform): erros.append("câmera dentro de um colisor: %s" % c.name)
		elif r and r.position.distance_to(alvo) > .8: erros.append("câmera %s tapada por %s" % [c.name, r.collider.name])
		elif (-c.global_basis.z).angle_to(alvo - c.global_position) > .01: erros.append("câmera %s não olha para o alvo" % c.name)
		else: n += 1
	print("VALIDA câmeras de cutscene e vitória livres: %d de %d" % [n, cena.get_node("marcadores/cutscene").get_child_count()])

func chega(mapa: RID, de: Vector3, ate: Vector3, camada := 1) -> bool:
	var caminho := NavigationServer3D.map_get_path(mapa, de, ate, true, camada)
	return caminho.size() > 0 and caminho[-1].distance_to(ate) < .16

# o mapa de navegação se refaz em outra linha de execução: espera a pergunta dar a resposta pedida, até 10 s
func espera(pergunta: Callable, resposta := true) -> bool:
	for i in 600:
		if pergunta.call() == resposta: return resposta
		await quadros(1)
	return not resposta

func mapa_de(nome: String) -> RID:
	var m := NavigationServer3D.map_create()  # cada malha desligada ganha um mapa só dela
	NavigationServer3D.map_set_cell_size(m, .05)
	NavigationServer3D.map_set_cell_height(m, .05)
	NavigationServer3D.map_set_active(m, true)
	var reg: NavigationRegion3D = cena.get_node("navegacao/navegacao_" + nome)
	reg.set_navigation_map(m)
	reg.enabled = true
	return m

func navegacao():
	var ini: Vector3 = cena.get_node("marcadores/gatas/spawn_ziluzinha").global_position
	var gatas := get_world_3d().navigation_map
	var baratas := mapa_de("baratas")
	var chefe := mapa_de("dona_baratona")
	var n := [0, 0, 0]
	for k in DESTINOS:
		if await espera(chega.bind(gatas, ini, DESTINOS[k])): n[0] += 1
		else: erros.append("navegação das gatas não chega em " + k)
	for i in 4:
		var p: Vector3 = cena.get_node("marcadores/invocacoes/cria_chao_%d" % (i + 1)).global_position
		if await espera(chega.bind(baratas, p, RALO, 2)): n[1] += 1
		else: erros.append("a cria %d não chega ao centro da arena" % (i + 1))
	for k in DESTINOS_CHEFE:
		if await espera(chega.bind(chefe, RALO, DESTINOS_CHEFE[k], 4)): n[2] += 1
		else: erros.append("navegação da Dona Baratona não chega em " + k)
	print("VALIDA navegação: gatas em %d de %d destinos, crias saindo de %d de 4 ralinhos, Dona Baratona em %d de %d destinos" % [n[0], DESTINOS.size(), n[1], n[2], DESTINOS_CHEFE.size()])
	for q in [["baratas", baratas], ["dona_baratona", chefe]]:
		cena.get_node("navegacao/navegacao_" + q[0]).enabled = false
		NavigationServer3D.free_rid(q[1])

# a cápsula do gameplay (raio 0,38 e altura 0,80) arranca do ralo a 5 m/s e precisa trombar nos dois caixotes
func investidas():
	for nome in ["caixote_norte", "caixote_sul"]:
		var c := capsula({"collider_half_width_m": .38, "collider_height_m": .80})
		c.global_position = RALO + Vector3(0, .03, 0)
		var alvo: Vector3 = cena.get_node("colisores/" + nome).get_child(0).global_position
		var d := (alvo - RALO).slide(Vector3.UP).normalized() * 5.0
		var bateu := ""
		for i in 120:
			c.velocity = d + Vector3(0, -.5, 0)
			c.move_and_slide()
			await get_tree().physics_frame
			for k in c.get_slide_collision_count():
				var q := String(c.get_slide_collision(k).get_collider().name)
				if q != "pisos" and bateu == "": bateu = q
			if bateu: break
		if bateu != nome: erros.append("investida no %s bateu em '%s'" % [nome, bateu])
		c.queue_free()
	print("VALIDA investida do ralo até os dois caixotes, sem nada no caminho")

func cabe(pos: Vector3, tam: Vector3, fora: Array[RID] = []) -> bool:
	var b := BoxShape3D.new()
	b.size = tam
	return bate(b, Transform3D(Basis(), pos), fora).is_empty()

# o caixote solto vai do lugar até a pilha de pratos sem esbarrar em nada
func empurrao():
	var cx: RigidBody3D = cena.get_node("objetos/caixote_solto")
	var ate: Vector3 = cena.get_node("marcadores/objetos/destino_caixote_solto").position
	for i in 21:
		var q := cx.position.lerp(ate, i / 20.0)
		if not cabe(q + Vector3(0, .32, 0), Vector3(.62, .58, .62), [cx.get_rid()]): erros.append("caminho do caixote solto obstruído em %s" % q.snappedf(.01)); break
	var pilha: AABB = cena.get_node("colisores/pilha_de_pratos/forma_1").global_transform * AABB(-cena.get_node("colisores/pilha_de_pratos/forma_1").shape.size / 2, cena.get_node("colisores/pilha_de_pratos/forma_1").shape.size)
	var vao := ate.x - .31 - pilha.end.x
	if vao > .25: erros.append("o caixote para longe da pilha: %.2f m" % vao)
	print("VALIDA empurrão: caminho livre, caixote para a %.2f m da pilha" % vao)

# aberto, o portão deixa passar; fechado, segura as duas
func portao(g: Dictionary):
	var p: AnimatableBody3D = cena.get_node("mecanismos/portao_de_grade")
	p.sync_to_physics = false
	for aberto in [true, false]:
		p.position.y = p.get_meta("y_aberto" if aberto else "y_fechado")
		await quadros(3)
		var c := capsula(g.stats)
		c.global_position = Vector3(6.2, .03, 6.0)
		var passou := await vai(c, g.stats, Vector2(3.8, 6.0), 120)
		if passou != aberto: erros.append("%s %s com o portão %s" % [g.name, "passou" if passou else "não passou", "aberto" if aberto else "fechado"])
		c.queue_free()
	p.position.y = p.get_meta("y_aberto")
	await quadros(2)
	print("VALIDA portão: %s passa com ele aberto e fica presa com ele fechado" % g.name)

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
	print("VALIDA %s percorreu %d de %d pontos%s" % [g.name, chegou, rota.size(), " do chão" if rota == ROTA else " da passarela a 3,10 m"])
	c.queue_free()

func assenta(c: CharacterBody3D):
	for i in 8:
		c.velocity = Vector3(0, -1, 0)
		c.move_and_slide()
		await get_tree().physics_frame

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

func pula(g: Dictionary):
	var feitos := 0
	var total := 0
	var barrados: Array[String] = []
	for cadeia in CADEIAS:
		var c := capsula(g.stats)
		c.global_position = Vector3(cadeia[0][1].x, .03, cadeia[0][1].y)
		await assenta(c)
		total += cadeia.size()
		for passo in cadeia:
			var id: String = passo[0]
			var apoio := cena.get_node("colisores/" + id)
			if not await vai(c, g.stats, passo[1]):
				erros.append("%s não chegou ao ponto de pulo para %s (parou em %s)" % [g.name, id, c.position.snappedf(.01)])
				break
			var ok: bool = await salta(c, g.stats, passo[2], apoio.get_meta("top_m"))
			var deve: bool = apoio.get_meta("access") in ["ambas", g.id]
			if ok != deve: erros.append("%s %s %s (parou em %s)" % [g.name, "não alcançou" if deve else "alcançou", id, c.position.snappedf(.01)])
			if ok: feitos += 1
			else:
				barrados.append(id)
				break
		c.queue_free()
	print("VALIDA %s pulou em %d de %d apoios%s" % [g.name, feitos, total, "" if barrados.is_empty() else ", barrada em %s" % [barrados]])
