"""Fase 4: lençóis jogados sobre os móveis, com a simulação de tecido do próprio Blender.

lencol() solta um pano sobre caixas e almofadas que fazem o papel do móvel e devolve a malha no formato do kit.
O resultado fica em build/lencois/, com o nome tirado dos parâmetros: só refaz o que mudou.
"""
import hashlib
import json

import bpy
import numpy as np

from kit import malha
from texturas import REPO

QUADROS = 70
PASTA = REPO / 'build/lencois'


def _apoio(forma):
    """Caixa (x, y, z, w, h, d) de quinas moles, com base em y, ou elipsoide (x, y, z, rx, ry, rz) se vier com 'e' na frente."""
    if forma[0] == 'e':
        _, x, y, z, rx, ry, rz = forma
        bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=12, location=(x, -z, y))
        ob = bpy.context.object
        ob.scale = (rx, rz, ry)
    else:
        x, y, z, w, h, d = forma
        bpy.ops.mesh.primitive_cube_add(size=1, location=(x, -z, y + h / 2))
        ob = bpy.context.object
        ob.scale = (w, d, h)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if forma[0] != 'e':
        m = ob.modifiers.new('quina', 'BEVEL')
        m.width, m.segments = min(.03, w / 4, h / 4, d / 4), 3
    ob.modifiers.new('bate', 'COLLISION')
    ob.collision.thickness_outer, ob.collision.cloth_friction = .012, 12
    return ob


def lencol(formas, w, d, centro=(0, 0), nx=46, nz=40, giro=0.0, seed=0, alto=None):
    """formas: apoios nos eixos do jogo. w x d: tamanho do pano. Devolve (v, f, uv, n) do kit, com o chão em y = 0."""
    chave = hashlib.md5(json.dumps([formas, w, d, centro, nx, nz, giro, seed, alto, QUADROS]).encode()).hexdigest()[:12]
    arq = PASTA / f'{chave}.npy'
    if not arq.exists():
        PASTA.mkdir(parents=True, exist_ok=True)
        cena = bpy.data.scenes.new('pano')
        antes, bpy.context.window.scene = bpy.context.window.scene, cena
        topo = alto or max(q[2] + q[5] if q[0] == 'e' else q[1] + q[4] for q in formas)
        apoios = [_apoio(q) for q in formas] + [_apoio((centro[0], -.5, centro[1], w * 3, .5, d * 3))]
        sorte = np.random.default_rng(seed)
        u, v = np.meshgrid(np.linspace(-.5, .5, nx), np.linspace(-.5, .5, nz))
        c, s = np.cos(giro), np.sin(giro)
        px, pz = u * w, v * d
        P = np.stack([centro[0] + px * c - pz * s, -(centro[1] + px * s + pz * c), np.full_like(u, topo + .05) + sorte.normal(0, .002, u.shape)], -1)
        i = np.arange(nx * nz).reshape(nz, nx)
        me = bpy.data.meshes.new('pano')
        me.from_pydata(P.reshape(-1, 3).tolist(), [], np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4).tolist())
        ob = bpy.data.objects.new('pano', me)
        cena.collection.objects.link(ob)
        m = ob.modifiers.new('pano', 'CLOTH')
        q = m.settings
        q.quality, q.mass = 7, .25
        q.tension_stiffness = q.compression_stiffness = 14
        q.shear_stiffness, q.bending_stiffness, q.air_damping = 5, .35, 2.0
        m.collision_settings.collision_quality, m.collision_settings.distance_min = 3, .012
        m.collision_settings.use_self_collision, m.collision_settings.self_distance_min = True, .010
        m.point_cache.frame_start, m.point_cache.frame_end = 1, QUADROS
        for k in range(1, QUADROS + 1):
            cena.frame_set(k)
        av = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
        co = np.empty(nx * nz * 3, np.float32)
        av.data.vertices.foreach_get('co', co)
        co = co.reshape(nz, nx, 3)
        assert np.isfinite(co).all() and np.abs(co).max() < 20, 'o pano explodiu'
        np.save(arq, np.stack([co[..., 0], np.maximum(co[..., 2], .004), -co[..., 1]], -1))
        for o in [*apoios, ob]:
            bpy.data.objects.remove(o)
        bpy.context.window.scene = antes
        bpy.data.scenes.remove(cena)
        print('pano', chave, flush=True)
    P = np.load(arq).astype(float)
    for _ in range(4):  # alisa o serrilhado que a autocolisão deixa na bainha
        for e in (0, 1):
            Q = np.swapaxes(P, 0, e)
            Q[1:-1] += .5 * ((Q[:-2] + Q[2:]) / 2 - Q[1:-1])
    P[..., 1] = np.maximum(P[..., 1], .004)
    nz, nx = P.shape[:2]
    u, v = np.meshgrid(np.linspace(0, w, nx), np.linspace(0, d, nz))
    # a grade corre em +X e +Z: vista de cima a face olha para baixo, por isso o vira
    return malha(P, np.stack([u, v], -1), ang=80, vira=True)
