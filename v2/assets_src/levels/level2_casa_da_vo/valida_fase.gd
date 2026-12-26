extends Node3D
# Confere a Fase 2 com a física ligada: ids do levels.json, tampos, apoios, rotas de voo, fresta, e as duas gatas andando e pulando.
const G := 12.5
# cadeias de pulo: [id, onde pular no apoio anterior, onde cair no alvo]. A altura vem do levels.json
const CADEIAS := [
	[["fogao_lenha", Vector2(1.2, 1.2), Vector2(1.2, .45)], ["prateleira_panelas", Vector2(1.5, .44), Vector2(2.15, .43)], ["prateleira_doces", Vector2(2.9, .44), Vector2(3.38, .27)]],
	[["saco_de_arroz", Vector2(5.85, 1.05), Vector2(5.86, .34)], ["prateleira_despensa_baixa", Vector2(5.93, .34), Vector2(6.35, .31)],
		["prateleira_despensa_media", Vector2(7.18, .31), Vector2(7.66, .65)], ["prateleira_despensa_alta", Vector2(7.66, 1.65), Vector2(7.22, 2.22)]],
	[["mesa_da_vo", Vector2(1.4, 2.55), Vector2(2.1, 2.58)]],
	[["guarda_corpo", Vector2(6.8, 5.9), Vector2(6.8, 6.42)], ["viga_varanda", Vector2(6.8, 6.42), Vector2(6.8, 5.86)]],
	[["tanque", Vector2(1.45, 8.85), Vector2(.55, 8.85)], ["muro_quintal", Vector2(.52, 8.85), Vector2(.09, 8.85)]],
]
# varanda, cozinha, despensa, volta, varanda, degraus, volta no quintal e subida
const ROTA := [Vector2(4.375, 5.2), Vector2(4.375, 4.2), Vector2(4.6, 3.4), Vector2(4.7, 1.55), Vector2(5.2, 1.2), Vector2(6.3, 1.2), Vector2(7.0, 1.5), Vector2(6.3, 1.2), Vector2(5.2, 1.2),
	Vector2(4.2, 1.75), Vector2(4.2, 3.7), Vector2(2.6, 3.9), Vector2(1.3, 3.55), Vector2(1.3, 1.55), Vector2(1.3, 3.55), Vector2(2.6, 3.9), Vector2(4.4, 3.8), Vector2(4.375, 4.5), Vector2(4.375, 5.2),
	Vector2(1.6, 5.55), Vector2(7.2, 5.6), Vector2(4.05, 5.6), Vector2(4.05, 7.4), Vector2(1.6, 8.0), Vector2(1.5, 10.1), Vector2(4.5, 9.95), Vector2(7.5, 9.95), Vector2(10.0, 9.4), Vector2(10.3, 8.2), Vector2(9.0, 7.3),
	Vector2(4.05, 7.4), Vector2(4.05, 5.6)]
var erros: Array[String] = []
var fase: Dictionary
var cena: Node3D

func raio(de: Vector3, ate: Vector3) -> Dictionary:
	return get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(de, ate))

func _ready():
	fase = JSON.parse_string(FileAccess.get_file_as_string("res://levels.json")).levels[1]
	var gatas = JSON.parse_string(FileAccess.get_file_as_string("res://characters.json")).characters
	cena = load("res://levels/level2_casa_da_vo/level2_casa_da_vo.tscn").instantiate()
	add_child(cena)
	for i in 3: await get_tree().physics_frame
	for n in cena.find_children("*", "", true, false):
		for p in fase.forbidden_names:
			if p in String(n.name): erros.append("nome proibido: " + n.name)
	var piso := {}
	for r in fase.rooms:
		piso[r.id] = r.floor_y
		if not cena.has_node("comodos/" + r.id): erros.append("sem cômodo " + r.id)
	for h in fase.hazards:
		if not cena.has_node("perigos/" + h.id): erros.append("sem perigo " + h.id)
	var tampos := 0
	var alturas := {}
	for c in fase.climbables:
		alturas[c.id] = piso[c.room] + c.top_m
		var achou := cena.get_node("colisores").find_children(c.id + "*", "StaticBody3D", true, false)
		if achou.is_empty(): erros.append("sem colisor " + c.id); continue
		var melhor := 99.0
		for corpo in achou:  # desce um raio em vários pontos do tampo
			var f: CollisionShape3D = corpo.find_children("*", "CollisionShape3D", true, false).front()
			var caixa: AABB = f.global_transform * f.shape.get_debug_mesh().get_aabb()
			var m := caixa.get_center()
			for d in [Vector2(0, 0), Vector2(.3, .3), Vector2(-.3, -.3), Vector2(.42, 0), Vector2(0, .42), Vector2(-.42, 0), Vector2(0, -.42)]:
				var q := Vector3(m.x + d.x * caixa.size.x, caixa.end.y + .06, m.z + d.y * caixa.size.z)
				var r := raio(q, q - Vector3(0, .5, 0))
				if r and r.collider == corpo: melhor = minf(melhor, absf(r.position.y - alturas[c.id]))
		if melhor <= .01: tampos += 1
		else: erros.append("tampo fora da altura: %s (erro %.3f m)" % [c.id, melhor])
	print("VALIDA tampos na altura: ", tampos, " de ", fase.climbables.size())
	var apoiados := 0
	for p in fase.props:
		var corpo: RigidBody3D = cena.get_node_or_null("objetos/" + p.id)
		if corpo == null: erros.append("sem objeto " + p.id); continue
		var o := corpo.global_position + Vector3(0, .03, 0)
		var par := PhysicsRayQueryParameters3D.create(o, o - Vector3(0, .08, 0))
		par.exclude = [corpo.get_rid()]
		var r := get_world_3d().direct_space_state.intersect_ray(par)
		if r and absf(r.position.y - corpo.global_position.y) <= .02 and corpo.freeze: apoiados += 1
		else: erros.append("objeto sem apoio: %s (%s)" % [p.id, r.get("position", "vazio")])
	print("VALIDA objetos apoiados e congelados: ", apoiados, " de ", fase.props.size())
	marcadores()
	rotas_de_voo()
	fresta(gatas)
	# porta emperrada aberta, como depois do puzzle
	cena.get_node("porta_da_despensa").rotation.y = deg_to_rad(-100)
	for i in 3: await get_tree().physics_frame
	for g in gatas:
		await anda(g)
		await pula(g, alturas)
	for e in erros: print("ERRO ", e)
	print("VALIDA ", "OK" if erros.is_empty() else "%d erro(s)" % erros.size())
	get_tree().quit(0 if erros.is_empty() else 1)

