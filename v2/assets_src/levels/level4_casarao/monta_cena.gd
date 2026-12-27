extends SceneTree
# Monta level4_casarao.tscn a partir dos GLBs, do levels.json e das medidas do Blender. Sem interface.
const RAIZ := "res://levels/level4_casarao/"
const PY := -2.8
const SY := 3.4
const LUA := Vector3(.49, -.70, .52)  # para onde o luar vai
# camada de desenho de cada cômodo: a lâmpada de um interruptor só ilumina a camada do cômodo dela (e a 1, dos atores)
const CAMADA := {"porao": 2, "adega": 4, "hall_escadaria": 8, "biblioteca": 16, "sotao": 32}
const MALHA_DO_COMODO := {"arq_porao": "porao", "porao_moveis": "porao", "porao_leste": "porao", "arq_adega": "adega", "adega_moveis": "adega", "arq_hall": "hall_escadaria", "hall_escadaria": "hall_escadaria",
	"arq_biblioteca": "biblioteca", "biblioteca": "biblioteca", "biblioteca_estantes": "biblioteca", "arq_sotao": "sotao", "sotao_moveis": "sotao", "sotao_leste": "sotao"}
const PETISQUINHOS := [[.6, 0, 3.0], [3.0, 0, 1.0], [6.2, 0, 3.9], [2.3, 0, 4.6], [6.3, 0, 5.4], [7.6, 0, 1.0], [10.5, 0, 2.9], [13.0, 0, .6], [12.9, 0, 4.6], [9.0, 1.6, 5.75],
	[1.0, -2.8, 5.4], [3.0, -2.8, 2.6], [6.6, -.6, .4], [9.2, -2.8, 2.6], [12.6, -2.8, .6], [2.4, 3.4, 5.0], [9.5, 3.4, 1.7], [12.4, 3.4, 2.2]]
# laços de voo, dentro dos corredores aéreos livres. O primeiro ponto é o spawn da barata
const ROTAS_VOADORAS := [
	[[3.4, 1.6, 1.2], [4.7, 1.9, 1.3], [5.4, 1.6, 2.2], [4.2, 1.85, 2.1]],
	[[9.3, 1.7, 2.4], [10.4, 1.95, 1.5], [11.2, 1.6, 2.4], [10.2, 1.8, 3.2]],
	[[11.9, 1.6, 2.0], [12.8, 1.9, 1.1], [12.9, 1.7, 2.4], [12.2, 1.85, 2.9]],
	[[2.9, 4.55, 1.9], [5.0, 4.75, 1.5], [6.0, 4.55, 3.2], [4.2, 4.7, 4.3]],
	[[10.6, 4.55, 2.6], [11.8, 4.72, 2.3], [12.0, 4.6, 4.2], [10.3, 4.7, 4.2]],
]
var fase: Dictionary
var medidas: Dictionary
var pisos := {}
var raiz := Node3D.new()

func no(tipo: Node, nome: String, pai: Node) -> Node:
	tipo.name = nome
	pai.add_child(tipo)
	tipo.owner = raiz
	return tipo

func v3(a) -> Vector3:
	return Vector3(a[0], a[1], a[2])

func instancia(caminho: String, nome: String, pai: Node, camada := 1) -> Node3D:
	var n: Node3D = no(load(caminho).instantiate(PackedScene.GEN_EDIT_STATE_INSTANCE), nome, pai)  # guarda só o que difere do GLB
	if camada != 1:
		raiz.set_editable_instance(n, true)
		for m in n.find_children("*", "MeshInstance3D", true, false): m.layers = camada
	return n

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

