"""Renderiza quadros reais dos clips a partir do GLB exportado.

Uso:
  blender --background --factory-startup --python previa.py -- <gata> folha | novos <saida.png>
novos: clips depois do piloto, com boca e pálpebras.
  blender --background --factory-startup --python previa.py -- <gata> quadros <pasta> <clip:segundo[:azimute[:altura]]> ...
"""
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

REPO = Path(__file__).resolve().parents[3]
# clip, segundo, azimute da câmera (0 = de frente, 90 = lado L), elevação, título
FOLHA = {
    'ziluzinha': [('idle', 1.19, 48, 10, 'idle  1,19 s'), ('run', .135, 78, 7, 'run  0,14 s (meio do passo)'),
                  ('special_attack', .354, 62, 24, 'special_attack  0,35 s (Coelhinho)'),
                  ('victory', 3.0, 42, 16, 'victory  3,00 s (pãozinho)')],
    'bilili': [('idle', .75, 48, 10, 'idle  0,75 s'), ('run', .135, 78, 7, 'run  0,14 s (meio do passo)'),
               ('special_attack', .583, 62, 16, 'special_attack  0,58 s (Barrigada Sísmica)'),
               ('victory', 3.0, 62, 24, 'victory  3,00 s (pança para cima)')],
}

# depois do piloto. O sexto campo aproxima a câmera do rosto
NOVOS = {
    'ziluzinha': [('meow', .3, 28, 0, 'meow  0,30 s', 1), ('dialogue_talk', .62, 24, 4, 'dialogue_talk  0,62 s', 1), ('basic_attack', .67, 50, 8, 'basic_attack  0,67 s (3º golpe)'),
                  ('walk', .3, 72, 7, 'walk  0,30 s'), ('crawl', .2, 65, 9, 'crawl  0,20 s (Passagem Estreita)'), ('pounce', .28, 68, 5, 'pounce  0,28 s (Bote Aéreo)'),
                  ('faint', .4, 48, 8, 'faint  0,40 s'), ('nap', 1, 48, 22, 'nap')],
    'bilili': [('meow', .25, 28, 0, 'meow  0,25 s', 1), ('dialogue_talk', .1, 24, 4, 'dialogue_talk  0,10 s', 1), ('basic_attack', .71, 50, 8, 'basic_attack  0,71 s (3º golpe)'),
               ('walk', .3, 72, 7, 'walk  0,30 s'), ('push', .2, 68, 7, 'push  0,20 s (Empurrão Pesado)'), ('swat', .2, 32, 8, 'swat  0,20 s (Tapa Arremessador)'),
               ('faint', 1.2, 55, 14, 'faint  1,20 s'), ('nap', 1, 50, 22, 'nap')],
}


def scene(glb, w, h, samples):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.fps = 60
    bpy.ops.import_scene.gltf(filepath=str(glb))
    s.render.engine = 'CYCLES'
    s.cycles.samples, s.cycles.use_denoising = samples, True
    s.render.resolution_x, s.render.resolution_y = w, h
    s.view_settings.view_transform = 'Standard'
    s.world = bpy.data.worlds.new('w')
    s.world.use_nodes = True
    s.world.node_tree.nodes['Background'].inputs[0].default_value = (.8, .77, .72, 1)
    s.world.node_tree.nodes['Background'].inputs[1].default_value = .45
    bpy.ops.mesh.primitive_plane_add(size=30)
    m = bpy.data.materials.new('chao')
    m.use_nodes = True
    m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.72, .66, .56, 1)
    m.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = .9
    bpy.context.object.data.materials.append(m)
    for loc, e, size in (((-1.6, -1.8, 2.4), 34, 1.2), ((2.2, -.9, 1.4), 24, 1.5), ((.4, 2.2, 1.8), 40, 1)):
        d = bpy.data.lights.new('l', 'AREA')
        d.energy, d.size = e, size
        o = bpy.data.objects.new('l', d)
        o.location = loc
        o.rotation_euler = (Vector((0, 0, .15)) - o.location).to_track_quat('-Z', 'Y').to_euler()
        s.collection.objects.link(o)
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    cam.data.lens = 70
    s.collection.objects.link(cam)
    s.camera = cam
    return s, cam


