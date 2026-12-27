extends SceneTree
# Monta level3_apartamento.tscn e robo_aspirador.tscn a partir dos GLBs, do levels.json e das medidas do Blender. Sem interface.
const RAIZ := "res://levels/level3_apartamento/"
const PETISQUINHOS := [[.55, 0, 2.0], [2.0, 0, 3.3], [2.1, .30, 1.62], [4.7, 0, .9], [5.2, 0, 3.7], [1.3, 0, 5.05], [5.6, 0, 5.05], [9.75, 0, 5.05],
	[6.75, 0, 3.6], [9.45, .90, .30], [5.85, 0, .3], [3.9, 0, 6.2], [1.5, 0, 6.2], [.5, .75, 7.95], [8.6, .60, 7.0], [5.9, .001, 7.6]]
# laços de voo, dentro dos corredores aéreos livres. O primeiro ponto é o spawn da barata
const ROTAS_VOADORAS := [
	[[4.4, 1.5, 1.8], [3.6, 1.85, 2.6], [4.6, 1.4, 3.5], [5.0, 1.8, 2.4]],
	[[1.2, 1.4, 1.6], [2.2, 1.9, 2.4], [1.2, 1.6, 3.2], [.6, 1.9, 2.3]],
	[[1.6, 1.5, 8.0], [2.3, 1.9, 6.8], [3.3, 1.6, 7.9], [2.2, 1.3, 8.5]],
	[[7.4, 1.5, 6.9], [6.9, 1.9, 7.8], [7.9, 1.7, 8.35], [8.6, 1.85, 6.6]],
]
# ronda do robô: sala, corredor, escritório, corredor, sala
const ROTA_ROBO := [[3.3, 3.4], [4.25, 3.6], [4.25, 5.03], [2.65, 5.03], [2.65, 6.5], [3.35, 7.0], [3.35, 7.95], [2.3, 7.95], [2.3, 6.7], [2.65, 6.2], [2.65, 5.08], [4.25, 5.08], [4.25, 3.6], [4.0, 3.2]]
var fase: Dictionary
var medidas: Dictionary
var raiz := Node3D.new()
var dono: Node = raiz

func no(tipo: Node, nome: String, pai: Node) -> Node:
	tipo.name = nome
	pai.add_child(tipo)
	tipo.owner = dono
	return tipo

func v3(a) -> Vector3:
	return Vector3(a[0], a[1], a[2])

func instancia(caminho: String, nome: String, pai: Node) -> Node3D:
	return no(load(caminho).instantiate(PackedScene.GEN_EDIT_STATE_INSTANCE), nome, pai)  # guarda só o que difere do GLB

func marca(nome: String, pai: Node, pos: Vector3, metas := {}, giro := 0.0) -> Marker3D:
	var m: Marker3D = no(Marker3D.new(), nome, pai)
	m.position = pos
	m.rotation.y = deg_to_rad(giro)
	m.gizmo_extents = .15
	for k in metas: m.set_meta(k, metas[k])
	return m

func caixa(pai: Node, nome: String, a: Vector3, b: Vector3) -> CollisionShape3D:
	var c: CollisionShape3D = no(CollisionShape3D.new(), nome, pai)
	c.shape = BoxShape3D.new()
	c.shape.size = (b - a).abs()
	c.position = (a + b) / 2
	return c

func formas(corpo: Node, caixas: Array) -> void:
	for i in caixas.size():
		var c = caixas[i]
		caixa(corpo, "forma_%d" % (i + 1), Vector3(c[0], c[1], c[2]), Vector3(c[3], c[4], c[5]))

func salva(no_raiz: Node, arquivo: String) -> int:
	var cena := PackedScene.new()
	var e := cena.pack(no_raiz)
	return e if e != OK else ResourceSaver.save(cena, RAIZ + arquivo)

