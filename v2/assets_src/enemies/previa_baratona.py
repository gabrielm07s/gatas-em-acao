"""Folha e quadros da Dona Baratona, a partir do GLB exportado.

Uso:
  blender --background --factory-startup --python previa_baratona.py -- folha <saida.png>
  blender --background --factory-startup --python previa_baratona.py -- quadros <pasta> <clip:segundo:azimute:elevação:estado[:rosto]> ...
estado: inteira, rachada, asas, inflada.
"""
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'characters'))
sys.dont_write_bytecode = True
import previa  # noqa: E402

FOLHA = [('idle', .1, 35, 10, 'inteira', '', 'Estágio 1: carapaça de tampinhas'), ('stunned', .4, 48, 22, 'rachada', '', 'Carapaça rachada'),
         ('fly', .05, 38, 12, 'asas', '', 'Estágio 2: asas de festa'), ('roar', .8, 25, 6, 'inflada', '', 'Estágio 3: inflada'),
         ('idle', .1, 22, 4, 'inteira', 'rosto', 'Pose de síndica'), ('roar', .8, 18, 0, 'inteira', 'rosto', 'Rugido'),
         ('stomp', .5, 55, 8, 'inteira', '', 'Pisão'), ('defeat', 2.6, 55, 28, 'asas', '', 'Derrota')]


def quadro(s, cam, clip, t, az, el, estado, rosto, path, titulo=None):
    arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
    for tr in arm.animation_data.nla_tracks:
        tr.mute = True
    act = bpy.data.actions[clip]
    arm.animation_data.action, arm.animation_data.action_slot = act, act.slots[0]
    for o in bpy.data.objects:
        if o.type == 'MESH' and o.parent == arm:
            o.hide_render = o.name.split('.')[0] in {'inteira': ('carapaca_rachada', 'asas'), 'rachada': ('carapaca_inteira', 'asas')}.get(estado, ('carapaca_inteira', 'carapaca_rachada'))
            if o.data.shape_keys:
                o.data.shape_keys.key_blocks['inflada'].value = float(estado == 'inflada')
    f = t * s.render.fps
    s.frame_set(int(f), subframe=f % 1)
    bpy.context.view_layer.update()
    osso = lambda n: arm.matrix_world @ arm.pose.bones[n].head
    c = osso('head') + Vector((0, 0, .06)) if rosto else (osso('body') * 1.6 + osso('head') * .4) / 2 + Vector((0, 0, .02))
    a, e = math.radians(az), math.radians(el)
    d = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
    cam.location = c + d * (1.15 if rosto else 3.3)
    cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
    for o in [o for o in bpy.data.objects if o.type == 'FONT']:
        bpy.data.objects.remove(o)
    if titulo:
        previa.titulo(s, cam, titulo, (cam.location - c).length)
    s.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)


def main():
    modo, out, *rest = sys.argv[sys.argv.index('--') + 1:]
    out = Path(out).resolve()
    glb = previa.REPO / 'v2/game/enemies/dona_baratona.glb'
    if modo == 'quadros':
        out.mkdir(parents=True, exist_ok=True)
        s, cam = previa.scene(glb, 560, 420, 10)
        for i, x in enumerate(rest):
            clip, t, az, el, estado, *r = x.split(':')
            quadro(s, cam, clip, float(t), float(az), float(el), estado, bool(r), out / f'{i:03d}.png')
        return
    w, h = 800, 600
    s, cam = previa.scene(glb, w, h, 32)
    sheet = np.ones((h * 2, w * 4, 4), np.float32)
    tmp = out.with_suffix('.tmp.png')
    for i, (*spec, titulo) in enumerate(FOLHA):
        quadro(s, cam, *spec, tmp, titulo)
        img = bpy.data.images.load(str(tmp))
        px = np.empty(w * h * 4, np.float32)
        img.pixels.foreach_get(px)
        y, x = (1 - i // 4) * h, (i % 4) * w
        sheet[y:y + h, x:x + w] = px.reshape(h, w, 4)
        bpy.data.images.remove(img)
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
