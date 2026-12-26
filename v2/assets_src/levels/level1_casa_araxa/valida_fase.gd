extends Node3D
# Confere a Fase 1 com a física ligada: ids do levels.json, altura de cada tampo, objetos apoiados e as duas gatas andando pela casa.
const G := 12.5
var erros: Array[String] = []
var fase: Dictionary
var cena: Node3D

func raio(de: Vector3, ate: Vector3, mascara := 0xFFFFFFFF) -> Dictionary:
	return get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(de, ate, mascara))

func _ready():
	fase = JSON.parse_string(FileAccess.get_file_as_string("res://levels.json")).levels[0]
	var gatas = JSON.parse_string(FileAccess.get_file_as_string("res://characters.json")).characters
	cena = load("res://levels/level1_casa_araxa/level1_casa_araxa.tscn").instantiate()
	add_child(cena)
	for i in 3: await get_tree().physics_frame
	var nos := cena.find_children("*", "", true, false)
	var nomes := {}
	for n in nos: nomes[String(n.name)] = n
	for n in nomes:
		for p in fase.forbidden_names:
			if p in n: erros.append("nome proibido: " + n)
	var piso := {}
	for r in fase.rooms:
		piso[r.id] = r.floor_y
		if not cena.has_node("comodos/" + r.id): erros.append("sem cômodo " + r.id)
	var tampos := 0
	for c in fase.climbables:
		var achou := cena.get_node("colisores").find_children(c.id + "*", "StaticBody3D", true, false)
		if achou.is_empty(): erros.append("sem colisor " + c.id); continue
		var ok := false
		for corpo in achou:  # desce um raio no meio do tampo
			var f: CollisionShape3D = corpo.find_children("*", "CollisionShape3D", true, false).front()
			var caixa: AABB = f.global_transform * f.shape.get_debug_mesh().get_aabb()
			var m := caixa.get_center()
			for d in [Vector2(0, 0), Vector2(.3, .3), Vector2(-.3, -.3), Vector2(.42, 0), Vector2(0, .42), Vector2(-.42, 0), Vector2(0, -.42)]:
				var q := Vector3(m.x + d.x * caixa.size.x, caixa.end.y + .06, m.z + d.y * caixa.size.z)
				var r := raio(q, q - Vector3(0, .5, 0))
				if r and r.collider == corpo and absf(r.position.y - piso[c.room] - c.top_m) <= .01: ok = true
		if ok: tampos += 1
		else: erros.append("tampo fora da altura: " + c.id)
	print("VALIDA tampos na altura: ", tampos, " de ", fase.climbables.size())
	var apoiados := 0
	for p in fase.props:
		var corpo: RigidBody3D = cena.get_node_or_null("objetos/" + p.id)
		if corpo == null: erros.append("sem objeto " + p.id); continue
		var o := corpo.global_position + Vector3(0, .03, 0)
		var par := PhysicsRayQueryParameters3D.create(o, o - Vector3(0, .08, 0))
		par.exclude = [corpo.get_rid()]
		var r := get_world_3d().direct_space_state.intersect_ray(par)
		if r and absf(r.position.y - corpo.global_position.y) <= .02: apoiados += 1
		else: erros.append("objeto sem apoio: %s (%s)" % [p.id, r.get("position", "vazio")])
	print("VALIDA objetos apoiados: ", apoiados, " de ", fase.props.size())
	var baratas := cena.get_node("marcadores/baratas").get_child_count()
	print("VALIDA marcadores: ", baratas, " baratas, ", cena.get_node("marcadores").find_children("*", "Marker3D", true, false).size(), " no total")
	if baratas != int(fase.enemy_total): erros.append("baratas: %d" % baratas)
	bloco_removido()
	await passagem(gatas)
	for g in gatas: await anda(g)
	for e in erros: print("ERRO ", e)
	print("VALIDA ", "OK" if erros.is_empty() else "%d erro(s)" % erros.size())
	get_tree().quit(0 if erros.is_empty() else 1)

