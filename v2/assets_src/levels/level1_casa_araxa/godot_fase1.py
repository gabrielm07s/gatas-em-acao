"""Leva a Fase 1 do Blender ao Godot 4.8: materiais, importação, cena, lightmap, fotos e vídeo.

Uso: python v2/assets_src/levels/level1_casa_araxa/godot_fase1.py <passos...>
  importa            grava .tres e .import e importa os assets
  monta              gera level1_casa_araxa.tscn
  assa [rapido]      gera o lightmap (abre uma janela do editor por alguns minutos)
  fotos [nomes...]   fotografa os cômodos na cena de inspeção
  folha              junta as capturas legendadas em previa_level1.png
  valida             confere ids, tampos, apoios e o percurso das duas gatas
  mede [1920x1080]   mede FPS, triângulos e chamadas de desenho no passeio
  video [segundos]   grava o vídeo do passeio
Trabalha numa cópia em build/godot_v2, com perfil próprio, e devolve só os arquivos finais a v2/game.
"""
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
AQUI = Path(__file__).resolve().parent
REPO = AQUI.parents[3]
sys.path[:0] = [str(AQUI.parent), str(REPO / 'v2/assets_src/characters')]
import materiais  # noqa: E402
from valida_godot import find_godot  # noqa: E402

JOGO, OBRA = REPO / 'v2/game', REPO / 'build/godot_v2'
FASE = 'levels/level1_casa_araxa'
RAIZ = f'res://{FASE}'
BLENDER = shutil.which('blender') or r'C:\Program Files\Blender Foundation\Blender 4.5\blender.exe'
RUIDO = ('Unreferenced static string', 'leaked', 'still in use at exit', 'PagedAllocator', 'RID allocations')  # aviso do próprio Godot ao fechar


def godot(*args, t=120, **env):
    (OBRA.parent / 'perfil_godot').mkdir(parents=True, exist_ok=True)
    r = subprocess.run([find_godot(), '--path', str(OBRA), *args], env=os.environ | {'APPDATA': str(OBRA.parent / 'perfil_godot')} | env,
                       capture_output=True, text=True, encoding='utf8', errors='replace', timeout=t)
    linhas = (r.stdout + r.stderr).splitlines()
    erros = [x for x in linhas if ('ERROR' in x or 'WARNING' in x) and not any(q in x for q in RUIDO)]
    return r.returncode, linhas, erros


def materiais_do_glb(arq):
    b = arq.read_bytes()
    j = json.loads(b[20:20 + int.from_bytes(b[12:16], 'little')])
    return [m['name'] for m in j.get('materials', [])]


def espelha(plugin=False):
    """Leva para a cópia de trabalho só o que mudou."""
    OBRA.mkdir(parents=True, exist_ok=True)
    n = 0
    for a in JOGO.rglob('*'):
        if a.is_file() and '.godot' not in a.parts and a.relative_to(JOGO).parts[0] in ('levels', 'items', 'characters') and '_mobile' not in a.stem:
            b = OBRA / a.relative_to(JOGO)
            if not b.exists() or b.stat().st_mtime < a.stat().st_mtime or b.stat().st_size != a.stat().st_size:
                b.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(a, b)
                n += 1
    ad = OBRA / 'addons/assa'
    ad.mkdir(parents=True, exist_ok=True)
    shutil.copy2(AQUI.parent / 'assa.gd', ad)
    (ad / 'plugin.cfg').write_text('[plugin]\nname="assa"\ndescription=""\nauthor=""\nversion="1"\nscript="assa.gd"\n', encoding='utf8')
    proj = (JOGO / 'project.godot').read_text(encoding='utf8')
    proj = proj.replace('import_etc2_astc=true', 'import_etc2_astc=false')  # só o formato do PC: metade do tempo de importação
    proj = proj.replace('window/stretch/mode="canvas_items"', 'window/size/resizable=false\nwindow/stretch/mode="viewport"')  # mexer na janela não muda a foto
    (OBRA / 'project.godot').write_text(proj + plugin * '\n[editor_plugins]\n\nenabled=PackedStringArray("res://addons/assa/plugin.cfg")\n', encoding='utf8')
    shutil.copy2(REPO / 'specs/data/levels.json', OBRA)
    shutil.copy2(REPO / 'build/level1_medidas.json', OBRA / 'medidas.json')
    shutil.copy2(AQUI / 'monta_cena.gd', OBRA)
    return n