func _initialize():
	var dados = JSON.parse_string(FileAccess.get_file_as_string("res://levels.json"))
	for f in dados.levels:
		if f.id == "fase4_casarao_antigo": fase = f
	for r in fase.rooms: pisos[r.id] = float(r.floor_y)
	medidas = JSON.parse_string(FileAccess.get_file_as_string("res://medidas.json"))
	raiz.name = "level4_casarao"
	raiz.set_meta("level_id", fase.id)
	for g in ["casa", "casca", "leves", "exterior"]:
		instancia(RAIZ + "level4_%s.glb" % g, g, raiz)
	colisores()
	custo()
	luz()
	pecas_dos_puzzles()
	objetos(dados.prop_types)
	itens()
	comodos()
	navegacao()
	marcadores()
	no(Node.new(), "visibilidade", raiz).set_script(load(RAIZ + "visibilidade.gd"))
	var lm: LightmapGI = no(LightmapGI.new(), "lightmap", raiz)
	lm.quality = 1
	lm.bounces = 4
	lm.bounce_indirect_energy = 1.3
	lm.interior = false
	lm.generate_probes_subdiv = LightmapGI.GENERATE_PROBES_SUBDIV_8
	lm.environment_mode = LightmapGI.ENVIRONMENT_MODE_SCENE
	lm.denoiser_strength = .1
	# sondas extras na altura das gatas, nos cantos escuros e onde ficam as peças que se movem e não entram no lightmap
	var k := 0
	for q in [[.4, .3, .4], [6.3, .3, 5.6], [2.9, 3.0, 3.0], [5.5, 3.0, 3.0], [5.0, .3, 3.0], [7.5, .3, 5.0], [13.6, .3, 5.6], [10.6, 2.4, 4.15], [.4, -2.5, 2.4], [2.2, -2.5, 5.5], [5.0, -2.4, 5.5], [7.5, -2.4, 5.6],
		[7.5, -2.4, 1.45], [7.5, -1.6, .5], [6.6, -2.4, 1.45], [4.0, -.4, .4], [8.4, -2.4, 3.0], [11.4, -2.4, 4.3], [13.5, -2.4, 5.4], [12.5, -2.4, 5.4], [1.4, 3.7, 3.0], [1.4, 3.7, 5.0], [8.6, 3.8, 2.95],
		[12.6, 3.7, 5.0], [12.6, 3.7, .5], [5.8, 5.6, 3.0], [11.9, 5.6, 3.0], [9.0, 5.6, 3.0], [2.0, 5.6, 3.0]]:
		k += 1
		var sonda: LightmapProbe = no(LightmapProbe.new(), "sonda_%d" % k, raiz)
		sonda.position = v3(q)
	var arq := RAIZ + "level4_casarao.lmbake"
	if not FileAccess.file_exists(arq): ResourceSaver.save(LightmapGIData.new(), arq)
	lm.light_data = load(arq)
	var cena := PackedScene.new()
	var e := cena.pack(raiz)
	if e == OK: e = ResourceSaver.save(cena, RAIZ + "level4_casarao.tscn")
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
			corpo.set_meta("floor_y", pisos[c.room])
		formas(corpo, medidas.colisores[id])
	for id in medidas.prismas:  # rampa da escada, guarda inclinada e águas do telhado
		var corpo: StaticBody3D = no(StaticBody3D.new(), id, pasta)
		corpo.set_meta("id", id)
		for i in medidas.prismas[id].size():
			var s: CollisionShape3D = no(CollisionShape3D.new(), "forma_%d" % (i + 1), corpo)
			var casco := ConvexPolygonShape3D.new()  # os pontos antes: vazio, o Jolt acusa erro
			casco.points = PackedVector3Array(medidas.prismas[id][i].map(v3))
			s.shape = casco
	# rampinha entre o alto da escada do sótão e o piso de cima
	var d = medidas.vaos.dobradica
	var a = medidas.vaos.alcapao
	var r: StaticBody3D = no(StaticBody3D.new(), "degrau_do_alcapao", pasta)
	r.set_meta("id", "degrau_do_alcapao")
	var s: CollisionShape3D = no(CollisionShape3D.new(), "forma_1", r)
	var casco := ConvexPolygonShape3D.new()
	var p := PackedVector3Array()
	for z in [a[1], a[3]]:
		for q in [[a[0], SY], [d[0] + .10, d[1] - .025], [a[0], SY - .2], [d[0] + .10, d[1] - .08]]: p.append(Vector3(q[0], q[1], z))  # mergulha na escada: sem ressalto
	casco.points = p
	s.shape = casco

