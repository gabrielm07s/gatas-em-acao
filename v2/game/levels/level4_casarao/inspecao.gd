extends Node3D
# Cena de inspeção da Fase 4: as duas gatas em escala real, os interruptores, as peças dos puzzles e um passeio de câmera. Só apresentação, sem gameplay.

const DURACAO := 30.0
const PY := -2.8
const SY := 3.4
# segundo, câmera, alvo. Dois pontos a 0,01 s um do outro são um corte
const PASSEIO := [
	[0.0, Vector3(6.4, 1.80, 3.95), Vector3(1.2, .95, 1.6)],
	[2.6, Vector3(4.4, 1.60, 3.6), Vector3(6.4, 1.05, 1.2)],
	[4.4, Vector3(6.2, 1.50, 4.5), Vector3(3.6, -.40, 5.45)],
	[5.6, Vector3(5.5, .95, 5.46), Vector3(2.0, -2.0, 5.46)],
	[7.4, Vector3(2.4, -1.35, 5.44), Vector3(1.2, -2.0, 3.4)],
	[8.6, Vector3(1.3, -1.15, 4.6), Vector3(3.8, -2.0, 1.6)],
	[10.4, Vector3(3.4, -1.30, 3.0), Vector3(7.0, -2.0, 1.1)],
	[12.0, Vector3(5.2, -1.45, 2.6), Vector3(7.4, -1.75, .95)],
	[13.0, Vector3(6.4, -1.40, 3.0), Vector3(9.4, -1.95, 2.9)],
	[14.4, Vector3(8.9, -1.25, 3.3), Vector3(12.0, -2.0, 1.4)],
	[16.2, Vector3(9.8, -1.30, 2.8), Vector3(12.4, -2.0, 5.5)],
	[16.21, Vector3(7.5, 1.75, 1.1), Vector3(11.6, 1.05, 4.6)],
	[18.4, Vector3(8.6, 1.65, 2.2), Vector3(12.6, 1.15, 3.2)],
	[19.8, Vector3(9.3, 1.60, 2.4), Vector3(9.8, 1.60, 5.8)],
	[19.81, Vector3(6.3, 1.25, 4.1), Vector3(3.4, 1.60, 2.8)],
	[21.2, Vector3(5.75, 1.45, 3.05), Vector3(2.2, 3.05, 3.0)],
	[22.8, Vector3(3.2, 3.55, 3.0), Vector3(1.0, 4.70, 3.0)],
	[24.0, Vector3(2.2, 4.75, 3.35), Vector3(3.6, 4.35, 1.4)],
	[25.6, Vector3(4.6, 4.85, 4.5), Vector3(8.4, 4.30, 2.6)],
	[27.4, Vector3(6.6, 4.90, 4.2), Vector3(8.8, 4.45, 2.8)],
	[27.41, Vector3(9.65, 4.85, 4.7), Vector3(12.6, 4.10, 1.7)],
	[30.0, Vector3(10.3, 4.80, 4.3), Vector3(12.4, 4.15, 2.6)],
]
# Belinha: segundo, posição
const ROTA := [
	[0.0, Vector3(2.6, 0, 2.2)], [2.4, Vector3(4.6, 0, 2.2)], [4.0, Vector3(6.2, 0, 4.4)], [4.01, Vector3(5.7, 0, 5.46)], [7.4, Vector3(1.9, PY, 5.46)], [8.6, Vector3(1.9, PY, 3.6)],
	[11.6, Vector3(5.75, PY, 1.95)], [12.6, Vector3(5.75, PY, 1.95)], [13.4, Vector3(7.3, PY, 2.95)], [15.2, Vector3(10.7, PY, 3.4)], [16.2, Vector3(11.42, PY, 3.70)],
	[16.21, Vector3(9.3, 0, 3.0)], [18.0, Vector3(10.9, 0, 3.4)], [19.8, Vector3(11.1, 0, 4.0)], [19.81, Vector3(5.5, 0, 3.0)], [20.0, Vector3(5.3, .06, 3.0)], [22.4, Vector3(2.45, 3.12, 3.0)], [22.7, Vector3(1.95, SY, 3.0)],
	[24.0, Vector3(3.6, SY, 2.1)], [26.2, Vector3(7.85, SY, 2.95)], [27.4, Vector3(7.85, SY, 2.95)], [27.41, Vector3(10.4, SY, 3.0)], [30.0, Vector3(11.4, SY, 2.6)],
]
# Ziluzinha: segundo, posição, para onde olha
const ZILU := [
	[0.0, Vector3(3.6, 0, 2.9), Vector3(1, 0, .6)], [4.0, Vector3(6.0, 0, 5.2), Vector3(-1, 0, .4)], [5.6, Vector3(1.4, PY, 3.6), Vector3(1, 0, .3)], [9.4, Vector3(6.4, PY + 2.2, .40), Vector3(1, 0, .2)],
	[13.2, Vector3(9.9, PY + 1.7, .28), Vector3(.4, 0, 1)], [15.4, Vector3(12.5, PY + .045, 5.40), Vector3(-.2, 0, -1)], [16.21, Vector3(10.35, 2.5, 5.74), Vector3(.2, 0, -1)],
	[19.81, Vector3(4.0, 0, 4.0), Vector3(-1, 0, -.6)], [21.8, Vector3(3.6, SY + 1.95, 3.0), Vector3(-1, 0, .2)], [24.6, Vector3(8.6, SY + 1.30, 2.05), Vector3(-1, 0, .5)], [27.41, Vector3(11.9, SY + 1.95, 3.0), Vector3(-1, 0, .5)],
]
# nome da foto: [Ziluzinha (posição, para onde olha, clip), Belinha (idem), interruptores ligados, estado resolvido]
const HALL := ["interruptor_hall"]
const POSES := {
	"hall": [[Vector3(3.9, 0, 2.6), Vector3(.8, 0, .6), "idle"], [Vector3(2.7, 0, 1.6), Vector3(1, 0, .8), "idle"], HALL, false],
	"hall_escada": [[Vector3(5.9, .0, 4.75), Vector3(-.6, 0, -1), "idle"], [Vector3(4.6, -.77, 5.46), Vector3(-1, 0, 0), "walk"], HALL, false],
	"hall_aparador": [[Vector3(6.70, 1.95, .55), Vector3(-1, 0, .5), "idle"], [Vector3(6.68, .90, 1.32), Vector3(-1, 0, .3), "idle"], HALL, false],
	"escada_baixada": [[Vector3(3.35, 2.10, 3.0), Vector3(-1, 0, 0), "idle"], [Vector3(5.0, .42, 3.0), Vector3(-1, 0, 0), "walk"], HALL, true],
	"biblioteca": [[Vector3(10.2, 2.5, 5.72), Vector3(.1, 0, -1), "idle"], [Vector3(9.8, 0, 3.3), Vector3(-.5, 0, -1), "idle"], [], false],
	"biblioteca_lareira": [[Vector3(11.1, 0, 3.1), Vector3(-.5, 0, .4), "idle"], [Vector3(11.7, 0, 1.9), Vector3(1, 0, .2), "idle"], [], false],
	"biblioteca_acesa": [[Vector3(10.2, 2.5, 5.72), Vector3(.4, 0, -1), "idle"], [Vector3(11.15, 0, 4.0), Vector3(.7, 0, -1), "idle"], ["interruptor_biblioteca"], false],
	"porao": [[Vector3(3.0, PY + .95, .95), Vector3(-.3, 0, 1), "idle"], [Vector3(2.9, PY, 3.1), Vector3(-.3, 0, 1), "idle"], [], false],
	"porao_escada": [[Vector3(4.7, PY, 3.3), Vector3(1, 0, -.4), "idle"], [Vector3(3.4, PY + 1.13, 5.46), Vector3(-1, 0, 0), "walk"], [], false],
	"passagem_bloqueada": [[Vector3(5.7, PY + 2.2, .40), Vector3(.7, 0, 1), "idle"], [Vector3(6.35, PY, 2.35), Vector3(.1, 0, -1), "idle"], [], false],
	"porao_duto": [[Vector3(6.55, PY + 2.2, .40), Vector3(1, 0, .25), "idle"], [Vector3(5.9, PY, 2.0), Vector3(1, 0, -.4), "idle"], [], false],
	"porao_areia": [[Vector3(5.75, PY, 4.75), Vector3(.7, 0, -1), "idle"], [Vector3(4.95, PY + .10, 5.42), Vector3(-.7, 0, -1), "idle"], [], false],
	"adega": [[Vector3(10.0, PY + 1.7, .28), Vector3(-.2, 0, 1), "idle"], [Vector3(10.35, PY + .8, 1.06), Vector3(-.6, 0, 1), "idle"], [], false],
	"adega_monta_cargas": [[Vector3(12.5, PY + .045, 5.36), Vector3(-.5, 0, -1), "idle"], [Vector3(11.42, PY, 3.62), Vector3(0, 0, 1), "walk"], [], false],
	"sotao": [[Vector3(3.6, SY + 1.95, 3.0), Vector3(.9, 0, .5), "idle"], [Vector3(4.3, SY, 3.1), Vector3(1, 0, .4), "idle"], [], false],
	"sotao_aceso": [[Vector3(3.6, SY + 1.95, 3.0), Vector3(.9, 0, .5), "idle"], [Vector3(4.3, SY, 3.1), Vector3(1, 0, .4), "idle"], ["cordinha_sotao"], false],
	"sotao_barricada": [[Vector3(8.6, SY + 1.30, 2.05), Vector3(-1, 0, .3), "idle"], [Vector3(7.75, SY, 2.95), Vector3(1, 0, 0), "walk"], [], false],
	"sotao_leste": [[Vector3(11.0, SY, 2.9), Vector3(-1, 0, .5), "idle"], [Vector3(11.9, SY, 2.5), Vector3(-.8, 0, .9), "idle"], [], false],
	"sotao_areia": [[Vector3(2.55, SY, 4.5), Vector3(.8, 0, -.7), "idle"], [Vector3(1.86, SY + .10, 4.52), Vector3(1, 0, -.6), "idle"], [], false],
	"sotao_viga": [[Vector3(6.75, SY + 1.95, 3.0), Vector3(.8, 0, .6), "idle"], [Vector3(6.6, SY, 3.7), Vector3(-.2, 0, 1), "idle"], [], false],
	"canto_porao_no": [[Vector3(.62, PY, 5.40), Vector3(.5, 0, -1), "idle"]], "canto_porao_se": [[Vector3(6.55, PY, 5.05), Vector3(-1, 0, -.6), "idle"]],
	"canto_porao_escada": [[Vector3(3.05, PY, 5.40), Vector3(.4, 0, -1), "idle"]], "canto_adega_ne": [[Vector3(13.45, PY, 4.70), Vector3(-1, 0, -.5), "idle"]],
	"canto_adega_so": [[Vector3(8.45, PY, 3.55), Vector3(1, 0, -.7), "idle"]], "canto_sotao_so": [[Vector3(2.55, SY, .42), Vector3(-.4, 0, 1), "idle"]],
	"canto_sotao_se": [[Vector3(12.76, SY, .48), Vector3(-.3, 0, 1), "idle"]], "canto_sotao_ne": [[Vector3(11.75, SY, 5.30), Vector3(-.8, 0, -1), "idle"]],
	"canto_sotao_viga": [[Vector3(11.9, SY + 1.95, 3.0), Vector3(-1, 0, .6), "idle"]], "canto_hall_no": [[Vector3(.55, 0, 5.40), Vector3(1, 0, -.6), "idle"]],
	"canto_bib_no": [[Vector3(7.50, 0, 4.98), Vector3(1, 0, -.7), "idle"]], "canto_bib_ne": [[Vector3(13.40, 0, 5.40), Vector3(-1, 0, -.6), "idle"]],
}