def devolve(*padroes):
    for p in padroes:
        for a in OBRA.glob(p):
            b = JOGO / a.relative_to(OBRA)
            if not b.exists() or b.read_bytes() != a.read_bytes():
                shutil.copy2(a, b)
                shutil.copystat(a, b)


def importa():
    pasta = JOGO / FASE
    materiais.materiais(pasta / 'materiais', RAIZ)
    materiais.importacao_texturas(pasta / 'texturas')
    for a in (*pasta.glob('*.glb'), *pasta.glob('props/*.glb')):
        materiais.importacao_glb(a, RAIZ, {'level1_casa': 2, 'level1_exterior': 0}.get(a.stem, 3), usados=materiais_do_glb(a))
    n = espelha()
    cod, _, erros = godot('--headless', '--import', t=300)
    devolve(f'{FASE}/**/*.import', 'items/*.import')
    print(f'importa: {n} arquivos novos, código {cod}, {len(erros)} erro(s) ou aviso(s)', *erros[:12], sep='\n  ')
    return cod


def monta():
    espelha()
    cod, linhas, erros = godot('--headless', '--script', 'res://monta_cena.gd')
    print(*[x for x in linhas if x.startswith('MONTA')], *erros[:12], sep='\n  ')
    devolve(f'{FASE}/*.tscn', f'{FASE}/*.lmbake')
    return cod


def assa(rapido=False):
    espelha(plugin=True)
    if rapido:
        cena = OBRA / FASE / 'level1_casa_araxa.tscn'
        t = cena.read_text(encoding='utf8')
        cena.write_text(t.replace('[node name="lightmap" type="LightmapGI" parent="."]\n', '[node name="lightmap" type="LightmapGI" parent="."]\nquality = 0\n', 1), encoding='utf8')
    cod, linhas, erros = godot('--editor', t=1500, ASSA_CENA=f'{RAIZ}/level1_casa_araxa.tscn', ASSA_PRAZO='1450')
    print(*[x for x in linhas if x.startswith('ASSA')], *erros[:8], sep='\n  ')
    if not cod:
        devolve(f'{FASE}/*.tscn', f'{FASE}/*.lmbake', f'{FASE}/*.exr', f'{FASE}/*.exr.import')
    return cod


# nome: câmera (x, y, z), alvo (x, y, z), campo de visão. As de "gato" ficam na altura da câmera do jogo
FOTOS = {
    'pia_perto': (9.9, 1.25, 2.6, 11.7, .8, 2.0, 50),
    'escada_perto': (.75, 1.15, 2.1, 2.7, .75, .45, 58), 'zilu_perto': (1.35, 1.12, 3.55, .32, 1.02, 4.1, 42), 'solteiro_mesa': (9.3, 4.1, 3.9, 7.6, 3.6, 5.2, 60),
    'sala': (6.15, 1.55, 1.75, 1.6, .75, 4.9, 62), 'sala_sofa': (3.7, .95, 2.6, .4, .62, 4.3, 50), 'sala_porta': (1.3, 1.5, 2.9, 6.0, .7, 6.4, 62),
    'escada': (3.9, 1.35, 4.4, 3.5, 1.35, .3, 66), 'cozinha': (7.0, 1.6, 6.5, 10.6, .85, .9, 66), 'cozinha_mesa': (11.6, 1.45, 3.4, 8.6, .75, 4.9, 62),
    'corredor': (11.6, 4.4, 1.9, 5.0, 3.7, .9, 66), 'quarto_casal': (.45, 4.55, 3.5, 3.6, 3.4, 5.3, 68), 'quarto_solteiro': (7.65, 4.5, 2.75, 10.6, 3.45, 5.6, 68),
    'banheiro': (6.05, 4.40, 2.62, 5.75, 3.45, 5.4, 78), 'cozinha_perto': (8.6, 1.35, 1.9, 9.5, .95, .2, 58), 'mesa_perto': (3.45, .75, 3.45, 2.3, .45, 4.3, 48), 'janela_perto': (2.2, 1.55, 5.2, 3.0, 1.45, 7.0, 62), 'banheiro_espelho': (5.05, 4.35, 3.9, 7.2, 4.2, 3.35, 60),
}