func custo():
	for g in ["casa", "casca", "exterior"]: raiz.set_editable_instance(raiz.get_node(g), true)
	for m in raiz.get_node("casa").find_children("*", "MeshInstance3D", true, false):
		m.layers = CAMADA[MALHA_DO_COMODO[String(m.name)]]
		# só projeta sombra o que o luar alcança. O resto já tem a sombra no lightmap
		if not String(m.name) in ["arq_hall", "arq_biblioteca", "arq_sotao", "sotao_moveis"]:
			m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	for m in raiz.get_node("exterior").find_children("*", "MeshInstance3D", true, false):
		m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		m.sorting_offset = -60  # desenha por último: as paredes já descartam quase tudo
	var v := PackedVector3Array()
	var idx := PackedInt32Array()
	for c in medidas.oclusores:  # paredes e lajes 2 cm mais finas escondem o que está atrás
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
	ceu.sky_top_color = Color(.045, .075, .17)
	ceu.sky_horizon_color = Color(.20, .27, .43)
	ceu.sky_curve = .14
	ceu.ground_horizon_color = Color(.13, .17, .27)
	ceu.ground_bottom_color = Color(.04, .05, .08)
	ceu.sun_angle_max = 0  # a lua é um disco no jardim
	ceu.energy_multiplier = 1.0
	env.sky = Sky.new()
	env.sky.sky_material = ceu
	env.sky.radiance_size = Sky.RADIANCE_SIZE_64
	env.background_mode = Environment.BG_SKY
	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env.reflected_light_source = Environment.REFLECTION_SOURCE_DISABLED
	env.tonemap_mode = Environment.TONE_MAPPER_ACES
	env.tonemap_exposure = 1.9
	env.tonemap_white = 5.0
	env.glow_enabled = true
	env.glow_intensity = .45
	env.glow_bloom = .03
	env.glow_hdr_threshold = 1.0
	# névoa azulada leve: levanta o fundo atrás da Ziluzinha sem clarear o que está perto
	env.fog_enabled = true
	env.fog_light_color = Color(.30, .40, .62)
	env.fog_light_energy = .24
	env.fog_density = .030
	env.fog_sky_affect = .15
	env.fog_aerial_perspective = 0
	var we: WorldEnvironment = no(WorldEnvironment.new(), "ambiente", pasta)
	we.environment = env
	# luar: a única luz com sombra. Só o indireto vai para o lightmap
	var lua: DirectionalLight3D = no(DirectionalLight3D.new(), "luar", pasta)
	lua.look_at_from_position(Vector3(4, 0, 1) - LUA * 14, Vector3(4, 0, 1), Vector3.UP)
	lua.light_color = Color(.62, .76, 1)
	lua.light_energy = 1.25
	lua.light_indirect_energy = 3.2
	lua.light_bake_mode = Light3D.BAKE_DYNAMIC
	lua.shadow_enabled = true
	lua.shadow_blur = 1.0
	lua.shadow_bias = .09
	lua.shadow_normal_bias = 2.2
	lua.directional_shadow_mode = DirectionalLight3D.SHADOW_ORTHOGONAL
	lua.directional_shadow_max_distance = 16
	# chamas acesas o tempo todo (lampiões, brasas, abajur): assadas no lightmap
	var chamas := no(Node3D.new(), "chamas", pasta)
	for l in medidas.luzes:
		if l.tipo != "chama": continue
		var o := lampada(chamas, "luz_" + l.nome, v3(l.pos), .85 * l.forca, 3.4 + l.forca, Color(1, .69, .41))
		o.light_bake_mode = Light3D.BAKE_STATIC
		o.light_size = .06
	# reforço frio e fraco, para nenhum canto virar um buraco preto
	var frio := no(Node3D.new(), "reforco_do_luar", pasta)
	var i := 0
	for q in [[1.6, 2.2, 1.5, .40], [4.6, 2.2, 1.5, .40], [1.6, 2.0, 4.7, .42], [6.2, 2.0, 4.6, .40], [8.9, 2.1, 1.5, .34], [11.5, 2.1, 1.5, .34], [8.4, 2.0, 3.6, .42], [13.45, 1.9, 4.5, .36], [10.4, 2.0, 3.6, .30],
		[1.8, -1.1, 2.4, .36], [4.9, -1.1, 1.2, .36], [6.3, -1.1, 4.2, .34], [1.2, -1.2, 5.2, .30], [7.5, -.9, 1.2, .22], [12.6, -1.1, 1.0, .36], [9.6, -1.1, 4.4, .34], [12.8, -1.1, 4.4, .30],
		[2.6, 4.7, 2.2, .36], [5.6, 4.7, 4.4, .32], [7.4, 4.7, 1.8, .30], [10.4, 4.7, 2.0, .34], [12.0, 4.7, 4.2, .32], [11.6, 5.55, 4.0, .30], [9.0, 5.55, 2.2, .26], [6.6, 5.55, 4.0, .30], [3.2, 5.55, 2.2, .26],
		# rentes à parede dos cinco cantos em que a Ziluzinha se confundia: clareiam o fundo, não a gata
		[12.72, 4.15, .30, .13, 2.4], [11.86, 4.10, 5.70, .13, 2.2], [2.9, -2.05, 5.72, .12, 2.2], [6.9, -1.75, 5.72, .10, 2.4], [7.62, 1.05, 5.70, .15, 2.4]]:
		i += 1
		var o := lampada(frio, "reforco_%d" % i, v3(q), q[3] * 3.0, q[4] if q.size() > 4 else 4.6, Color(.60, .74, 1))
		o.light_bake_mode = Light3D.BAKE_STATIC
		o.light_specular = 0
		o.light_size = .3
	# lâmpadas dos interruptores: dinâmicas, sem sombra, fora do lightmap. Ligar é mostrar o grupo luz_<interruptor>
	for s in fase.lighting.switches:
		var grupo: Node3D = no(Node3D.new(), "lampadas_" + s.id, pasta)
		grupo.add_to_group("luz_" + s.id, true)
		grupo.visible = s.starts_on
		grupo.set_meta("interruptor", s.id)
		if s.id != "interruptor_biblioteca": instancia(RAIZ + "brilho_%s.glb" % s.id, "brilho", grupo)
		var lista = medidas.luzes.filter(func(l): return l.tipo == "lampada" and l.interruptor == s.id)
		if s.id == "interruptor_biblioteca": lista = [{"nome": "lustre_aceso", "comodo": "biblioteca", "pos": [10.6, 2.52, 4.15], "forca": 1.5}]
		for l in lista:
			var o := lampada(grupo, l.nome, v3(l.pos), .85 * l.forca, 6.0, Color(1, .76, .48))
			o.light_bake_mode = Light3D.BAKE_DISABLED
			o.light_cull_mask = CAMADA[l.comodo] | 1
			o.omni_attenuation = 1.0
	# uma sonda de reflexo por cômodo: caixa (x0, y0, z0, x1, y1, z1) e intensidade
	var sondas := {"porao": [[0, PY, 0, 8, -.05, 6], .40], "adega": [[8, PY, 0, 14, -.05, 6], .40], "hall_escadaria": [[0, 0, 0, 7, 3.2, 6], .42], "biblioteca": [[7, 0, 0, 14, 3.2, 6], .42], "sotao": [[1, SY, 0, 13, 6.3, 6], .40]}
	for id in sondas:
		var b = sondas[id][0]
		var s: ReflectionProbe = no(ReflectionProbe.new(), "reflexo_" + id, pasta)
		s.size = Vector3(b[3] - b[0] + .06, b[4] - b[1] + .04, b[5] - b[2] + .06)
		s.position = Vector3((b[0] + b[3]) / 2.0, (b[1] + b[4]) / 2.0, (b[2] + b[5]) / 2.0)
		s.box_projection = true
		s.interior = true
		s.update_mode = ReflectionProbe.UPDATE_ONCE
		s.max_distance = 16
		s.blend_distance = .05
		s.intensity = sondas[id][1]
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

