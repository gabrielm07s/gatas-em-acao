extends Node3D
# Confere a Fase 3 com a física ligada: ids do levels.json, tampos, apoios, spawns, navegação, ronda do robô, voos, frestas
# e as duas gatas andando pelo apartamento e pulando em todos os apoios.
const G := 12.5
const RAIZ := "res://levels/level3_apartamento/"
# cadeias de pulo: [id, onde pular no apoio anterior, onde cair no alvo]. A altura vem do levels.json
const CADEIAS := [
	[["sofa_modular", Vector2(2.7, 1.25), Vector2(2.7, .19)], ["estante_suspensa_1", Vector2(2.75, .20), Vector2(3.40, .22)],
		["estante_suspensa_2", Vector2(3.62, .24), Vector2(4.35, .24)], ["estante_suspensa_3", Vector2(4.62, .24), Vector2(5.14, .24)]],
	[["ilha_cozinha", Vector2(6.95, 1.02), Vector2(6.95, 1.72)], ["geladeira_inox", Vector2(7.35, 1.95), Vector2(8.05, 2.50)]],
	[["maquina_lavar", Vector2(6.7, 3.45), Vector2(5.95, 3.45)]],
	[["mesa_escritorio", Vector2(1.05, 8.0), Vector2(.35, 7.95)], ["estante_livros", Vector2(.22, 8.0), Vector2(.18, 8.48)]],
	[["cama_box", Vector2(7.65, 7.3), Vector2(8.35, 7.3)], ["prateleira_neon", Vector2(9.40, 7.3), Vector2(9.83, 7.3)]],
]
# sala, cozinha, lavanderia, volta, corredor de ponta a ponta, escritório, quarto, banheiro e volta
const ROTA := [Vector2(4.6, 2.6), Vector2(5.75, 2.65), Vector2(5.75, 1.0), Vector2(7.0, 1.0), Vector2(9.0, 1.1), Vector2(9.1, 2.5), Vector2(9.17, 3.55), Vector2(7.6, 3.55), Vector2(6.6, 3.45),
	Vector2(9.17, 3.55), Vector2(9.1, 2.5), Vector2(9.0, 1.1), Vector2(5.75, 1.0), Vector2(4.6, 2.6), Vector2(4.25, 3.6), Vector2(4.25, 5.05), Vector2(9.5, 4.9), Vector2(1.0, 5.05), Vector2(2.65, 5.05),
	Vector2(2.65, 6.5), Vector2(1.6, 6.4), Vector2(1.8, 8.4), Vector2(3.3, 7.5), Vector2(2.65, 6.5), Vector2(2.65, 5.05), Vector2(8.0, 5.0), Vector2(8.0, 6.4), Vector2(7.3, 7.4), Vector2(7.2, 8.2),
	Vector2(6.75, 8.15), Vector2(5.6, 8.15), Vector2(6.75, 8.15), Vector2(8.0, 6.4), Vector2(8.0, 5.0), Vector2(4.25, 5.05), Vector2(4.25, 3.6), Vector2(3.2, 3.0)]