func _initialize():
	var dados = JSON.parse_string(FileAccess.get_file_as_string("res://levels.json"))
	for f in dados.levels:
		if f.id == "fase3_apartamento_moderno": fase = f
	medidas = JSON.parse_string(FileAccess.get_file_as_string("res://medidas.json"))
	var erro := robo()
	raiz.name = "level3_apartamento"
	raiz.set_meta("level_id", fase.id)
	for g in ["casa", "leves", "exterior"]:
		instancia(RAIZ + "level3_%s.glb" % g, g, raiz)
	colisores()
	moveis_soltos()
	custo()
	luz()
	objetos(dados.prop_types)
	itens()
	comodos()
	navegacao()
	marcadores()
	var lm: LightmapGI = no(LightmapGI.new(), "lightmap", raiz)
	lm.quality = 1
	lm.bounces = 4
	lm.bounce_indirect_energy = 1.2
	lm.interior = false
	lm.generate_probes_subdiv = LightmapGI.GENERATE_PROBES_SUBDIV_8
	lm.environment_mode = LightmapGI.ENVIRONMENT_MODE_SCENE
	lm.denoiser_strength = .1
	# sondas extras onde ficam a porta e a base do robô, que se movem e não entram no lightmap
	var k := 0
	for q in [Vector3(8.0, .3, 5.15), Vector3(8.0, 1.2, 5.15), Vector3(8.8, 1.2, 5.95), Vector3(8.8, .3, 5.95), Vector3(9.2, 1.2, 5.8)]:
		k += 1
		var sonda: LightmapProbe = no(LightmapProbe.new(), "sonda_%d" % k, raiz)
		sonda.position = q
	var arq := RAIZ + "level3_apartamento.lmbake"
	if not FileAccess.file_exists(arq): ResourceSaver.save(LightmapGIData.new(), arq)
	lm.light_data = load(arq)
	var e := salva(raiz, "level3_apartamento.tscn")
	print("MONTA ", "OK" if e == OK and erro == OK else "ERRO %d %d" % [e, erro], ", ", raiz.find_children("*", "", true, false).size(), " nós")
	raiz.free()
	quit(e + erro)

# o robô é um ator à parte: a Etapa D o move pelo Path3D, como plataforma e obstáculo
func robo() -> int:
	var r := AnimatableBody3D.new()
	r.name = "robo_aspirador"
	dono = r
	instancia(RAIZ + "robo_aspirador.glb", "modelo", r)
	var s: CollisionShape3D = no(CollisionShape3D.new(), "forma", r)
	s.shape = CylinderShape3D.new()
	s.shape.radius = .20
	s.shape.height = .12
	s.position.y = .07
	var e := salva(r, "robo_aspirador.tscn")
	r.free()
	dono = raiz
	return e

# um corpo por id lógico, com o nome igual ao id. Os apoios levam os dados do levels.json
func colisores():
	var pasta := no(Node3D.new(), "colisores", raiz)
	var apoios := {}
	for c in fase.climbables: apoios[c.id] = c
	for id in medidas.colisores:
		var corpo: StaticBody3D = no(StaticBody3D.new(), id, pasta)
		corpo.set_meta("id", id)
		if apoios.has(id):
			var c = apoios[id]
			corpo.add_to_group("climbable", true)
			for k in ["room", "top_m", "from", "access"]: corpo.set_meta(k, c[k])
		formas(corpo, medidas.colisores[id])

func moveis_soltos():
	# porta emperrada em corpo próprio, com a origem na dobradiça
	var porta: AnimatableBody3D = no(AnimatableBody3D.new(), "porta_do_quarto", raiz)
	porta.position = Vector3(8.447, .006, 5.6)
	instancia(RAIZ + "porta_do_quarto.glb", "folha", porta)
	caixa(porta, "forma", Vector3(-.895, 0, -.021), Vector3(0, 2.06, .021))
	var base: AnimatableBody3D = no(AnimatableBody3D.new(), "robo_base", raiz)
	base.position = Vector3(8.15, 0, 5.39)
	instancia(RAIZ + "robo_base.glb", "modelo", base)
	formas(base, medidas.base)
	var perigos := no(Node3D.new(), "perigos", raiz)
	for h in fase.hazards:
		var r := instancia(RAIZ + "%s.tscn" % h.id, h.id, perigos)
		r.position = Vector3(ROTA_ROBO[0][0], 0, ROTA_ROBO[0][1])
		for k in ["damage", "speed_mps"]: r.set_meta(k, h[k])
		r.set_meta("rota", "rota_" + h.id)
		var p: Path3D = no(Path3D.new(), "rota_" + h.id, perigos)
		p.curve = Curve3D.new()
		for q in ROTA_ROBO + [ROTA_ROBO[0]]: p.curve.add_point(Vector3(q[0], 0, q[1]))

