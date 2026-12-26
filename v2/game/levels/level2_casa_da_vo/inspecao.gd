extends Node3D
# Cena de inspeção da Fase 2: as duas gatas em escala real e um passeio de câmera. Só apresentação, sem gameplay.

const DURACAO := 28.0
# segundo, câmera, alvo. Dois pontos a 0,01 s um do outro são um corte
const PASSEIO := [
	[0.0, Vector3(7.45, 1.45, 5.15), Vector3(2.5, .75, 5.6)],
	[2.6, Vector3(5.3, 1.25, 5.65), Vector3(3.7, .95, 3.6)],
	[4.6, Vector3(4.4, 1.30, 4.6), Vector3(2.0, .95, 1.4)],
	[6.8, Vector3(4.35, 1.50, 3.55), Vector3(1.2, 1.05, .5)],
	[9.0, Vector3(3.9, 1.60, 1.85), Vector3(.7, 1.00, 1.7)],
	[11.0, Vector3(2.0, 1.55, .95), Vector3(4.9, .95, 3.4)],
	[12.8, Vector3(4.3, 1.45, 1.25), Vector3(7.0, 1.05, 1.3)],
	[12.81, Vector3(5.62, 1.72, .92), Vector3(7.5, 1.10, 1.85)],
	[16.2, Vector3(5.82, 1.95, .58), Vector3(7.15, 1.55, 2.35)],
	[16.21, Vector3(3.0, 1.45, 4.85), Vector3(6.6, 1.55, 6.1)],
	[18.4, Vector3(4.3, 1.50, 5.25), Vector3(4.6, .55, 8.2)],
	[20.4, Vector3(4.05, 1.30, 7.05), Vector3(7.4, .55, 9.7)],
	[22.4, Vector3(5.6, 1.75, 7.3), Vector3(10.9, .65, 9.3)],
	[24.4, Vector3(8.6, 1.80, 7.7), Vector3(6.0, .35, 10.4)],
	[26.2, Vector3(7.6, 1.75, 9.9), Vector3(1.0, .60, 8.5)],
	[28.0, Vector3(7.4, 2.10, 10.55), Vector3(3.2, 1.10, 5.2)],
]
# rota da Belinha: segundo, posição
const ROTA := [
	[1.2, Vector3(2.6, 0, 5.45)], [3.4, Vector3(4.375, 0, 5.1)], [4.6, Vector3(4.375, 0, 4.1)], [7.0, Vector3(4.1, 0, 2.6)], [9.0, Vector3(2.6, 0, 3.9)],
	[11.0, Vector3(4.3, 0, 3.0)], [12.6, Vector3(5.0, 0, 1.2)], [14.4, Vector3(6.5, 0, 1.25)], [16.2, Vector3(6.5, 0, 1.25)], [16.21, Vector3(4.05, 0, 5.4)],
	[18.6, Vector3(4.05, 0, 6.4)], [19.6, Vector3(4.05, -.3, 7.3)], [22.0, Vector3(6.4, -.3, 8.9)], [24.4, Vector3(5.0, -.3, 8.4)], [28.0, Vector3(4.4, -.3, 7.9)],
]
# nome da foto: [Ziluzinha (posição, para onde olha, clip), Belinha (idem)]
const POSES := {
	"cozinha": [[Vector3(2.5, 1.55, .42), Vector3(1, 0, .4), "idle"], [Vector3(2.15, .78, 2.62), Vector3(1, 0, .7), "idle"]],
	"cozinha_fogao": [[Vector3(2.5, 1.55, .42), Vector3(-.4, 0, 1), "idle"], [Vector3(1.7, 0, 1.15), Vector3(1, 0, .4), "idle"]],
	"cozinha_pia": [[Vector3(.45, .88, 1.3), Vector3(1, 0, .6), "idle"], [Vector3(1.55, 0, 2.4), Vector3(.5, 0, 1), "idle"]],
	"cozinha_mesa": [[Vector3(5.0, 0, 2.05), Vector3(-1, 0, -.5), "idle"], [Vector3(2.15, .78, 2.62), Vector3(-.6, 0, -1), "idle"]],
	"despensa": [[Vector3(7.66, 1.55, .65), Vector3(-1, 0, .2), "idle"], [Vector3(6.6, 0, 1.5), Vector3(-1, 0, -.4), "idle"]],
	"despensa_alta": [[Vector3(7.2, 2.15, 2.22), Vector3(-1, 0, -.35), "idle"], [Vector3(6.75, 0, 1.75), Vector3(-1, 0, -.6), "idle"]],
	"varanda": [[Vector3(5.2, .95, 6.42), Vector3(1, 0, -.6), "victory"], [Vector3(3.2, 0, 5.4), Vector3(1, 0, -.2), "walk"]],
	"varanda_viga": [[Vector3(6.7, 2.35, 5.86), Vector3(-1, 0, -.4), "idle"], [Vector3(5.6, 0, 5.6), Vector3(-.6, 0, -1), "idle"]],
	"quintal": [[Vector3(.09, 1.6, 9.6), Vector3(1, 0, -.2), "idle"], [Vector3(5.6, -.3, 8.6), Vector3(1, 0, .5), "walk"]],
	"quintal_tanque": [[Vector3(.09, 1.6, 8.75), Vector3(1, 0, -.7), "idle"], [Vector3(1.6, -.3, 8.3), Vector3(.4, 0, -1), "idle"]],
	"quintal_forno": [[Vector3(11.91, 1.6, 8.3), Vector3(-1, 0, -.2), "idle"], [Vector3(9.3, -.3, 8.4), Vector3(.6, 0, 1), "idle"]],
	"quintal_casa": [[Vector3(5.2, .95, 6.42), Vector3(.3, 0, 1), "victory"], [Vector3(4.05, -.3, 7.6), Vector3(.5, 0, 1), "idle"]],
}