def titulo(s, cam, title, dist, alto=False):
    cu = bpy.data.curves.new('t', 'FONT')
    cu.body, cu.size, cu.align_x = title, .012, 'CENTER'
    o = bpy.data.objects.new('t', cu)
    m = bpy.data.materials.new('t')
    m.use_nodes = True
    m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.02, .02, .02, 1)
    cu.materials.append(m)
    o.parent = cam
    k = min(1, dist * .5 / .62)  # sempre entre a câmera e o modelo
    o.location = (0, (.094 if alto else -.103) * k, -.62 * k)
    o.scale = (k, k, k)
    s.collection.objects.link(o)


def shoot(s, cam, clip, t, az, el, path, title=None, aperto=1., rosto=0):
    arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
    for tr in arm.animation_data.nla_tracks:
        tr.mute = True
    act = bpy.data.actions[clip]
    arm.animation_data.action = act
    arm.animation_data.action_slot = act.slots[0]
    f = t * s.render.fps
    s.frame_set(int(f), subframe=f % 1)
    dg = bpy.context.evaluated_depsgraph_get()
    body = max((o for o in bpy.data.objects if o.type == 'MESH' and o.parent == arm), key=lambda o: len(o.data.vertices))
    me = body.evaluated_get(dg).to_mesh()
    P = np.array([body.matrix_world @ v.co for v in me.vertices])
    c = Vector((P.min(0) + P.max(0)) / 2)
    r = np.linalg.norm(P - np.array(c), axis=1).max()
    if rosto:
        c, r = arm.matrix_world @ ((arm.pose.bones['head'].head + arm.pose.bones['head'].tail) / 2) + Vector((0, 0, .015)), .105
    a, e = math.radians(az), math.radians(el)
    d = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
    fov = 2 * math.atan(18 / cam.data.lens) * min(1, s.render.resolution_y / s.render.resolution_x)
    cam.location = c + d * (r / math.sin(fov / 2) * .97 * aperto)
    cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
    for o in [o for o in bpy.data.objects if o.type == 'FONT']:
        bpy.data.objects.remove(o)
    if title:
        titulo(s, cam, title, (cam.location - c).length, bool(rosto))
    s.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    print(f'QUADRO {clip} {t:.3f}s chão {P[:, 2].min() * 1000:.1f} mm')


def main():
    who, mode, out, *rest = sys.argv[sys.argv.index('--') + 1:]
    out = Path(out).resolve()
    glb = REPO / f'v2/game/characters/{who}/{who}.glb'
    if mode == 'quadros':
        s, cam = scene(glb, 640, 480, 12)
        out.mkdir(parents=True, exist_ok=True)
        for i, spec in enumerate(rest):
            clip, t, *k = spec.split(':')
            az, el = (float(k[0]) if k else 80), (float(k[1]) if len(k) > 1 else 10)
            shoot(s, cam, clip, float(t), az, el, out / f'{i:03d}.png')
        return
    folha = NOVOS[who] if mode == 'novos' else FOLHA[who]
    col = 4 if len(folha) > 4 else 2
    w, h = (800, 600) if col == 4 else (1200, 900)
    s, cam = scene(glb, w, h, 32)
    sheet = np.ones((h * 2, w * col, 4), np.float32)
    tmp = out.with_suffix('.tmp.png')
    for i, (clip, t, az, el, title, *rosto) in enumerate(folha):
        shoot(s, cam, clip, t, az, el, tmp, title, rosto=bool(rosto))
        img = bpy.data.images.load(str(tmp))
        px = np.empty(w * h * 4, np.float32)
        img.pixels.foreach_get(px)
        y, x = (1 - i // col) * h, (i % col) * w
        sheet[y:y + h, x:x + w] = px.reshape(h, w, 4)
        bpy.data.images.remove(img)
    tmp.unlink()
    im = bpy.data.images.new('folha', w * col, h * 2)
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