# um ponto livre por cômodo (e o pé de cada rota alta), que a navegação das gatas precisa alcançar saindo do início
const DESTINOS := {"sala_integrada": Vector3(2.7, 0, 1.25), "cozinha_americana": Vector3(7.9, 0, 1.0), "lavanderia": Vector3(7.6, 0, 3.5), "corredor_estreito": Vector3(7.0, 0, 5.0),
	"escritorio": Vector3(1.8, 0, 8.2), "quarto_moderno": Vector3(7.4, 0, 7.6), "banheiro": Vector3(5.3, 0, 8.0)}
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
		if f.id == "fase3_apartamento_moderno": fase = f
	var gatas = JSON.parse_string(FileAccess.get_file_as_string("res://characters.json")).characters
	cena = load(RAIZ + "level3_apartamento.tscn").instantiate()
	add_child(cena)
	await quadros(4)
	ids()
	tampos()
	objetos()
	spawns()
	await navegacao()
	ronda_do_robo()
	rotas_de_voo()
	frestas(gatas)
	# puzzle resolvido: robô fora da ronda, porta aberta rente à parede e base recolhida
	for n in ["perigos/robo_aspirador", "porta_do_quarto", "robo_base"]: cena.get_node(n).sync_to_physics = false
	cena.get_node("perigos/robo_aspirador").position.y = -20
	cena.get_node("robo_base").position.y = -20
	cena.get_node("porta_do_quarto").rotation.y = deg_to_rad(170)
	await quadros(4)
	var alturas := {}
	for c in fase.climbables: alturas[c.id] = float(c.top_m)
	for g in gatas:
		await anda(g)
		await pula(g, alturas)
	for e in erros: print("ERRO ", e)
	print("VALIDA ", "OK" if erros.is_empty() else "%d erro(s)" % erros.size())
	get_tree().quit(0 if erros.is_empty() else 1)

func ids():
	for r in fase.rooms:
		if not cena.has_node("comodos/" + r.id): erros.append("sem cômodo " + r.id)
	for h in fase.hazards:
		if not cena.has_node("perigos/" + h.id) or not cena.has_node("perigos/rota_" + h.id): erros.append("sem perigo ou rota " + h.id)
	for c in fase.climbables:
		var n := cena.get_node_or_null("colisores/" + c.id)
		if n == null or n.get_meta("id", "") != c.id or absf(n.get_meta("top_m", -1.0) - c.top_m) > .001: erros.append("apoio sem id ou dados: " + c.id)
	for p in fase.props:
		if not cena.has_node("objetos/" + p.id): erros.append("sem objeto " + p.id)
	print("VALIDA ids: %d cômodos, %d apoios, %d objetos, %d perigo" % [fase.rooms.size(), fase.climbables.size(), fase.props.size(), fase.hazards.size()])

func tampos():
	var certos := 0
	var pior := 0.0
	for c in fase.climbables:
		var corpo := cena.get_node_or_null("colisores/" + c.id)
		if corpo == null: continue
		var melhor := 99.0
		for f: CollisionShape3D in corpo.get_children():  # desce um raio em vários pontos do tampo
			var caixa: AABB = f.global_transform * AABB(-f.shape.size / 2, f.shape.size)
			if caixa.end.y < c.top_m - .05: continue
			var m := caixa.get_center()
			for d in [Vector2(0, 0), Vector2(.3, .3), Vector2(-.3, -.3), Vector2(.4, 0), Vector2(0, .4), Vector2(-.4, 0), Vector2(0, -.4)]:
				var q := Vector3(m.x + d.x * caixa.size.x, caixa.end.y + .06, m.z + d.y * caixa.size.z)
				var r := raio(q, q - Vector3(0, .5, 0))
				if r and r.collider == corpo: melhor = minf(melhor, absf(r.position.y - float(c.top_m)))
		if melhor <= .01:
			certos += 1
			pior = maxf(pior, melhor)
		else: erros.append("tampo fora da altura: %s (erro %.3f m)" % [c.id, melhor])
	print("VALIDA tampos na altura: %d de %d, maior erro %.4f m" % [certos, fase.climbables.size(), pior])

func corpos_dos_objetos() -> Array[RID]:
	var out: Array[RID] = []
	for c: RigidBody3D in cena.get_node("objetos").get_children(): out.append(c.get_rid())
	return out

func objetos():
	var apoiados := 0
	for p in fase.props:
		var corpo: RigidBody3D = cena.get_node_or_null("objetos/" + p.id)
		if corpo == null: continue
		var o := corpo.global_position + Vector3(0, .03, 0)
		var r := raio(o, o - Vector3(0, .08, 0), [corpo.get_rid()])
		if r and absf(r.position.y - corpo.global_position.y) <= .02 and corpo.freeze: apoiados += 1
		else: erros.append("objeto sem apoio: %s (%s)" % [p.id, r.get("position", "vazio")])
	print("VALIDA objetos apoiados e congelados: %d de %d" % [apoiados, fase.props.size()])

