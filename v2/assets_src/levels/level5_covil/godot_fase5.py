"""Leva a Fase 5 do Blender ao Godot 4.8: materiais, importação, cena, lightmap, fotos, validação, medidas e vídeo.

Uso: python v2/assets_src/levels/level5_covil/godot_fase5.py <passos...>
  importa            grava .tres e .import e importa os assets, nos formatos de PC (BC7) e Android (ASTC)
  monta              gera level5_covil.tscn
  assa [rapido]      gera o lightmap (abre uma janela do editor por alguns minutos)
  fotos [nomes...]   fotografa os cômodos na cena de inspeção
  legivel            mede o contraste da Ziluzinha contra o fundo nos cantos mais escuros
  folha              junta as capturas legendadas em previa_level5.png
  valida             confere ids, tampos, spawns, navegação, espaço aéreo, investida da Dona Baratona e o percurso e os pulos das duas gatas
  mede [1920x1080] [android]   mede FPS, triângulos, chamadas de desenho e textura no passeio
  video [segundos]   grava o vídeo do passeio
Usa a mesma cópia de trabalho das outras fases (build/godot_v2) e devolve só os arquivos da Fase 5 a v2/game.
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

FASE = 'levels/level5_covil'
RAIZ = f'res://{FASE}'
# texturas emprestadas das fases anteriores, pelo caminho delas
COMUNS = {t: 'res://levels/level4_casarao/texturas' for t in ('madeira_velha', 'lajeado', 'papelao')} | {'tecido': 'res://levels/level1_casa_araxa/texturas'}
CENA = f'{RAIZ}/level5_covil.tscn'
INSPECAO = f'{RAIZ}/level5_inspecao.tscn'
# quem abre janela fixa o renderer do projeto. GODOT_DRIVER=d3d12 contorna a queda do Vulkan da Intel com a sessão bloqueada
JANELA = ('--rendering-method', 'mobile', '--rendering-driver', os.environ.get('GODOT_DRIVER', 'vulkan'))

_emite = lambda cor, forca: {'emission_enabled': 'true', 'emission': cor, 'emission_energy_multiplier': forca, 'roughness': .4}
_agua = lambda cor, rug: {'transparency': 1, 'cull_mode': 2, 'albedo_color': cor, 'roughness': rug, 'metallic_specular': .85}
materiais.MATERIAIS.update({
    **{k: (k, {}) for k in ('piso_covil', 'azulejo_velho', 'tijolo_umido', 'reboco_umido', 'ferro_velho', 'rotulos', 'madeira_velha', 'lajeado', 'papelao')},
    'fita': ('fita', {'cull_mode': 2}), 'tecido': ('tecido', {'cull_mode': 2}),
    'metal': (None, {'metallic': .55, 'roughness': .34}),
    'luz': (None, _emite('Color(1, 0.76, 0.46, 1)', 2.6)),
    'esgoto': (None, _agua('Color(0.17, 0.21, 0.11, 0.62)', .05)),
    'perfume': (None, _agua('Color(1, 0.72, 0.82, 0.38)', .05)),
    'agua_do_poco': (None, _emite('Color(0.10, 0.30, 0.20, 1)', .10) | {'albedo_color': 'Color(0.035, 0.06, 0.045, 1)', 'roughness': .06}),
    'ceu': (None, _emite('Color(0.74, 0.90, 1, 1)', 2.2)), 'luar_do_cano': (None, _emite('Color(0.50, 0.70, 0.86, 1)', .9)),
})
# feixe da claraboia: soma pouca luz, falha em listras como a grade, some nas bordas do cone e antes do chão
FEIXE = """[gd_resource type="ShaderMaterial" load_steps=2 format=3]

