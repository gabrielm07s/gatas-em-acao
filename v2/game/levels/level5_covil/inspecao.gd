extends Node3D
# Cena de inspeção da Fase 5: as duas gatas e a Dona Baratona em escala real, com um passeio que ensaia a entrada do Chefão. Só apresentação, sem gameplay.

const DURACAO := 30.0
const RALO := Vector3(11, 0, 6)
const LUSTRE := Vector3(13.2, 3.1, 8.5)
# segundo, câmera, alvo, campo de visão. Dois pontos a 0,01 s um do outro são um corte
const PASSEIO := [
	[0.0, Vector3(.9, 1.05, 6.9), Vector3(3.4, .95, 5.3), 68], [2.2, Vector3(3.3, .95, 6.5), Vector3(8.0, 1.05, 5.9), 68], [4.0, Vector3(5.9, 1.25, 6.35), Vector3(11.0, 1.05, 5.4), 66],
	# tomadas de chefao_apresentacao: plano geral, das patas à coroa, zoom seco e a dupla
	[4.01, Vector3(8.6, 2.75, 11.2), Vector3(11.05, 1.10, 4.6), 62], [6.6, Vector3(9.9, 2.15, 10.7), Vector3(11.05, 1.25, 4.6), 58],
	[6.61, Vector3(11.75, .16, 7.75), Vector3(11.0, .10, 6.15), 46], [9.2, Vector3(11.40, .92, 7.95), Vector3(11.0, .62, 6.0), 46], [9.6, Vector3(11.15, .72, 7.55), Vector3(11.0, .60, 6.2), 40], [11.2, Vector3(11.15, .74, 7.60), Vector3(11.0, .60, 6.2), 40],
	[11.21, Vector3(8.35, .64, 6.85), Vector3(6.4, .26, 5.95), 48], [13.0, Vector3(8.15, .60, 6.60), Vector3(6.4, .26, 5.95), 46],
	# volta na arena
	[13.01, Vector3(8.4, 1.35, 2.9), Vector3(5.9, 1.05, .7), 68], [15.4, Vector3(10.2, 1.55, 3.7), Vector3(11.1, 1.35, 1.0), 66], [17.6, Vector3(12.5, 2.1, 3.7), Vector3(14.8, 1.9, .4), 66], [19.6, Vector3(13.7, 2.35, 5.2), Vector3(16.9, 1.6, 5.6), 68],
	[21.6, Vector3(14.1, 2.1, 6.4), Vector3(15.9, 1.4, 9.8), 68], [22.8, Vector3(12.6, 1.8, 6.6), Vector3(13.8, 1.7, 9.4), 66],
	# estágio 2: rasante e pouso no lustre
	[22.81, Vector3(9.2, 1.25, 10.2), Vector3(12.6, 2.3, 7.4), 66], [25.4, Vector3(9.0, 1.40, 9.6), Vector3(12.9, 2.6, 8.1), 64],
	[25.41, Vector3(8.6, 1.25, 8.9), Vector3(6.0, .40, 10.9), 62], [27.4, Vector3(7.9, 1.05, 9.2), Vector3(6.0, .35, 10.8), 60],
	[27.41, Vector3(13.2, 2.2, 6.3), Vector3(11.10, 1.12, 1.9), 54], [30.0, Vector3(12.70, 2.05, 5.55), Vector3(11.10, 1.22, 1.9), 50],
]
# segundo, posição, para onde olha, clip. Entre dois pontos com o mesmo clip de andar, a personagem se move
const ZILU := [
	[0.0, Vector3(2.0, 0, 5.75), Vector3(1, 0, .05), "walk"], [4.0, Vector3(6.55, 0, 5.55), Vector3(1, 0, 0), "idle"], [13.01, Vector3(13.2, 2.1, .45), Vector3(-.5, 0, 1), "idle"], [18.6, Vector3(16.7, 3.1, 4.2), Vector3(-1, 0, .5), "idle"],
	[21.0, Vector3(14.05, 1.7, 9.45), Vector3(-1, 0, -1), "idle"], [25.41, Vector3(7.25, 0, 10.75), Vector3(-1, 0, -.2), "idle"], [27.41, Vector3(11, 1.8, 1.25), Vector3(.25, 0, 1), "victory"],
]
const BELINHA := [
	[0.0, Vector3(1.2, 0, 6.5), Vector3(1, 0, -.02), "walk"], [4.0, Vector3(6.45, 0, 6.40), Vector3(1, 0, 0), "idle"], [13.01, Vector3(9.28, .9, 1.78), Vector3(.6, 0, 1), "idle"], [18.6, Vector3(15.18, 0, 6.70), Vector3(0, 0, 1), "walk"],
	[21.8, Vector3(15.18, 0, 8.85), Vector3(0, 0, 1), "idle"], [22.81, Vector3(8.2, 0, 7.6), Vector3(1, 0, .3), "idle"], [25.41, Vector3(6.30, .10, 10.35), Vector3(.9, 0, -.5), "idle"], [27.41, Vector3(11.35, 0, 3.05), Vector3(.30, 0, 1), "victory"],
]
const CHEFE := [[0.0, "idle"], [6.61, "idle"], [9.6, "roar"], [11.21, "idle"], [13.01, "idle"], [22.81, "fly"], [27.41, ""]]
# nome da foto: [Ziluzinha (posição, para onde olha, clip), Belinha (idem), Dona Baratona (idem, ou vazio)]
const CHEFONA := [RALO, Vector3(.12, 0, 1), "idle"]
const POSES := {
	"geral": [[Vector3(9.0, 0, 7.6), Vector3(1, 0, -.7), "idle"], [Vector3(8.6, 0, 6.6), Vector3(1, 0, -.2), "idle"], CHEFONA],
	"geral_leste": [[Vector3(13.4, 2.1, .45), Vector3(-.4, 0, 1), "idle"], [Vector3(9.0, 0, 7.4), Vector3(1, 0, -.6), "idle"], CHEFONA],
	"trono": [[Vector3(9.35, .9, 1.85), Vector3(.5, 0, 1), "idle"], [Vector3(12.7, 0, 7.4), Vector3(-1, 0, -.8), "idle"], [RALO, Vector3(0, 0, 1), "idle"]],
	"baratona": [[Vector3(8.4, 0, 4.0), Vector3(1, 0, .7), "idle"], [Vector3(8.8, 0, 4.9), Vector3(1, 0, .5), "idle"], [RALO, Vector3(.45, 0, 1), "roar"]],
	"ralo": [[Vector3(9.35, 0, 7.1), Vector3(1, 0, -.7), "idle"], [Vector3(12.95, 0, 6.5), Vector3(-1, 0, -.3), "idle"], []],
	"entrada": [[Vector3(6.55, 0, 5.55), Vector3(1, 0, 0), "idle"], [Vector3(6.45, 0, 6.40), Vector3(1, 0, 0), "idle"], [RALO, Vector3(-1, 0, 0), "idle"]],
	"plano_geral": [[Vector3(6.55, 0, 5.55), Vector3(1, 0, 0), "idle"], [Vector3(6.45, 0, 6.40), Vector3(1, 0, 0), "idle"], [RALO, Vector3(0, 0, 1), "idle"]],
	"dupla": [[Vector3(6.55, 0, 5.55), Vector3(1, 0, .2), "idle"], [Vector3(6.45, 0, 6.40), Vector3(1, 0, 0), "idle"], [RALO, Vector3(-1, 0, 0), "idle"]],
	"zilu_alto": [[Vector3(14.1, 2.1, .47), Vector3(-.6, 0, 1), "idle"], [Vector3(13.0, .7, 1.02), Vector3(.2, 0, 1), "idle"], CHEFONA],
	"zilu_cano": [[Vector3(16.70, 3.1, 5.0), Vector3(-1, 0, .7), "idle"], [Vector3(15.18, 0, 6.8), Vector3(0, 0, 1), "idle"], CHEFONA],
	"lustre": [[Vector3(14.0, 1.7, 9.35), Vector3(-1, 0, -1), "idle"], [Vector3(13.1, .9, 9.95), Vector3(-.8, 0, .6), "idle"], CHEFONA],
	"voo": [[Vector3(13.35, 3.1, 8.65), Vector3(-1, 0, -.9), "idle"], [Vector3(9.9, 0, 8.6), Vector3(.7, 0, -1), "idle"], [Vector3(11.5, 2.15, 6.7), Vector3(-.35, 0, 1), "fly"]],
	"areia": [[Vector3(7.25, 0, 10.75), Vector3(-1, 0, -.3), "idle"], [Vector3(6.30, .10, 10.35), Vector3(1, 0, -.7), "idle"], CHEFONA],
	"tunel": [[Vector3(2.6, .7, 4.8), Vector3(1, 0, .4), "idle"], [Vector3(1.30, 0, 6.85), Vector3(-.5, 0, .7), "idle"], CHEFONA],
	"nicho": [[Vector3(2.55, 2.1, 4.22), Vector3(1, 0, .1), "idle"], [Vector3(3.2, 0, 5.8), Vector3(-.4, 0, -1), "idle"], CHEFONA],
	"interditada": [[Vector3(16.1, 0, 5.1), Vector3(-1, 0, .5), "idle"], [Vector3(15.6, 0, 6.6), Vector3(-1, 0, .2), "idle"], CHEFONA],
	"despensa_sul": [[Vector3(9.9, 1.7, 11.55), Vector3(-.2, 0, -1), "idle"], [Vector3(11.1, .9, 11.5), Vector3(-.5, 0, -1), "idle"], CHEFONA],
	"bancada": [[Vector3(16.70, 3.1, 8.4), Vector3(-1, 0, -.2), "idle"], [Vector3(16.62, .9, 9.1), Vector3(-1, 0, -.4), "idle"], CHEFONA],
	"vitoria": [[Vector3(11, 1.8, 1.25), Vector3(.25, 0, 1), "victory"], [Vector3(11.35, 0, 3.05), Vector3(.30, 0, 1), "victory"], []],
	"noroeste": [[Vector3(6.6, 2.1, .45), Vector3(.5, 0, 1), "idle"], [Vector3(5.40, .7, 2.0), Vector3(1, 0, .5), "idle"], CHEFONA],
	"canto_noroeste": [[Vector3(5.80, 0, .98), Vector3(1, 0, .7), "idle"]], "canto_nordeste": [[Vector3(16.12, 0, 2.13), Vector3(-1, 0, .3), "idle"]], "canto_sudeste": [[Vector3(15.55, 0, 11.50), Vector3(-.4, 0, -1), "idle"]],
	"canto_sudoeste": [[Vector3(6.55, 0, 11.45), Vector3(.3, 0, -1), "idle"]], "canto_prateleira": [[Vector3(13.4, 2.1, .45), Vector3(-1, 0, .6), "idle"]], "canto_alto": [[Vector3(15.6, 3.1, .45), Vector3(-1, 0, .5), "idle"]],
	"canto_cano": [[Vector3(16.70, 3.1, 10.8), Vector3(-1, 0, -.6), "idle"]], "canto_tunel_oeste": [[Vector3(.55, 0, 7.60), Vector3(1, 0, -.5), "idle"]], "canto_tunel_norte": [[Vector3(.95, 0, 5.25), Vector3(1, 0, .4), "idle"]],
	"canto_nicho": [[Vector3(2.60, 2.1, 4.20), Vector3(.8, 0, .6), "idle"]], "canto_trono": [[Vector3(11.0, 1.8, 1.25), Vector3(-.4, 0, 1), "idle"]], "canto_centro": [[Vector3(10.05, 0, 5.55), Vector3(-1, 0, .5), "idle"]],
}