func custo():
	# só projeta sombra o que o sol alcança (sala e cozinha). O resto já tem a sombra das lâmpadas no lightmap
	for g in ["casa", "exterior"]: raiz.set_editable_instance(raiz.get_node(g), true)
	for m in raiz.get_node("casa").find_children("*", "MeshInstance3D", true, false):
		if not String(m.name) in ["arq_apartamento", "sala_integrada", "cozinha_americana"]:
			m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	for m in raiz.get_node("exterior").find_children("*", "MeshInstance3D", true, false):
		m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		m.sorting_offset = -60  # desenha por último: as paredes já descartam quase tudo
	var v := PackedVector3Array()
	var idx := PackedInt32Array()
	for c in medidas.oclusores:  # paredes 2 cm mais finas escondem o que está atrás
		var a := Vector3(c[0], c[1], c[2]) + Vector3.ONE * .02
		var b := Vector3(c[3], c[4], c[5]) - Vector3.ONE * .02
		if b.x <= a.x or b.y <= a.y or b.z <= a.z: continue
		var k := v.size()
		for i in 8: v.append(Vector3(b.x if i & 1 else a.x, b.y if i & 2 else a.y, b.z if i & 4 else a.z))
		for f in [[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]]:
			for q in [0, 1, 2, 0, 2, 3]: idx.append(k + f[q])
	var o: OccluderInstance3D = no(OccluderInstance3D.new(), "oclusores", raiz)
	o.occluder = ArrayOccluder3D.new()
	o.occluder.set_arrays(v, idx)

func luz():
	var pasta := no(Node3D.new(), "iluminacao", raiz)
	var env := Environment.new()
	var ceu := ProceduralSkyMaterial.new()
	ceu.sky_top_color = Color(.55, .70, .88)
	ceu.sky_horizon_color = Color(.92, .93, .94)
	ceu.sky_curve = .12
	ceu.ground_horizon_color = Color(.80, .80, .78)
	ceu.ground_bottom_color = Color(.42, .42, .40)
	ceu.sun_angle_max = 10
	ceu.energy_multiplier = 1.35
	env.sky = Sky.new()
	env.sky.sky_material = ceu
	env.sky.radiance_size = Sky.RADIANCE_SIZE_128
	env.background_mode = Environment.BG_SKY
	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env.reflected_light_source = Environment.REFLECTION_SOURCE_DISABLED  # só as sondas refletem: o céu não azula nada
	env.tonemap_mode = Environment.TONE_MAPPER_ACES
	env.tonemap_exposure = .95
	env.tonemap_white = 6.0
	env.glow_enabled = true
	env.glow_intensity = .40
	env.glow_bloom = .02
	env.glow_hdr_threshold = 1.1
	var we: WorldEnvironment = no(WorldEnvironment.new(), "ambiente", pasta)
	we.environment = env
	# sol de meio-dia, alto, pelo lado da sacada. Só o indireto vai para o lightmap
	var sol: DirectionalLight3D = no(DirectionalLight3D.new(), "sol", pasta)
	sol.look_at_from_position(Vector3(-5, 10, -3), Vector3(2, 0, 2), Vector3.UP)
	sol.light_color = Color(1, .97, .92)
	sol.light_energy = 2.0
	sol.light_indirect_energy = 1.3
	sol.light_bake_mode = Light3D.BAKE_DYNAMIC
	sol.shadow_enabled = true
	sol.shadow_blur = .6
	sol.shadow_bias = .09
	sol.shadow_normal_bias = 2.2
	sol.directional_shadow_mode = DirectionalLight3D.SHADOW_ORTHOGONAL
	sol.directional_shadow_max_distance = 16
	var quente := Color(1, .91, .80)
	var clara := Color(1, .97, .93)
	# nome: posição, energia, alcance, cor
	var luzes := [["sala_a", Vector3(1.7, 2.35, 2.2), .80, 4.6, quente], ["sala_b", Vector3(4.2, 2.35, 2.2), .70, 4.2, quente],
		["cozinha", Vector3(7.9, 2.35, 1.2), .80, 4.2, quente], ["lavanderia", Vector3(7.8, 2.3, 3.7), .65, 3.4, Color(.96, .97, 1)],
		["corredor_a", Vector3(1.6, 2.35, 5.05), .68, 3.2, clara], ["corredor_b", Vector3(5.0, 2.35, 5.05), .68, 3.2, clara], ["corredor_c", Vector3(8.4, 2.35, 5.05), .68, 3.2, clara],
		["escritorio", Vector3(2.3, 2.35, 7.3), .80, 4.2, quente], ["quarto", Vector3(8.0, 2.35, 7.4), .70, 4.0, quente],
		["banheiro", Vector3(5.4, 2.3, 8.0), .60, 2.8, quente], ["abajur_de_arco", Vector3(.88, 1.48, 3.40), .45, 2.2, Color(1, .80, .55)],
		["neon_do_quarto", Vector3(9.55, 1.90, 7.40), .30, 1.8, Color(1, .35, .62)], ["neon_da_sala", Vector3(1.65, 2.05, 4.20), .25, 1.6, Color(1, .35, .62)]]
	for l in medidas.luzes: luzes.append([l[0], Vector3(l[1], l[2], l[3]), .40, 2.2, Color(1, .84, .62)])
	for l in luzes:
		var o: OmniLight3D = no(OmniLight3D.new(), l[0] if String(l[0]).begins_with("luz_") else "luz_" + l[0], pasta)
		o.position = l[1]
		o.light_energy = l[2]
		o.omni_range = l[3]
		o.light_color = l[4]
		o.omni_attenuation = 1.1
		o.light_size = .12
		o.light_bake_mode = Light3D.BAKE_STATIC
	# caixa da sonda no piso (x0, z0, x1, z1) e intensidade
	var sondas := {"sala_integrada": [[0, 0, 5.5, 4.5], .42], "cozinha_americana": [[5.5, 0, 10, 3], .42], "lavanderia": [[5.5, 3, 10, 4.5], .40],
		"corredor_estreito": [[0, 4.5, 10, 5.6], .36], "escritorio": [[0, 5.6, 4.5, 9], .40], "quarto_moderno": [[4.5, 5.6, 10, 9], .40], "banheiro": [[4.55, 7.05, 6.3, 9], .50]}
	for id in sondas:
		var b = sondas[id][0]
		var s: ReflectionProbe = no(ReflectionProbe.new(), "reflexo_" + id, pasta)
		s.size = Vector3(b[2] - b[0] + .06, 2.66, b[3] - b[1] + .06)
		s.position = Vector3((b[0] + b[2]) / 2.0, 1.30, (b[1] + b[3]) / 2.0)
		s.box_projection = true
		s.interior = true
		s.update_mode = ReflectionProbe.UPDATE_ONCE
		s.max_distance = 14
		s.blend_distance = .05
		s.intensity = sondas[id][1]
		s.ambient_mode = ReflectionProbe.AMBIENT_DISABLED
		s.origin_offset = Vector3(0, -.10, 0)
		if id == "banheiro": s.reflection_mask = 1

