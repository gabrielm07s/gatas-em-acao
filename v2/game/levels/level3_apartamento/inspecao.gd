extends Node3D
# Cena de inspeção da Fase 3: as duas gatas em escala real, o robô em ronda e um passeio de câmera. Só apresentação, sem gameplay.

const DURACAO := 28.0
# segundo, câmera, alvo. Dois pontos a 0,01 s um do outro são um corte
const PASSEIO := [
	[0.0, Vector3(5.25, 1.55, 3.95), Vector3(1.4, .80, .7)],
	[2.6, Vector3(3.5, 1.40, 3.1), Vector3(3.9, 1.15, .1)],
	[4.8, Vector3(2.9, 1.40, 1.5), Vector3(1.0, 1.0, 3.6)],
	[6.8, Vector3(3.6, 1.45, 1.6), Vector3(2.2, 1.0, 4.4)],
	[8.6, Vector3(4.9, 1.65, 2.75), Vector3(8.0, .85, 1.0)],
	[10.6, Vector3(5.8, 1.70, .95), Vector3(8.6, .80, 2.5)],
	[12.4, Vector3(8.7, 1.65, 1.05), Vector3(6.6, .75, 2.3)],
	[12.41, Vector3(9.7, 1.80, 3.20), Vector3(6.4, .55, 4.1)],
	[14.4, Vector3(9.4, 1.60, 3.25), Vector3(6.0, .60, 3.7)],
	[14.41, Vector3(.30, 1.05, 5.0), Vector3(5.0, .30, 5.1)],
	[16.6, Vector3(1.6, 1.10, 5.0), Vector3(6.0, .25, 5.1)],
	[18.0, Vector3(2.7, 1.45, 5.25), Vector3(1.6, .80, 8.0)],
	[19.6, Vector3(2.9, 1.65, 6.2), Vector3(.4, .85, 8.4)],
	[20.8, Vector3(3.7, 1.65, 6.4), Vector3(.5, .75, 7.6)],
	[20.81, Vector3(7.12, 1.30, 4.70), Vector3(8.7, .10, 5.42)],
	[21.5, Vector3(7.35, 1.15, 4.72), Vector3(8.8, .10, 5.42)],
	[21.51, Vector3(9.96, .55, 5.37), Vector3(8.4, .10, 5.39)],
	[22.4, Vector3(9.96, .46, 5.37), Vector3(8.4, .10, 5.39)],
	[22.41, Vector3(6.55, 1.75, 6.45), Vector3(9.8, .85, 7.9)],
	[24.4, Vector3(7.3, 1.75, 8.5), Vector3(9.9, 1.50, 7.1)],
	[25.6, Vector3(7.0, 1.70, 8.6), Vector3(8.6, .9, 5.9)],
	[25.61, Vector3(6.18, 1.75, 8.15), Vector3(4.75, .70, 7.75)],
	[28.0, Vector3(6.15, 1.60, 8.30), Vector3(4.75, .85, 7.35)],
]
# Belinha: segundo, posição. Entre 14,4 e 18 ela anda em cima do robô
const ROTA := [
	[1.0, Vector3(3.3, 0, 2.3)], [4.0, Vector3(3.4, 0, 1.2)], [6.8, Vector3(2.9, 0, 3.0)], [8.6, Vector3(5.6, 0, 1.1)],
	[10.8, Vector3(7.0, 0, 1.0)], [12.4, Vector3(8.8, 0, 2.3)], [12.41, Vector3(8.8, 0, 3.6)], [14.4, Vector3(7.3, 0, 3.55)],
	[18.0, Vector3(7.3, 0, 3.55)], [18.01, Vector3(2.65, 0, 6.0)], [20.8, Vector3(1.6, 0, 7.9)], [20.81, Vector3(7.3, 0, 4.95)],
	[22.4, Vector3(7.7, 0, 4.95)], [22.41, Vector3(7.7, 0, 6.6)], [24.4, Vector3(8.6, .6, 7.4)], [25.6, Vector3(8.6, .6, 7.4)],
	[25.61, Vector3(5.3, 0, 8.3)], [28.0, Vector3(5.2, 0, 7.8)],
]
# nome da foto: [Ziluzinha (posição, para onde olha, clip), Belinha (idem), robô (posição)]
const ROBO_PADRAO := Vector3(3.3, 0, 3.4)
const POSES := {
	"sala": [[Vector3(1.9, .70, .19), Vector3(.5, 0, 1), "idle"], [Vector3(2.9, 0, 2.45), Vector3(.6, 0, 1), "idle"], ROBO_PADRAO],
	"sala_estantes": [[Vector3(5.12, 2.05, .23), Vector3(-1, 0, .5), "idle"], [Vector3(3.7, 0, 1.25), Vector3(.5, 0, 1), "idle"], ROBO_PADRAO],
	"sala_tv": [[Vector3(2.62, .46, 4.2), Vector3(-.5, 0, -1), "idle"], [Vector3(2.9, 0, 3.1), Vector3(-1, 0, -.3), "walk"], Vector3(1.2, 0, 3.3)],
	"sala_sacada": [[Vector3(1.2, .70, .19), Vector3(-1, 0, .5), "idle"], [Vector3(1.0, 0, 3.0), Vector3(-1, 0, -.2), "idle"], Vector3(4.0, 0, 3.2)],
	"cozinha": [[Vector3(8.2, 1.80, 2.58), Vector3(-1, 0, -.6), "idle"], [Vector3(7.05, .92, 1.75), Vector3(-1, 0, -.3), "idle"], ROBO_PADRAO],
	"cozinha_ilha": [[Vector3(8.2, 1.80, 2.58), Vector3(.4, 0, -1), "victory"], [Vector3(6.6, 0, 1.0), Vector3(1, 0, -.4), "walk"], ROBO_PADRAO],
	"cozinha_cuba": [[Vector3(8.2, 1.80, 2.58), Vector3(-.2, 0, -1), "idle"], [Vector3(7.0, 0, 1.0), Vector3(.6, 0, -1), "idle"], ROBO_PADRAO],
	"lavanderia": [[Vector3(5.92, .88, 3.45), Vector3(1, 0, .2), "idle"], [Vector3(7.45, 0, 3.55), Vector3(1, 0, .6), "idle"], ROBO_PADRAO],
	"corredor": [[Vector3(4.4, 0, 4.85), Vector3(-1, 0, .1), "walk"], [Vector3(2.4, .11, 5.05), Vector3(-1, 0, 0), "idle"], Vector3(2.4, 0, 5.05)],
	"corredor_robo": [[Vector3(9.74, 0, 5.395), Vector3(-1, 0, 0), "idle"], [Vector3(7.5, 0, 4.85), Vector3(.7, 0, .7), "idle"], Vector3(7.95, 0, 4.82)],
	"escritorio": [[Vector3(.19, 1.80, 8.45), Vector3(1, 0, -.6), "idle"], [Vector3(.42, .75, 8.0), Vector3(1, 0, -.4), "idle"], ROBO_PADRAO],
	"quarto": [[Vector3(7.6, 0, 6.7), Vector3(1, 0, .6), "walk"], [Vector3(8.6, .60, 7.45), Vector3(-1, 0, -.4), "idle"], ROBO_PADRAO],
	"quarto_neon": [[Vector3(9.84, 2.05, 7.2), Vector3(-1, 0, .5), "idle"], [Vector3(8.7, .60, 7.5), Vector3(-.5, 0, 1), "idle"], ROBO_PADRAO],
	"banheiro": [[Vector3(4.76, .86, 7.34), Vector3(.6, 0, 1), "idle"], [Vector3(5.25, 0, 8.05), Vector3(1, 0, .3), "idle"], ROBO_PADRAO],
}