var t := -2.0  # espera as sondas de reflexo antes de andar
var passeando := true
@onready var cam: Camera3D = $camera
@onready var zilu: Node3D = $ziluzinha
@onready var bel: Node3D = $bilili
@onready var chefe: Node3D = $dona_baratona
@onready var portao: AnimatableBody3D = $fase/mecanismos/portao_de_grade
@onready var caixote: Node3D = $fase/objetos/caixote_solto

func anim(quem: Node3D) -> AnimationPlayer:
	return quem.find_children("*", "AnimationPlayer", true, false).front()

func _ready():
	for n in [cam, zilu, bel, chefe, portao, caixote]: n.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF  # movidos por quadro, não pela física
	portao.sync_to_physics = false
	for q in [zilu, bel, chefe]:
		for a in ["idle", "walk", "fly"]:
			if anim(q).has_animation(a): anim(q).get_animation(a).loop_mode = Animation.LOOP_LINEAR
	petisco()
	partes("carapaca_inteira")
	poe(zilu, ZILU[0][1], ZILU[0][2], "idle")

# o Petisco Dourado do nicho, com a mesma forma que o gameplay desenha no marcador
func petisco():
	var m := MeshInstance3D.new()
	m.mesh = CylinderMesh.new()
	m.mesh.top_radius = .048
	m.mesh.bottom_radius = .06
	m.mesh.height = .04
	m.mesh.radial_segments = 6
	m.mesh.material = StandardMaterial3D.new()
	m.mesh.material.albedo_color = Color("ffcb32")
	m.position.y = .035
	$fase/marcadores/itens/petisco_dourado.add_child(m)

