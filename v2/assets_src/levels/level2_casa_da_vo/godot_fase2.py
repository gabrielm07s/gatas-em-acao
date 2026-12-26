"""Leva a Fase 2 do Blender ao Godot 4.8: materiais, importação, cena, lightmap, fotos, validação, medidas e vídeo.

Uso: python v2/assets_src/levels/level2_casa_da_vo/godot_fase2.py <passos...>
  importa            grava .tres e .import e importa os assets, nos formatos de PC (BC7) e Android (ASTC)
  monta              gera level2_casa_da_vo.tscn
  assa [rapido]      gera o lightmap (abre uma janela do editor por alguns minutos)
  fotos [nomes...]   fotografa os cômodos na cena de inspeção
  folha              junta as capturas legendadas em previa_level2.png
  valida             confere ids, tampos, apoios, rotas de voo e o percurso e os pulos das duas gatas
  mede [1920x1080] [android]   mede FPS, triângulos e chamadas de desenho no passeio
  video [segundos]   grava o vídeo do passeio
Usa a mesma cópia de trabalho da Fase 1 (build/godot_v2) e devolve só os arquivos da Fase 2 a v2/game.
"""
import shutil
import subprocess
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent / 'level1_casa_araxa'))
# do driver da Fase 1 vêm o lançador do Godot e os dois scripts de Blender (folha e MP4)
from godot_fase1 import BLENDER, JOGO, JUNTA, MP4, OBRA, REPO, godot, materiais, materiais_do_glb  # noqa: E402

FASE = 'levels/level2_casa_da_vo'
RAIZ = f'res://{FASE}'
COMUNS = 'res://levels/level1_casa_araxa/texturas'  # madeira, reboco, tecido...: as mesmas da Fase 1
CENA = f'{RAIZ}/level2_casa_da_vo.tscn'
INSPECAO = f'{RAIZ}/level2_inspecao.tscn'

materiais.MATERIAIS.update({
    'ladrilho_vo': ('ladrilho_vo', {}), 'azulejo_vo': ('azulejo_vo', {}), 'cimento': ('cimento', {}), 'caquinho': ('caquinho', {}),
    'terra': ('terra', {}), 'renda': ('renda', {'transparency': 2, 'alpha_scissor_threshold': .5, 'cull_mode': 2}),
    'brasa': (None, {'emission_enabled': 'true', 'emission': 'Color(1, 0.36, 0.08, 1)', 'emission_energy_multiplier': 2.2, 'albedo_color': 'Color(0.25, 0.08, 0.03, 1)', 'roughness': .8}),
})


def glbs():
    pasta = JOGO / FASE
    return (*pasta.glob('*.glb'), *pasta.glob('props/*.glb'))


def espelha(plugin=False):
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
    proj = (JOGO / 'project.godot').read_text(encoding='utf8')  # com BC7 e ASTC ligados, como o projeto real
    proj = proj.replace('window/stretch/mode="canvas_items"', 'window/size/resizable=false\nwindow/stretch/mode="viewport"')
    (OBRA / 'project.godot').write_text(proj + plugin * '\n[editor_plugins]\n\nenabled=PackedStringArray("res://addons/assa/plugin.cfg")\n', encoding='utf8')
    shutil.copy2(REPO / 'specs/data/levels.json', OBRA)
    shutil.copy2(REPO / 'build/level2_medidas.json', OBRA / 'medidas.json')
    shutil.copy2(AQUI / 'monta_cena.gd', OBRA)
    return n


def devolve(*padroes):
    for p in padroes:
        for a in OBRA.glob(p):
            b = JOGO / a.relative_to(OBRA)
            if not b.exists() or b.read_bytes() != a.read_bytes():
                shutil.copy2(a, b)
                shutil.copystat(a, b)


def escreve_materiais():
    usados = {m for a in glbs() for m in materiais_do_glb(a)}
    faltam = usados - set(materiais.MATERIAIS)
    assert not faltam, f'material sem definição: {faltam}'
    todos = dict(materiais.MATERIAIS)
    materiais.MATERIAIS.clear()
    materiais.MATERIAIS.update({k: v for k, v in todos.items() if k in usados})
    pasta = JOGO / FASE / 'materiais'
    materiais.materiais(pasta, RAIZ)
    materiais.MATERIAIS.update(todos)
    proprias = {a.stem.rsplit('_', 1)[0] for a in (JOGO / FASE / 'texturas').glob('*.webp')}
    for tres in pasta.glob('*.tres'):
        if tres.stem not in usados:
            tres.unlink()
            continue
        t = tres.read_text(encoding='utf8')
        for tex, _ in (v for v in todos.values() if v[0] and v[0] not in proprias):
            for suf in ('cor', 'nor', 'orm'):  # nome inteiro: 'ladrilho' não pode pegar 'ladrilho_vo'
                t = t.replace(f'{RAIZ}/texturas/{tex}_{suf}.', f'{COMUNS}/{tex}_{suf}.')
        tres.write_text(t, encoding='utf8', newline='\n')


