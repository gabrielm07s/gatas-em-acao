extends SceneTree
# Monta level5_covil.tscn a partir dos GLBs, do levels.json e das medidas do Blender. Sem interface.
const RAIZ := "res://levels/level5_covil/"
const C := Vector3(11, 0, 6)  # centro do ralo e da claraboia
const PETISQUINHOS := [[.75, 0, 4.9], [4.35, 0, 7.3], [3.0, .7, 4.8], [5.9, 0, 1.4], [5.4, .7, 2.65], [9.05, .9, 2.0], [16.5, .9, 1.42], [16.62, .9, 8.75], [12.95, .9, 10.15], [8.6, 1.7, 11.55], [15.9, 0, 6.1], [6.9, 0, 9.5]]
# apoios que não são climbables do levels.json: usam as mesmas alturas e servem à rota alta
const APOIOS := {"cano_baixo": [.70, "ambas", "chao"], "engradados_nordeste": [.70, "ambas", "chao"], "engradados_sul": [.90, "ambas", "chao"], "bancada_leste": [.90, "ambas", "chao"], "tambores_leste": [.90, "ambas", "chao"],
	"prateleira_sul": [1.70, "ambas", "engradados_sul"], "prateleira_noroeste": [2.10, "ziluzinha", "cano_baixo"], "prateleira_nordeste": [2.10, "ziluzinha", "engradados_nordeste"],
	"prateleira_alta": [3.10, "ziluzinha", "prateleira_nordeste"], "cano_alto": [3.10, "ziluzinha", "prateleira_alta"]}
# voo do estágio 2: volta larga, com o pouso no lustre. Dentro do espaço aéreo livre
const VOO := [[11.0, 1.9, 2.75], [7.9, 2.3, 4.3], [7.6, 1.9, 7.6], [9.7, 1.5, 9.2], [11.2, 3.4, 9.6], [13.2, 3.98, 8.5], [14.7, 3.8, 6.7], [14.0, 2.5, 3.9]]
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

# marcador de câmera: olha para o alvo pelo -Z, como uma Camera3D
func camera(nome: String, pai: Node, pos: Vector3, alvo: Vector3, fov: float, metas := {}):
	var m := marca(nome, pai, pos, metas)
	m.look_at_from_position(pos, alvo, Vector3.UP)
	m.set_meta("fov", fov)
	m.set_meta("alvo", alvo)

func caixa(pai: Node, nome: String, a: Vector3, b: Vector3) -> CollisionShape3D:
	var c: CollisionShape3D = no(CollisionShape3D.new(), nome, pai)
	c.shape = BoxShape3D.new()
	c.shape.size = (b - a).abs()
	c.position = (a + b) / 2
	return c

func formas(corpo: Node, caixas: Array, origem := Vector3.ZERO) -> void:
	for i in caixas.size():
		var c = caixas[i]
		caixa(corpo, "forma_%d" % (i + 1), Vector3(c[0], c[1], c[2]) - origem, Vector3(c[3], c[4], c[5]) - origem)