# nenhum marcador dentro de colisor nem abaixo do apoio; os de chão e de móvel encostam nele
func spawns():
	var m := cena.get_node("marcadores")
	var contagem := {"baratas": int(fase.enemy_total), "itens": 1 + fase.items.tigelas.size() + 1 + int(fase.items.petisquinhos), "objetos": fase.props.size(), "gatas": 4, "checkpoints": 2, "puzzles": 3}
	for k in contagem:
		var n := m.get_node(k).get_child_count()
		if n != contagem[k]: erros.append("marcadores de %s: %d, esperado %d" % [k, n, contagem[k]])
	var fora := corpos_dos_objetos()
	var total := 0
	var no_ar := 0
	var enterrados := 0
	for p: Marker3D in m.find_children("*", "Marker3D", true, false):
		total += 1
		var pos := p.global_position
		var q := PhysicsPointQueryParameters3D.new()
		q.position = pos + Vector3(0, .02, 0)
		q.exclude = fora
		var dentro := espaco().intersect_point(q, 4)
		var r := raio(pos + Vector3(0, .03, 0), pos - Vector3(0, 4, 0), fora)
		var voa: bool = String(p.get_meta("enemy_id", "")) == "barata_voadora"
		if not dentro.is_empty() or not r or r.position.y > pos.y + .002:
			enterrados += 1
			erros.append("spawn enterrado: %s em %s (%s)" % [p.name, pos, dentro.map(func(h): return String(h.collider.name))])
		elif voa: no_ar += 1
		elif pos.y - r.position.y > .012: erros.append("spawn solto no ar: %s em %s, apoio em %.3f" % [p.name, pos, r.position.y])
	print("VALIDA spawns: %d marcadores, %d no ar de propósito, %d enterrados" % [total, no_ar, enterrados])

func navegacao():
	var mapa := get_world_3d().navigation_map
	var baixo := NavigationServer3D.map_create()  # a malha das baratas ganha um mapa só dela
	NavigationServer3D.map_set_cell_size(baixo, .05)
	NavigationServer3D.map_set_cell_height(baixo, .05)
	NavigationServer3D.map_set_active(baixo, true)
	var reg: NavigationRegion3D = cena.get_node("navegacao/navegacao_baratas")
	reg.set_navigation_map(baixo)
	reg.enabled = true
	for i in 120:  # o mapa novo sincroniza fora do passo da física
		await quadros(1)
		if NavigationServer3D.map_get_iteration_id(baixo) > 1: break
	await quadros(4)
	var ini := Vector3(fase.start.position[0], 0, fase.start.position[2])
	var chegou := 0
	for k in DESTINOS:
		var caminho := NavigationServer3D.map_get_path(mapa, ini, DESTINOS[k], true)
		var fim: Vector3 = caminho[-1] if caminho.size() else Vector3.INF
		if Vector2(fim.x, fim.z).distance_to(Vector2(DESTINOS[k].x, DESTINOS[k].z)) < .12: chegou += 1
		else: erros.append("navegação das gatas não chega em %s (parou em %s)" % [k, fim])
	var no_chao := 0
	var alcancadas := 0
	for p: Marker3D in cena.get_node("marcadores/baratas").get_children():
		if p.get_meta("enemy_id") == "barata_voadora": continue
		no_chao += 1
		var caminho := NavigationServer3D.map_get_path(baixo, ini, p.global_position, true, 2)  # camada das baratas
		var fim: Vector3 = caminho[-1] if caminho.size() else Vector3.INF
		if Vector2(fim.x, fim.z).distance_to(Vector2(p.position.x, p.position.z)) < .12: alcancadas += 1
		else: erros.append("navegação das baratas não chega em %s (parou em %s)" % [p.name, fim])
	print("VALIDA navegação: gatas em %d de %d cômodos, baratas em %d de %d spawns de chão" % [chegou, DESTINOS.size(), alcancadas, no_chao])
	reg.enabled = false
	NavigationServer3D.free_rid(baixo)