var t := -2.0  # espera as sondas de reflexo antes de andar
var passeando := true
@onready var cam: Camera3D = $camera
@onready var zilu: Node3D = $ziluzinha
@onready var bel: Node3D = $bilili
@onready var anim_z: AnimationPlayer = zilu.find_children("*", "AnimationPlayer", true, false).front()
@onready var anim_b: AnimationPlayer = bel.find_children("*", "AnimationPlayer", true, false).front()
@onready var mec: Node3D = $fase/mecanismos

func _ready():
	for n in [cam, zilu, bel]: n.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF  # movidos por quadro, não pela física
	for n in mec.get_children():
		n.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
		if n is AnimatableBody3D: n.sync_to_physics = false
	for p in [anim_z, anim_b]:
		for a in ["idle", "walk"]: p.get_animation(a).loop_mode = Animation.LOOP_LINEAR
	poe(zilu, anim_z, Vector3(3.6, 0, 2.9), Vector3(1, 0, .6), "idle")

func acende(ligados: Array):
	for a in $fase/interruptores.get_children():
		get_tree().set_group(a.get_meta("grupo_de_luz"), "visible", String(a.name) in ligados)

func escada(quanto: float):
	mec.get_node("escada_do_sotao").rotation.z = mec.get_node("escada_do_sotao").get_meta("giro_z_baixada") * quanto