func bloco_removido():
	# o lugar do bloco da v1 precisa estar vazio até a altura da gata
	var r = fase.removed_elements[0]
	var q := PhysicsShapeQueryParameters3D.new()
	q.shape = BoxShape3D.new()
	q.shape.size = Vector3(r.size_m[0], r.size_m[1] - .05, r.size_m[2])
	q.transform.origin = Vector3(r.center_m[0], r.size_m[1] / 2 + .04, r.center_m[2])
	var h := get_world_3d().direct_space_state.intersect_shape(q)
	print("VALIDA espaço entre a porta da rua e a sala: ", "livre" if h.is_empty() else str(h.map(func(x): return x.collider.name)))
	if h: erros.append("há algo no lugar do bloco removido")

func passagem(gatas: Array):
	# porta emperrada: o corpo rastejante da Zilu (0,22 m de altura) cabe na passagem e o da Belinha não
	for g in gatas:
		var s: Dictionary = g.stats
		var q := PhysicsShapeQueryParameters3D.new()
		q.shape = BoxShape3D.new()
		q.shape.size = Vector3(s.collider_half_width_m * 2, .20, .30)
		q.transform.origin = Vector3(5.532 + .418, 2.912 + .11, 2.4)
		var bate := not get_world_3d().direct_space_state.intersect_shape(q).is_empty()
		print("VALIDA passagem de gato: ", g.name, " ", "não passa" if bate else "passa")
		if bate == (g.id == "ziluzinha"): erros.append("passagem errada para " + g.id)

func anda(g: Dictionary):
	var s: Dictionary = g.stats
	var c := CharacterBody3D.new()
	var f := CollisionShape3D.new()
	f.shape = CapsuleShape3D.new()
	f.shape.radius = s.collider_half_width_m
	f.shape.height = s.collider_height_m
	f.position.y = s.collider_height_m / 2
	c.add_child(f)
	c.floor_max_angle = deg_to_rad(50)
	c.floor_snap_length = .15
	add_child(c)
	c.global_position = Vector3(3.0, .05, 3.0)
	# sala, porta da rua, cozinha, volta, escada, corredor e os dois quartos
	var rota := [Vector2(4.4, 3.0), Vector2(4.95, 6.2), Vector2(5.77, 6.5), Vector2(4.6, 2.35), Vector2(7.3, 2.35), Vector2(7.6, 5.6), Vector2(10.9, 5.6), Vector2(10.9, 2.0), Vector2(7.6, 2.35), Vector2(5.0, 2.35),
		Vector2(1.0, 1.7), Vector2(1.0, .55), Vector2(5.9, .55), Vector2(6.3, 1.3), Vector2(8.97, 1.3), Vector2(8.97, 3.4), Vector2(10.3, 4.2), Vector2(8.97, 3.4), Vector2(8.97, 1.3), Vector2(3.37, 1.75), Vector2(3.37, 3.2), Vector2(1.6, 3.9), Vector2(1.2, 5.8)]
	var inicio := Time.get_ticks_msec()
	for i in rota.size():
		var n := 0
		while Vector2(c.position.x, c.position.z).distance_to(rota[i]) > .12:
			var d: Vector2 = (rota[i] - Vector2(c.position.x, c.position.z)).normalized() * s.speed_mps
			c.velocity = Vector3(d.x, 0 if c.is_on_floor() else c.velocity.y - G / 60, d.y)
			c.move_and_slide()
			await get_tree().physics_frame
			n += 1
			if n > 400:
				erros.append("%s parou em %s a caminho de %s" % [g.name, c.position.snappedf(.01), rota[i]])
				break
		if c.position.y < -.1: erros.append(g.name + " atravessou o piso"); break
	print("VALIDA ", g.name, " percorreu ", rota.size(), " pontos, terminou em ", c.position.snappedf(.01))
	c.queue_free()