func ronda_do_robo():
	var curva: Curve3D = cena.get_node("perigos/rota_robo_aspirador").curve
	var q := PhysicsShapeQueryParameters3D.new()
	q.shape = CylinderShape3D.new()
	q.shape.radius = .21  # 1 cm de folga
	q.shape.height = .10
	q.exclude = [cena.get_node("perigos/robo_aspirador").get_rid()]
	var comp := curva.get_baked_length()
	var bate := {}
	var s := 0.0
	while s < comp:
		var p := curva.sample_baked(s)
		q.transform.origin = p + Vector3(0, .07, 0)
		for h in espaco().intersect_shape(q, 6): bate[String(h.collider.name)] = p.snappedf(.01)
		if not raio(p + Vector3(0, .05, 0), p - Vector3(0, .05, 0), q.exclude): bate["sem piso"] = p
		s += .04
	if bate: erros.append("ronda do robô bate em %s" % [bate])
	if curva.get_point_position(0).distance_to(curva.get_point_position(curva.point_count - 1)) > .01: erros.append("ronda do robô não fecha")
	print("VALIDA ronda do robô: %.1f m, %s" % [comp, "livre" if bate.is_empty() else "obstruída"])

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

func frestas(gatas: Array):
	# o corpo rastejante da Zilu cabe nas duas frestas e o da Belinha não
	for f in [["fresta da lavanderia", Vector3(7.135, .12, 4.5)], ["vão do painel do robô", Vector3(9.0, .12, 5.395)]]:
		for g in gatas:
			var q := PhysicsShapeQueryParameters3D.new()
			q.shape = BoxShape3D.new()
			q.shape.size = Vector3(g.stats.collider_half_width_m * 2, .19, .30) if f[1].z < 5.0 else Vector3(.30, .19, g.stats.collider_half_width_m * 2)
			q.transform.origin = f[1]
			var bate := not espaco().intersect_shape(q).is_empty()
			print("VALIDA ", f[0], ": ", g.name, " ", "não passa" if bate else "passa")
			if bate == (g.id == "ziluzinha"): erros.append("%s errado para %s" % [f[0], g.id])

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
func vai(c: CharacterBody3D, s: Dictionary, alvo: Vector2) -> bool:
	var n := 0
	while Vector2(c.position.x, c.position.z).distance_to(alvo) > .07:
		var d: Vector2 = (alvo - Vector2(c.position.x, c.position.z)).normalized() * minf(s.speed_mps, Vector2(c.position.x, c.position.z).distance_to(alvo) * 30)
		c.velocity = Vector3(d.x, -.1 if c.is_on_floor() else c.velocity.y - G / 60, d.y)
		c.move_and_slide()
		await get_tree().physics_frame
		n += 1
		if n > 500: return false
	return true

func anda(g: Dictionary):
	var c := capsula(g.stats)
	c.global_position = Vector3(fase.start.position[0], .05, fase.start.position[2])
	var chegou := 0
	for i in ROTA.size():
		if await vai(c, g.stats, ROTA[i]): chegou += 1
		else:
			erros.append("%s parou em %s a caminho de %s" % [g.name, c.position.snappedf(.01), ROTA[i]])
			c.position = Vector3(ROTA[i].x, .05, ROTA[i].y)
		if c.position.y < -.05 or c.position.y > .08: erros.append("%s saiu do piso em %s" % [g.name, c.position.snappedf(.01)]); break
	print("VALIDA %s percorreu %d de %d pontos" % [g.name, chegou, ROTA.size()])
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
		var c := capsula(g.stats)
		c.global_position = Vector3(cadeia[0][1].x, .03, cadeia[0][1].y)
		for i in 6:
			c.velocity = Vector3(0, -1, 0)
			c.move_and_slide()
			await get_tree().physics_frame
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
