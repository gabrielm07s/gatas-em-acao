"""Importa os GLBs de um personagem ou inimigo num projeto Godot temporário e confere o resultado.

Uso: python v2/assets_src/characters/valida_godot.py <ziluzinha | bilili | baratas | dona_baratona> [caminho do godot_console]
Sai com 1 se houver erro de importação, osso, clip, duração, material, escala ou frente errados.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
PILOTO = ['idle', 'run', 'jump_start', 'jump_air', 'jump_land', 'special_attack', 'victory']
GD = '''extends SceneTree
func _initialize():
	var cfg = JSON.parse_string(FileAccess.get_file_as_string("res://cfg.json"))
	var bad := 0
	for f in cfg.files:
		var alvo = cfg.files[f]
		var fails := []
		var scene = load("res://" + f)
		if scene == null:
			print("ERRO ", f, " não carregou"); bad += 1; continue
		var n = scene.instantiate()
		if alvo.get("solta"):  # peças soltas, sem esqueleto
			var nomes = n.find_children("*", "MeshInstance3D", true, false).map(func(k): return String(k.name))
			print(f, ": ", nomes)
			for x in alvo.malhas:
				if not x in nomes: print("ERRO ", f, " falta a malha ", x); bad += 1
			n.free(); continue
		get_root().add_child(n)
		await process_frame  # o AnimationPlayer só responde depois de pronto na árvore
		var sk: Skeleton3D = n.find_children("*", "Skeleton3D", true, false).front()
		var ap: AnimationPlayer = n.find_children("*", "AnimationPlayer", true, false).front()
		var malhas: Array = n.find_children("*", "MeshInstance3D", true, false)
		var mi: MeshInstance3D = malhas.front()
		for x in malhas:
			if x.name == alvo.get("principal"): mi = x
		if sk == null or ap == null or mi == null:
			print("ERRO ", f, " sem Skeleton3D, AnimationPlayer ou malha"); bad += 1; continue
		for x in malhas:
			if x.skin == null: fails.append("%s sem skin" % x.name)
		for x in alvo.malhas:
			if not malhas.any(func(k): return k.name == x): fails.append("falta a malha " + x)
		for x in malhas:
			for k in x.mesh.get_blend_shape_count(): print("  shape key ", x.name, ".", x.mesh.get_blend_shape_name(k), " = ", x.get_blend_shape_value(k))
		print(f, ": Skeleton3D com ", sk.get_bone_count(), " ossos, malha ", mi.name, " com ", mi.mesh.get_surface_count(), " superfícies", "" if malhas.size() == 1 else ", malhas: %s" % [malhas.map(func(k): return str(k.name))])
		var tris := 0
		for i in mi.mesh.get_surface_count():
			tris += mi.mesh.surface_get_array_index_len(i) / 3
			var m = mi.mesh.surface_get_material(i)
			if not m is StandardMaterial3D: fails.append("superfície %d sem StandardMaterial3D" % i); continue
			print("  material ", m.resource_name, ": albedo ", "textura %s" % m.albedo_texture.get_size() if m.albedo_texture else m.albedo_color.to_html(false),
				", normal ", m.normal_enabled, ", rugosidade ", snappedf(m.roughness, .01), ", metal ", snappedf(m.metallic, .01), ", cor de vértice ", m.vertex_color_use_as_albedo)
			if m.resource_name == "pelo":
				if m.albedo_texture == null or m.normal_texture == null: fails.append("pelo sem textura")
				if m.roughness < .6 or m.metallic > .05: fails.append("pelo não está fosco")
				if m.vertex_color_use_as_albedo:
					for c in mi.mesh.surface_get_arrays(i)[Mesh.ARRAY_COLOR]:
						if c.r < .99: fails.append("cor de vértice escurece o pelo"); break
		var box = mi.get_aabb()
		print("  ", tris, " triângulos, chão y=", snappedf(box.position.y, .0001), " m, tamanho ", box.size.snappedf(.001))
		if absf(box.position.y) > .002: fails.append("base fora de Y=0")
		if box.size.y < alvo.altura[0] or box.size.y > alvo.altura[1]: fails.append("escala errada")
		var head = sk.get_bone_global_rest(sk.find_bone("head")).origin
		var pelvis = sk.get_bone_global_rest(sk.find_bone(alvo.tronco)).origin
		if head.z <= pelvis.z: fails.append("frente não é +Z")
		for clip in alvo.clips:
			if not ap.has_animation(clip): fails.append("falta o clip " + clip); continue
			var a: Animation = ap.get_animation(clip)
			if absf(a.length - alvo.clips[clip]) > .002: fails.append("%s dura %.3f, esperado %.3f" % [clip, a.length, alvo.clips[clip]])
			ap.play(clip)
			var moved := 0.0
			var root := 0.0
			var squash := 1.0
			var lost := 0
			for t in a.get_track_count():
				if sk.find_bone(a.track_get_path(t).get_concatenated_subnames()) < 0: lost += 1
			if lost: fails.append("%s tem %d trilhas sem osso" % [clip, lost])
			ap.seek(0, true)
			var p0 := []
			for b in sk.get_bone_count(): p0.append(sk.get_bone_global_pose(b) * Vector3(0, .05, 0))
			for k in range(1, 9):
				ap.seek(a.length * k / 8.0 * .999, true)
				for b in sk.get_bone_count(): moved = maxf(moved, (sk.get_bone_global_pose(b) * Vector3(0, .05, 0)).distance_to(p0[b]))
				if sk.find_bone("belly") >= 0: squash = minf(squash, sk.get_bone_pose_scale(sk.find_bone("belly")).y)
				root = maxf(root, sk.get_bone_pose_position(sk.find_bone("root")).length())
			print("  clip ", clip, ": ", snappedf(a.length, .001), " s, ", a.get_track_count(), " trilhas, maior deslocamento de osso ", snappedf(moved * 100, .1), " cm", "" if squash > .99 else ", pança achata até %d%%" % (squash * 100))
			if moved < .003: fails.append(clip + " não move o esqueleto")
			if root > .0001: fails.append(clip + " desloca o root")
		for x in fails: print("  ERRO ", x)
		bad += fails.size()
		n.free()
	print("RESULTADO ", "OK" if bad == 0 else "%d erro(s)" % bad)
	quit(0 if bad == 0 else 1)
'''


def find_godot():
    base = Path(os.environ.get('LOCALAPPDATA', '')) / 'Microsoft/WinGet/Packages'
    hits = sorted(base.glob('GodotEngine.GodotEngine_*/*_console.exe'))
    return str(hits[-1]) if hits else shutil.which('godot_console') or shutil.which('godot') or sys.exit('Godot não encontrado')


def main():
    who = sys.argv[1]
    ler = lambda n: json.loads((REPO / f'specs/data/{n}.json').read_text(encoding='utf8'))
    files = {}
    if who == 'baratas':
        d = ler('enemies')
        for e in d['enemies']:
            base = e['model'][:-4]
            partes = {'barata_cascuda': ['casca_inteira', 'casca_rachada'], 'barata_toxica': ['bolsa']}.get(base, [])
            for suf in ('', '_mobile'):
                files[REPO / f'v2/game/enemies/{base}{suf}.glb'] = dict(
                    clips={c: d['animation_clips'][c]['duration_s'] for c in e['animation_clips']}, tronco='body', altura=[.015, .12], malhas=partes)
    elif who == 'dona_baratona':
        d = ler('enemies')
        b = d['bosses'][0]
        dur = d['animation_clips'] | b['clip_overrides']
        for suf in ('', '_mobile'):
            files[REPO / f'v2/game/enemies/{who}{suf}.glb'] = dict(
                clips={c: dur[c]['duration_s'] for c in b['animation_clips']}, tronco='body', altura=[.75, .87], principal='corpo',
                malhas=['corpo', 'coroa', 'carapaca_inteira', 'carapaca_rachada', 'asas'])
            files[REPO / f'v2/game/enemies/{who}_carapaca_solta{suf}.glb'] = dict(solta=True, malhas=['metade_l', 'metade_r', 'tampinha'])
    else:
        dur = ler('characters')['animation_clips']
        for g in sorted((REPO / 'v2/game/characters' / who).glob('*.glb')):
            files[g] = dict(clips={c: dur[c]['duration_s'] for c in PILOTO}, tronco='pelvis', altura=[.4, .5], malhas=[])
    godot = sys.argv[2] if len(sys.argv) > 2 else find_godot()
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        env = os.environ | {'APPDATA': str(d / 'perfil')}  # não mexe no perfil do editor
        (d / 'perfil').mkdir()
        (d / 'project.godot').write_text('config_version=5\n[application]\nconfig/name="valida"\n'
                                         '[rendering]\nrenderer/rendering_method="mobile"\n', encoding='utf8')
        (d / 'valida.gd').write_text(GD, encoding='utf8')
        (d / 'cfg.json').write_text(json.dumps({'files': {g.name: c for g, c in files.items()}}), encoding='utf8')
        for g in files:
            shutil.copy(g, d)
        run = lambda *a: subprocess.run([godot, '--headless', '--path', str(d), *a], env=env, capture_output=True,
                                        text=True, encoding='utf8', errors='replace', timeout=100)
        i = run('--import')
        r = run('--script', 'res://valida.gd')
        log = [x for x in (i.stdout + i.stderr + r.stderr).splitlines() if 'ERROR' in x or 'WARNING' in x]
    print(f'Importação: código {i.returncode}, {len(log)} erro(s) ou aviso(s)')
    print('\n'.join(log[:20]))
    print(r.stdout)
    sys.exit(bool(i.returncode or r.returncode or any('ERROR' in x for x in log)))


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf8')
    main()