[sub_resource type="Shader" id="1"]
code = "shader_type spatial;
render_mode unshaded, blend_add, cull_disabled, depth_draw_never, shadows_disabled, fog_disabled;
uniform vec3 cor : source_color = vec3(0.72, 0.90, 1.0);
uniform float forca = 0.075;
void fragment() {
	float listra = 0.62 + 0.38 * sin(UV.x * 50.265) * sin(UV.x * 18.850 + 1.3);
	float queda = smoothstep(0.0, 0.05, UV.y) * pow(1.0 - UV.y, 1.5);
	float quina = pow(abs(dot(normalize(NORMAL), normalize(VIEW))), 1.6);
	float perto = smoothstep(0.4, 2.2, length(VERTEX));
	ALBEDO = cor * listra * queda * quina * perto * forca;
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
        if a.is_file() and '.godot' not in a.parts and a.relative_to(JOGO).parts[0] in ('levels', 'items', 'characters', 'enemies') and '_mobile' not in a.stem:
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
    shutil.copy2(REPO / 'build/level5_medidas.json', OBRA / 'medidas.json')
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
    for tres in pasta.glob('*.tres'):
        if tres.stem not in usados | {'feixe'}:
            tres.unlink()
            continue
        t = tres.read_text(encoding='utf8')
        for tex in COMUNS:
            for suf in ('cor', 'nor', 'orm'):
                t = t.replace(f'{RAIZ}/texturas/{tex}_{suf}.', f'{COMUNS[tex]}/{tex}_{suf}.')
        tres.write_text(t, encoding='utf8', newline='\n')


def importa():
    pasta = JOGO / FASE
    escreve_materiais()
    (pasta / 'materiais/feixe.tres').write_text(FEIXE, encoding='utf8', newline='\n')
    materiais.importacao_texturas(pasta / 'texturas')
    for a in glbs():
        luz = {'level5_casa': 2, 'level5_exterior': 0}.get(a.stem, 3)
        materiais.importacao_glb(a, RAIZ, luz, usados=materiais_do_glb(a))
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
        cena = OBRA / FASE / 'level5_covil.tscn'
        cena.write_text(cena.read_text(encoding='utf8').replace('bounces = 4\n', 'quality = 0\nbounces = 4\n', 1), encoding='utf8')
    cod, linhas, erros = godot(*JANELA, '--editor', t=3000, ASSA_CENA=CENA, ASSA_PRAZO='2900')
    print(*[x for x in linhas if x.startswith('ASSA')], *erros[:8], sep='\n  ')
    if not cod:
        devolve(f'{FASE}/*.tscn', f'{FASE}/*.lmbake', f'{FASE}/*.exr', f'{FASE}/*.exr.import')
    return cod


# nome: câmera (x, y, z), alvo (x, y, z), campo de visão. As cenas de cada uma estão em POSES, no inspecao.gd
FOTOS = {
    'geral': (5.65, 3.0, 8.9, 11.9, .75, 5.0, 76), 'geral_leste': (16.2, 3.9, 1.4, 9.6, .5, 7.6, 76), 'trono': (11.0, 1.15, 9.6, 11.0, 1.05, 4.0, 58),
    'baratona': (12.55, .78, 8.0, 10.95, .42, 5.9, 48), 'ralo': (11.0, 2.55, 8.9, 11.0, 0, 5.9, 56), 'entrada': (4.2, .85, 6.35, 11.0, 1.05, 5.7, 66),
    'plano_geral': (9.35, 2.35, 11.05, 11.05, 1.25, 4.6, 62), 'dupla': (8.25, .62, 6.75, 6.4, .26, 5.95, 48),
    'zilu_alto': (12.3, 2.75, 3.2, 14.8, 2.35, .35, 66), 'zilu_cano': (13.9, 3.35, 7.2, 16.7, 3.1, 4.9, 62), 'lustre': (11.6, 2.15, 10.9, 13.5, 2.45, 8.5, 64),
    'voo': (9.3, 3.55, 10.9, 12.7, 2.55, 7.6, 62), 'areia': (8.0, 1.05, 9.0, 5.9, .35, 10.9, 60), 'tunel': (4.35, 1.25, 7.1, 1.2, 1.05, 4.6, 74),
    'nicho': (3.9, 2.35, 5.9, 2.75, 2.25, 4.0, 60), 'interditada': (13.6, 1.35, 6.9, 17.0, 1.25, 5.9, 66), 'despensa_sul': (9.8, 1.35, 8.6, 9.9, .85, 11.8, 66),
    'bancada': (14.6, 1.55, 7.6, 16.9, .85, 9.8, 66), 'vitoria': (12.70, 2.05, 5.55, 11.10, 1.22, 1.9, 50), 'noroeste': (8.6, 1.5, 3.6, 5.6, 1.1, .6, 66),
    # os cantos mais sombreados, com a câmera do jogo atrás da Ziluzinha
    'canto_noroeste': (7.0, 1.05, 2.6, 5.75, .25, .95, 62), 'canto_nordeste': (14.9, 1.05, 2.9, 16.1, .25, 2.15, 62), 'canto_sudeste': (14.4, 1.0, 9.9, 15.6, .25, 11.55, 62), 'canto_sudoeste': (7.0, 1.0, 9.6, 6.6, .25, 11.6, 62),
    'canto_prateleira': (11.6, 2.75, 2.1, 13.4, 2.3, .45, 62), 'canto_alto': (13.3, 3.6, 2.2, 15.6, 3.3, .45, 62), 'canto_cano': (14.4, 3.55, 9.2, 16.7, 3.3, 10.9, 62), 'canto_tunel_oeste': (2.2, 1.0, 6.7, .6, .25, 7.6, 62),
    'canto_tunel_norte': (3.0, 1.05, 6.6, 1.0, .3, 5.2, 62), 'canto_nicho': (3.6, 2.7, 5.9, 2.6, 2.3, 4.1, 58), 'canto_trono': (9.6, 2.5, 3.4, 11.0, 2.05, 1.2, 58), 'canto_centro': (8.6, .95, 6.9, 10.0, .25, 5.6, 62),
}
FOLHA = {'geral': 'Visão geral da arena', 'geral_leste': 'Visão geral, do canto nordeste', 'trono': 'O ralo gigante, a Dona Baratona e o trono de latas', 'baratona': 'Close da Dona Baratona no Trono do Ralo',
         'plano_geral': 'Cutscene: plano geral', 'dupla': 'Cutscene: plano da dupla', 'entrada': 'Saída do túnel, com o portão erguido', 'ralo': 'Grade do ralo em relevo, tampinhas e moedas',
         'zilu_alto': 'Prateleiras altas: só a Ziluzinha', 'zilu_cano': 'Passarela no cano alto, a 3,10 m', 'lustre': 'Pilha de pratos e lustre de talheres', 'voo': 'Estágio 2: a Baratona no ar e a Zilu no lustre',
         'areia': 'Caixa de Areia Rosa, com a Belinha', 'interditada': 'Porta interditada, tábuas e fita', 'despensa_sul': 'Despensa do lado sul', 'bancada': 'Bancada, registros e cano alto',
         'tunel': 'Túnel do ralo: tigela e cano de 0,70 m', 'nicho': 'Nicho escondido, com o Petisco Dourado', 'canto_nordeste': 'Legibilidade: Zilu no canto nordeste', 'vitoria': 'Pose de vitória da dupla'}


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
    out = AQUI / 'previa_level5.png'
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
    return custo_maximo() or cod or bool(erros)


def custo_maximo():
    """Conta direto nos GLBs a cena inteira com as personagens do celular, sem LOD nem descarte: o pior caso possível de chamadas de desenho."""
    import json
    sup = tri = 0
    extras = [JOGO / 'items/caixa_areia.glb', JOGO / 'items/tigela.glb', *(JOGO / f'{g}_mobile.glb' for g in ('characters/ziluzinha/ziluzinha', 'characters/bilili/bilili', 'enemies/dona_baratona'))]
    for a in (*glbs(), *extras):
        b = a.read_bytes()
        j = json.loads(b[20:20 + int.from_bytes(b[12:16], 'little')])
        for n in j['nodes']:
            if 'mesh' in n and n['name'] != 'carapaca_rachada':
                for q in j['meshes'][n['mesh']]['primitives']:
                    sup += 1
                    tri += j['accessors'][q['indices']]['count'] // 3
    print(f'  CUSTO cena inteira no celular, sem LOD nem descarte: {tri} triângulos em {sup} superfícies (limite de 150 chamadas)')
    return sup > 150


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
        # e as personagens do celular, que são as malhas que o jogo usa lá
        cena = OBRA / FASE / 'level5_inspecao.tscn'
        s = cena.read_text(encoding='utf8')
        for g in ('characters/ziluzinha/ziluzinha', 'characters/bilili/bilili', 'enemies/dona_baratona'):
            for a in JOGO.glob(f'{g}_mobile.glb*'):
                shutil.copy2(a, OBRA / Path(g).parent)
            s = s.replace(f'{g}.glb', f'{g}_mobile.glb')
        cena.write_text(s, encoding='utf8')
        godot('--headless', '--import', t=300)
    p.write_text(t, encoding='utf8')
    _cena_de_script('mede')
    cod, linhas, erros = godot(*JANELA, '--disable-vsync', 'res://mede.tscn', '--resolution', resolucao, t=120, MEDE_CENA=INSPECAO)
    (OBRA / FASE / 'level5_inspecao.tscn').unlink()  # a cópia volta com as gatas do PC no próximo passo
    print(alvo.upper(), *[x for x in linhas if x.startswith('MEDE')], *erros[:8], sep='\n  ')
    return cod


def video(segundos='30'):
    """O Godot grava em MJPEG e o Blender passa para H.264. Os 2 s de espera do início saem no corte."""
    espelha()
    fps, n = 30, int(float(segundos) * 30)
    p = OBRA / 'project.godot'
    p.write_text(p.read_text(encoding='utf8') + '\n[editor]\n\nmovie_writer/mjpeg_quality=0.97\n', encoding='utf8')
    avi, out = OBRA / 'fotos/passeio5.avi', AQUI / 'previa_level5.mp4'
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