# feixes de luar: três lâminas por vão, na direção da lua, com um degradê que some antes do chão
func raios(pasta: Node):
	var v := PackedVector3Array()
	var uv := PackedVector2Array()
	var idx := PackedInt32Array()
	var d := LUA.normalized()
	# vão: canto, lado e altura (vetores), comprimento do feixe
	for f in [[Vector3(1.2, .85, .06), Vector3(1.0, 0, 0), Vector3(0, 1.75, 0), 2.6], [Vector3(3.6, .85, .06), Vector3(1.0, 0, 0), Vector3(0, 1.75, 0), 2.6],
		[Vector3(8.4, .85, .06), Vector3(1.0, 0, 0), Vector3(0, 1.75, 0), 2.6], [Vector3(11.0, .85, .06), Vector3(1.0, 0, 0), Vector3(0, 1.75, 0), 2.6],
		[Vector3(1.65, -.84, .06), Vector3(.6, 0, 0), Vector3(0, .36, 0), 2.7], [Vector3(4.65, -.84, .06), Vector3(.6, 0, 0), Vector3(0, .36, 0), 2.7], [Vector3(12.4, -.84, .06), Vector3(.6, 0, 0), Vector3(0, .36, 0), 2.7],
		[Vector3(4.25, 5.25, 1.05), Vector3(.8, 0, 0), Vector3(0, .38, .76), 2.7], [Vector3(9.65, 5.25, 1.05), Vector3(.8, 0, 0), Vector3(0, .38, .76), 2.7],
		[Vector3(1.05, 4.05, 2.45), Vector3(0, 0, 1.1), Vector3(0, 1.2, 0), 1.9]]:
		for i in 3:
			var q := (i + .5) / 3.0
			for par in [[f[0] + f[2] * q, f[1]], [f[0] + f[1] * q, f[2]]]:
				var k := v.size()
				v.append_array([par[0], par[0] + par[1], par[0] + par[1] + d * f[3], par[0] + d * f[3]])
				uv.append_array([Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 1)])
				idx.append_array([k, k + 1, k + 2, k, k + 2, k + 3])
	var a := []
	a.resize(Mesh.ARRAY_MAX)
	a[Mesh.ARRAY_VERTEX] = v
	a[Mesh.ARRAY_TEX_UV] = uv
	a[Mesh.ARRAY_INDEX] = idx
	var malha := ArrayMesh.new()
	malha.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
	var m: MeshInstance3D = no(MeshInstance3D.new(), "raios_de_luar", pasta)
	m.mesh = malha
	m.material_override = load(RAIZ + "materiais/raio.tres")
	m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	m.gi_mode = GeometryInstance3D.GI_MODE_DISABLED

