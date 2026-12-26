"""Vídeo dos clips tocados no Godot, em velocidade real e em câmera lenta.

Uso: python v2/assets_src/characters/video_godot.py <ziluzinha | bilili | baratas | dona_baratona> <saida.mp4> [--novos]
--novos: nas gatas, só os clips que vieram depois do piloto, com boca e pálpebras.
O Godot grava os quadros (precisa de tela, não roda --headless) e o Blender monta o MP4.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
from valida_godot import REPO, find_godot  # noqa: E402

BLENDER = shutil.which('blender') or r'C:\Program Files\Blender Foundation\Blender 4.5\blender.exe'
W, H, FPS = 1280, 720, 30
SALTO = ['jump_start', 'jump_air', 'jump_air', 'jump_land']
# título, clips em sequência, velocidade, azimute (0 = de frente, 90 = lado L), elevação, segundos parados no fim
CENAS = [
    ('idle', ['idle'], 1, 50, 10, 0),
    ('run', ['run'] * 5, 1, 78, 8, 0),
    ('run  (4x mais lento)', ['run'] * 2, .25, 78, 8, 0),
    ('jump_start + jump_air + jump_land', SALTO, 1, 75, 8, .4),
    ('jump_start + jump_air + jump_land  (4x mais lento)', ['jump_start', 'jump_air', 'jump_land'], .25, 75, 8, .4),
    ('special_attack  ({especial})', ['special_attack'], 1, 62, None, .4),
    ('special_attack  ({especial}, 3x mais lento)', ['special_attack'], 1 / 3, 62, None, .4),
    ('victory', ['victory'], 1, 48, 14, 1),
]
# clips depois do piloto. de: 'corpo' ou 'rosto', a distância da câmera
CENAS_NOVAS = [
    ('walk', ['walk'] * 3, 1, 70, 8, 0, 'corpo'), ('walk  (3x mais lento)', ['walk'], 1 / 3, 70, 8, 0, 'corpo'),
    ('basic_attack', ['basic_attack'], 1, 48, 10, .2, 'corpo'), ('basic_attack  (3x mais lento)', ['basic_attack'], 1 / 3, 48, 10, .2, 'corpo'),
    ('meow', ['meow', 'meow'], 1, 32, 2, 0, 'rosto'), ('meow  (3x mais lento)', ['meow'], 1 / 3, 32, 2, 0, 'rosto'),
    ('dialogue_talk', ['dialogue_talk'] * 2, 1, 26, 4, 0, 'rosto'), ('interact_eat', ['interact_eat'], 1, 58, 10, .2, 'corpo'),
    ('interact_litter', ['interact_litter'], 1, 50, 12, .2, 'corpo'), ('hurt  (3x mais lento)', ['hurt'], 1 / 3, 50, 8, 0, 'corpo'),
]
CENAS_PROPRIAS = {
    'ziluzinha': [('crawl  (Passagem Estreita)', ['crawl'] * 3, 1, 65, 10, 0, 'corpo'), ('jump_air + pounce  (Bote Aéreo, 2x mais lento)', ['jump_air', 'pounce', 'jump_air'], .5, 70, 6, 0, 'corpo')],
    'bilili': [('push  (Empurrão Pesado)', ['push'] * 3, 1, 70, 8, 0, 'corpo'), ('swat  (Tapa Arremessador)', ['swat'], 1, 40, 10, .3, 'corpo'), ('swat  (4x mais lento)', ['swat'], .25, 40, 10, .3, 'corpo')],
}
CENAS_FIM = [('faint', ['faint'], 1, 55, 14, .6, 'corpo'), ('nap', ['nap'], 1, 50, 22, 0, 'corpo'), ('idle, com piscada', ['idle'], 1, 28, 4, 0, 'rosto'),
             ('special_attack, agora com rosto  (2x mais lento)', ['special_attack'], .5, 62, 14, .2, 'corpo'), ('victory, agora com rosto', ['victory'], 1, 48, 18, .4, 'corpo')]
# baratas: título, clips, velocidade, quem aparece, segundos parados no fim, estado (nada, 'quebra' ou 'murcha')
CINCO = ['barata_comum', 'barata_alada', 'barata_cascuda', 'barata_entocada', 'barata_toxica']
VOO = ['takeoff'] + ['fly'] * 8 + ['land']
CENAS_BARATAS = [
    ('Comum, Voadora, Cascuda, Entocada e Tóxica:  idle', ['idle'], 1, CINCO, 0, ''),
    ('walk', ['walk'] * 3, 1, CINCO, 0, ''), ('walk  (3x mais lento)', ['walk'], 1 / 3, CINCO, 0, ''),
    ('run', ['run'] * 6, 1, CINCO, 0, ''), ('run  (5x mais lento)', ['run'] * 2, .2, CINCO, 0, ''),
    ('attack', ['attack'], 1, CINCO, .2, ''), ('attack  (2,5x mais lento)', ['attack'], .4, CINCO, .2, ''),
    ('stunned', ['stunned'] * 2, 1, CINCO, 0, ''), ('flipped', ['flipped'] * 2, 1, CINCO, 0, ''), ('held', ['held'] * 4, 1, CINCO, 0, ''),
    ('die', ['die'], 1, CINCO, .4, ''), ('die  (2,5x mais lento)', ['die'], .4, CINCO, .3, ''),
    ('Voadora:  takeoff + fly + land', VOO, 1, ['barata_alada'], .3, ''),
    ('Voadora:  takeoff + fly + land  (4x mais lento)', ['takeoff', 'fly', 'fly', 'land'], .25, ['barata_alada'], .2, ''),
    ('Cascuda:  casca inteira e casco quebrado', ['walk'] * 6, 1, ['barata_cascuda'], 0, 'quebra'),
    ('Tóxica:  inflada e murcha', ['walk'] * 6, 1, ['barata_toxica'], 0, 'murcha'),
]
# Dona Baratona: título, clips, velocidade, azimute, segundos parados no fim, estado
CARGA, QUEDA = ['charge'] + ['run'] * 6, ['fall', 'flipped', 'flipped']
CENAS_BARATONA = [
    ('Estágio 1:  idle', ['idle'], 1, 35, 0, 'inteira'), ('walk', ['walk'] * 4, 1, 45, 0, 'inteira'), ('dialogue_talk', ['dialogue_talk'] * 2, 1, 22, 0, 'inteira'),
    ('roar', ['roar'], 1, 28, .2, 'inteira'), ('stomp', ['stomp'], 1, 55, .2, 'inteira'), ('stomp  (2,5x mais lento)', ['stomp'], .4, 55, .2, 'inteira'),
    ('charge + run  (investida)', CARGA, 1, 60, 0, 'inteira'), ('summon', ['summon'], 1, 30, .2, 'inteira'), ('hurt  (3x mais lento)', ['hurt'], 1 / 3, 45, 0, 'rachada'),
    ('stunned, carapaça rachada', ['stunned'], 1, 45, 0, 'rachada'),
    ('Estágio 2:  fly', ['fly'] * 7, 1, 40, 0, 'asas'), ('fly_attack  (rasante)', ['fly_attack'], 1, 60, 0, 'asas'), ('fly_attack  (2x mais lento)', ['fly_attack'], .5, 60, 0, 'asas'),
    ('cap_rain  (chuva de tampinhas)', ['cap_rain'], 1, 35, 0, 'asas'), ('fall + flipped', QUEDA, 1, 60, 0, 'asas'),
    ('Estágio 3:  gas_burst', ['gas_burst'], 1, 55, .2, 'inflada'), ('tantrum  (chilique)', ['tantrum'], 1, 35, .2, 'inflada'), ('stunned, murchando', ['stunned'] * 2, 1, 50, 0, 'murchando'),
    ('defeat', ['defeat'], 1, 50, 1, 'asas'),
]
SOME = {'inteira': ['carapaca_rachada', 'asas'], 'rachada': ['carapaca_inteira', 'asas']}
GD = '''extends Node3D
var frames: Array
var i := -3  # os primeiros quadros aquecem os shaders
var atores := {}
var cam := Camera3D.new()
var label := Label.new()
func _ready():
	var dados = JSON.parse_string(FileAccess.get_file_as_string("res://quadros.json"))
	frames = dados.quadros
	for m in dados.modelos:
		var n = load("res://%s.glb" % m).instantiate()
		add_child(n)
		var ap: AnimationPlayer = n.find_children("*", "AnimationPlayer", true, false).front()
		ap.callback_mode_process = AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
		atores[m] = [n, ap]
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(.8, .77, .72)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(1, .97, .92)
	env.ambient_light_energy = .38
	var we := WorldEnvironment.new()
	we.environment = env
	add_child(we)
	for d in [[Vector3(-38, -35, 0), .62, true], [Vector3(-25, 140, 0), .4, false], [Vector3(-20, 60, 0), .22, false]]:
		var l := DirectionalLight3D.new()
		l.rotation_degrees = d[0]
		l.light_energy = d[1]
		l.shadow_enabled = d[2]
		l.directional_shadow_max_distance = 6
		add_child(l)
	var floor := MeshInstance3D.new()
	floor.mesh = PlaneMesh.new()
	floor.mesh.size = Vector2(40, 40)
	var m := StandardMaterial3D.new()
	m.albedo_color = Color(.74, .69, .6)
	m.roughness = 1
	floor.material_override = m
	add_child(floor)
	cam.fov = 17
	add_child(cam)
	label.set_anchors_preset(Control.PRESET_BOTTOM_WIDE)
	label.offset_top = -80
	label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	label.add_theme_font_size_override("font_size", 28)
	label.add_theme_color_override("font_color", Color(.12, .1, .1))
	label.add_theme_color_override("font_outline_color", Color(.95, .92, .86))
	label.add_theme_constant_override("outline_size", 8)
	add_child(label)
func _process(_d):
	i += 1
	if i >= frames.size():
		get_tree().quit()
		return
	var f = frames[max(i, 0)]
	label.text = f[0]
	for m in atores: atores[m][0].visible = false
	for x in f[1]:  # [modelo, x, clip, segundo, inflada, rachada, giro, malhas escondidas]
		var n = atores[x[0]][0]
		var ap = atores[x[0]][1]
		n.visible = true
		n.position.x = x[1]
		n.rotation.y = deg_to_rad(x[6])
		if ap.current_animation != x[2]: ap.play(x[2])
		ap.seek(x[3], true)
		for k in n.find_children("*", "MeshInstance3D", true, false):
			if x.size() > 7: k.visible = not (String(k.name) in x[7])
			if k.name == "casca_inteira": k.visible = x[5] < .5
			if k.name == "casca_rachada": k.visible = x[5] > .5
			if k.mesh.get_blend_shape_count(): k.set_blend_shape_value(0, x[4])
	var a = deg_to_rad(f[2])
	var e = deg_to_rad(f[3])
	var c := Vector3(0, f[5], f[6])
	cam.position = c + Vector3(sin(a) * cos(e), sin(e), cos(a) * cos(e)) * f[4]  # fixa por cena
	cam.look_at(c)
'''
MONTA = '''import bpy, sys
from pathlib import Path
folder, out, w, h, fps, n = sys.argv[sys.argv.index('--') + 1:]
files = sorted(Path(folder).glob('*.png'))[-int(n):]
bpy.ops.wm.read_factory_settings(use_empty=True)
s = bpy.context.scene
r = s.render
r.fps, s.frame_start, s.frame_end = int(fps), 1, len(files)
r.resolution_x, r.resolution_y = int(w), int(h)
s.view_settings.view_transform = 'Standard'
st = s.sequence_editor_create().strips.new_image('v', str(files[0]), 1, 1)
for f in files[1:]:
    st.elements.append(f.name)
st.frame_final_duration = len(files)
r.image_settings.file_format = 'FFMPEG'
r.ffmpeg.format, r.ffmpeg.codec, r.ffmpeg.constant_rate_factor = 'MPEG4', 'H264', 'HIGH'
r.filepath = out
bpy.ops.render.render(animation=True)
'''


def passo(seq, dur, t):
    """(clip, segundo) no instante t de uma sequência de clips."""
    for j, clip in enumerate(seq):
        if t < dur[clip] - 1e-6 or j == len(seq) - 1:
            return clip, min(t, dur[clip])
        t -= dur[clip]


def timeline(who):
    """Um item por quadro: [título, atores, azimute, elevação, distância, altura e profundidade do alvo]."""
    ler = lambda n: json.loads((REPO / f'specs/data/{n}.json').read_text(encoding='utf8'))
    out = []
    if who == 'baratas':
        dur = {k: v['duration_s'] for k, v in ler('enemies')['animation_clips'].items()}
        for title, seq, speed, quem, hold, estado in CENAS_BARATAS:
            total = sum(dur[c] for c in seq)
            n = round((total / speed + hold) * FPS)
            for i in range(n):
                clip, t = passo(seq, dur, min(i / FPS * speed, total))
                x = i / n
                inflada = 1 - min(max((x - .4) / .1, 0), 1) + min(max((x - .85) / .1, 0), 1) if estado == 'murcha' else 1
                rachada = float(estado == 'quebra' and x > .5)
                atores = [[m, (q - (len(quem) - 1) / 2) * .245, clip, t, inflada, rachada, -38] for q, m in enumerate(quem)]
                out.append([title, atores, *((0, 27, 2.75, .0, .0) if len(quem) > 1 else (0, 24, 1.3, .015, .0))])
        return out
    if who == 'dona_baratona':
        d = ler('enemies')
        dur = {k: v['duration_s'] for k, v in (d['animation_clips'] | d['bosses'][0]['clip_overrides']).items()}
        for title, seq, speed, az, hold, estado in CENAS_BARATONA:
            total = sum(dur[c] for c in seq)
            n = round((total / speed + hold) * FPS)
            for i in range(n):
                clip, t = passo(seq, dur, min(i / FPS * speed, total))
                inflada = {'inflada': 1, 'murchando': 1 - min(i / n / .35, 1)}.get(estado, 0)
                some = SOME.get(estado, ['carapaca_inteira', 'carapaca_rachada'])
                out.append([title, [[who, 0, clip, t, inflada, 0, 0, some]], az, 11, 5.3, .42, -.12])
        return out
    spec = ler('characters')
    dur = {k: v['duration_s'] for k, v in spec['animation_clips'].items()}
    cat = next(c for c in spec['characters'] if c['id'] == who)
    especial = next(spec['abilities'][a]['name'] for a in cat['abilities'] if 'special_attack' in spec['abilities'][a]['clips'])
    cenas = CENAS_NOVAS + CENAS_PROPRIAS[who] + CENAS_FIM if '--novos' in sys.argv else CENAS
    for title, seq, speed, az, el, hold, *de in cenas:
        el = {'ziluzinha': 22, 'bilili': 5}[who] if el is None else el  # rolando, de cima. De pança, rente ao chão
        total = sum(dur[c] for c in seq)
        for i in range(round((total / speed + hold) * FPS)):
            clip, t = passo(seq, dur, min(i / FPS * speed, total))
            out.append([title.format(especial=especial), [[who, 0, clip, t, 0, 0, 0]], az, el, *((1.35, .285, .10) if de == ['rosto'] else (2.75, .215, -.08))])
    return out


def main():
    who, out, *extra = [x for x in sys.argv[1:] if x != '--novos']
    out = Path(out).resolve()
    frames = timeline(who)
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        for x in ('perfil', 'quadros'):
            (d / x).mkdir()
        (d / 'project.godot').write_text(
            'config_version=5\n[application]\nconfig/name="video"\nrun/main_scene="res://m.tscn"\n'
            f'[display]\nwindow/size/viewport_width={W}\nwindow/size/viewport_height={H}\n'
            'window/size/resizable=false\nwindow/stretch/mode="viewport"\n'  # mexer na janela não muda o vídeo
            '[rendering]\nrenderer/rendering_method="mobile"\nanti_aliasing/quality/msaa_3d=2\n'
            'lights_and_shadows/directional_shadow/size=4096\n', encoding='utf8')
        (d / 'm.gd').write_text(GD, encoding='utf8')
        (d / 'm.tscn').write_text('[gd_scene load_steps=2 format=3]\n[ext_resource type="Script" path="res://m.gd" id="1"]\n'
                                  '[node name="m" type="Node3D"]\nscript = ExtResource("1")\n', encoding='utf8')
        modelos = CINCO if who == 'baratas' else [who]
        (d / 'quadros.json').write_text(json.dumps({'modelos': modelos, 'quadros': frames}), encoding='utf8')
        for m in modelos:
            shutil.copy(REPO / 'v2/game' / ('enemies' if 'barat' in who else f'characters/{who}') / f'{m}.glb', d)
        (d / 'quadros/.gdignore').touch()
        env = os.environ | {'APPDATA': str(d / 'perfil')}
        godot = find_godot()
        run = lambda *a, t: subprocess.run([godot, '--path', str(d), *a], env=env, capture_output=True,
                                           text=True, encoding='utf8', errors='replace', timeout=t)
        run('--headless', '--import', t=60)
        r = run('--fixed-fps', str(FPS), '--write-movie', str(d / 'quadros/f.png'), t=400)
        erros = [x for x in (r.stdout + r.stderr).splitlines() if 'ERROR' in x]
        n = len(list((d / 'quadros').glob('*.png')))
        print(f'Godot: {n} quadros gravados de {len(frames)}, {len(erros)} erro(s)', *erros[:5], sep='\n')
        if n < len(frames):
            sys.exit(1)
        (d / 'monta.py').write_text(MONTA, encoding='utf8')
        subprocess.run([BLENDER, '-b', '--factory-startup', '--python', str(d / 'monta.py'), '--', str(d / 'quadros'), str(out),
                        str(W), str(H), str(FPS), str(len(frames))], capture_output=True, timeout=300, check=True)
        if extra:  # guarda os quadros para revisão
            shutil.copytree(d / 'quadros', extra[0], dirs_exist_ok=True)
    print(f'{out.name}: {len(frames) / FPS:.1f} s, {out.stat().st_size / 1e6:.1f} MB')


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf8')
    main()