func _initialize():
	var dados = JSON.parse_string(FileAccess.get_file_as_string("res://levels.json"))
	for f in dados.levels:
		if f.id == "fase5_covil_da_rainha": fase = f
	medidas = JSON.parse_string(FileAccess.get_file_as_string("res://medidas.json"))
	raiz.name = "level5_covil"
	raiz.set_meta("level_id", fase.id)
	root.add_child(raiz)  # look_at pede a árvore
	for g in ["casa", "leves", "exterior"]: instancia(RAIZ + "level5_%s.glb" % g, g, raiz)
	colisores()
	custo()
	luz()
	mecanismos()
	objetos(dados.prop_types)
	itens()
	comodos()
	navegacao()
	marcadores()
	var lm: LightmapGI = no(LightmapGI.new(), "lightmap", raiz)
	lm.quality = 1
	lm.bounces = 4
	lm.bounce_indirect_energy = 1.25
	lm.interior = true
	lm.generate_probes_subdiv = LightmapGI.GENERATE_PROBES_SUBDIV_8
	lm.environment_mode = LightmapGI.ENVIRONMENT_MODE_DISABLED
	lm.denoiser_strength = .1
	# sondas extras na altura das gatas, nos cantos, na passarela e onde ficam as peças que não entram no lightmap
	var k := 0
	for q in [[.5, .3, 4.5], [.5, .3, 7.5], [2.8, 2.35, 4.2], [2.6, .3, 6.0], [4.4, .3, 5.2], [5.4, .3, 6.0], [5.5, .3, .6], [5.5, .3, 11.0], [6.3, .3, 10.4], [16.4, .3, .7], [16.4, .3, 11.2], [16.2, .3, 6.0], [8.0, .3, 3.0], [8.0, .3, 9.0],
		[11.0, .5, 6.0], [9.4, .5, 6.0], [12.6, .5, 6.0], [11.0, .5, 4.4], [11.0, .5, 7.6], [11.0, 2.0, 6.0], [11.0, 2.1, 1.3], [14.3, 2.0, 9.6], [13.2, 3.4, 8.5], [13.2, 2.6, 8.5], [14.0, .4, 4.0], [14.2, .4, 7.8],
		[16.6, 3.4, 1.0], [16.6, 3.4, 5.0], [16.6, 3.4, 9.0], [15.0, 3.4, 11.6], [11.8, 3.4, 11.6], [7.0, 2.4, .5], [13.6, 2.4, .5], [9.2, 2.0, 11.5], [5.2, 3.8, 6.0]]:
		k += 1
		var sonda: LightmapProbe = no(LightmapProbe.new(), "sonda_%d" % k, raiz)
		sonda.position = v3(q)
	var arq := RAIZ + "level5_covil.lmbake"
	if not FileAccess.file_exists(arq): ResourceSaver.save(LightmapGIData.new(), arq)
	lm.light_data = load(arq)
	var cena := PackedScene.new()
	var e := cena.pack(raiz)
	if e == OK: e = ResourceSaver.save(cena, RAIZ + "level5_covil.tscn")
	print("MONTA ", "OK" if e == OK else "ERRO %d" % e, ", ", raiz.find_children("*", "", true, false).size(), " nós")
	raiz.free()
	quit(e)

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
			corpo.set_meta("floor_y", 0.0)
		elif APOIOS.has(id):
			corpo.add_to_group("apoio_de_cenario", true)
			corpo.set_meta("top_m", APOIOS[id][0])
			corpo.set_meta("access", APOIOS[id][1])
			corpo.set_meta("from", APOIOS[id][2])
		if id.begins_with("caixote"): corpo.add_to_group("boss_crate", true)  # a investida da Baratona bate aqui
		if id == "lustre_de_talheres":  # corpo com a origem no centro do tampo: a Etapa D derruba o conjunto inteiro
			corpo.position = v3(medidas.lustre)
			corpo.set_meta("puzzle", "derrubar_o_lustre")
			corpo.set_meta("y_no_chao", .42)
			formas(corpo, medidas.colisores[id], v3(medidas.lustre))
			instancia(RAIZ + "lustre_de_talheres.glb", "malha", corpo)
			var o := lampada(corpo, "luz_do_lustre", Vector3(0, .30, 0), 1.5, 5.5, Color(1, .74, .45))
			o.light_bake_mode = Light3D.BAKE_DISABLED  # desce junto com o lustre
			o.omni_attenuation = 1.0
		else: formas(corpo, medidas.colisores[id])

func custo():
	for g in ["casa", "exterior", "leves"]: raiz.set_editable_instance(raiz.get_node(g), true)
	# só projeta sombra o que o feixe da claraboia alcança. O resto já tem a sombra no lightmap
	for m in raiz.get_node("casa").find_children("*", "MeshInstance3D", true, false):
		if not String(m.name) in ["paredes", "trono_de_latas_malha", "pilha_de_pratos_malha", "caixotes"]: m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	for g in ["exterior", "leves"]:
		for m in raiz.get_node(g).find_children("*", "MeshInstance3D", true, false): m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF

func luz():
	var pasta := no(Node3D.new(), "iluminacao", raiz)
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(.02, .03, .035)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(.52, .66, .70)
	env.ambient_light_energy = .10
	env.reflected_light_source = Environment.REFLECTION_SOURCE_DISABLED
	env.tonemap_mode = Environment.TONE_MAPPER_ACES
	env.tonemap_exposure = 1.7
	env.tonemap_white = 5.5
	env.glow_enabled = true
	env.glow_intensity = .45
	env.glow_bloom = .03
	env.glow_hdr_threshold = 1.1
	# bruma leve do esgoto: levanta o fundo atrás da Ziluzinha sem clarear o que está perto
	env.fog_enabled = true
	env.fog_light_color = Color(.40, .52, .52)
	env.fog_light_energy = .26
	env.fog_density = .020
	env.fog_aerial_perspective = 0
	no(WorldEnvironment.new(), "ambiente", pasta).environment = env
	# feixe da claraboia: a única luz com sombra. Fica acima da grade e desenha as barras dela no piso. Só o indireto vai para o lightmap
	var f: SpotLight3D = no(SpotLight3D.new(), "feixe_da_claraboia", pasta)
	f.position = Vector3(C.x + .12, 6.95, C.z + .10)
	f.rotation.x = -PI / 2
	f.spot_range = 9.5
	f.spot_angle = 47
	f.spot_attenuation = .35
	f.spot_angle_attenuation = .35
	f.light_color = Color(.80, .93, 1)
	f.light_energy = 5.6
	f.light_indirect_energy = 1.5
	f.light_bake_mode = Light3D.BAKE_DYNAMIC
	f.shadow_enabled = true
	f.shadow_bias = .06
	f.shadow_normal_bias = 1.4
	f.shadow_blur = 1.2
	# luminárias de parede: quentes, no lightmap
	var quentes := no(Node3D.new(), "luminarias", pasta)
	for l in medidas.luzes:
		var o := lampada(quentes, "luz_" + l.nome, v3(l.pos), 1.15 * l.forca, 5.2, Color(1, .77, .54))
		o.light_bake_mode = Light3D.BAKE_STATIC
		o.light_size = .07
	# apoio: o clarão frio da boca do cano, o verde que sobe do poço e reforços fracos onde a Ziluzinha sumiria
	var apoio := no(Node3D.new(), "apoio", pasta)
	var i := 0
	for q in [[.55, 1.25, 6.0, 1.5, 4.6, Color(.62, .82, 1)], [11.0, -.45, 6.0, .40, 2.4, Color(.62, 1, .82)],
		[7.0, 2.7, 6.0, .55, 5.0, Color(1, .84, .64)], [11.0, 2.6, 10.0, .55, 5.0, Color(1, .82, .60)], [15.0, 2.4, 5.0, .55, 5.0, Color(1, .84, .64)], [11.0, 3.2, 3.2, .60, 4.5, Color(1, .80, .58)],
		[5.9, 1.6, .9, .30, 3.0, Color(.72, .86, 1)], [16.2, 2.0, .9, .28, 3.0, Color(.72, .86, 1)], [15.9, 1.6, 11.2, .30, 3.0, Color(1, .82, .60)], [16.0, 3.9, 6.0, .35, 4.5, Color(.72, .86, 1)], [13.0, 3.9, 11.2, .30, 4.0, Color(.72, .86, 1)], [2.6, 1.9, 6.6, .35, 3.6, Color(1, .80, .56)], [2.55, 2.60, 4.12, .30, 1.9, Color(1, .82, .58)], [11.0, 2.75, 2.1, .55, 2.6, Color(1, .86, .68)]]:
		i += 1
		var o := lampada(apoio, "apoio_%d" % i, Vector3(q[0], q[1], q[2]), q[3], q[4], q[5])
		o.light_bake_mode = Light3D.BAKE_STATIC
		o.light_specular = 0
		o.light_size = .3
	# uma sonda de reflexo por cômodo
	for q in [["salao", Vector3(5, 0, 0), Vector3(17, 5, 12), .42], ["tunel", Vector3(0, 0, 4), Vector3(4.85, 3.95, 8), .42]]:
		var s: ReflectionProbe = no(ReflectionProbe.new(), "reflexo_" + q[0], pasta)
		s.size = q[2] - q[1] + Vector3.ONE * .06
		s.position = (q[1] + q[2]) / 2.0
		s.box_projection = true
		s.interior = true
		s.update_mode = ReflectionProbe.UPDATE_ONCE
		s.max_distance = 18
		s.blend_distance = .05
		s.intensity = q[3]
		s.ambient_mode = ReflectionProbe.AMBIENT_DISABLED
	raios(pasta)

func lampada(pai: Node, nome: String, pos: Vector3, energia: float, alcance: float, cor: Color) -> OmniLight3D:
	var o: OmniLight3D = no(OmniLight3D.new(), nome, pai)
	o.position = pos
	o.light_energy = energia
	o.omni_range = alcance
	o.light_color = cor
	o.omni_attenuation = 1.2
	return o

