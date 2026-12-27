"""Leva a Fase 4 do Blender ao Godot 4.8: materiais, importação, cena, lightmap, fotos, validação, medidas e vídeo.

Uso: python v2/assets_src/levels/level4_casarao/godot_fase4.py <passos...>
  importa            grava .tres e .import e importa os assets, nos formatos de PC (BC7) e Android (ASTC)
  monta              gera level4_casarao.tscn
  assa [rapido]      gera o lightmap (abre uma janela do editor por alguns minutos)
  fotos [nomes...]   fotografa os cômodos na cena de inspeção
  legivel            mede o contraste da Ziluzinha contra o fundo nos cantos mais escuros
  folha              junta as capturas legendadas em previa_level4.png
  valida             confere ids, tampos, spawns, navegação, interruptores, vãos cooperativos e o percurso e os pulos das duas gatas
  mede [1920x1080] [android]   mede FPS, triângulos, chamadas de desenho e textura no passeio
  video [segundos]   grava o vídeo do passeio
Usa a mesma cópia de trabalho das outras fases (build/godot_v2) e devolve só os arquivos da Fase 4 a v2/game.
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

FASE = 'levels/level4_casarao'
RAIZ = f'res://{FASE}'
PY, SY = -2.8, 3.4
COMUNS = 'res://levels/level1_casa_araxa/texturas'  # madeira, reboco, tecido...: as mesmas da Fase 1
CENA = f'{RAIZ}/level4_casarao.tscn'
INSPECAO = f'{RAIZ}/level4_inspecao.tscn'
# quem abre janela fixa o renderer do projeto. GODOT_DRIVER=d3d12 contorna a queda do Vulkan da Intel com a sessão bloqueada
JANELA = ('--rendering-method', 'mobile', '--rendering-driver', os.environ.get('GODOT_DRIVER', 'vulkan'))

_emite = lambda cor, forca: {'emission_enabled': 'true', 'emission': cor, 'emission_energy_multiplier': forca, 'roughness': .4}
materiais.MATERIAIS.update({
    **{k: (k, {}) for k in ('tabua_velha', 'madeira_velha', 'pedra', 'lajeado', 'reboco_velho', 'papel_parede', 'tijolo', 'papelao')},
    'chama': (None, _emite('Color(1, 0.62, 0.26, 1)', 3.2)), 'brasa': (None, _emite('Color(1, 0.30, 0.08, 1)', 2.2)),
    'cupula': (None, _emite('Color(1, 0.66, 0.34, 1)', .9) | {'cull_mode': 2, 'roughness': .9}),
    'luz': (None, _emite('Color(1, 0.78, 0.50, 1)', 2.4)),
    'metal': (None, {'metallic': .75, 'roughness': .46}),
    'tecido': ('tecido', {'cull_mode': 2}),
    'vidro_velho': (None, {'transparency': 1, 'cull_mode': 2, 'albedo_color': 'Color(0.70, 0.80, 0.92, 0.12)', 'roughness': .10, 'metallic_specular': .7}),
    'teia': (None, {'transparency': 1, 'cull_mode': 2, 'albedo_color': 'Color(0.80, 0.84, 0.90, 0.34)', 'roughness': .9}),
    'espelho_velho': (None, {'metallic': .35, 'roughness': .12, 'metallic_specular': .9}),
    'noturno': (None, {'shading_mode': 0}),
})
# feixe de luar: soma pouca luz, some nas bordas e no fim, e não entra na profundidade
RAIO = """[gd_resource type="ShaderMaterial" load_steps=2 format=3]

