"""Leva a Fase 3 do Blender ao Godot 4.8: materiais, importação, cena, lightmap, fotos, validação, medidas e vídeo.

Uso: python v2/assets_src/levels/level3_apartamento/godot_fase3.py <passos...>
  importa            grava .tres e .import e importa os assets, nos formatos de PC (BC7) e Android (ASTC)
  monta              gera level3_apartamento.tscn e robo_aspirador.tscn
  assa [rapido]      gera o lightmap (abre uma janela do editor por alguns minutos)
  fotos [nomes...]   fotografa os cômodos na cena de inspeção
  folha              junta as capturas legendadas em previa_level3.png
  valida             confere ids, tampos, spawns, navegação, rota do robô e o percurso e os pulos das duas gatas
  mede [1920x1080] [android]   mede FPS, triângulos, chamadas de desenho e textura no passeio
  video [segundos]   grava o vídeo do passeio
Usa a mesma cópia de trabalho das Fases 1 e 2 (build/godot_v2) e devolve só os arquivos da Fase 3 a v2/game.
"""
import os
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

FASE = 'levels/level3_apartamento'
RAIZ = f'res://{FASE}'
COMUNS = 'res://levels/level1_casa_araxa/texturas'  # madeira, reboco, tecido...: as mesmas da Fase 1
CENA = f'{RAIZ}/level3_apartamento.tscn'
INSPECAO = f'{RAIZ}/level3_inspecao.tscn'
# quem abre janela fixa o renderer do projeto. GODOT_DRIVER=d3d12 contorna a queda do Vulkan da Intel com a sessão bloqueada
JANELA = ('--rendering-method', 'mobile', '--rendering-driver', os.environ.get('GODOT_DRIVER', 'vulkan'))

