"""Materiais do Godot (.tres) e opções de importação (.import) dos cenários. Texto puro, sem abrir o motor.

O nome do material no Blender é o nome do .tres. Os neutros são tingidos pela cor de vértice da malha.
"""
import re
from pathlib import Path

# textura (ou None) e as propriedades que fogem do padrão
MATERIAIS = {
    'piso_ceramica': ('piso_ceramica', {}), 'assoalho': ('assoalho', {}), 'madeira': ('madeira', {}), 'reboco': ('reboco', {}),
    'azulejo': ('azulejo', {}), 'ladrilho': ('ladrilho', {}), 'degrau': ('degrau', {}), 'granito': ('granito', {}),
    'tecido': ('tecido', {'cull_mode': 2}), 'couro': ('couro', {}), 'colcha': ('colcha', {'cull_mode': 2}), 'trico': ('trico', {'cull_mode': 2}),
    'tapete': ('tapete', {'cull_mode': 2}), 'quadros': ('quadros', {}),
    'folha': ('folha', {'cull_mode': 2, 'backlight_enabled': 'true', 'backlight': 'Color(0.16, 0.22, 0.07, 1)'}),
    'cortina': ('tecido', {'cull_mode': 2, 'backlight_enabled': 'true', 'backlight': 'Color(0.40, 0.36, 0.30, 1)'}),
    'laca': (None, {'roughness': .28}), 'fosco': (None, {'roughness': .85}),
    'metal': (None, {'metallic': 1.0, 'roughness': .28}),
    'espelho': (None, {'metallic': 1.0, 'roughness': 0.0, 'metallic_specular': 1.0}),
    'tela': (None, {'roughness': .06, 'metallic_specular': .7}),
    'vidro': (None, {'transparency': 1, 'cull_mode': 2, 'albedo_color': 'Color(0.86, 0.95, 0.97, 0.10)', 'roughness': .04, 'metallic_specular': .8}),
    'vidro_box': (None, {'transparency': 1, 'cull_mode': 2, 'albedo_color': 'Color(0.72, 0.90, 0.88, 0.20)', 'roughness': .05, 'metallic_specular': .9}),
    'vidro_copo': (None, {'transparency': 1, 'cull_mode': 2, 'albedo_color': 'Color(1, 1, 1, 0.42)', 'roughness': .05, 'metallic_specular': .9}),
    'luz': (None, {'emission_enabled': 'true', 'emission': 'Color(1, 0.80, 0.55, 1)', 'emission_energy_multiplier': 1.5, 'roughness': .4}),
}


def materiais(pasta, raiz):
    """pasta: .../materiais. raiz: caminho res:// da fase."""
    pasta.mkdir(parents=True, exist_ok=True)
    for nome, (tex, extra) in MATERIAIS.items():
        ext, pro = [], []
        if tex:
            for i, (suf, prop) in enumerate((('cor', 'albedo_texture'), ('nor', 'normal_texture'), ('orm', 'orm_texture')), 1):
                ext.append(f'[ext_resource type="Texture2D" path="{raiz}/texturas/{tex}_{suf}.webp" id="{i}"]')
                pro.append(f'{prop} = ExtResource("{i}")')
            pro.append('normal_enabled = true')
        if 'albedo_color' not in extra:
            pro.append('vertex_color_use_as_albedo = true')
        elif nome == 'vidro_copo':
            pro.append('vertex_color_use_as_albedo = true')
        pro += [f'{k} = {v}' for k, v in extra.items()] + ['texture_filter = 5']
        tipo = 'ORMMaterial3D' if tex else 'StandardMaterial3D'
        (pasta / f'{nome}.tres').write_text(f'[gd_resource type="{tipo}" load_steps={len(ext) + 1} format=3]\n\n' + '\n'.join(ext) + ('\n\n' if ext else '')
                                            + f'[resource]\nresource_name = "{nome}"\n' + '\n'.join(pro) + '\n', encoding='utf8', newline='\n')


def _grava(arq, tipo, params):
    """Cria o .import ou troca só estas opções, preservando o uid e o que o Godot já escreveu."""
    alvo = Path(f'{arq}.import')
    if not alvo.exists():
        alvo.write_text(f'[remap]\n\nimporter="{tipo}"\n\n[deps]\n\n[params]\n\n' + ''.join(f'{k}={v}\n' for k, v in params.items()), encoding='utf8', newline='\n')
        return
    t = alvo.read_text(encoding='utf8')
    for k, v in params.items():
        if k == '_subresources':
            t = re.sub(r'(?ms)^_subresources=.*?(?=^\S+=|\Z)', '', t)
            t = t.rstrip('\n') + f'\n{k}={v}\n'
        elif re.search(rf'(?m)^{re.escape(k)}=', t):
            t = re.sub(rf'(?m)^{re.escape(k)}=.*$', lambda _: f'{k}={v}', t)
        else:
            t = t.rstrip('\n') + f'\n{k}={v}\n'
    if t != alvo.read_text(encoding='utf8'):
        alvo.write_text(t, encoding='utf8', newline='\n')


def importacao_texturas(pasta):
    for a in pasta.glob('*.webp'):
        _grava(a, 'texture', {'compress/mode': 2, 'compress/high_quality': 'true', 'compress/normal_map': 1 if a.stem.endswith('_nor') else 2,
                              'mipmaps/generate': 'true', 'detect_3d/compress_to': 0})


def importacao_glb(arq, raiz, luz, texel=.025, usados=()):
    """luz: 2 = estático com lightmap, 3 = dinâmico, iluminado pelas sondas."""
    mats = ', '.join(f'"{m}": {{"use_external/enabled": true, "use_external/path": "{raiz}/materiais/{m}.tres"}}' for m in usados)
    _grava(arq, 'scene', {'meshes/light_baking': luz, 'meshes/lightmap_texel_size': texel, 'animation/import': 'false',
                          '_subresources': '{"materials": {' + mats + '}}'})
