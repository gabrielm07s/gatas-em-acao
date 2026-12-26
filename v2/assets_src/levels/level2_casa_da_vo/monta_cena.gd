extends SceneTree
# Monta level2_casa_da_vo.tscn a partir dos GLBs, do levels.json e das medidas do Blender. Roda sem interface.
const RAIZ := "res://levels/level2_casa_da_vo/"
const PETISQUINHOS := [[1.1, 0, .95], [2.6, 0, 2.55], [4.9, 0, 4.0], [2.55, 1.55, .40], [2.2, .78, 2.95], [5.85, 0, 1.9], [6.9, .95, .30], [7.66, 1.55, 1.1],
	[7.0, 2.15, 2.2], [3.0, 0, 5.9], [7.6, 0, 5.9], [6.35, .435, 4.8], [1.7, -.3, 9.2], [8.6, -.3, 9.9], [11.4, -.3, 8.6], [.09, 1.6, 9.6]]
# laços de voo, dentro dos corredores aéreos livres
const ROTAS_VOADORAS := [
	[[5.4, 1.55, 5.2], [6.6, 1.80, 5.0], [7.3, 1.50, 5.45], [6.0, 1.35, 5.65], [4.6, 1.75, 5.35]],
	[[3.2, .90, 8.0], [4.6, 1.40, 8.3], [4.2, .80, 9.0], [2.6, 1.20, 8.9], [2.2, 1.50, 7.6]],
	[[9.2, 1.30, 8.4], [10.2, 1.70, 8.1], [9.9, 1.00, 9.0], [8.4, 1.45, 8.9], [8.0, 1.85, 7.7]],
]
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
	fase = dados.levels[1]
	medidas = JSON.parse_string(FileAccess.get_file_as_string("res://medidas.json"))
	raiz.name = "level2_casa_da_vo"
	raiz.set_meta("level_id", fase.id)
	for g in ["casa", "quintal", "leves", "exterior", "colisores"]:
		instancia(RAIZ + "level2_%s.glb" % g, g, raiz)
	porta()
	custo()
	luz()
	objetos(dados.prop_types)
	itens()
	comodos()
	perigos()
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
	var arq := RAIZ + "level2_casa_da_vo.lmbake"
	if not FileAccess.file_exists(arq): ResourceSaver.save(LightmapGIData.new(), arq)
	lm.light_data = load(arq)
	var cena := PackedScene.new()
	var e := cena.pack(raiz)
	if e == OK: e = ResourceSaver.save(cena, RAIZ + "level2_casa_da_vo.tscn")
	print("MONTA ", "OK" if e == OK else "ERRO %d" % e, ", ", raiz.find_children("*", "", true, false).size(), " nós")
	raiz.free()
	quit(e)

func porta():
	# porta emperrada em corpo próprio: na Etapa D o puzzle gira este nó pela dobradiça
	var p: AnimatableBody3D = no(AnimatableBody3D.new(), "porta_da_despensa", raiz)
	p.position = Vector3(5.5, .005, .77)
	instancia(RAIZ + "porta_da_despensa.glb", "folha", p)
	for i in medidas.porta.size():
		var c = medidas.porta[i]
		caixa(p, "forma_%d" % (i + 1), Vector3(c[0], c[1], c[2]), Vector3(c[3], c[4], c[5]))