var t := -2.0  # espera as sondas de reflexo antes de andar
var passeando := true
var andado := 0.0
@onready var cam: Camera3D = $camera
@onready var zilu: Node3D = $ziluzinha
@onready var bel: Node3D = $bilili
@onready var anim_z: AnimationPlayer = zilu.find_children("*", "AnimationPlayer", true, false).front()
@onready var anim_b: AnimationPlayer = bel.find_children("*", "AnimationPlayer", true, false).front()
@onready var robo: Node3D = $fase/perigos/robo_aspirador
@onready var rota_robo: Curve3D = $fase/perigos/rota_robo_aspirador.curve
@onready var porta: Node3D = $fase/porta_do_quarto

func _ready():
	for n in [cam, zilu, bel, robo, porta]: n.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF  # movidos por quadro, não pela física
	robo.sync_to_physics = false
	porta.sync_to_physics = false
	for p in [anim_z, anim_b]:
		for a in ["idle", "walk"]: p.get_animation(a).loop_mode = Animation.LOOP_LINEAR
	poe(zilu, anim_z, Vector3(1.9, .70, .19), Vector3(.5, 0, 1), "idle")

func abre_porta(aberta: bool):
	porta.rotation.y = deg_to_rad(170 if aberta else 0)

func parado():
	# para as fotos: câmera de fora e as gatas em pose
	passeando = false
	cam.current = false

