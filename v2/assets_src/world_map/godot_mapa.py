"""Valida e fotografa o Mapa da Vizinhança num projeto Godot temporário (nada é escrito em v2/game).

Uso: python v2/assets_src/world_map/godot_mapa.py valida
     python v2/assets_src/world_map/godot_mapa.py previa [pasta para guardar os quadros do vídeo]
'previa' precisa de tela (não roda --headless) e grava previa_world_map*.png e .mp4 nesta pasta.
"""
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent / 'characters'))
from valida_godot import REPO, find_godot  # noqa: E402
from video_godot import BLENDER, MONTA  # noqa: E402

FPS, W, H = 30, 1280, 720
# o mesmo estado de exemplo nas fotos e no teste: duas casas vencidas, a terceira aberta
DEMO = '{"fase1_casa_araxa": [true, true, true], "fase2_casa_da_vo": [true, false, true]}'

TESTE = '''extends SceneTree
var falhas := 0
var emitido := ""
func confere(ok: bool, o_que: String) -> void:
	if not ok:
		falhas += 1
		print("FALHA ", o_que)
func _initialize():
	var fonte := ProjectSettings.globalize_path("res://").path_join("../../specs/data/levels.json").simplify_path()
	var dados = JSON.parse_string(FileAccess.get_file_as_string(fonte))
	var mapa = load("res://world_map/world_map.tscn").instantiate()
	root.add_child(mapa)
	await process_frame
	await process_frame
	var n: int = dados.levels.size()
	confere(mapa.levels.size() == n, "fases lidas de specs/data")
	confere(mapa.hud._marcadores.size() == n, "um marcador por fase")
	for sufixo in ["", "_mobile"]:
		var d = load("res://world_map/world_map%s.glb" % sufixo).instantiate()
		for l in dados.levels:
			confere(d.find_child(l.id, true, false) != null, "casa %s no GLB%s" % [l.id, sufixo])
		d.free()
	mapa.jogar_pressionado.connect(func(id): emitido = id)
	confere(range(n).map(func(i): return mapa.desbloqueada(i)).count(true) == 1, "sem progresso, só a primeira aberta")
	mapa.seleciona(1)
	mapa.joga()
	confere(emitido == "" and mapa.hud.jogar.disabled, "fase bloqueada não joga")
	mapa.set_progress(JSON.parse_string('__DEMO__'))
	confere(mapa.desbloqueada(2) and not mapa.desbloqueada(3), "abre pela conclusão da anterior")
	confere(mapa.selecionada == 2, "sugere a primeira casa aberta sem conclusão")
	confere(mapa.hud._total.text == "Petiscos 5/%d" % (n * 3), "total de petiscos")
	mapa.hud.jogar.pressed.emit()
	confere(emitido == dados.levels[2].id, "botão Jogar emite o sinal")
	mapa.ve_bairro()
	for tam in [Vector2i(1280, 720), Vector2i(1600, 720), Vector2i(720, 1560)]:
		root.size = tam
		await process_frame
		mapa._enquadra(1.0)
		await process_frame
		confere(mapa.hud.area_livre().size.x > 100 and mapa.hud.area_livre().size.y > 100, "sobra área para o mapa em %s" % tam)
		var sumidos: Array = range(n).filter(func(i): return not mapa.hud._marcadores[i].botao.visible)
		confere(sumidos.is_empty(), "todos os marcadores na visão geral em %s, sumiram %s" % [tam, sumidos])
		confere(mapa.hud.jogar.get_global_rect().end.y <= mapa.hud.size.y + 1, "botão Jogar dentro da tela em %s" % tam)
	print("RESULTADO ", "OK" if falhas == 0 else "%d falha(s)" % falhas)
	quit(1 if falhas else 0)
'''

CENA = '''extends Node
## Roteiro das fotos e do vídeo.
var mapa
var quadro := -12  # aquece os shaders
var modo := "video"
func _ready():
	var args := OS.get_cmdline_user_args()
	if args.size():
		modo = args[0]
	mapa = load("res://world_map/world_map.tscn").instantiate()
	add_child(mapa)
	mapa.set_progress(JSON.parse_string('__DEMO__'))
func _process(_d):
	quadro += 1
	if modo != "video":
		if quadro == 1 and modo == "foco":
			mapa.seleciona(4)
		if quadro == 75:
			get_viewport().get_texture().get_image().save_png("res://foto.png")
			get_tree().quit()
		return
	# 1,5 s de bairro, 1,6 s em cada casa, 1 s de volta ao bairro
	if quadro >= 45 and quadro < 285 and (quadro - 45) % 48 == 0:
		mapa.seleciona((quadro - 45) / 48)
	if quadro == 285:
		mapa.ve_bairro()
	if quadro >= 318:
		get_tree().quit()
'''