func animavel(nome: String, pos: Vector3, pai: Node, camada: int) -> AnimatableBody3D:
	var c: AnimatableBody3D = no(AnimatableBody3D.new(), nome, pai)
	c.position = pos
	c.set_meta("id", nome)
	instancia(RAIZ + nome + ".glb", "malha", c, camada)
	if medidas.formas.has(nome): formas(c, medidas.formas[nome])
	return c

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

# as peças que a Etapa D vai mover, já no estado inicial. O estado resolvido fica em metadata
func pecas_dos_puzzles():
	var pasta := no(Node3D.new(), "mecanismos", raiz)
	var d := v3(medidas.vaos.dobradica)
	var esc := animavel("escada_do_sotao", d, pasta, CAMADA.hall_escadaria | CAMADA.sotao)
	var comp: float = medidas.vaos.comp_escada
	var ang := .7
	for i in 60: ang += (d.y - comp * sin(ang) + .06 * cos(ang)) / comp  # o plano de andar encosta no piso
	esc.set_meta("giro_z_baixada", -ang)
	esc.set_meta("opened_by", "lustre_da_biblioteca")
	var porta := animavel("porta_da_adega", Vector3(8.0, PY + .005, 2.515), pasta, CAMADA.porao | CAMADA.adega)
	porta.set_meta("giro_y_aberta", deg_to_rad(112))
	porta.set_meta("opened_by", "quadro_de_luz")
	var cab := animavel("monta_cargas_cabine", Vector3(12.5, PY, 5.50), pasta, CAMADA.adega | CAMADA.sotao)
	cab.set_meta("y_no_sotao", SY - .045)
	var al := animavel("alavanca", Vector3(7.85, PY + .62, 1.45), pasta, CAMADA.porao)
	al.set_meta("giro_z_baixada", deg_to_rad(65))
	al.set_meta("puzzle", "quadro_de_luz")
	var lus := animavel("lustre_da_biblioteca", Vector3(10.6, 3.2, 4.15), pasta, CAMADA.biblioteca)
	lus.set_meta("puzzle", "lustre_da_biblioteca")
	var bri := instancia(RAIZ + "brilho_interruptor_biblioteca.glb", "brilho", lus)
	bri.add_to_group("luz_interruptor_biblioteca", true)
	bri.visible = false
	for q in [["barril_do_contrapeso", Vector3(11.42, PY, 4.25), "empurravel", 25.0, CAMADA.adega], ["trava_do_monta_cargas", Vector3(12.22, SY + 1.025, 5.18), "derrubavel", .9, CAMADA.sotao]]:
		var c: RigidBody3D = no(RigidBody3D.new(), q[0], pasta)
		c.position = q[1]
		c.mass = q[3]
		c.freeze = true
		c.set_meta("id", q[0])
		c.set_meta("puzzle", "monta_cargas")
		c.set_meta("prop_type", "movel_empurravel" if q[2] == "empurravel" else "metal")
		c.add_to_group(q[2], true)
		instancia(RAIZ + q[0] + ".glb", "malha", c, q[4])
		forma_solta(c, medidas.formas[q[0]])
	var perigos := no(Node3D.new(), "perigos", raiz)
	for h in fase.hazards:
		var a: Area3D = no(Area3D.new(), h.id, perigos)
		a.position = v3(h.position)
		a.rotation.y = .5
		a.set_meta("damage", h.damage)
		instancia(RAIZ + h.id + ".glb", "malha", a, CAMADA[h.room])
		formas(a, medidas.formas[h.id])
	# interruptores: área de toque no lugar da peça, com as luzes que ela controla
	var inter := no(Node3D.new(), "interruptores", raiz)
	for s in fase.lighting.switches:
		var a: Area3D = no(Area3D.new(), s.id, inter)
		a.position = v3(s.position)
		a.add_to_group("interruptor", true)
		a.set_meta("room", s.room)
		a.set_meta("lights", s.lights)
		a.set_meta("starts_on", s.starts_on)
		a.set_meta("grupo_de_luz", "luz_" + s.id)
		var f: CollisionShape3D = no(CollisionShape3D.new(), "forma", a)
		f.shape = SphereShape3D.new()
		f.shape.radius = .22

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
		c.set_meta("id", p.id)
		c.set_meta("prop_type", p.type)
		c.add_to_group("empurravel" if t.heavy else "derrubavel", true)
		instancia(RAIZ + "props/%s.glb" % p.id, "malha", c, CAMADA[p.room])
		forma_solta(c, f)