# o feixe visível: três cones, um dentro do outro, que abrem na mesma inclinação da luz e somem antes do chão
func raios(pasta: Node):
	var v := PackedVector3Array()
	var uv := PackedVector2Array()
	var n := PackedVector3Array()
	var idx := PackedInt32Array()
	for q in [[1.24, 3.05], [.84, 2.05], [.42, 1.02]]:
		var k := v.size()
		for i in 49:
			var a := TAU * i / 48.0
			var d := Vector3(cos(a), 0, sin(a))
			for j in 2:
				v.append(C + d * float(q[j]) + Vector3(0, [5.0, .25][j], 0))
				n.append((d * 4.75 + Vector3(0, q[1] - q[0], 0)).normalized())
				uv.append(Vector2(i / 48.0, j))
		for i in 48:
			var b: int = k + i * 2
			idx.append_array([b, b + 1, b + 2, b + 2, b + 1, b + 3])
	var a := []
	a.resize(Mesh.ARRAY_MAX)
	a[Mesh.ARRAY_VERTEX] = v
	a[Mesh.ARRAY_NORMAL] = n
	a[Mesh.ARRAY_TEX_UV] = uv
	a[Mesh.ARRAY_INDEX] = idx
	var malha := ArrayMesh.new()
	malha.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
	var m: MeshInstance3D = no(MeshInstance3D.new(), "raios_da_claraboia", pasta)
	m.mesh = malha
	m.material_override = load(RAIZ + "materiais/feixe.tres")
	m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	m.gi_mode = GeometryInstance3D.GI_MODE_DISABLED

func forma_solta(c: RigidBody3D, f: Dictionary):
	var s: CollisionShape3D = no(CollisionShape3D.new(), "forma", c)
	if f.forma == "cilindro":
		s.shape = CylinderShape3D.new()
		s.shape.radius = f.raio
		s.shape.height = f.alto
	else:
		s.shape = BoxShape3D.new()
		s.shape.size = v3(f.tam)
	s.position.y = f.alto / 2.0

# o portão que cai atrás das gatas começa aberto. A poça é uma área só, com uma forma por poça
func mecanismos():
	var pasta := no(Node3D.new(), "mecanismos", raiz)
	var p: AnimatableBody3D = no(AnimatableBody3D.new(), "portao_de_grade", pasta)
	p.position = Vector3(medidas.portao.x, medidas.portao.aberta, C.z)
	p.set_meta("id", "portao_de_grade")
	p.set_meta("y_aberto", medidas.portao.aberta)
	p.set_meta("y_fechado", 0.0)
	p.set_meta("cutscene", "chefao_apresentacao")
	instancia(RAIZ + "portao_de_grade.glb", "malha", p)
	formas(p, medidas.formas.portao_de_grade)
	var perigos := no(Node3D.new(), "perigos", raiz)
	for h in fase.hazards:
		var a: Area3D = no(Area3D.new(), h.id, perigos)
		a.set_meta("id", h.id)
		a.set_meta("damage", h.damage)
		a.set_meta("lentidao", .40)
		for i in h.positions.size():
			var s: CollisionShape3D = no(CollisionShape3D.new(), "forma_%d" % (i + 1), a)
			s.shape = CylinderShape3D.new()
			s.shape.radius = medidas.pocas[i][2] * .92
			s.shape.height = .12
			s.position = v3(h.positions[i]) + Vector3(0, .06, 0)

func objetos(tipos: Dictionary):
	var pasta := no(Node3D.new(), "objetos", raiz)
	for p in fase.props:
		var t = tipos[p.type]
		var c: RigidBody3D = no(RigidBody3D.new(), p.id, pasta)
		c.position = v3(p.position)
		c.mass = t.mass_kg
		c.freeze = true  # solto pelo gameplay na Etapa D
		c.set_meta("id", p.id)
		c.set_meta("prop_type", p.type)
		c.add_to_group("empurravel" if t.heavy else "derrubavel", true)
		instancia(RAIZ + "props/%s.glb" % p.id, "malha", c)
		forma_solta(c, medidas.props[p.id])

