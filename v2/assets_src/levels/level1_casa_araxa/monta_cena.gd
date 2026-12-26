extends SceneTree
# Monta level1_casa_araxa.tscn a partir dos GLBs, do levels.json e das medidas do Blender. Roda sem interface.
const RAIZ := "res://levels/level1_casa_araxa/"
const PETISQUINHOS := [[3.4, 0, 2.2], [1.0, 0, 6.6], [5.7, 0, 1.9], [2.45, .435, 4.1], [7.4, 0, 5.9], [9.1, .765, 4.95], [8.1, .9, .35], [10.8, 0, 3.3], [.7, 2.9, .9],
	[10.9, 2.9, 1.7], [3.3, 3.455, 4.4], [4.2, 2.9, 6.6], [5.0, 2.9, 3.0], [8.0, 2.9, 5.7], [9.4, 3.68, 6.74], [7.87, 4.0, 6.45]]  # posições da v1
const COR_LUZ := Color(1, .87, .70)
var fase: Dictionary
var medidas: Dictionary
var raiz := Node3D.new()

func no(tipo: Node, nome: String, pai: Node) -> Node:
	tipo.name = nome
	pai.add_child(tipo)
	tipo.owner = raiz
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

func _initialize():
	var dados = JSON.parse_string(FileAccess.get_file_as_string("res://levels.json"))
	fase = dados.levels[0]
	medidas = JSON.parse_string(FileAccess.get_file_as_string("res://medidas.json"))
	raiz.name = "level1_casa_araxa"
	raiz.set_meta("level_id", fase.id)
	instancia(RAIZ + "level1_casa.glb", "casa", raiz)
	instancia(RAIZ + "level1_leves.glb", "leves", raiz)
	instancia(RAIZ + "level1_exterior.glb", "exterior", raiz)
	instancia(RAIZ + "level1_colisores.glb", "colisores", raiz)
	porta()
	custo()
	luz()
	objetos(dados.prop_types)
	itens()
	comodos()
	marcadores()
	var lm: LightmapGI = no(LightmapGI.new(), "lightmap", raiz)
	lm.quality = int(medidas.get("qualidade", 1))
	lm.bounces = 4
	lm.bounce_indirect_energy = 1.25
	lm.interior = false
	lm.texel_scale = 1.0
	lm.generate_probes_subdiv = LightmapGI.GENERATE_PROBES_SUBDIV_8
	lm.environment_mode = LightmapGI.ENVIRONMENT_MODE_SCENE
	lm.denoiser_strength = .1
	var arq := RAIZ + "level1_casa_araxa.lmbake"
	if not FileAccess.file_exists(arq): ResourceSaver.save(LightmapGIData.new(), arq)
	lm.light_data = load(arq)
	var cena := PackedScene.new()
	var e := cena.pack(raiz)
	if e == OK: e = ResourceSaver.save(cena, RAIZ + "level1_casa_araxa.tscn")
	print("MONTA ", "OK" if e == OK else "ERRO %d" % e, ", ", raiz.find_children("*", "", true, false).size(), " nós")
	raiz.free()
	quit(e)

func porta():
	# corpo próprio: na Etapa D o puzzle gira este nó pela dobradiça
	var p: AnimatableBody3D = no(AnimatableBody3D.new(), "porta_do_banheiro", raiz)
	p.position = Vector3(5.532, 2.912, 2.4)
	instancia(RAIZ + "porta_do_banheiro.glb", "folha", p)
	for i in medidas.porta.size():
		var c = medidas.porta[i]
		caixa(p, "forma_%d" % (i + 1), Vector3(c[0], c[1], c[2]), Vector3(c[3], c[4], c[5]))