func itens():
	var pasta := no(Node3D.new(), "itens", raiz)
	for i in fase.items.caixa_de_areia.size():
		var q = fase.items.caixa_de_areia[i]
		var areia := instancia("res://items/caixa_areia.glb", "caixa_de_areia_%d" % (i + 1), pasta, CAMADA[q.room])
		areia.position = v3(q.position)
		areia.scale = Vector3.ONE * 1.25
	for i in fase.items.tigelas.size():
		var q = fase.items.tigelas[i]
		var t := instancia("res://items/tigela.glb", "tigela_%d" % (i + 1), pasta, CAMADA[q.room])
		t.position = v3(q.position)
		t.scale = Vector3.ONE * 1.15

func comodos():
	var pasta := no(Node3D.new(), "comodos", raiz)
	for r in fase.rooms:
		var a: Area3D = no(Area3D.new(), r.id, pasta)
		var b = r.bounds_m
		a.set_meta("nome", r.name)
		a.set_meta("camada_de_luz", CAMADA[r.id])  # a Etapa D põe os atores nesta camada ao entrar no cômodo
		a.monitorable = false
		caixa(a, "limite", Vector3(b[0], r.floor_y, b[1]), Vector3(b[2], r.floor_y + 2.7, b[3]))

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

# duas malhas feitas dos próprios colisores: porão, escada, térreo e sótão na mesma região.
# A das gatas fica ativa. A das baratas, mais baixa e fina, passa sob os móveis e fica desligada até a Etapa D dar um mapa a ela.
func navegacao():
	var pasta := no(Node3D.new(), "navegacao", raiz)
	for n in [["gatas", .15, .40, 1], ["baratas", .05, .10, 2]]:
		var nm := NavigationMesh.new()
		nm.cell_size = .05
		nm.cell_height = .05
		nm.agent_radius = n[1]
		nm.agent_height = n[2]
		nm.agent_max_climb = .10
		nm.agent_max_slope = 50
		nm.region_min_size = 4
		nm.edge_max_error = 1.0
		nm.filter_baking_aabb = AABB(Vector3(-.1, PY - .4, -.1), Vector3(14.2, 9.0, 6.2))
		var fonte := NavigationMeshSourceGeometryData3D.new()
		for id in medidas.colisores:
			for c in medidas.colisores[id]:
				var pts := []
				for i in 8: pts.append(Vector3(c[3] if i & 1 else c[0], c[4] if i & 2 else c[1], c[5] if i & 4 else c[2]))
				fonte.add_faces(faces_do_solido(pts), Transform3D())
		for id in medidas.prismas:
			for pr in medidas.prismas[id]:
				fonte.add_faces(faces_do_solido(pr.map(v3)), Transform3D())
		NavigationServer3D.bake_from_source_geometry_data(nm, fonte)
		var reg: NavigationRegion3D = no(NavigationRegion3D.new(), "navegacao_" + n[0], pasta)
		reg.navigation_mesh = nm
		reg.navigation_layers = n[3]
		reg.enabled = n[0] == "gatas"
		print("MONTA navmesh das ", n[0], ": ", nm.get_polygon_count(), " polígonos")
	# ligações que só abrem quando o puzzle é resolvido
	for l in [["ligacao_escada_do_sotao", Vector3(5.62, 0, 3.0), Vector3(1.85, SY, 3.0), "lustre_da_biblioteca"], ["ligacao_monta_cargas", Vector3(12.5, PY, 4.72), Vector3(12.5, SY, 4.72), "monta_cargas"]]:
		var k: NavigationLink3D = no(NavigationLink3D.new(), l[0], pasta)
		k.start_position = l[1]
		k.end_position = l[2]
		k.enabled = false
		k.set_meta("opened_by", l[3])