func marcadores():
	var m := cena.get_node("marcadores")
	var baratas := m.get_node("baratas").get_child_count()
	if baratas != int(fase.enemy_total): erros.append("baratas: %d" % baratas)
	for n in ["gatas/spawn_ziluzinha", "gatas/spawn_bilili", "gatas/vitoria_ziluzinha", "gatas/vitoria_bilili", "itens/caixa_de_areia", "itens/tigela_1", "itens/tigela_2", "itens/petisco_dourado", "checkpoints/checkpoint_varanda", "checkpoints/checkpoint_despensa"]:
		if not m.has_node(n): erros.append("sem marcador " + n)
	var petisquinhos := m.get_node("itens").find_children("petisquinho_*", "Marker3D", true, false).size()
	if petisquinhos != int(fase.items.petisquinhos): erros.append("petisquinhos: %d" % petisquinhos)
	print("VALIDA marcadores: ", baratas, " baratas, ", petisquinhos, " petisquinhos, ", m.find_children("*", "Marker3D", true, false).size(), " no total")

func rotas_de_voo():
	var q := PhysicsShapeQueryParameters3D.new()
	q.shape = SphereShape3D.new()
	q.shape.radius = .20
	var rotas := cena.get_node("marcadores/rotas").get_children()
	for r: Path3D in rotas:
		var comp := r.curve.get_baked_length()
		var bate := {}
		var s := 0.0
		while s < comp:
			q.transform.origin = r.curve.sample_baked(s)
			for h in get_world_3d().direct_space_state.intersect_shape(q, 4): bate[String(h.collider.name)] = true
			s += .08
		if bate: erros.append("%s bate em %s" % [r.name, bate.keys()])
		var spawn: Marker3D = cena.get_node("marcadores/baratas/" + r.get_meta("barata"))
		if r.curve.get_point_position(0).distance_to(spawn.position) > .05: erros.append("%s não começa no spawn" % r.name)
		print("VALIDA ", r.name, ": %.1f m de voo, %s" % [comp, "livre" if bate.is_empty() else "obstruída"])
	var voadoras := 0
	for e in fase.enemies:
		if e.enemy_id == "barata_voadora": voadoras += int(e.count)
	if rotas.size() != voadoras: erros.append("rotas de voo: %d de %d" % [rotas.size(), voadoras])

func fresta(gatas: Array):
	# o corpo rastejante da Zilu (0,22 m de altura) cabe na fresta e o da Belinha não
	for g in gatas:
		var q := PhysicsShapeQueryParameters3D.new()
		q.shape = BoxShape3D.new()
		q.shape.size = Vector3(.30, .20, g.stats.collider_half_width_m * 2)
		q.transform.origin = Vector3(5.5, .11, 2.085)
		var bate := not get_world_3d().direct_space_state.intersect_shape(q).is_empty()
		print("VALIDA fresta da despensa: ", g.name, " ", "não passa" if bate else "passa")
		if bate == (g.id == "ziluzinha"): erros.append("fresta errada para " + g.id)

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
	for i in ROTA.size():
		if not await vai(c, g.stats, ROTA[i]):
			erros.append("%s parou em %s a caminho de %s" % [g.name, c.position.snappedf(.01), ROTA[i]])
			c.position = Vector3(ROTA[i].x, c.position.y + .05, ROTA[i].y)
		if c.position.y < -.36: erros.append(g.name + " atravessou o piso"); break
	print("VALIDA ", g.name, " percorreu ", ROTA.size(), " pontos, terminou em ", c.position.snappedf(.01))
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
		var chao: float = -.3 if cadeia[0][0] == "tanque" else 0.0
		c.global_position = Vector3(cadeia[0][1].x, chao + .03, cadeia[0][1].y)
		c.velocity = Vector3.ZERO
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
	print("VALIDA ", g.name, " pulou em ", feitos, " de ", fase.climbables.size(), " apoios", "" if barrados.is_empty() else ", barrada em %s" % [barrados])