def importa():
    pasta = JOGO / FASE
    escreve_materiais()
    materiais.importacao_texturas(pasta / 'texturas')
    texel = dict(level2_quintal=.045)  # quintal é grande e o sol dele é dinâmico: lightmap mais grosso basta
    for a in glbs():
        materiais.importacao_glb(a, RAIZ, {'level2_casa': 2, 'level2_quintal': 2, 'level2_exterior': 0}.get(a.stem, 3), texel.get(a.stem, .025), materiais_do_glb(a))
    n = espelha()
    cod, _, erros = godot('--headless', '--import', t=900)
    devolve(f'{FASE}/**/*.import', 'items/*.import')
    print(f'importa: {n} arquivos novos, código {cod}, {len(erros)} erro(s) ou aviso(s)', *erros[:12], sep='\n  ')
    return cod or bool(erros)


def monta():
    espelha()
    cod, linhas, erros = godot('--headless', '--script', 'res://monta_cena.gd')
    print(*[x for x in linhas if x.startswith('MONTA')], *erros[:12], sep='\n  ')
    devolve(f'{FASE}/*.tscn', f'{FASE}/*.lmbake')
    return cod or bool(erros)


def assa(rapido=False):
    espelha(plugin=True)
    if rapido:
        cena = OBRA / FASE / 'level2_casa_da_vo.tscn'
        t = cena.read_text(encoding='utf8')
        cena.write_text(t.replace('[node name="lightmap" type="LightmapGI" parent="."', '[node name="lightmap" type="LightmapGI" parent="."', 1).replace('bounces = 4\n', 'quality = 0\nbounces = 4\n', 1), encoding='utf8')
    cod, linhas, erros = godot('--editor', t=2400, ASSA_CENA=CENA, ASSA_PRAZO='2350')
    print(*[x for x in linhas if x.startswith('ASSA')], *erros[:8], sep='\n  ')
    if not cod:
        devolve(f'{FASE}/*.tscn', f'{FASE}/*.lmbake', f'{FASE}/*.exr', f'{FASE}/*.exr.import')
    return cod


# nome: câmera (x, y, z), alvo (x, y, z), campo de visão
FOTOS = {
    'cozinha': (4.55, 1.85, 4.15, 1.3, .75, .9, 70), 'cozinha_fogao': (3.45, 1.55, 1.80, 1.35, .95, .35, 62),
    'cozinha_pia': (3.55, 1.55, 3.75, .3, 1.05, 1.75, 56), 'cozinha_mesa': (.75, 1.65, .95, 4.1, .80, 3.6, 68),
    'despensa': (5.66, 1.70, .92, 7.5, 1.10, 1.85, 82), 'despensa_alta': (5.80, 2.00, .55, 7.2, 1.70, 2.4, 70),
    'varanda': (7.6, 1.60, 5.55, 2.0, .75, 5.35, 68), 'varanda_viga': (5.25, 2.00, 7.55, 6.75, 2.20, 5.85, 56),
    'quintal': (8.3, 2.55, 10.6, 2.4, .10, 7.7, 70), 'quintal_tanque': (3.5, 1.10, 7.25, .1, .70, 9.3, 60),
    'quintal_casa': (7.3, 1.55, 10.55, 3.8, 1.55, 4.5, 72),
    'quintal_forno': (6.6, 1.35, 7.5, 11.0, .50, 9.1, 66),
}
FOLHA = {'cozinha': 'Cozinha antiga', 'cozinha_fogao': 'Fogão a lenha e prateleiras', 'cozinha_pia': 'Pia sob a janela', 'cozinha_mesa': 'Belinha na mesa da vó',
         'despensa': 'Despensa', 'despensa_alta': 'Despensa: Ziluzinha na prateleira alta', 'varanda': 'Varanda', 'varanda_viga': 'Varanda: Ziluzinha na viga do telhado',
         'quintal': 'Quintalzinho', 'quintal_casa': 'A casa vista do quintal', 'quintal_tanque': 'Tanque e muro', 'quintal_forno': 'Forno de barro e jabuticabeira'}