# a Baratona mostra uma carapaça por vez e as asas só no estágio 2
func partes(casca: String):
	for m in chefe.find_children("*", "MeshInstance3D", true, false):
		if String(m.name).begins_with("carapaca"): m.visible = m.name == casca
		elif m.name == "asas": m.visible = casca == ""

func parado():
	# para as fotos: câmera de fora e as personagens em pose
	passeando = false
	cam.current = false

func na_foto(nome: String):
	var q: Array = POSES.get(nome.trim_suffix("_vazio"), POSES.geral)
	zilu.visible = not nome.ends_with("_vazio")
	bel.visible = q.size() > 1
	chefe.visible = q.size() > 2 and not q[2].is_empty()
	for par in [[zilu, 0], [bel, 1], [chefe, 2]]:
		if not par[0].visible: continue
		var p: Array = q[par[1]]
		poe(par[0], p[0], p[1], p[2], true)
		anim(par[0]).seek({"idle": .3, "roar": .75, "victory": 1.1}.get(p[2], .1), true)
	if chefe.visible: partes("" if q[2][2] == "fly" else "carapaca_inteira")

func poe(quem: Node3D, pos: Vector3, rumo: Vector3, clip: String, ja := false):
	quem.global_position = pos
	quem.look_at(pos - rumo, Vector3.UP)  # a frente das personagens é +Z
	if anim(quem).current_animation != clip and anim(quem).assigned_animation != clip: anim(quem).play(clip, 0.0 if ja else .2)