_emite = lambda cor, forca: {'emission_enabled': 'true', 'emission': cor, 'emission_energy_multiplier': forca, 'roughness': .4}
materiais.MATERIAIS.update({
    'vinilico': ('vinilico', {}), 'porcelanato': ('porcelanato', {}), 'concreto': ('concreto', {}), 'quartzo': ('quartzo', {}), 'fachada': ('fachada', {}),
    'neon': (None, _emite('Color(1, 0.22, 0.55, 1)', 3.0)), 'neon_ciano': (None, _emite('Color(0.2, 0.85, 1, 1)', 1.8)),
    'led': (None, _emite('Color(1, 0.82, 0.58, 1)', 1.6)),
    'inox': (None, {'metallic': .55, 'roughness': .36}),
    'vidro_temperado': (None, {'transparency': 1, 'cull_mode': 2, 'albedo_color': 'Color(0.74, 0.90, 0.90, 0.16)', 'roughness': .04, 'metallic_specular': .9}),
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
    shutil.copy2(REPO / 'build/level3_medidas.json', OBRA / 'medidas.json')
    shutil.copy2(AQUI / 'monta_cena.gd', OBRA / 'monta_cena.gd')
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
            for suf in ('cor', 'nor', 'orm'):
                t = t.replace(f'{RAIZ}/texturas/{tex}_{suf}.', f'{COMUNS}/{tex}_{suf}.')
        tres.write_text(t, encoding='utf8', newline='\n')


def importa():
    pasta = JOGO / FASE
    escreve_materiais()
    materiais.importacao_texturas(pasta / 'texturas')
    for a in glbs():
        luz = {'level3_casa': 2, 'level3_exterior': 0}.get(a.stem, 3)
        materiais.importacao_glb(a, RAIZ, luz, .025, materiais_do_glb(a))
    n = espelha()
    cod, _, erros = godot('--headless', '--import', t=900)
    devolve(f'{FASE}/**/*.import')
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
        cena = OBRA / FASE / 'level3_apartamento.tscn'
        cena.write_text(cena.read_text(encoding='utf8').replace('bounces = 4\n', 'quality = 0\nbounces = 4\n', 1), encoding='utf8')
    cod, linhas, erros = godot(*JANELA, '--editor', t=3000, ASSA_CENA=CENA, ASSA_PRAZO='2900')
    print(*[x for x in linhas if x.startswith('ASSA')], *erros[:8], sep='\n  ')
    if not cod:
        devolve(f'{FASE}/*.tscn', f'{FASE}/*.lmbake', f'{FASE}/*.exr', f'{FASE}/*.exr.import')
    return cod


# nome: câmera (x, y, z), alvo (x, y, z), campo de visão
FOTOS = {
    'sala': (5.25, 1.55, 3.9, 1.3, .80, .7, 72), 'sala_estantes': (3.2, 1.35, 2.9, 4.4, 1.30, .1, 66),
    'sala_tv': (2.9, 1.35, .9, 1.7, 1.15, 4.4, 70), 'sala_sacada': (4.3, 1.55, 3.7, .0, .80, 1.6, 68),
    'cozinha': (5.2, 1.75, 3.0 - .1, 8.3, .85, .6, 72), 'cozinha_ilha': (9.1, 1.65, .85, 6.1, .80, 2.0, 70),
    'cozinha_cuba': (7.2, 1.60, 1.95, 8.0, .90, .1, 66),
    'lavanderia': (9.75, 1.85, 3.75, 6.2, .45, 3.75, 76),
    'corredor': (.25, 1.05, 5.0, 6.0, .35, 5.1, 70), 'corredor_robo': (7.12, 1.30, 4.70, 8.75, .10, 5.42, 68),
    'escritorio': (3.95, 1.70, 5.95, .6, .75, 8.3, 74), 'quarto': (6.55, 1.75, 6.45, 9.8, .85, 7.9, 74),
    'quarto_neon': (7.3, 1.75, 8.5, 9.9, 1.60, 7.1, 62), 'banheiro': (6.18, 1.75, 8.15, 4.75, .70, 7.75, 84),
}
FOLHA = {'sala': 'Sala integrada', 'sala_estantes': 'Estantes suspensas: Ziluzinha no alto', 'sala_tv': 'Painel de concreto, rack e TV', 'sala_sacada': 'Sacada de vidro e a cidade',
         'cozinha': 'Cozinha americana', 'cozinha_ilha': 'Ilha: Ziluzinha no alto da geladeira', 'cozinha_cuba': 'Bancada, cuba e coifa', 'corredor': 'Corredor estreito e robô aspirador', 'corredor_robo': 'Base do robô e o vão do painel',
         'escritorio': 'Escritório', 'lavanderia': 'Lavanderia e caixa de areia', 'quarto': 'Quarto', 'quarto_neon': 'Prateleira neon, só da Zilu', 'banheiro': 'Banheiro da suíte'}


def fotos(*nomes, legenda=False):
    espelha()
    d = dict(cena=CENA if 'sem_gatas' in nomes else INSPECAO,
             fotos=[[k, *v, FOLHA.get(k, '') if legenda else ''] for k, v in FOTOS.items() if not [n for n in nomes if n != 'sem_gatas'] or k in nomes])
    (OBRA / 'fotos.json').write_text(__import__('json').dumps(d), encoding='utf8')
    (OBRA / 'fotos').mkdir(exist_ok=True)
    (OBRA / 'fotos/.gdignore').touch()
    _cena_de_script('foto')
    saidas = [OBRA / f'fotos/{f[0]}.png' for f in d['fotos']]
    for a in saidas:
        a.unlink(missing_ok=True)
    cod, linhas, erros = godot(*JANELA, 'res://foto.tscn', '--resolution', '1280x720', t=250)
    print(*[x for x in linhas if x.startswith('FOTO')], *erros[:12], sep='\n  ')
    return cod or not all(a.exists() for a in saidas)


def folha():
    cod = fotos(*FOLHA, legenda=True)
    if cod:
        return cod
    assert not len(FOLHA) % 2, 'a folha é em duas colunas'
    (OBRA / 'junta.py').write_text(JUNTA, encoding='utf8')
    out = AQUI / 'previa_level3.png'
    subprocess.run([BLENDER, '-b', '--factory-startup', '--python', str(OBRA / 'junta.py'), '--', str(out), *(str(OBRA / f'fotos/{k}.png') for k in FOLHA)], capture_output=True, timeout=200, check=True)
    print(f'  {out.name}: {out.stat().st_size / 1e6:.1f} MB')
    return cod


def valida():
    espelha()
    shutil.copy2(AQUI / 'valida_fase.gd', OBRA)
    shutil.copy2(REPO / 'specs/data/characters.json', OBRA)
    (OBRA / 'valida.tscn').write_text('[gd_scene load_steps=2 format=3]\n[ext_resource type="Script" path="res://valida_fase.gd" id="1"]\n[node name="v" type="Node3D"]\nscript = ExtResource("1")\n', encoding='utf8')
    cod, linhas, erros = godot('--headless', 'res://valida.tscn', '--fixed-fps', '60', t=600)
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
    cod, linhas, erros = godot(*JANELA, '--disable-vsync', 'res://mede.tscn', '--resolution', resolucao, t=120, MEDE_CENA=INSPECAO)
    print(alvo.upper(), *[x for x in linhas if x.startswith('MEDE')], *erros[:8], sep='\n  ')
    return cod


def video(segundos='28'):
    """O Godot grava em MJPEG e o Blender passa para H.264. Os 2 s de espera do início saem no corte."""
    espelha()
    fps, n = 30, int(float(segundos) * 30)
    p = OBRA / 'project.godot'
    p.write_text(p.read_text(encoding='utf8') + '\n[editor]\n\nmovie_writer/mjpeg_quality=0.97\n', encoding='utf8')
    avi, out = OBRA / 'fotos/passeio3.avi', AQUI / 'previa_level3.mp4'
    (OBRA / 'fotos').mkdir(exist_ok=True)
    (OBRA / 'fotos/.gdignore').touch()
    cod, linhas, erros = godot(*JANELA, '--write-movie', str(avi), '--fixed-fps', str(fps), '--quit-after', str(n + 2 * fps + 1), INSPECAO, t=900)
    print(f'video: código {cod}, {len(erros)} erro(s)', *erros[:8], sep='\n  ')
    (OBRA / 'mp4.py').write_text(MP4, encoding='utf8')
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
