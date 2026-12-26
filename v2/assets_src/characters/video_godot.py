"""Vídeo dos clips tocados no Godot, em velocidade real e em câmera lenta.

Uso: python v2/assets_src/characters/video_godot.py ziluzinha <saida.mp4>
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
GD = '''extends Node3D
var frames: Array
var i := -3  # os primeiros quadros aquecem os shaders
var ap: AnimationPlayer
var cam := Camera3D.new()
var label := Label.new()
func _ready():
	frames = JSON.parse_string(FileAccess.get_file_as_string("res://quadros.json"))
	var n = load("res://modelo.glb").instantiate()
	add_child(n)
	ap = n.find_children("*", "AnimationPlayer", true, false).front()
	ap.callback_mode_process = AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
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
	add_child(label)
func _process(_d):
	i += 1
	if i >= frames.size():
		get_tree().quit()
		return
	var f = frames[max(i, 0)]
	label.text = f[0]
	if ap.current_animation != f[1]: ap.play(f[1])
	ap.seek(f[2], true)
	var a = deg_to_rad(f[3])
	var e = deg_to_rad(f[4])
	var c := Vector3(0, .215, -.08)
	cam.position = c + Vector3(sin(a) * cos(e), sin(e), cos(a) * cos(e)) * 2.75  # fixa por cena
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


def timeline(who):
    """[título, clip, segundo no clip, azimute, elevação] para cada quadro do vídeo."""
    spec = json.loads((REPO / 'specs/data/characters.json').read_text(encoding='utf8'))
    dur = {k: v['duration_s'] for k, v in spec['animation_clips'].items()}
    cat = next(c for c in spec['characters'] if c['id'] == who)
    especial = next(spec['abilities'][a]['name'] for a in cat['abilities'] if 'special_attack' in spec['abilities'][a]['clips'])
    out = []
    for title, seq, speed, az, el, hold in CENAS:
        el = {'ziluzinha': 22, 'bilili': 5}[who] if el is None else el  # rolando, de cima. De pança, rente ao chão
        total = sum(dur[c] for c in seq)
        for i in range(round((total / speed + hold) * FPS)):
            t = min(i / FPS * speed, total)
            for j, clip in enumerate(seq):
                if t < dur[clip] - 1e-6 or j == len(seq) - 1:
                    break
                t -= dur[clip]
            out.append([title.format(especial=especial), clip, min(t, dur[clip]), az, el])
    return out


def main():
    who, out = sys.argv[1], Path(sys.argv[2]).resolve()
    frames = timeline(who)
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        for x in ('perfil', 'quadros'):
            (d / x).mkdir()
        (d / 'project.godot').write_text(
            'config_version=5\n[application]\nconfig/name="video"\nrun/main_scene="res://m.tscn"\n'
            f'[display]\nwindow/size/viewport_width={W}\nwindow/size/viewport_height={H}\n'
            '[rendering]\nrenderer/rendering_method="mobile"\nanti_aliasing/quality/msaa_3d=2\n'
            'lights_and_shadows/directional_shadow/size=4096\n', encoding='utf8')
        (d / 'm.gd').write_text(GD, encoding='utf8')
        (d / 'm.tscn').write_text('[gd_scene load_steps=2 format=3]\n[ext_resource type="Script" path="res://m.gd" id="1"]\n'
                                  '[node name="m" type="Node3D"]\nscript = ExtResource("1")\n', encoding='utf8')
        (d / 'quadros.json').write_text(json.dumps(frames), encoding='utf8')
        shutil.copy(REPO / f'v2/game/characters/{who}/{who}.glb', d / 'modelo.glb')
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
        if len(sys.argv) > 3:  # guarda os quadros para revisão
            shutil.copytree(d / 'quadros', sys.argv[3], dirs_exist_ok=True)
    print(f'{out.name}: {len(frames) / FPS:.1f} s, {out.stat().st_size / 1e6:.1f} MB')


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf8')
    main()