FOLHA = {'sala': 'Sala', 'zilu_perto': 'Sala: Ziluzinha no encosto do sofá', 'cozinha': 'Cozinha', 'cozinha_perto': 'Cozinha: fogão e bancada', 'escada_perto': 'Escada: Belinha a caminho do 2º andar',
         'corredor': '2º andar: corredor', 'quarto_casal': '2º andar: quarto de casal', 'quarto_solteiro': '2º andar: quarto de solteiro', 'banheiro': 'Banheiro: Caixa de Areia Rosa', 'banheiro_espelho': 'Banheiro: espelho'}
JUNTA = """import bpy, sys
import numpy as np
out, *arqs = sys.argv[sys.argv.index('--') + 1:]
q = []
for a in arqs:
    i = bpy.data.images.load(a)
    i.scale(960, 540)
    p = np.empty(960 * 540 * 4, np.float32)
    i.pixels.foreach_get(p)
    q.append(p.reshape(540, 960, 4))
f = np.vstack([np.hstack(q[k:k + 2]) for k in range(0, len(q), 2)][::-1])
f[..., 3] = 1
i = bpy.data.images.new('f', f.shape[1], f.shape[0], alpha=False)
i.pixels.foreach_set(f.ravel())
i.file_format, i.filepath_raw = 'PNG', out
i.save()
"""


def folha():
    cod = fotos(*FOLHA, legenda=True)
    (OBRA / 'junta.py').write_text(JUNTA, encoding='utf8')
    out = AQUI / 'previa_level1.png'
    subprocess.run([BLENDER, '-b', '--factory-startup', '--python', str(OBRA / 'junta.py'), '--', str(out), *(str(OBRA / f'fotos/{k}.png') for k in FOLHA)], capture_output=True, timeout=100, check=True)
    print(f'  {out.name}: {out.stat().st_size / 1e6:.1f} MB')
    return cod


def fotos(*nomes, legenda=False):
    espelha()
    cena = JOGO / FASE / 'level1_inspecao.tscn'
    d = dict(cena=f'{RAIZ}/level1_inspecao.tscn' if cena.exists() and 'sem_gatas' not in nomes else f'{RAIZ}/level1_casa_araxa.tscn',
             fotos=[[k, *v, FOLHA.get(k, '') if legenda else ''] for k, v in FOTOS.items() if not [n for n in nomes if n != 'sem_gatas'] or k in nomes])
    (OBRA / 'fotos.json').write_text(json.dumps(d), encoding='utf8')
    (OBRA / 'fotos').mkdir(exist_ok=True)
    (OBRA / 'fotos/.gdignore').touch()
    _cena_de_script('foto')
    cod, linhas, erros = godot('res://foto.tscn', '--resolution', '1280x720', t=110)
    print(*[x for x in linhas if x.startswith('FOTO')], *erros[:12], sep='\n  ')
    return cod