func custo():
	# só projeta sombra o que o sol alcança. O resto já tem a sombra das lâmpadas no lightmap
	raiz.set_editable_instance(raiz.get_node("casa"), true)
	raiz.set_editable_instance(raiz.get_node("exterior"), true)
	for m in raiz.get_node("casa").find_children("*", "MeshInstance3D", true, false):
		if String(m.name) in ["fogao_lenha", "cozinha_prateleiras", "mesa_da_vo", "cadeiras_vo", "cozinha_pia", "cristaleira", "cozinha_objetos", "despensa_prateleiras", "despensa_objetos"]:
			m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	for m in raiz.get_node("exterior").find_children("*", "MeshInstance3D", true, false):
		m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		m.sorting_offset = -60  # desenha por último: paredes e muros já descartam quase tudo
	var v := PackedVector3Array()
	var idx := PackedInt32Array()
	for c in medidas.oclusores:  # paredes, lajes e muros, 2 cm mais finos, escondem o que está atrás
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
	ceu.sky_top_color = Color(.50, .65, .82)
	ceu.sky_horizon_color = Color(.95, .90, .80)
	ceu.sky_curve = .14
	ceu.ground_horizon_color = Color(.80, .72, .58)
	ceu.ground_bottom_color = Color(.38, .33, .25)
	ceu.sun_angle_max = 10
	ceu.energy_multiplier = 1.5
	env.sky = Sky.new()
	env.sky.sky_material = ceu
	env.sky.radiance_size = Sky.RADIANCE_SIZE_128
	env.background_mode = Environment.BG_SKY
	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env.reflected_light_source = Environment.REFLECTION_SOURCE_DISABLED  # só as sondas refletem: o céu não azula nada
	env.tonemap_mode = Environment.TONE_MAPPER_ACES
	env.tonemap_exposure = 1.0
	env.tonemap_white = 6.0
	env.glow_enabled = true
	env.glow_intensity = .35
	env.glow_bloom = .02
	env.glow_hdr_threshold = 1.1
	var we: WorldEnvironment = no(WorldEnvironment.new(), "ambiente", pasta)
	we.environment = env
	# sol de manhã: vem do quintal, pelo sudeste. Só o indireto vai para o lightmap
	var sol: DirectionalLight3D = no(DirectionalLight3D.new(), "sol", pasta)
	sol.look_at_from_position(Vector3(10, 7.4, 14), Vector3(3, 0, 5), Vector3.UP)
	sol.position = Vector3(10, 9, 13)
	sol.light_color = Color(1, .91, .78)
	sol.light_energy = 2.5
	sol.light_indirect_energy = 1.3
	sol.light_bake_mode = Light3D.BAKE_DYNAMIC
	sol.shadow_enabled = true
	sol.shadow_blur = .6
	sol.shadow_bias = .09
	sol.shadow_normal_bias = 2.2
	sol.directional_shadow_mode = DirectionalLight3D.SHADOW_ORTHOGONAL
	sol.directional_shadow_max_distance = 16
	var forca := {"luz_cozinha": [1.35, 6.5], "luz_despensa": [1.0, 4.0], "luz_abajur_fogao": [.45, 1.8], "luz_abajur_varanda": [.55, 3.0]}
	for l in medidas.luzes:
		var o: OmniLight3D = no(OmniLight3D.new(), l[0], pasta)
		o.position = Vector3(l[1], l[2], l[3])
		o.light_color = Color(1, .62, .32) if "fogao" in l[0] else Color(1, .90, .77)
		o.light_energy = forca[l[0]][0]
		o.omni_range = forca[l[0]][1]
		o.omni_attenuation = 1.1
		o.light_size = .12
		o.light_bake_mode = Light3D.BAKE_STATIC
	var sondas := {"cozinha_antiga": [.40, 2.9], "despensa": [.36, 2.9], "varanda": [.28, 3.0]}
	for r in fase.rooms:
		if not r.id in sondas: continue  # no quintal não há sonda: ao ar livre ela só tingiria tudo de céu
		var b = r.bounds_m
		var s: ReflectionProbe = no(ReflectionProbe.new(), "reflexo_" + r.id, pasta)
		var alto: float = sondas[r.id][1]
		s.size = Vector3(b[2] - b[0] + .1, alto + .1, b[3] - b[1] + .1)
		s.position = Vector3((b[0] + b[2]) / 2.0, r.floor_y + alto / 2.0, (b[1] + b[3]) / 2.0)
		s.box_projection = true
		s.interior = true
		s.update_mode = ReflectionProbe.UPDATE_ONCE
		s.max_distance = 14
		s.blend_distance = .01
		s.intensity = sondas[r.id][0]
		s.ambient_mode = ReflectionProbe.AMBIENT_DISABLED
		s.origin_offset = Vector3(0, -.15, 0)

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
		caixa(a, "limite", Vector3(b[0], r.floor_y, b[1]), Vector3(b[2], r.floor_y + 2.9, b[3]))

func perigos():
	var pasta := no(Node3D.new(), "perigos", raiz)
	for h in fase.hazards:
		var a: Area3D = no(Area3D.new(), h.id, pasta)
		a.set_meta("damage", h.damage)
		a.monitorable = false
		a.monitoring = false  # liga com o ciclo de 10 s na Etapa D
		caixa(a, "limite", Vector3(.43, .85, .14), Vector3(1.77, 1.0, .64))

func marcadores():
	var m := no(Node3D.new(), "marcadores", raiz)
	var g := no(Node3D.new(), "gatas", m)
	var ini := v3(fase.start.position)
	marca("spawn_ziluzinha", g, ini, {"character": "ziluzinha"}, 180)
	marca("spawn_bilili", g, ini + Vector3(.55, 0, .25), {"character": "bilili"}, 180)
	for gata in ["ziluzinha", "bilili"]:
		var v = fase.victory_spots[gata]
		marca("vitoria_" + gata, g, v3(v.position), {"character": gata, "on": v.on}, 180 if gata == "ziluzinha" else 0)
	var c := no(Node3D.new(), "checkpoints", m)
	marca("checkpoint_varanda", c, ini)
	marca("checkpoint_despensa", c, Vector3(6.4, 0, 1.2))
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
	marca("doce_da_vo_banquinho", z, Vector3(3.80, 0, .45), {"character": "bilili", "ability": "empurrao_pesado"})
	marca("doce_da_vo_pote", z, Vector3(3.55, 2.05, .27), {"character": "ziluzinha", "ability": "derrubar_com_pata"})
	marca("porta_da_despensa_fresta", z, Vector3(5.30, 0, 2.085), {"character": "ziluzinha", "ability": "passagem_estreita"})
	marca("porta_da_despensa_trinco", z, Vector3(5.75, 0, 1.55), {"character": "ziluzinha"})

func laco(pontos: Array) -> Curve3D:
	var c := Curve3D.new()
	var n := pontos.size()
	for i in n + 1:
		var t: Vector3 = (v3(pontos[(i + 1) % n]) - v3(pontos[(i + n - 1) % n])) / 6.0
		c.add_point(v3(pontos[i % n]), -t, t)
	return c