func porta(quanto: float):
	mec.get_node("porta_da_adega").rotation.y = mec.get_node("porta_da_adega").get_meta("giro_y_aberta") * quanto

func parado():
	# para as fotos: câmera de fora e as gatas em pose
	passeando = false
	cam.current = false

func na_foto(nome: String):
	var q: Array = POSES.get(nome.trim_suffix("_vazio"), POSES.hall)
	zilu.visible = not nome.ends_with("_vazio")
	bel.visible = q.size() > 1
	poe(zilu, anim_z, q[0][0], q[0][1], q[0][2], true)
	if bel.visible: poe(bel, anim_b, q[1][0], q[1][1], q[1][2], true)
	for a in [anim_z, anim_b]: a.seek(.3, true)
	acende(q[2] if q.size() > 2 else [])
	escada(1.0 if q.size() > 3 and q[3] else 0.0)
	porta(0.0)

# cada gata só recebe as lâmpadas do cômodo em que está
func camada(gata: Node3D):
	for a in $fase/comodos.get_children():
		var c: CollisionShape3D = a.get_child(0)
		if AABB(c.global_position - c.shape.size / 2, c.shape.size).grow(.02).has_point(gata.global_position + Vector3(0, .1, 0)):
			for m in gata.find_children("*", "VisualInstance3D", true, false): m.layers = a.get_meta("camada_de_luz")
			return