def valida():
    espelha()
    shutil.copy2(AQUI / 'valida_fase.gd', OBRA)
    shutil.copy2(REPO / 'specs/data/characters.json', OBRA)
    (OBRA / 'valida.tscn').write_text('[gd_scene load_steps=2 format=3]\n[ext_resource type="Script" path="res://valida_fase.gd" id="1"]\n[node name="v" type="Node3D"]\nscript = ExtResource("1")\n', encoding='utf8')
    cod, linhas, erros = godot('--headless', 'res://valida.tscn', '--fixed-fps', '60', t=100)
    print(*[x for x in linhas if x.startswith(('VALIDA', 'ERRO'))], *erros[:12], sep='\n  ')
    return cod


def _cena_de_script(nome):
    shutil.copy2(AQUI.parent / f'{nome}.gd', OBRA)
    (OBRA / f'{nome}.tscn').write_text(f'[gd_scene load_steps=2 format=3]\n[ext_resource type="Script" path="res://{nome}.gd" id="1"]\n[node name="n" type="Node"]\nscript = ExtResource("1")\n', encoding='utf8')


def mede(resolucao='1920x1080'):
    espelha()
    w, h = resolucao.split('x')
    p = OBRA / 'project.godot'
    p.write_text(p.read_text(encoding='utf8').replace('viewport_width=1280', f'viewport_width={w}').replace('viewport_height=720', f'viewport_height={h}'), encoding='utf8')
    _cena_de_script('mede')
    cod, linhas, erros = godot('--disable-vsync', 'res://mede.tscn', t=80, MEDE_CENA=f'{RAIZ}/level1_inspecao.tscn')
    print(*[x for x in linhas if x.startswith('MEDE')], *erros[:8], sep='\n  ')
    return cod


MP4 = """import bpy, sys
avi, out, fora, n, fps = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
s = bpy.context.scene
st = s.sequence_editor_create().strips.new_movie('v', avi, 1, 1 - int(fora))
s.frame_start, s.frame_end = 1, int(n)
r = s.render
r.fps, r.resolution_x, r.resolution_y = int(fps), 1280, 720
s.view_settings.view_transform = 'Standard'
r.image_settings.file_format = 'FFMPEG'
r.ffmpeg.format, r.ffmpeg.codec, r.ffmpeg.constant_rate_factor = 'MPEG4', 'H264', 'MEDIUM'
r.filepath = out
bpy.ops.render.render(animation=True)
"""


def video(segundos='26'):
    """O Godot grava em MJPEG, bem mais rápido que PNG, e o Blender passa para H.264. Os 2 s de espera do início saem no corte."""
    espelha()
    fps, n = 30, int(float(segundos) * 30)
    p = OBRA / 'project.godot'
    p.write_text(p.read_text(encoding='utf8') + '\n[editor]\n\nmovie_writer/mjpeg_quality=0.97\n', encoding='utf8')
    avi, out = OBRA / 'fotos/passeio.avi', AQUI / 'previa_level1.mp4'
    cod, linhas, erros = godot('--write-movie', str(avi), '--fixed-fps', str(fps), '--quit-after', str(n + 2 * fps + 1), f'{RAIZ}/level1_inspecao.tscn', t=280)
    print(f'video: código {cod}, {len(erros)} erro(s)', *erros[:8], sep='\n  ')
    (OBRA / 'mp4.py').write_text(MP4, encoding='utf8')
    subprocess.run([BLENDER, '-b', '--factory-startup', '--python', str(OBRA / 'mp4.py'), '--', str(avi), str(out), str(2 * fps), str(n), str(fps)], capture_output=True, timeout=280, check=True)
    print(f'  {out.name}: {n / fps:.0f} s, {out.stat().st_size / 1e6:.1f} MB')
    return cod


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf8')
    passos = dict(importa=importa, monta=monta, assa=assa, fotos=fotos, valida=valida, mede=mede, folha=folha, video=video)
    args = sys.argv[1:]
    while args:
        nome = args.pop(0)
        extra = []
        while args and args[0] not in passos:
            extra.append(args.pop(0))
        t = time.time()
        cod = passos[nome](*extra)
        print(f'[{nome}: {time.time() - t:.0f} s]', flush=True)
        if cod:
            sys.exit(1)