def projeto(d: Path):
    """d/v2/game + d/specs/data, para o mapa ler o JSON pelo mesmo caminho do repositório."""
    game = d / 'v2/game'
    (game / 'ui').mkdir(parents=True)
    for pasta in ('world_map', 'ui/world_map'):
        shutil.copytree(REPO / 'v2/game' / pasta, game / pasta)
    shutil.copytree(REPO / 'specs/data', d / 'specs/data')
    (game / 'project.godot').write_text(
        'config_version=5\n[application]\nconfig/name="mapa"\nrun/main_scene="res://cena.tscn"\n'
        f'[display]\nwindow/size/viewport_width={W}\nwindow/size/viewport_height={H}\n'
        'window/stretch/mode="canvas_items"\nwindow/stretch/aspect="expand"\n'
        '[rendering]\nrenderer/rendering_method="mobile"\nanti_aliasing/quality/msaa_3d=2\n'
        'textures/vram_compression/import_etc2_astc=true\n'
        'lights_and_shadows/directional_shadow/size=4096\n'
        'lights_and_shadows/directional_shadow/soft_shadow_filter_quality=3\n', encoding='utf8')
    (game / 'cena.gd').write_text(CENA.replace('__DEMO__', DEMO), encoding='utf8')
    (game / 'cena.tscn').write_text('[gd_scene format=3]\n[ext_resource type="Script" path="res://cena.gd" id="1"]\n'
                                    '[node name="Cena" type="Node"]\nscript = ExtResource("1")\n', encoding='utf8')
    (game / 'teste.gd').write_text(TESTE.replace('__DEMO__', DEMO), encoding='utf8')
    (d / 'perfil').mkdir()
    return game


def main():
    passo = sys.argv[1] if len(sys.argv) > 1 else 'valida'
    godot = find_godot()
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        game = projeto(d)
        env = os.environ | {'APPDATA': str(d / 'perfil')}  # não mexe no perfil do editor

        def roda(*args, t=300):
            r = subprocess.run([godot, '--path', str(game), *args], env=env, capture_output=True,
                               text=True, encoding='utf8', errors='replace', timeout=t)
            ruins = [x for x in (r.stdout + r.stderr).splitlines() if 'ERROR' in x or 'WARNING' in x]
            print(f'godot {" ".join(args)}: código {r.returncode}, {len(ruins)} erro(s) ou aviso(s)')
            print('\n'.join(ruins[:20]))
            return r, ruins

        i, ruins_i = roda('--headless', '--import')
        if passo == 'valida':
            r, ruins_r = roda('--headless', '--script', 'res://teste.gd', t=120)
            print('\n'.join(x for x in r.stdout.splitlines() if x.startswith(('FALHA', 'RESULTADO'))))
            sys.exit(bool(i.returncode or r.returncode or ruins_i or ruins_r or 'RESULTADO OK' not in r.stdout))

        for nome, modo, res in (('geral', 'geral', f'{W}x{H}'), ('foco', 'foco', f'{W}x{H}'),
                                ('celular', 'geral', '1600x720'), ('celular_em_pe', 'foco', '480x1040'), ('celular_em_pe_geral', 'geral', '480x1040')):
            (game / 'foto.png').unlink(missing_ok=True)
            roda('--fixed-fps', str(FPS), '--resolution', res, '--', modo)
            sufixo = '' if nome == 'geral' else f'_{nome}'
            shutil.copy(game / 'foto.png', AQUI / f'previa_world_map{sufixo}.png')
        quadros = d / 'quadros'
        quadros.mkdir()
        (quadros / '.gdignore').touch()
        roda('--fixed-fps', str(FPS), '--write-movie', str(quadros / 'f.png'), t=600)
        n = len(list(quadros.glob('*.png'))) - 12  # sem os quadros de aquecimento
        assert n >= 300, f'vídeo curto: {n} quadros'
        (d / 'monta.py').write_text(MONTA, encoding='utf8')
        mp4 = AQUI / 'previa_world_map.mp4'
        subprocess.run([BLENDER, '-b', '--factory-startup', '--python', str(d / 'monta.py'), '--', str(quadros), str(mp4),
                        str(W), str(H), str(FPS), str(n)], capture_output=True, timeout=600, check=True)
        print(f'{mp4.name}: {n / FPS:.1f} s, {mp4.stat().st_size / 1e6:.1f} MB')
        if sys.argv[2:]:  # guarda os quadros para revisão
            shutil.copytree(quadros, sys.argv[2], dirs_exist_ok=True)


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf8')
    main()
