extends Node3D
# Cena de inspeção da Fase 1: as duas gatas em escala real e um passeio de câmera. Só apresentação, sem gameplay.

const DURACAO := 26.0
# segundo, câmera, alvo
const PASSEIO := [
	[0.0, Vector3(5.75, 1.05, 5.9), Vector3(2.2, .75, 4.2)],
	[3.2, Vector3(3.55, .95, 3.05), Vector3(.45, .85, 4.15)],
	[5.6, Vector3(4.3, 1.05, 2.5), Vector3(6.9, .95, 2.5)],
	[7.6, Vector3(7.5, 1.25, 2.5), Vector3(10.2, .85, 3.2)],
	[9.8, Vector3(8.05, 1.35, 2.75), Vector3(9.6, .90, .4)],
	[11.6, Vector3(5.4, 1.10, 2.5), Vector3(2.2, .75, .9)],
	[13.2, Vector3(1.05, .95, 1.75), Vector3(2.3, .75, .60)],
	[14.6, Vector3(1.25, 1.10, .62), Vector3(3.2, 1.70, .58)],
	[16.8, Vector3(4.0, 3.55, .58), Vector3(6.2, 3.35, .85)],
	[18.2, Vector3(5.7, 3.95, 1.35), Vector3(8.8, 3.35, 1.60)],
	[19.6, Vector3(8.75, 3.95, 1.55), Vector3(9.4, 3.45, 4.2)],
	[21.0, Vector3(8.55, 4.00, 2.9), Vector3(11.0, 3.35, 5.6)],
	[21.01, Vector3(5.95, 3.95, 2.0), Vector3(6.05, 3.55, 5.0)],
	[23.2, Vector3(5.95, 4.00, 3.55), Vector3(6.55, 3.35, 5.6)],
	[23.21, Vector3(3.38, 3.95, 2.0), Vector3(3.2, 3.45, 4.6)],
	[26.0, Vector3(1.55, 4.10, 3.45), Vector3(3.7, 3.45, 5.0)],
]
# rota da Belinha: segundo, posição. Sobe a escada na frente da câmera
const ROTA := [
	[11.8, Vector3(1.05, 0, 1.05)], [12.6, Vector3(1.25, 0, .62)], [16.8, Vector3(5.55, 2.9, .60)], [18.6, Vector3(7.4, 2.9, 1.5)],
]

var t := -2.0  # espera as sondas de reflexo antes de andar
var passeando := true
@onready var cam: Camera3D = $camera
@onready var zilu: Node3D = $ziluzinha
@onready var bel: Node3D = $bilili
@onready var anim_z: AnimationPlayer = zilu.find_children("*", "AnimationPlayer", true, false).front()
@onready var anim_b: AnimationPlayer = bel.find_children("*", "AnimationPlayer", true, false).front()

func _ready():
	$fase/porta_do_banheiro.rotation.y = deg_to_rad(-97)  # aberta só aqui, para ver o banheiro
	anim_z.play("victory")
	anim_z.seek(anim_z.current_animation_length, true)
	for a in ["idle", "walk"]: anim_b.get_animation(a).loop_mode = Animation.LOOP_LINEAR
	anim_b.play("idle")

func parado():
	# para as fotos: câmera de fora e as gatas em pose
	passeando = false
	cam.current = false

func na_foto(nome: String):
	if nome in ["escada", "corredor", "escada_perto"]: poe(Vector3(3.10, 1.69, .60), Vector3(1.75, .95, 0), "walk")
	else: poe(Vector3(3.05, .013, 3.35), Vector3(.5, 0, .55), "idle")

func poe(pos: Vector3, rumo: Vector3, clip: String):
	bel.global_position = pos
	bel.look_at(pos - rumo, Vector3.UP)  # a frente das gatas é +Z
	if anim_b.current_animation != clip: anim_b.play(clip, .2)

func suave(lista: Array, k: int, quando: float) -> Vector3:
	# Catmull-Rom no tempo. Dois pontos a 0,01 s um do outro são um corte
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
	cam.look_at_from_position(suave(PASSEIO, 1, maxf(t, 0)), suave(PASSEIO, 2, maxf(t, 0)))
	if t < ROTA[0][0]:
		if t < 6.0: poe(Vector3(3.05, .013, 3.35), Vector3(.5, 0, .55), "idle")
		else: poe(ROTA[0][1], Vector3(.4, 0, -.5), "idle")
		return
	var i := 0
	while i < ROTA.size() - 2 and t >= ROTA[i + 1][0]: i += 1
	var x := clampf((t - ROTA[i][0]) / (ROTA[i + 1][0] - ROTA[i][0]), 0, 1)
	var rumo: Vector3 = ROTA[i + 1][1] - ROTA[i][1]
	if x >= 1.0: poe(ROTA[-1][1], Vector3(-1, 0, 0), "idle")
	else: poe(ROTA[i][1].lerp(ROTA[i + 1][1], x), rumo, "walk")