func marcadores():
	var m := no(Node3D.new(), "marcadores", raiz)
	var g := no(Node3D.new(), "gatas", m)
	var ini := v3(fase.start.position)
	marca("spawn_ziluzinha", g, ini, {"character": "ziluzinha"}, 90)
	marca("spawn_bilili", g, ini + Vector3(-.1, 0, .5), {"character": "bilili"}, 90)
	for gata in ["ziluzinha", "bilili"]:
		var v = fase.victory_spots[gata]
		marca("vitoria_" + gata, g, v3(v.position), {"character": gata, "on": v.on})
	var c := no(Node3D.new(), "checkpoints", m)
	marca("checkpoint_hall_escadaria", c, ini)
	marca("checkpoint_porao", c, Vector3(1.2, PY, 4.6))
	marca("checkpoint_sotao", c, Vector3(1.75, SY, 3.0))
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
	for k in fase.items.caixa_de_areia.size(): marca("caixa_de_areia_%d" % (k + 1), i, v3(fase.items.caixa_de_areia[k].position))
	for k in fase.items.tigelas.size(): marca("tigela_%d" % (k + 1), i, v3(fase.items.tigelas[k].position))
	var ouro: Dictionary = fase.petiscos[2].any_of[1]
	marca("petisco_dourado", i, v3(ouro.position), {"room": ouro.room, "on": ouro.on})
	for k in PETISQUINHOS.size(): marca("petisquinho_%02d" % (k + 1), i, v3(PETISQUINHOS[k]))
	var o := no(Node3D.new(), "objetos", m)
	for p in fase.props: marca(p.id, o, v3(p.position), {"prop_type": p.type})
	marca("barril_do_contrapeso", o, Vector3(11.42, PY, 4.25), {"prop_type": "movel_empurravel"})
	# para onde a Belinha empurra cada peça pesada
	marca("destino_caixote_pesado", o, Vector3(6.62, PY, .52), {"prop": "caixote_pesado"})
	marca("destino_bau_pesado", o, Vector3(7.75, SY, 2.95), {"prop": "bau_pesado"})
	marca("destino_barril_do_contrapeso", o, Vector3(11.42, PY + .038, 5.40), {"prop": "barril_do_contrapeso"})
	var z := no(Node3D.new(), "puzzles", m)
	marca("quadro_de_luz_alavanca", z, Vector3(7.45, PY, 1.45), {"character": "bilili", "ability": "empurrao_pesado"})
	marca("quadro_de_luz_duto", z, Vector3(6.75, PY + 2.2, .40), {"character": "ziluzinha", "ability": "passagem_estreita"})
	marca("quadro_de_luz_fio", z, Vector3(7.74, PY + .9, .46), {"character": "ziluzinha"})
	marca("lustre_da_biblioteca_salto", z, Vector3(10.6, 2.5, 5.74), {"character": "ziluzinha", "ability": "bote_aereo"})
	marca("lustre_da_biblioteca_corda", z, Vector3(11.15, 0, 4.42), {"character": "bilili", "ability": "barrigada_sismica"})
	marca("monta_cargas_cabine", z, Vector3(12.5, PY + .045, 5.45), {"character": "ziluzinha", "ability": "pulo"})
	marca("monta_cargas_barril", z, Vector3(11.42, PY, 3.70), {"character": "bilili", "ability": "empurrao_pesado"})
	marca("monta_cargas_trava", z, Vector3(12.22, SY, 4.75), {"character": "ziluzinha", "ability": "derrubar_com_pata"})

func laco(pontos: Array) -> Curve3D:
	var c := Curve3D.new()
	var n := pontos.size()
	for i in n + 1:
		var t: Vector3 = (v3(pontos[(i + 1) % n]) - v3(pontos[(i + n - 1) % n])) / 6.0
		c.add_point(v3(pontos[i % n]), -t, t)
	return c