func suave(lista: Array, k: int, quando: float):
	# Catmull-Rom no tempo. Serve para vetor e para número
	var i := 0
	while i < lista.size() - 2 and quando >= lista[i + 1][0]: i += 1
	var a = lista[i]
	var b = lista[i + 1]
	var x := clampf((quando - a[0]) / (b[0] - a[0]), 0, 1)
	if a[k] is int: return lerpf(a[k], b[k], smoothstep(0, 1, x))
	var corte := func(p, q): return absf(p[0] - q[0]) < .05
	var ant = lista[i - 1] if i > 0 and not corte.call(lista[i - 1], a) else a
	var dep = lista[i + 2] if i + 2 < lista.size() and not corte.call(b, lista[i + 2]) else b
	return a[k].cubic_interpolate_in_time(b[k], ant[k], dep[k], x, b[0] - a[0], ant[0] - a[0] if ant != a else -1.0, dep[0] - a[0] if dep != b else b[0] - a[0] + 1.0)

func anda(quem: Node3D, rota: Array, q: float):
	var i := 0
	while i < rota.size() - 1 and q >= rota[i + 1][0]: i += 1
	var p = rota[i]
	var pos: Vector3 = p[1]
	if p[3] == "walk": pos = pos.lerp(rota[i + 1][1], (q - p[0]) / (rota[i + 1][0] - p[0]))
	poe(quem, pos, p[2], p[3], p[3] == "victory")

func _process(d: float):
	if not passeando: return
	t = fmod(t + d, DURACAO)
	var q := maxf(t, 0)
	cam.look_at_from_position(suave(PASSEIO, 1, q), suave(PASSEIO, 2, q))
	cam.fov = suave(PASSEIO, 3, q)
	anda(zilu, ZILU, q)
	anda(bel, BELINHA, q)
	# o portão cai logo depois que a dupla entra
	portao.position.y = portao.get_meta("y_aberto") * (1.0 - smoothstep(4.4, 4.9, q) ** 2)
	caixote.position.z = 7.45 + clampf((q - 18.6) / 3.2, 0, 1) * 2.15
	var i := 0
	while i < CHEFE.size() - 1 and q >= CHEFE[i + 1][0]: i += 1
	var clip: String = CHEFE[i][1]
	chefe.visible = clip != ""
	if clip == "fly":  # entra em rasante e pousa no lustre
		partes("")
		var x := smoothstep(22.8, 25.2, q)
		var c := Vector3(9.4, 1.5, 4.6).lerp(Vector3(11.4, 1.55, 6.6), x).lerp(Vector3(11.4, 1.55, 6.6).lerp(LUSTRE + Vector3(0, .25, 0), x), x)
		poe(chefe, c, Vector3(1, 0, .85), "fly")
	elif clip:
		partes("carapaca_inteira")
		poe(chefe, RALO, Vector3(-1, 0, 0) if q < 4.01 else Vector3(.05, 0, 1) if q < 13.0 else Vector3(1, 0, .3 - (q - 13.0) * .1), clip)