func custo():
	# só projeta sombra o que o sol alcança. O resto já tem a sombra das lâmpadas no lightmap
	raiz.set_editable_instance(raiz.get_node("casa"), true)
	raiz.set_editable_instance(raiz.get_node("exterior"), true)
	for m in raiz.get_node("casa").find_children("*", "MeshInstance3D", true, false):
		if String(m.name) in ["arq_banheiro", "banheiro_loucas", "corredor_moveis", "cozinha_bancada", "fogao", "geladeira_branca", "armarios_aereos", "cozinha_objetos", "tapete_sala", "arranhador", "escada_ceramica"]:
			m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	for m in raiz.get_node("exterior").find_children("*", "MeshInstance3D", true, false):
		m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF  # as árvores tapariam o sol das janelas
		m.sorting_offset = -60  # desenha por último: as paredes já descartam quase tudo
	var v := PackedVector3Array()
	var idx := PackedInt32Array()
	for c in medidas.oclusores:  # paredes e lajes, 2 cm mais finas, escondem o que está atrás
		var a := Vector3(c[0], c[1], c[2]) + Vector3.ONE * .02
		var b := Vector3(c[3], c[4], c[5]) - Vector3.ONE * .02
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
	ceu.sky_top_color = Color(.36, .50, .70)
	ceu.sky_horizon_color = Color(.98, .78, .55)
	ceu.sky_curve = .16
	ceu.ground_horizon_color = Color(.80, .63, .45)
	ceu.ground_bottom_color = Color(.34, .29, .22)
	ceu.sun_angle_max = 12
	ceu.energy_multiplier = 1.7
	env.sky = Sky.new()
	env.sky.sky_material = ceu
	env.sky.radiance_size = Sky.RADIANCE_SIZE_128
	env.background_mode = Environment.BG_SKY
	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env.reflected_light_source = Environment.REFLECTION_SOURCE_DISABLED  # dentro de casa só as sondas refletem
	env.tonemap_mode = Environment.TONE_MAPPER_ACES
	env.tonemap_exposure = 1.0
	env.tonemap_white = 6.0
	env.glow_enabled = true
	env.glow_intensity = .35
	env.glow_bloom = .02
	env.glow_hdr_threshold = 1.1
	var we: WorldEnvironment = no(WorldEnvironment.new(), "ambiente", pasta)
	we.environment = env
	# sol de fim de tarde: entra pela frente (z = 7) e pelo oeste (x = 0). Só o indireto vai para o lightmap
	var sol: DirectionalLight3D = no(DirectionalLight3D.new(), "sol", pasta)
	sol.look_at_from_position(Vector3(-6, 6.3, 13), Vector3(0, 0, 5), Vector3.UP)
	sol.position = Vector3(6, 9, 12)
	sol.light_color = Color(1, .85, .64)
	sol.light_energy = 3.2
	sol.light_indirect_energy = 1.3
	sol.light_bake_mode = Light3D.BAKE_DYNAMIC
	sol.shadow_enabled = true
	sol.shadow_blur = .55
	sol.shadow_bias = .09
	sol.shadow_normal_bias = 2.2
	sol.directional_shadow_mode = DirectionalLight3D.SHADOW_ORTHOGONAL
	sol.directional_shadow_max_distance = 14
	for l in medidas.luzes:
		var o: OmniLight3D = no(OmniLight3D.new(), l[0], pasta)
		o.position = Vector3(l[1], l[2], l[3])
		o.light_color = COR_LUZ
		o.light_energy = 1.45 if not "abajur" in l[0] else .5
		o.omni_range = 7.0 if not "abajur" in l[0] else 2.4
		o.omni_attenuation = 1.1
		o.light_size = .12
		o.light_bake_mode = Light3D.BAKE_STATIC
	for r in fase.rooms:
		var b = r.bounds_m
		var s: ReflectionProbe = no(ReflectionProbe.new(), "reflexo_" + r.id, pasta)
		var alto := 2.7
		s.size = Vector3(b[2] - b[0] + .1, alto + .1, b[3] - b[1] + .1)
		s.position = Vector3((b[0] + b[2]) / 2.0, r.floor_y + alto / 2.0, (b[1] + b[3]) / 2.0)
		s.box_projection = true
		s.interior = true
		s.update_mode = ReflectionProbe.UPDATE_ONCE
		s.max_distance = 14
		s.blend_distance = .01  # com mistura larga, o piso rente à caixa refletia o céu
		s.intensity = .62 if r.id == "banheiro" else .40  # a sonda soma lightmap e lâmpadas: sem isto o reflexo sai mais claro que o cômodo
		s.ambient_mode = ReflectionProbe.AMBIENT_DISABLED
		if r.id == "banheiro": s.origin_offset = Vector3(.85, .25, -1.35)  # perto do espelho: a imagem fica coerente
		else: s.origin_offset = Vector3(0, -.15, 0)

