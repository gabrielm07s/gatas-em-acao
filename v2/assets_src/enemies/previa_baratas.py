"""Folha com as cinco baratas e seus estados, a partir dos GLBs exportados.

Uso:
  blender --background --factory-startup --python previa_baratas.py -- folha <saida.png>
  blender --background --factory-startup --python previa_baratas.py -- quadros <pasta> <modelo:clip:segundo:azimute:elevação[:estado]> ...
estado: rachada (Cascuda), murcha (Tóxica).
"""
import sys
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'characters'))
sys.dont_write_bytecode = True
import previa  # noqa: E402

FOLHA = [('barata_comum', 'walk', .12, 40, 24, '', 'Comum'), ('barata_cascuda', 'walk', .12, 40, 22, '', 'Cascuda, blindada'),
         ('barata_entocada', 'idle', 0, 40, 26, '', 'Entocada'), ('barata_toxica', 'walk', .12, 40, 20, '', 'Tóxica, inflada'),
         ('barata_alada', 'fly', .025, 40, 24, '', 'Voadora, voando'), ('barata_cascuda', 'stunned', .1, 40, 30, 'rachada', 'Cascuda, casco quebrado'),
         ('barata_alada', 'idle', 0, 40, 26, '', 'Voadora, pousada'), ('barata_toxica', 'stunned', .1, 40, 22, 'murcha', 'Tóxica, murcha')]


def abre(nome, w, h, samples):
    s, cam = previa.scene(previa.REPO / f'v2/game/enemies/{nome}.glb', w, h, samples)
    for o in bpy.data.objects:
        if o.type == 'LIGHT':  # as luzes do palco das gatas, aproximadas do tamanho de uma barata
            o.location *= .5
            o.data.energy *= .3
            o.data.size *= .5
    return s, cam


def quadro(s, cam, nome, clip, t, az, el, estado, path, titulo=None):
    for o in bpy.data.objects:
        if o.name.startswith('casca_'):
            o.hide_render = o.name.startswith('casca_rachada') != (estado == 'rachada')
        if o.type == 'MESH' and o.data.shape_keys:
            o.data.shape_keys.key_blocks['inflada'].value = float(estado != 'murcha')
    previa.shoot(s, cam, clip, t, az, el, path, titulo, .66)  # a antena longa não manda no enquadramento


def main():
    modo, out, *rest = sys.argv[sys.argv.index('--') + 1:]
    out = Path(out).resolve()
    if modo == 'quadros':
        out.mkdir(parents=True, exist_ok=True)
        antes = None
        for i, x in enumerate(rest):
            nome, clip, t, az, el, *e = x.split(':')
            if nome != antes:
                s, cam = abre(nome, 560, 420, 10)
                antes = nome
            quadro(s, cam, nome, clip, float(t), float(az), float(el), e[0] if e else '', out / f'{i:03d}.png')
        return
    w, h = 800, 600
    sheet = np.ones((h * 2, w * 4, 4), np.float32)
    tmp = out.with_suffix('.tmp.png')
    for i, (nome, clip, t, az, el, estado, titulo) in enumerate(FOLHA):
        s, cam = abre(nome, w, h, 32)
        quadro(s, cam, nome, clip, t, az, el, estado, tmp, titulo)
        img = bpy.data.images.load(str(tmp))
        px = np.empty(w * h * 4, np.float32)
        img.pixels.foreach_get(px)
        y, x = (1 - i // 4) * h, (i % 4) * w
        sheet[y:y + h, x:x + w] = px.reshape(h, w, 4)
    tmp.unlink()
    im = bpy.data.images.new('folha', w * 4, h * 2)
    im.pixels.foreach_set(sheet.ravel())
    im.filepath_raw, im.file_format = str(out), 'PNG'
    im.save()


if __name__ == '__main__':
    try:
        main()
    except Exception:
        import traceback
        traceback.print_exc()
        sys.exit(1)