func itens():
	var pasta := no(Node3D.new(), "itens", raiz)
	var areia := instancia("res://items/caixa_areia.glb", "caixa_de_areia", pasta)
	areia.position = v3(fase.items.caixa_de_areia[0].position)
	areia.rotation.y = .16
	areia.scale = Vector3.ONE * 1.25
	var t := instancia("res://items/tigela.glb", "tigela_1", pasta)
	t.position = v3(fase.items.tigelas[0].position)
	t.scale = Vector3.ONE * 1.15

func comodos():
	var pasta := no(Node3D.new(), "comodos", raiz)
	for r in fase.rooms:
		var a: Area3D = no(Area3D.new(), r.id, pasta)
		var b = r.bounds_m
		a.set_meta("nome", r.name)
		a.monitorable = false
		caixa(a, "limite", Vector3(b[0], 0, b[1]), Vector3(b[2], 4.9 if r.id == "salao_do_trono" else 3.9, b[3]))

func faces_do_solido(pts: Array) -> PackedVector3Array:
	# 8 cantos na ordem x, y, z binária. A frente de cada face aponta para fora
	var out := PackedVector3Array()
	var meio := Vector3.ZERO
	for q in pts: meio += q / 8.0
	for f in [[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]]:
		for t in [[f[0], f[1], f[2]], [f[0], f[2], f[3]]]:
			var a: Vector3 = pts[t[0]]
			var b: Vector3 = pts[t[1]]
			var c: Vector3 = pts[t[2]]
			var n := (b - a).cross(c - a)
			if n.dot((a + b + c) / 3.0 - meio) > 0: out.append_array([a, c, b])  # o Godot desenha a frente no sentido horário
			else: out.append_array([a, b, c])
	return out

# três malhas feitas dos próprios colisores. A das gatas fica ativa. A da Dona Baratona, com o porte dela, e a das crias ficam
# desligadas até a Etapa D dar um mapa a cada uma. O caixote solto não entra: ele se move
func navegacao():
	var pasta := no(Node3D.new(), "navegacao", raiz)
	for n in [["gatas", .15, .40, 1], ["baratas", .05, .10, 2], ["dona_baratona", .50, .85, 4]]:
		var nm := NavigationMesh.new()
		nm.cell_size = .05
		nm.cell_height = .05
		nm.agent_radius = n[1]
		nm.agent_height = n[2]
		nm.agent_max_climb = .10
		nm.region_min_size = 4
		nm.edge_max_error = 1.0
		nm.filter_baking_aabb = AABB(Vector3(-.1, -.4, -.1), Vector3(17.2, 4.9, 12.2))
		var fonte := NavigationMeshSourceGeometryData3D.new()
		for id in medidas.colisores:
			for c in medidas.colisores[id]:
				var pts := []
				for i in 8: pts.append(Vector3(c[3] if i & 1 else c[0], c[4] if i & 2 else c[1], c[5] if i & 4 else c[2]))
				fonte.add_faces(faces_do_solido(pts), Transform3D())
		NavigationServer3D.bake_from_source_geometry_data(nm, fonte)
		var reg: NavigationRegion3D = no(NavigationRegion3D.new(), "navegacao_" + n[0], pasta)
		reg.navigation_mesh = nm
		reg.navigation_layers = n[3]
		reg.enabled = n[0] == "gatas"
		print("MONTA navmesh ", n[0], ": ", nm.get_polygon_count(), " polígonos")