def fotos(*nomes, legenda=False):
    espelha()
    d = dict(cena=CENA if 'sem_gatas' in nomes else INSPECAO,
             fotos=[[k, *v, FOLHA.get(k, '') if legenda else ''] for k, v in FOTOS.items() if not [n for n in nomes if n != 'sem_gatas'] or k in nomes])
    (OBRA / 'fotos.json').write_text(__import__('json').dumps(d), encoding='utf8')
    (OBRA / 'fotos').mkdir(exist_ok=True)
    (OBRA / 'fotos/.gdignore').touch()
    _cena_de_script('foto')
    cod, linhas, erros = godot('res://foto.tscn', '--resolution', '1280x720', t=200)
    print(*[x for x in linhas if x.startswith('FOTO')], *erros[:12], sep='\n  ')
    return cod


def folha():
    cod = fotos(*FOLHA, legenda=True)
    (OBRA / 'junta.py').write_text(JUNTA, encoding='utf8')
    out = AQUI / 'previa_level2.png'
    subprocess.run([BLENDER, '-b', '--factory-startup', '--python', str(OBRA / 'junta.py'), '--', str(out), *(str(OBRA / f'fotos/{k}.png') for k in FOLHA)], capture_output=True, timeout=200, check=True)
    print(f'  {out.name}: {out.stat().st_size / 1e6:.1f} MB')
    return cod


def valida():
    espelha()
    shutil.copy2(AQUI / 'valida_fase.gd', OBRA)
    shutil.copy2(REPO / 'specs/data/characters.json', OBRA)
    (OBRA / 'valida.tscn').write_text('[gd_scene load_steps=2 format=3]\n[ext_resource type="Script" path="res://valida_fase.gd" id="1"]\n[node name="v" type="Node3D"]\nscript = ExtResource("1")\n', encoding='utf8')
    cod, linhas, erros = godot('--headless', 'res://valida.tscn', '--fixed-fps', '60', t=300)
    print(*[x for x in linhas if x.startswith(('VALIDA', 'ERRO'))], f'{len(erros)} erro(s) ou aviso(s) do motor', *erros[:12], sep='\n  ')
    return cod or bool(erros)


def _cena_de_script(nome):
    shutil.copy2(AQUI.parent / f'{nome}.gd', OBRA)
    (OBRA / f'{nome}.tscn').write_text(f'[gd_scene load_steps=2 format=3]\n[ext_resource type="Script" path="res://{nome}.gd" id="1"]\n[node name="n" type="Node"]\nscript = ExtResource("1")\n', encoding='utf8')


def mede(resolucao='1920x1080', alvo='pc'):
    espelha()
    w, h = resolucao.split('x')
    p = OBRA / 'project.godot'
    t = p.read_text(encoding='utf8').replace('viewport_width=1280', f'viewport_width={w}').replace('viewport_height=720', f'viewport_height={h}')
    if alvo == 'android':  # os mesmos ajustes que o projeto aplica no celular: LOD mais solto e sombra menor
        t = (t.replace('mesh_lod/lod_change/threshold_pixels=1.0', 'mesh_lod/lod_change/threshold_pixels=4.0')
             .replace('directional_shadow/size=2048', 'directional_shadow/size=1024').replace('soft_shadow_filter_quality=3', 'soft_shadow_filter_quality=1'))
    p.write_text(t, encoding='utf8')
    _cena_de_script('mede')
    cod, linhas, erros = godot('--disable-vsync', 'res://mede.tscn', t=100, MEDE_CENA=INSPECAO)
    print(alvo.upper(), *[x for x in linhas if x.startswith('MEDE')], *erros[:8], sep='\n  ')
    return cod


def video(segundos='28'):
    """O Godot grava em MJPEG e o Blender passa para H.264. Os 2 s de espera do início saem no corte."""
    espelha()
    fps, n = 30, int(float(segundos) * 30)
    p = OBRA / 'project.godot'
    p.write_text(p.read_text(encoding='utf8') + '\n[editor]\n\nmovie_writer/mjpeg_quality=0.97\n', encoding='utf8')
    avi, out = OBRA / 'fotos/passeio2.avi', AQUI / 'previa_level2.mp4'
    (OBRA / 'fotos').mkdir(exist_ok=True)
    (OBRA / 'fotos/.gdignore').touch()
    cod, linhas, erros = godot('--write-movie', str(avi), '--fixed-fps', str(fps), '--quit-after', str(n + 2 * fps + 1), INSPECAO, t=600)
    print(f'video: código {cod}, {len(erros)} erro(s)', *erros[:8], sep='\n  ')
    (OBRA / 'mp4.py').write_text(MP4.replace("'MEDIUM'", "'LOW'"), encoding='utf8')  # o piso estampado pesa no H.264
    subprocess.run([BLENDER, '-b', '--factory-startup', '--python', str(OBRA / 'mp4.py'), '--', str(avi), str(out), str(2 * fps), str(n), str(fps)], capture_output=True, timeout=600, check=True)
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