func objetos(tipos: Dictionary):
	var pasta := no(Node3D.new(), "objetos", raiz)
	for p in fase.props:
		var f = medidas.props[p.id]
		var t = tipos[p.type]
		var c: RigidBody3D = no(RigidBody3D.new(), p.id, pasta)
		c.position = v3(p.position)
		c.rotation.y = f.get("giro", 0.0)
		c.mass = t.mass_kg
		c.freeze = true  # solto pela KnockableProp na Etapa D
		c.set_meta("prop_type", p.type)
		c.add_to_group("derrubavel", true)
		instancia(RAIZ + "props/%s.glb" % p.id, "malha", c)
		var s: CollisionShape3D = no(CollisionShape3D.new(), "forma", c)
		match f.forma:
			"cilindro":
				s.shape = CylinderShape3D.new()
				s.shape.radius = f.raio
				s.shape.height = f.alto
			"caixa":
				s.shape = BoxShape3D.new()
				s.shape.size = v3(f.tam)
		s.position.y = f.alto / 2.0

func itens():
	var pasta := no(Node3D.new(), "itens", raiz)
	var areia := instancia("res://items/caixa_areia.glb", "caixa_de_areia", pasta)
	areia.position = v3(fase.items.caixa_de_areia[0].position)
	areia.scale = Vector3.ONE * 1.25
	for i in fase.items.tigelas.size():
		var t := instancia("res://items/tigela.glb", "tigela_%d" % (i + 1), pasta)
		t.position = v3(fase.items.tigelas[i].position)
		t.scale = Vector3.ONE * 1.15

func comodos():
	var pasta := no(Node3D.new(), "comodos", raiz)
	for r in fase.rooms:
		var a: Area3D = no(Area3D.new(), r.id, pasta)
		var b = r.bounds_m
		a.set_meta("nome", r.name)
		a.monitorable = false
		caixa(a, "limite", Vector3(b[0], r.floor_y, b[1]), Vector3(b[2], r.floor_y + 2.6, b[3]))