func marcadores():
	var m := no(Node3D.new(), "marcadores", raiz)
	var g := no(Node3D.new(), "gatas", m)
	var ini := v3(fase.start.position)
	marca("spawn_ziluzinha", g, ini, {"character": "ziluzinha"}, 90)
	marca("spawn_bilili", g, ini + Vector3(-.1, 0, .75), {"character": "bilili"}, 90)
	for gata in ["ziluzinha", "bilili"]:
		var v = fase.victory_spots[gata]
		marca("vitoria_" + gata, g, v3(v.position), {"character": gata, "on": v.on}, 12 if gata == "bilili" else 6)
	marca("entrada_ziluzinha", g, Vector3(6.55, 0, 5.55), {"character": "ziluzinha"}, 90)  # onde a dupla para na cutscene
	marca("entrada_bilili", g, Vector3(6.45, 0, 6.40), {"character": "bilili"}, 90)
	var c := no(Node3D.new(), "checkpoints", m)
	marca("checkpoint_tunel_do_ralo", c, ini, {}, 90)
	marca("checkpoint_salao_do_trono", c, Vector3(6.3, 0, 6.0), {}, 90)
	var b := no(Node3D.new(), "baratas", m)
	marca("dona_baratona", b, v3(fase.enemies[0].positions[0]), {"enemy_id": "dona_baratona", "room": "salao_do_trono"})  # de frente para o sul, onde está a câmera da apresentação
	# crias: quatro ralinhos no chão e duas bocas no alto. Fora de "baratas", que o gameplay lê como spawn inicial
	var q := no(Node3D.new(), "invocacoes", m)
	for i in medidas.crias.size(): marca("cria_chao_%d" % (i + 1), q, Vector3(medidas.crias[i][0], .012, medidas.crias[i][1]), {"serve_a": ["barata_comum", "barata_cascuda", "barata_toxica"]})
	marca("cria_ar_1", q, Vector3(8.2, 3.6, 2.2), {"serve_a": ["barata_voadora"]})
	marca("cria_ar_2", q, Vector3(15.2, 3.7, 7.4), {"serve_a": ["barata_voadora"]})
	var i := no(Node3D.new(), "itens", m)
	marca("caixa_de_areia", i, v3(fase.items.caixa_de_areia[0].position))
	marca("tigela_1", i, v3(fase.items.tigelas[0].position))
	var ouro: Dictionary = fase.petiscos[2].any_of[1]
	marca("petisco_dourado", i, v3(ouro.position), {"room": ouro.room, "on": ouro.on})
	for k in PETISQUINHOS.size(): marca("petisquinho_%02d" % (k + 1), i, v3(PETISQUINHOS[k]))
	var o := no(Node3D.new(), "objetos", m)
	for p in fase.props: marca(p.id, o, v3(p.position), {"prop_type": p.type})
	marca("destino_caixote_solto", o, Vector3(15.18, 0, 9.60), {"prop": "caixote_solto"})  # encostado na pilha de pratos
	var z := no(Node3D.new(), "puzzles", m)
	marca("derrubar_o_lustre_empurrao", z, Vector3(15.18, 0, 6.95), {"character": "bilili", "ability": "empurrao_pesado"})
	marca("derrubar_o_lustre_salto", z, Vector3(13.99, 1.7, 9.31), {"character": "ziluzinha", "ability": "bote_aereo"})
	var pouso := v3(medidas.lustre)
	marca("derrubar_o_lustre_pouso", z, pouso, {"enemy_id": "dona_baratona"})
	var rotas := no(Node3D.new(), "rotas", m)
	var voo: Path3D = no(Path3D.new(), "rota_voo_dona_baratona", rotas)
	voo.set_meta("enemy_id", "dona_baratona")
	voo.curve = laco(VOO)
	# câmeras. Os nomes de tomada são os de dialogues.json
	var k := no(Node3D.new(), "cutscene", m)
	camera("chefao_plano_geral", k, Vector3(9.35, 2.35, 11.05), Vector3(11.05, 1.25, 4.6), 62, {"shot": "plano_geral", "cutscene": "chefao_apresentacao"})
	camera("chefao_travelling_baixo_inicio", k, Vector3(11.75, .16, 7.75), Vector3(11.0, .10, 6.15), 46, {"shot": "travelling_baixo", "cutscene": "chefao_apresentacao"})
	camera("chefao_travelling_baixo_fim", k, Vector3(11.40, .92, 7.95), Vector3(11.0, .62, 6.0), 46, {"shot": "travelling_baixo", "cutscene": "chefao_apresentacao"})
	camera("chefao_zoom_seco", k, Vector3(11.15, .72, 7.55), Vector3(11.0, .60, 6.2), 40, {"shot": "zoom_seco", "cutscene": "chefao_apresentacao"})
	camera("chefao_plano_dupla", k, Vector3(8.25, .62, 6.75), Vector3(6.4, .26, 5.95), 48, {"shot": "plano_dupla", "cutscene": "chefao_apresentacao"})
	camera("vitoria_camera", k, Vector3(12.70, 2.05, 5.55), Vector3(11.10, 1.22, 1.9), 50, {"shot": "vitoria"})

func laco(pontos: Array) -> Curve3D:
	var c := Curve3D.new()
	var n := pontos.size()
	for i in n + 1:
		var t: Vector3 = (v3(pontos[(i + 1) % n]) - v3(pontos[(i + n - 1) % n])) / 6.0
		c.add_point(v3(pontos[i % n]), -t, t)
	return c