func objetos(tipos: Dictionary):
	var pasta := no(Node3D.new(), "objetos", raiz)
	for p in fase.props:
		var f = medidas.props[p.id]
		var t = tipos[p.type]
		var c: RigidBody3D = no(RigidBody3D.new(), p.id, pasta)
		c.position = v3(p.get("position", f.get("posicao", [0, 0, 0])))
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
			"esfera":
				s.shape = SphereShape3D.new()
				s.shape.radius = f.raio
			"caixa":
				s.shape = BoxShape3D.new()
				s.shape.size = v3(f.tam)
		s.position.y = f.alto / 2.0

func itens():
	var pasta := no(Node3D.new(), "itens", raiz)
	var areia := instancia("res://items/caixa_areia.glb", "caixa_de_areia", pasta)
	areia.position = v3(fase.items.caixa_de_areia[0].position)
	areia.rotation.y = -PI / 2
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
		caixa(a, "limite", Vector3(b[0], r.floor_y, b[1]), Vector3(b[2], r.floor_y + 2.7, b[3]))

func marcadores():
	var m := no(Node3D.new(), "marcadores", raiz)
	var g := no(Node3D.new(), "gatas", m)
	var ini := v3(fase.start.position)
	marca("spawn_ziluzinha", g, ini, {"character": "ziluzinha"}, 70)
	marca("spawn_bilili", g, ini + Vector3(.55, 0, .35), {"character": "bilili"}, 70)
	marca("vitoria_ziluzinha", g, v3(fase.victory_spots.ziluzinha.position), {"character": "ziluzinha", "on": "sofa_encosto"}, 90)
	marca("vitoria_bilili", g, v3(fase.victory_spots.bilili.position), {"character": "bilili", "on": "chao"}, 60)
	var c := no(Node3D.new(), "checkpoints", m)
	marca("checkpoint_sala", c, ini)
	marca("checkpoint_corredor", c, Vector3(6.3, 2.92, 1.3))
	var b := no(Node3D.new(), "baratas", m)
	var n := 0
	for e in fase.enemies:
		for p in e.positions:
			n += 1
			marca("%s_%02d" % [e.enemy_id, n], b, v3(p), {"enemy_id": e.enemy_id, "room": e.room})
	var i := no(Node3D.new(), "itens", m)
	marca("caixa_de_areia", i, v3(fase.items.caixa_de_areia[0].position))
	for k in fase.items.tigelas.size(): marca("tigela_%d" % (k + 1), i, v3(fase.items.tigelas[k].position))
	marca("petisco_dourado", i, Vector3(1.45, 5.0, 2.80), {"room": "quarto_casal", "on": "guarda_roupa"})
	for k in PETISQUINHOS.size(): marca("petisquinho_%02d" % (k + 1), i, v3(PETISQUINHOS[k]))
	var o := no(Node3D.new(), "objetos", m)
	for p in fase.props: marca(p.id, o, v3(p.get("position", medidas.props[p.id].get("posicao", [0, 0, 0]))), {"prop_type": p.type})
	var z := no(Node3D.new(), "puzzles", m)
	marca("porta_do_banheiro_passagem", z, Vector3(5.95, 2.91, 2.10), {"character": "ziluzinha", "ability": "passagem_estreita"})
	marca("porta_do_banheiro_trinco", z, Vector3(5.75, 2.91, 2.72), {"character": "ziluzinha"})
	marca("porta_do_banheiro_empurrao", z, Vector3(6.10, 2.91, 1.95), {"character": "bilili", "ability": "empurrao_pesado"})