func poe(gata: Node3D, anim: AnimationPlayer, pos: Vector3, rumo: Vector3, clip: String, ja := false):
	gata.global_position = pos
	gata.look_at(pos - rumo, Vector3.UP)  # a frente das gatas é +Z
	camada(gata)
	if anim.current_animation != clip: anim.play(clip, 0.0 if ja else .2)

func suave(lista: Array, k: int, quando: float) -> Vector3:
	# Catmull-Rom no tempo
	var i := 0
	while i < lista.size() - 2 and quando >= lista[i + 1][0]: i += 1
	var a = lista[i]
	var b = lista[i + 1]
	var corte := func(p, q): return absf(p[0] - q[0]) < .05
	var ant = lista[i - 1] if i > 0 and not corte.call(lista[i - 1], a) else a
	var dep = lista[i + 2] if i + 2 < lista.size() and not corte.call(b, lista[i + 2]) else b
	var x := clampf((quando - a[0]) / (b[0] - a[0]), 0, 1)
	return a[k].cubic_interpolate_in_time(b[k], ant[k], dep[k], x, b[0] - a[0], ant[0] - a[0] if ant != a else -1.0, dep[0] - a[0] if dep != b else b[0] - a[0] + 1.0)

func _process(d: float):
	if not passeando: return
	t = fmod(t + d, DURACAO)
	var q := maxf(t, 0)
	cam.look_at_from_position(suave(PASSEIO, 1, q), suave(PASSEIO, 2, q))
	# no passeio, a biblioteca começa apagada e acende no meio; o sótão acende ao passar pela cordinha
	acende(HALL + (["interruptor_biblioteca"] if q > 18.6 and q < 20.0 else []))
	porta(smoothstep(12.2, 13.2, q))
	escada(1.0 if q > 19.8 else 0.0)
	var i := 0
	while i < ZILU.size() - 1 and q >= ZILU[i + 1][0]: i += 1
	poe(zilu, anim_z, ZILU[i][1], ZILU[i][2], "idle", true)
	i = 0
	while i < ROTA.size() - 2 and q >= ROTA[i + 1][0]: i += 1
	var x := clampf((q - ROTA[i][0]) / (ROTA[i + 1][0] - ROTA[i][0]), 0, 1)
	var de: Vector3 = ROTA[i][1]
	var ate: Vector3 = ROTA[i + 1][1]
	var rumo := Vector3(ate.x - de.x, 0, ate.z - de.z)
	var andando: bool = x > 0 and x < 1 and rumo.length() > .05 and ROTA[i + 1][0] - ROTA[i][0] > .05
	poe(bel, anim_b, de.lerp(ate, x), rumo if rumo.length() > .05 else Vector3(1, 0, -.3), "walk" if andando else "idle")