func na_foto(nome: String):
	var q: Array = POSES.get(nome, POSES.sala)
	poe(zilu, anim_z, q[0][0], q[0][1], q[0][2], true)
	poe(bel, anim_b, q[1][0], q[1][1], q[1][2], true)
	robo.position = q[2]
	robo.rotation.y = -PI / 2
	abre_porta(nome.begins_with("quarto") or nome == "banheiro")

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

func ronda(metros: float):
	var total := rota_robo.get_baked_length()
	var s := fposmod(metros, total)
	var aqui := rota_robo.sample_baked(s)
	var frente := rota_robo.sample_baked(fposmod(s + .12, total)) - aqui
	robo.position = aqui
	if frente.length() > .01: robo.rotation.y = atan2(frente.x, frente.z)

func _process(d: float):
	for e in ["escovinha_esq", "escovinha_dir"]:
		var no := robo.find_child(e, true, false)
		if no: no.rotate_y(d * (9.0 if e == "escovinha_esq" else -9.0))
	if not passeando: return
	t = fmod(t + d, DURACAO)
	var q := maxf(t, 0)
	cam.look_at_from_position(suave(PASSEIO, 1, q), suave(PASSEIO, 2, q))
	cam.fov = 72.0 + 8.0 * float((q > 12.4 and q < 14.4) or q > 25.6)  # cômodos pequenos: abre a lente
	abre_porta(q > 22.4)
	# o robô segue a rota; no trecho do corredor ele entra em quadro com a Belinha em cima
	var no_corredor := q > 14.4 and q <= 18.0
	ronda(2.45 + (q - 14.4) * .40 if no_corredor else q * .45)
	if q > 20.8 and q <= 22.4: robo.position = Vector3(8.0, 0, 4.85)
	if q > 8.0 and q < 14.4: poe(zilu, anim_z, Vector3(8.2, 1.80, 2.58), Vector3(-1, 0, -.5), "idle")
	elif q > 2.0 and q <= 8.0: poe(zilu, anim_z, Vector3(5.12, 2.05, .23), Vector3(-1, 0, .5), "idle")
	elif q > 14.4 and q <= 18.0: poe(zilu, anim_z, Vector3(5.6, 0, 5.2), Vector3(-1, 0, 0), "idle")
	elif q > 18.0 and q <= 20.8: poe(zilu, anim_z, Vector3(.19, 1.80, 8.45), Vector3(1, 0, -.6), "idle")
	elif q > 20.8 and q <= 22.4: poe(zilu, anim_z, Vector3(lerpf(9.55, 8.85, clampf((q - 21.5) / .9, 0, 1)), 0, 5.395), Vector3(-1, 0, 0), "walk")
	elif q > 22.4 and q <= 25.6: poe(zilu, anim_z, Vector3(9.84, 2.05, 7.2), Vector3(-1, 0, .5), "idle")
	elif q > 25.6: poe(zilu, anim_z, Vector3(4.76, .86, 7.34), Vector3(.6, 0, 1), "idle")
	else: poe(zilu, anim_z, Vector3(1.9, .70, .19), Vector3(.5, 0, 1), "idle")
	if no_corredor:
		poe(bel, anim_b, robo.position + Vector3(0, .11, 0), robo.basis.z, "idle")
		return
	var i := 0
	while i < ROTA.size() - 2 and q >= ROTA[i + 1][0]: i += 1
	var x := clampf((q - ROTA[i][0]) / (ROTA[i + 1][0] - ROTA[i][0]), 0, 1)
	var de: Vector3 = ROTA[i][1]
	var ate: Vector3 = ROTA[i + 1][1]
	var rumo := Vector3(ate.x - de.x, 0, ate.z - de.z)
	var andando: bool = x > 0 and x < 1 and rumo.length() > .05 and ROTA[i + 1][0] - ROTA[i][0] > .05 and absf(ate.y - de.y) < .01
	var pos := de.lerp(ate, x) + Vector3(0, sin(x * PI) * .35 if absf(ate.y - de.y) > .01 else 0.0, 0)
	if andando: poe(bel, anim_b, pos, rumo, "walk")
	else: poe(bel, anim_b, pos, rumo if rumo.length() > .05 else Vector3(1, 0, .3), "idle")