var t := -2.0  # espera as sondas de reflexo antes de andar
var passeando := true
@onready var cam: Camera3D = $camera
@onready var zilu: Node3D = $ziluzinha
@onready var bel: Node3D = $bilili
@onready var anim_z: AnimationPlayer = zilu.find_children("*", "AnimationPlayer", true, false).front()
@onready var anim_b: AnimationPlayer = bel.find_children("*", "AnimationPlayer", true, false).front()

func _ready():
	for n in [cam, zilu, bel]: n.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF  # movidos por quadro, não pela física
	$fase/porta_da_despensa.rotation.y = deg_to_rad(-100)  # aberta só aqui, para ver a despensa
	for p in [anim_z, anim_b]:
		for a in ["idle", "walk"]: p.get_animation(a).loop_mode = Animation.LOOP_LINEAR
	poe(zilu, anim_z, Vector3(5.2, .95, 6.42), Vector3(1, 0, -.6), "idle")

func parado():
	# para as fotos: câmera de fora e as gatas em pose
	passeando = false
	cam.current = false

func na_foto(nome: String):
	var q: Array = POSES.get(nome, POSES.varanda)
	poe(zilu, anim_z, q[0][0], q[0][1], q[0][2], true)
	poe(bel, anim_b, q[1][0], q[1][1], q[1][2], true)

func poe(gata: Node3D, anim: AnimationPlayer, pos: Vector3, rumo: Vector3, clip: String, ja := false):
	gata.global_position = pos
	gata.look_at(pos - rumo, Vector3.UP)  # a frente das gatas é +Z
	if anim.current_animation != clip:
		anim.play(clip, 0.0 if ja else .2)
		if ja and clip == "victory": anim.seek(anim.current_animation_length, true)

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
	cam.fov = 68.0 + 12.0 * clampf(minf(q - 11.8, 16.2 - q) * 1.2, 0, 1)  # a despensa é pequena: abre a lente
	if q > 12.0 and q < 16.2: poe(zilu, anim_z, Vector3(7.2, 2.15, 2.22), Vector3(-1, 0, -.35), "idle")
	elif q > 3.0 and q <= 12.0: poe(zilu, anim_z, Vector3(2.5, 1.55, .42), Vector3(1, 0, .5), "idle")
	else: poe(zilu, anim_z, Vector3(5.2, .95, 6.42), Vector3(1, 0, -.6), "idle")
	var i := 0
	while i < ROTA.size() - 2 and q >= ROTA[i + 1][0]: i += 1
	var x := clampf((q - ROTA[i][0]) / (ROTA[i + 1][0] - ROTA[i][0]), 0, 1)
	var de: Vector3 = ROTA[i][1]
	var ate: Vector3 = ROTA[i + 1][1]
	var rumo := Vector3(ate.x - de.x, 0, ate.z - de.z)
	var andando: bool = x > 0 and x < 1 and rumo.length() > .05 and ROTA[i + 1][0] - ROTA[i][0] > .05
	if andando: poe(bel, anim_b, de.lerp(ate, x), rumo, "walk")
	else: poe(bel, anim_b, de.lerp(ate, x), Vector3(1, 0, .3), "idle")