[sub_resource type="Shader" id="1"]
code = "shader_type spatial;
render_mode unshaded, blend_add, cull_disabled, depth_draw_never, shadows_disabled, fog_disabled;
uniform vec3 cor : source_color = vec3(0.55, 0.68, 0.95);
uniform float forca = 0.032;
void fragment() {
	float borda = smoothstep(0.0, 0.35, UV.x) * smoothstep(1.0, 0.65, UV.x);
	float queda = smoothstep(0.0, 0.10, UV.y) * pow(1.0 - UV.y, 1.4);
	float quina = pow(abs(dot(normalize(NORMAL), normalize(VIEW))), 0.7);
	ALBEDO = cor * borda * queda * quina * forca;
}
"

[resource]
render_priority = 1
shader = SubResource("1")
"""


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
    shutil.copy2(REPO / 'build/level4_medidas.json', OBRA / 'medidas.json')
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
        if tres.stem not in usados | {'raio'}:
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
    (pasta / 'materiais/raio.tres').write_text(RAIO, encoding='utf8', newline='\n')
    materiais.importacao_texturas(pasta / 'texturas')
    for a in glbs():
        luz = {'level4_casa': 2, 'level4_casca': 2, 'level4_exterior': 0}.get(a.stem, 3)
        materiais.importacao_glb(a, RAIZ, luz, .20 if a.stem == 'level4_casca' else .025, materiais_do_glb(a))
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
        cena = OBRA / FASE / 'level4_casarao.tscn'
        cena.write_text(cena.read_text(encoding='utf8').replace('bounces = 4\n', 'quality = 0\nbounces = 4\n', 1), encoding='utf8')
    cod, linhas, erros = godot(*JANELA, '--editor', t=3000, ASSA_CENA=CENA, ASSA_PRAZO='2900')
    print(*[x for x in linhas if x.startswith('ASSA')], *erros[:8], sep='\n  ')
    if not cod:
        devolve(f'{FASE}/*.tscn', f'{FASE}/*.lmbake', f'{FASE}/*.exr', f'{FASE}/*.exr.import')
    return cod


# nome: câmera (x, y, z), alvo (x, y, z), campo de visão
FOTOS = {
    'hall': (6.5, 1.75, 3.9, 1.2, .95, 1.6, 74), 'hall_escada': (2.2, 1.65, 2.7, 5.9, .30, 5.9, 72), 'hall_aparador': (3.9, 1.45, 3.1, 6.9, 1.20, 1.1, 60),
    'escada_baixada': (.75, 1.35, 4.35, 4.4, 1.55, 2.6, 74),
    'biblioteca': (7.4, 1.80, 1.0, 11.6, 1.05, 4.8, 74), 'biblioteca_lareira': (8.3, 1.50, 3.5, 13.9, 1.0, 2.0, 66), 'biblioteca_acesa': (13.4, 1.90, .8, 9.2, 1.10, 5.0, 74),
    'porao': (1.0, PY + 1.70, 5.6, 5.2, PY + .75, 1.2, 74), 'porao_escada': (6.9, PY + 1.60, 2.4, 2.0, PY + .85, 5.4, 74),
    'passagem_bloqueada': (4.5, PY + 1.40, 2.95, 7.1, PY + 1.05, .85, 66), 'porao_duto': (4.75, PY + 1.75, 1.75, 7.3, PY + 1.85, .35, 62),
    'porao_areia': (6.7, PY + 1.25, 3.5, 4.5, PY + .40, 5.6, 66),
    'adega': (8.6, PY + 1.75, 4.9, 12.4, PY + .75, 1.2, 76), 'adega_monta_cargas': (12.3, PY + 1.45, 2.1, 11.9, PY + .62, 5.6, 68),
    'sotao': (7.7, SY + 1.45, 4.6, 1.6, SY + .75, 2.4, 74), 'sotao_barricada': (5.2, SY + 1.30, 4.4, 8.6, SY + .75, 2.7, 70),
    'sotao_leste': (9.35, SY + 1.45, 4.7, 12.6, SY + .70, 1.7, 76), 'sotao_areia': (3.9, SY + 1.20, 3.3, 1.5, SY + .45, 5.0, 66),
    'sotao_viga': (5.0, SY + 1.30, 4.75, 7.2, SY + 1.95, 3.0, 62), 'sotao_aceso': (7.7, SY + 1.45, 4.6, 1.6, SY + .75, 2.4, 74),
    # os cantos mais sombreados, com a câmera do jogo atrás da Ziluzinha
    'canto_porao_no': (2.5, PY + 1.05, 3.9, .55, PY + .25, 5.45, 62), 'canto_porao_se': (5.2, PY + 1.05, 3.9, 6.6, PY + .25, 5.10, 62), 'canto_porao_escada': (3.5, PY + .55, 3.6, 3.05, PY + .22, 5.40, 62),
    'canto_adega_ne': (11.6, PY + 1.05, 3.3, 13.5, PY + .25, 4.75, 62), 'canto_adega_so': (9.9, PY + 1.05, 2.6, 8.45, PY + .25, 3.6, 62), 'canto_sotao_so': (2.40, SY + .95, 2.9, 2.55, SY + .25, .45, 62),
    'canto_sotao_se': (12.80, SY + 1.0, 2.75, 12.76, SY + .25, .50, 62), 'canto_sotao_ne': (11.0, SY + 1.00, 3.6, 11.75, SY + .25, 5.35, 62), 'canto_sotao_viga': (10.6, SY + 1.85, 4.2, 11.9, SY + 2.10, 3.0, 62),
    'canto_hall_no': (2.4, 1.05, 3.9, .55, .25, 5.45, 62), 'canto_bib_no': (7.75, 1.0, 2.6, 7.50, .25, 5.0, 62), 'canto_bib_ne': (13.5, 1.05, 3.1, 13.4, .25, 5.45, 62),
}
FOLHA = {'hall': 'Hall da escadaria, com a luz de início', 'hall_escada': 'Escada para o porão', 'porao': 'Porão só com luar, caldeira e lampião', 'porao_escada': 'Porão: escada de madeira e esteios',
         'passagem_bloqueada': 'Passagem bloqueada: o caixote da Belinha', 'porao_duto': 'Cano do teto e duto: só a Ziluzinha', 'porao_areia': 'Caixa de Areia Rosa sob a escada', 'adega': 'Adega: tonéis, vinhos e luar',
         'adega_monta_cargas': 'Monta-cargas e barril do contrapeso', 'biblioteca': 'Biblioteca apagada: luar e brasas', 'biblioteca_acesa': 'Biblioteca com o interruptor ligado', 'biblioteca_lareira': 'Lareira e lustre',
         'escada_baixada': 'Escada do sótão baixada', 'sotao': 'Sótão com luar', 'sotao_barricada': 'Barricada: baú pesado no vão, Zilu por cima', 'sotao_viga': 'Cordinha do sótão, ao alcance da viga',
         'sotao_areia': 'Caixa de Areia Rosa do sótão', 'sotao_leste': 'Lado leste do sótão', 'canto_porao_no': 'Legibilidade: Zilu no canto escuro do porão', 'canto_sotao_se': 'Legibilidade: Zilu no canto escuro do sótão'}


def fotos(*nomes, legenda=False, sufixo=''):
    espelha()
    d = dict(cena=CENA if 'sem_gatas' in nomes else INSPECAO,
             fotos=[[k + sufixo, *v, FOLHA.get(k, '') if legenda else ''] for k, v in FOTOS.items() if not [n for n in nomes if n != 'sem_gatas'] or k in nomes])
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


def legivel():
    """Fotografa cada canto escuro com e sem a Ziluzinha. A diferença dá a silhueta; o anel em volta dela é o fundo.

    Contraste de Weber = (fundo - gata) / fundo, em luminância linear. Abaixo de 0,35, ou com fundo mais escuro que 0,006, a gata some."""
    cantos = [k for k in FOTOS if k.startswith('canto_')]
    cod = fotos(*cantos) or fotos(*cantos, sufixo='_vazio')
    if cod:
        return cod
    from statistics import median

    from PIL import Image, ImageChops, ImageFilter
    lin = [(q / 255 / 12.92 if q <= 10 else ((q / 255 + .055) / 1.055) ** 2.4) for q in range(256)]
    ruins = []
    for k in cantos:
        a, b = (Image.open(OBRA / f'fotos/{k}{s}.png').convert('RGB').resize((640, 360), Image.BOX) for s in ('', '_vazio'))
        dif = ImageChops.difference(a, b).split()
        dif = ImageChops.lighter(ImageChops.lighter(dif[0], dif[1]), dif[2])
        m = dif.point(lambda q: 255 * (q > 5)).filter(ImageFilter.MedianFilter(5))
        largo, junto = m.filter(ImageFilter.MaxFilter(21)), m.filter(ImageFilter.MaxFilter(5))
        lum = [.2126 * lin[r] + .7152 * lin[g] + .0722 * lin[c] for r, g, c in a.get_flattened_data()]
        gata = [q for q, s in zip(lum, m.get_flattened_data()) if s]
        anel = [q for q, s, j in zip(lum, largo.get_flattened_data(), junto.get_flattened_data()) if s and not j]
        if len(gata) < 300:
            ruins.append(k)
            print(f'  LEGIVEL {k}: a gata não aparece na foto ({len(gata)} px)')
            continue
        dentro, fora = median(gata), median(anel)
        c = (fora - dentro) / max(fora, 1e-6)
        if c < .35 or fora < .006:
            ruins.append(k)
        print(f'  LEGIVEL {k}: gata {dentro:.4f}, fundo {fora:.4f}, contraste {c:.2f}{"  <-- some no fundo" if k in ruins else ""}')
    return bool(ruins)


def folha():
    cod = fotos(*FOLHA, legenda=True)
    if cod:
        return cod
    assert not len(FOLHA) % 2, 'a folha é em duas colunas'
    (OBRA / 'junta.py').write_text(JUNTA, encoding='utf8')
    out = AQUI / 'previa_level4.png'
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
        # e as gatas do celular, que são as malhas que o jogo usa lá
        cena = OBRA / FASE / 'level4_inspecao.tscn'
        s = cena.read_text(encoding='utf8')
        for g in ('ziluzinha', 'bilili'):
            for suf in ('.glb', '.glb.import'):
                shutil.copy2(JOGO / f'characters/{g}/{g}_mobile{suf}', OBRA / f'characters/{g}')
            s = s.replace(f'{g}/{g}.glb', f'{g}/{g}_mobile.glb')
        cena.write_text(s, encoding='utf8')
        godot('--headless', '--import', t=300)
    p.write_text(t, encoding='utf8')
    _cena_de_script('mede')
    cod, linhas, erros = godot(*JANELA, '--disable-vsync', 'res://mede.tscn', '--resolution', resolucao, t=120, MEDE_CENA=INSPECAO)
    (OBRA / FASE / 'level4_inspecao.tscn').unlink()  # a cópia volta com as gatas do PC no próximo passo
    print(alvo.upper(), *[x for x in linhas if x.startswith('MEDE')], *erros[:8], sep='\n  ')
    return cod


def video(segundos='28'):
    """O Godot grava em MJPEG e o Blender passa para H.264. Os 2 s de espera do início saem no corte."""
    espelha()
    fps, n = 30, int(float(segundos) * 30)
    p = OBRA / 'project.godot'
    p.write_text(p.read_text(encoding='utf8') + '\n[editor]\n\nmovie_writer/mjpeg_quality=0.97\n', encoding='utf8')
    avi, out = OBRA / 'fotos/passeio4.avi', AQUI / 'previa_level4.mp4'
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
    passos = dict(legivel=legivel, importa=importa, monta=monta, assa=assa, fotos=fotos, valida=valida, mede=mede, folha=folha, video=video)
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