# duas malhas: a das gatas (ativa) e a das baratas, mais baixa e fina, que passa sob os móveis.
# A das baratas fica desligada para não disputar o mesmo mapa; a Etapa D a liga num mapa próprio.
func navegacao():
	var pasta := no(Node3D.new(), "navegacao", raiz)
	for n in [["gatas", .15, .40, 1], ["baratas", .05, .10, 2]]:
		var nm := NavigationMesh.new()
		nm.cell_size = .05
		nm.cell_height = .05
		nm.agent_radius = n[1]
		nm.agent_height = n[2]
		nm.agent_max_climb = .05
		var fonte := NavigationMeshSourceGeometryData3D.new()
		var q := [Vector3(0, 0, 0), Vector3(10, 0, 0), Vector3(10, 0, 9), Vector3(0, 0, 9)]
		fonte.add_faces(PackedVector3Array([q[0], q[1], q[2], q[0], q[2], q[3]]), Transform3D())
		for id in medidas.colisores:
			if id in ["pisos", "forro"]: continue
			for c in medidas.colisores[id]:
				if c[1] >= n[2] or c[4] <= .02: continue  # passa por baixo
				fonte.add_projected_obstruction(PackedVector3Array([Vector3(c[0], 0, c[2]), Vector3(c[3], 0, c[2]), Vector3(c[3], 0, c[5]), Vector3(c[0], 0, c[5])]), -.1, c[4] + .1, false)
		NavigationServer3D.bake_from_source_geometry_data(nm, fonte)
		var reg: NavigationRegion3D = no(NavigationRegion3D.new(), "navegacao_" + n[0], pasta)
		reg.navigation_mesh = nm
		reg.navigation_layers = n[3]
		reg.enabled = n[0] == "gatas"
		print("MONTA navmesh das ", n[0], ": ", nm.get_polygon_count(), " polígonos")

func marcadores():
	var m := no(Node3D.new(), "marcadores", raiz)
	var g := no(Node3D.new(), "gatas", m)
	var ini := v3(fase.start.position)
	marca("spawn_ziluzinha", g, ini, {"character": "ziluzinha"}, 0)
	marca("spawn_bilili", g, ini + Vector3(.5, 0, -.1), {"character": "bilili"}, 0)
	for gata in ["ziluzinha", "bilili"]:
		var v = fase.victory_spots[gata]
		marca("vitoria_" + gata, g, v3(v.position), {"character": gata, "on": v.on})
	var c := no(Node3D.new(), "checkpoints", m)
	marca("checkpoint_sala_integrada", c, ini)
	marca("checkpoint_corredor_estreito", c, Vector3(5.5, 0, 5.05))
	var b := no(Node3D.new(), "baratas", m)
	var rotas := no(Node3D.new(), "rotas", m)
	var n := 0
	var voo := 0
	for e in fase.enemies:
		for p in e.positions:
			n += 1
			var nome := "%s_%02d" % [e.enemy_id, n]
			marca(nome, b, v3(p), {"enemy_id": e.enemy_id, "room": e.room})
			if e.enemy_id == "barata_voadora":
				var caminho: Path3D = no(Path3D.new(), "rota_" + nome, rotas)
				caminho.set_meta("barata", nome)
				caminho.curve = laco(ROTAS_VOADORAS[voo])
				voo += 1
	var i := no(Node3D.new(), "itens", m)
	marca("caixa_de_areia", i, v3(fase.items.caixa_de_areia[0].position))
	for k in fase.items.tigelas.size(): marca("tigela_%d" % (k + 1), i, v3(fase.items.tigelas[k].position))
	var ouro: Dictionary = fase.petiscos[2].any_of[1]
	marca("petisco_dourado", i, v3(ouro.position), {"room": ouro.room, "on": ouro.on})
	for k in PETISQUINHOS.size(): marca("petisquinho_%02d" % (k + 1), i, v3(PETISQUINHOS[k]))
	var o := no(Node3D.new(), "objetos", m)
	for p in fase.props: marca(p.id, o, v3(p.position), {"prop_type": p.type})
	var z := no(Node3D.new(), "puzzles", m)
	marca("desligar_o_robo_barrigada", z, Vector3(5.2, 0, 5.05), {"character": "bilili", "ability": "barrigada_sismica"})
	marca("desligar_o_robo_vao", z, Vector3(9.78, 0, 5.395), {"character": "ziluzinha", "ability": "passagem_estreita"})
	marca("desligar_o_robo_botao", z, Vector3(8.70, 0, 5.395), {"character": "ziluzinha"})

func laco(pontos: Array) -> Curve3D:
	var c := Curve3D.new()
	var n := pontos.size()
	for i in n + 1:
		var t: Vector3 = (v3(pontos[(i + 1) % n]) - v3(pontos[(i + n - 1) % n])) / 6.0
		c.add_point(v3(pontos[i % n]), -t, t)
	return c
