"""Ziluzinha v2: malha aprovada da web + esqueleto + pesos + clips -> GLB para o Godot.

Uso, na raiz do repositório:
  blender --background --factory-startup --python v2/assets_src/characters/ziluzinha/rig_ziluzinha.py

Só lê public/assets/models/ziluzinha.glb. Grava em v2/game/characters/ziluzinha/.
Eixos no Blender: Z para cima, frente em -Y, L = +X. No GLB: Y para cima, frente em +Z.
"""
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

REPO = Path(__file__).resolve().parents[4]
SRC = REPO / 'public/assets/models/ziluzinha.glb'
OUT = REPO / 'v2/game/characters/ziluzinha'
BUILD = Path(__file__).resolve().parent / 'build'
SPEC = json.loads((REPO / 'specs/data/characters.json').read_text(encoding='utf8'))
CLIPS = SPEC['animation_clips']
COELHINHO = SPEC['abilities']['coelhinho']
FPS = 60  # com 30, durações do JSON como 0,45 s e 0,15 s caem no meio de um quadro
TRIS = {'ziluzinha': 45000, 'ziluzinha_mobile': 27000}

# ---------------------------------------------------------------- esqueleto
V = lambda *a: np.array(a, float)
SIDES = (('l', 1.0), ('r', -1.0))
TAIL_N = 8
TAIL_LINE = [V(0, .158, .224), V(0, .2, .225), V(-.004, .237, .232), V(-.01, .275, .249), V(-.016, .305, .278),
             V(-.024, .325, .316), V(-.028, .333, .355), V(-.027, .322, .4), V(-.018, .298, .44)]


def resample(line, n):
    d = np.r_[0, np.cumsum([np.linalg.norm(b - a) for a, b in zip(line, line[1:])])]
    at = np.linspace(0, d[-1], n + 1)
    return np.stack([np.interp(at, d, [p[k] for p in line]) for k in range(3)], 1)


BONES = {  # nome: (pai, cabeça, cauda)
    'root': (None, V(0, 0, 0), V(0, 0, .06)),
    'pelvis': ('root', V(0, .118, .212), V(0, .068, .216)),
    'spine_01': ('pelvis', V(0, .068, .216), V(0, .016, .214)),
    'spine_02': ('spine_01', V(0, .016, .214), V(0, -.04, .216)),
    'chest': ('spine_02', V(0, -.04, .216), V(0, -.104, .246)),
    'neck': ('chest', V(0, -.104, .246), V(0, -.142, .28)),
    'head': ('neck', V(0, -.142, .28), V(0, -.205, .305)),
}
for s, k in SIDES:
    BONES |= {
        f'ear_{s}': ('head', V(k * .022, -.16, .326), V(k * .038, -.158, .384)),
        f'scapula_{s}': ('chest', V(k * .028, -.072, .236), V(k * .035, -.104, .176)),
        f'upper_{s}': (f'scapula_{s}', V(k * .035, -.104, .176), V(k * .036, -.058, .118)),
        f'lower_{s}': (f'upper_{s}', V(k * .036, -.058, .118), V(k * .034, -.084, .034)),
        f'paw_f_{s}': (f'lower_{s}', V(k * .034, -.084, .034), V(k * .034, -.128, .01)),
        f'thigh_{s}': ('pelvis', V(k * .032, .116, .195), V(k * .044, .064, .108)),
        f'shin_{s}': (f'thigh_{s}', V(k * .044, .064, .108), V(k * .041, .138, .062)),
        f'hock_{s}': (f'shin_{s}', V(k * .041, .138, .062), V(k * .041, .12, .017)),
        f'paw_b_{s}': (f'hock_{s}', V(k * .041, .12, .017), V(k * .041, .074, .01)),
    }
_t = resample(TAIL_LINE, TAIL_N)
TAIL = [f'tail_{i + 1:02d}' for i in range(TAIL_N)]
for i, n in enumerate(TAIL):
    BONES[n] = (TAIL[i - 1] if i else 'pelvis', _t[i], _t[i + 1])
NAMES = list(BONES)
IDX = {n: i for i, n in enumerate(NAMES)}
HEAD = {n: b[1] for n, b in BONES.items()}
unit = lambda v: v / (np.linalg.norm(v) + 1e-12)
TAIL_REST = np.stack([unit(BONES[n][2] - BONES[n][1]) for n in TAIL])


# ---------------------------------------------------------------- malha
def load_parts():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(SRC))
    parts = [o for o in bpy.data.objects if o.type == 'MESH']
    world = [o.matrix_world.copy() for o in parts]  # antes de soltar: uma parte é filha da outra
    for o, m in zip(parts, world):
        o.parent = None
        o.data.transform(m)
        o.matrix_world = Matrix()
        select([o])
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.mesh.remove_doubles(threshold=1e-6)  # as ilhas do GLB são só costuras de UV
        bpy.ops.object.mode_set(mode='OBJECT')
    for o in [o for o in bpy.data.objects if o.type == 'EMPTY']:
        bpy.data.objects.remove(o)
    return parts


def select(objs):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]


def join(objs, name):
    select(objs)
    bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active
    o.name = o.data.name = name
    return o


def coords(me):
    a = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get('co', a)
    return a.reshape(-1, 3).astype(float)


def split_fur(parts):
    """Separa pelo de olhos, focinho, bigodes e almofadas."""
    fur, detail = [], []
    for o in parts:
        select([o])
        if len(o.data.materials) > 1:
            before = set(bpy.data.objects)
            bpy.ops.object.mode_set(mode='EDIT')
            bpy.ops.mesh.separate(type='MATERIAL')
            bpy.ops.object.mode_set(mode='OBJECT')
            group = [o, *(set(bpy.data.objects) - before)]
        else:
            group = [o]
        for g in group:
            mat = g.data.materials[g.data.polygons[0].material_index].name
            (fur if mat == 'pelo' else detail).append(g)
    return join(fur, 'pelo'), join(detail, 'detalhes')


def make_proxy(fur):
    """Superfície única e fechada, usada só para calcular pesos e achar o que está enterrado."""
    p = fur.copy()
    p.data = fur.data.copy()
    p.name = 'guia'
    bpy.context.collection.objects.link(p)
    select([p])
    m = p.modifiers.new('r', 'REMESH')
    m.mode, m.voxel_size = 'VOXEL', .0032
    bpy.ops.object.modifier_apply(modifier='r')
    m = p.modifiers.new('d', 'DECIMATE')
    m.ratio = .5
    bpy.ops.object.modifier_apply(modifier='d')
    return p


def drop_buried(fur, bvh, depth=.008):
    """Remove pelo enterrado sob outra parte. A faixa rasa fica para as emendas."""
    me = fur.data
    P = coords(me)
    deep = np.zeros(len(P), bool)
    for i, c in enumerate(P):
        hit, n, _, d = bvh.find_nearest(Vector(c))
        deep[i] = d > depth and (Vector(c) - hit).dot(n) < 0
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(me)
    kill = [f for f in bm.faces if all(deep[v.index] for v in f.verts)]
    n = len(kill)
    bmesh.ops.delete(bm, geom=kill, context='FACES')
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    bm.to_mesh(me)
    bm.free()
    return n


def tri_count(o):
    return sum(len(p.vertices) - 2 for p in o.data.polygons)


def decimate(o, target):
    r = target / tri_count(o)
    if r < 1:
        select([o])
        m = o.modifiers.new('d', 'DECIMATE')
        m.ratio = r
        m.use_collapse_triangulate = True
        bpy.ops.object.modifier_apply(modifier='d')


# ---------------------------------------------------------------- armature e pesos
def make_armature():
    arm = bpy.data.objects.new('Armature', bpy.data.armatures.new('ziluzinha_rig'))
    bpy.context.collection.objects.link(arm)
    select([arm])
    bpy.ops.object.mode_set(mode='EDIT')
    for n, (parent, h, t) in BONES.items():
        b = arm.data.edit_bones.new(n)
        b.head, b.tail = h, t
        b.align_roll(Vector((1, 0, 0)))
        if parent:
            b.parent = arm.data.edit_bones[parent]
        b.use_deform = n != 'root'
    bpy.ops.object.mode_set(mode='OBJECT')
    for pb in arm.pose.bones:
        pb.rotation_mode = 'QUATERNION'
    return arm


def heat_weights(proxy, arm):
    bpy.ops.object.select_all(action='DESELECT')
    proxy.select_set(True)
    arm.select_set(True)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.parent_set(type='ARMATURE_AUTO')
    W = np.zeros((len(proxy.data.vertices), len(NAMES)))
    gi = {g.index: IDX[g.name] for g in proxy.vertex_groups}
    for v in proxy.data.vertices:
        for g in v.groups:
            W[v.index, gi[g.group]] = g.weight
    empty = W.sum(1) < .5
    assert empty.mean() < .02, f'peso automático falhou em {empty.mean():.1%} da guia'
    E = np.array([e.vertices[:] for e in proxy.data.edges])
    P = coords(proxy.data)
    deg = np.bincount(E.ravel(), minlength=len(W))[:, None]
    # A frente do peito é do osso chest: com peso de braço, ela sobe junto no salto e vinca a garganta.
    g = np.clip((-.112 - P[:, 1]) / .025, 0, 1) * np.clip((P[:, 2] - .125) / .02, 0, 1)
    g = np.maximum(g, np.clip((.03 - abs(P[:, 0])) / .015, 0, 1) * (P[:, 1] < 0) * (P[:, 2] > .11))
    for s, _ in SIDES:
        for n in (f'scapula_{s}', f'upper_{s}'):
            W[:, IDX['chest']] += W[:, IDX[n]] * g
            W[:, IDX[n]] *= 1 - g
    # A barriga é da coluna: antebraço não sobe no tronco e braço e coxa não se encontram no meio.
    b = np.clip((.045 - abs(P[:, 1] - .012)) / .02, 0, 1)
    for s, _ in SIDES:
        up = np.clip((P[:, 2] - .125) / .015, 0, 1)
        W[:, IDX[f'upper_{s}']] += W[:, IDX[f'lower_{s}']] * up
        W[:, IDX[f'lower_{s}']] *= 1 - up
        for n, to in ((f'scapula_{s}', 'spine_02'), (f'upper_{s}', 'spine_02'), (f'thigh_{s}', 'spine_01'), (f'shin_{s}', 'spine_01')):
            k = b * (P[:, 2] > .115)
            W[:, IDX[to]] += W[:, IDX[n]] * k
            W[:, IDX[n]] *= 1 - k
    # Mais suavização no tronco e na cauda, menos nas pernas finas e nada no crânio.
    f = np.clip((-.15 - P[:, 1]) / .025, 0, 1) * np.clip((P[:, 2] - .256) / .02, 0, 1)
    k = (np.clip((P[:, 2] - .06) / .06, .15, 1) * (1 - f) * .6)[:, None]
    for _ in range(45):
        S = np.zeros_like(W)
        np.add.at(S, E[:, 0], W[E[:, 1]])
        np.add.at(S, E[:, 1], W[E[:, 0]])
        W = W * (1 - k) + S / np.maximum(deg, 1) * k
    # Crânio rígido do queixo para cima: a cara não derrete e a garganta continua macia.
    ears = W[:, IDX['ear_l']] + W[:, IDX['ear_r']]
    f = (f * (1 - np.clip(ears * 1.5, 0, 1)))[:, None]
    rigid = np.zeros_like(W)
    rigid[:, IDX['head']] = 1
    W = W * (1 - f) + rigid * f
    return W / W.sum(1, keepdims=True), P


def transfer(P, bvh, tris, GW, GP):
    """Peso = função só da posição. Partes sobrepostas recebem o mesmo peso e não abrem vão."""
    out = np.zeros((len(P), GW.shape[1]))
    for i, c in enumerate(P):
        hit, _, f, _ = bvh.find_nearest(Vector(c))
        a, b, d = tris[f]
        A, B, C = GP[a], GP[b], GP[d]
        n = np.cross(B - A, C - A)
        nn = n @ n + 1e-20
        h = np.array(hit)
        u, v = np.cross(C - B, h - B) @ n / nn, np.cross(A - C, h - C) @ n / nn
        out[i] = GW[a] * u + GW[b] * v + GW[d] * (1 - u - v)
    return limit4(out)


def limit4(W):
    W = np.clip(W, 0, None)
    # Subtrair o 5º maior mantém os pesos contínuos. Só cortar troca de osso entre vizinhos e rasga.
    W = np.clip(W - np.maximum(np.sort(W, 1)[:, -5][:, None], .003), 0, None)
    return W / W.sum(1, keepdims=True)


def write_weights(o, W):
    o.vertex_groups.clear()
    for j, n in enumerate(NAMES):
        idx = np.nonzero(W[:, j])[0]
        if n == 'root':
            continue
        g = o.vertex_groups.new(name=n)
        for i in idx:
            g.add([int(i)], float(W[i, j]), 'REPLACE')


def read_weights(o):
    W = np.zeros((len(o.data.vertices), len(NAMES)))
    gi = {g.index: IDX[g.name] for g in o.vertex_groups}
    for v in o.data.vertices:
        for g in v.groups:
            W[v.index, gi[g.group]] = g.weight
    return W


# ---------------------------------------------------------------- pose
def rot(pitch=0., yaw=0., roll=0.):
    """pitch + abaixa o focinho, yaw + vira para L, roll + gira no eixo do corpo."""
    cx, sx, cz, sz, cy, sy = (f(a) for a in (pitch, yaw, roll) for f in (math.cos, math.sin))
    X = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
    Z = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    Y = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    return Z @ X @ Y


def between(a, b):
    a, b = unit(a), unit(b)
    v, c = np.cross(a, b), a @ b
    if c < -.9999:
        return rot(yaw=math.pi)
    K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + K + K @ K / (1 + c)


TORSO = ('pelvis', 'spine_01', 'spine_02', 'chest', 'neck', 'head', 'ear_l', 'ear_r')


def rest():
    p = {'off': V(0, 0, 0), 'g_rot': V(0, 0, 0), 'g_off': V(0, 0, 0), 'ground': V(0), 'hold': V(0), 'seat': V(0), 'tail': TAIL_REST.copy()}
    p |= {n: V(0, 0, 0) for n in TORSO}
    for s, k in SIDES:
        # pos: punho ou base dos dedos. ang: (pata, tarso ou escápula, abertura, guinada)
        p[f'f_{s}'], p[f'f_{s}_ang'] = HEAD[f'paw_f_{s}'].copy(), V(0, 0, 0, 0)
        p[f'b_{s}'], p[f'b_{s}_ang'] = HEAD[f'paw_b_{s}'].copy(), V(0, 0, 0, 0)
    return p


def pose(base=None, **kw):
    """Cópia de base com campos trocados. f, b, f_ang e b_ang valem para os dois lados."""
    p = {k: v.copy() for k, v in (base or rest()).items()}
    for k, v in kw.items():
        v = np.atleast_1d(np.array(v, float))
        if k in ('f', 'b', 'f_ang', 'b_ang'):
            for s, sx in SIDES:
                name = f'{k[0]}_{s}{k[1:]}'
                p[name] = V(sx * v[0], *v[1:]) if len(v) == 3 else v.copy()
        elif k == 'tail':
            p[k] = np.stack([unit(x) for x in np.array(v).reshape(-1, 3)])
        else:
            assert k in p, k
            p[k] = v
    return p


def ik(s, t, a, b, hint):
    d = t - s
    c = min(max(np.linalg.norm(d), abs(a - b) + 1e-4), (a + b) * .9985)
    u = unit(d)
    v = unit(hint - (hint @ u) * u)
    ca = (a * a + c * c - b * b) / (2 * a * c)
    mid = s + u * ca * a + v * math.sqrt(max(0, 1 - ca * ca)) * a
    return mid, s + u * c, np.cross(u, v)


def frame(d, n):
    d = unit(d)
    n = unit(n - (n @ d) * d)
    return np.stack([d, n, np.cross(d, n)], 1)


def limb(D, H, up, low, end, target, hint):
    s0, m0, e0 = HEAD[up], HEAD[low], HEAD[end]
    u0 = unit(e0 - s0)
    n0 = np.cross(u0, unit((m0 - s0) - ((m0 - s0) @ u0) * u0))
    mid, tip, n1 = ik(H[up], target, np.linalg.norm(m0 - s0), np.linalg.norm(e0 - m0), hint)
    D[up] = frame(mid - H[up], n1) @ frame(m0 - s0, n0).T
    H[low] = mid
    D[low] = frame(tip - mid, n1) @ frame(e0 - m0, n0).T
    H[end] = tip


def solve(p):
    """Devolve rotação D e posição da junta H de cada osso: x' = D (x - HEAD) + H."""
    D, H = {'root': np.eye(3)}, {'root': V(0, 0, 0)}
    D['pelvis'], H['pelvis'] = rot(*p['pelvis']), HEAD['pelvis'] + p['off']

    def fk(n, R=None):
        q = BONES[n][0]
        H[n] = D[q] @ (HEAD[n] - HEAD[q]) + H[q]
        D[n] = D[q] @ (np.eye(3) if R is None else R)

    hold = p['hold'][0]

    def held(n, t):
        return t * (1 - hold) + (D[n] @ (t - HEAD[n]) + H[n]) * hold

    def turned(n, R):
        q = Matrix(R.tolist()).to_quaternion().slerp(Matrix((D[n] @ R).tolist()).to_quaternion(), hold)
        return np.array(q.to_matrix())

    for n in TORSO[1:]:
        fk(n, rot(*p[n]))
    for s, k in SIDES:
        # hold = 1: alvo da pata preso ao tronco, para quando ela rola ou se enrola
        paw, scap, out, yaw = p[f'f_{s}_ang']
        fk(f'scapula_{s}', rot(scap))
        up, low, end = f'upper_{s}', f'lower_{s}', f'paw_f_{s}'
        fk(up)
        limb(D, H, up, low, end, held('chest', p[f'f_{s}']), D['chest'] @ V(k * out, 1, -.15 + .22 * p['seat'][0]))  # deitada, o cotovelo sobe
        D[end] = turned('chest', rot(paw, k * yaw))
        paw, hock, out, yaw = p[f'b_{s}_ang']
        up, low, hk, end = f'thigh_{s}', f'shin_{s}', f'hock_{s}', f'paw_b_{s}'
        fk(up)
        D[hk] = turned('pelvis', rot(hock, k * yaw))
        limb(D, H, up, low, hk, held('pelvis', p[f'b_{s}']) - D[hk] @ (HEAD[end] - HEAD[hk]), D['pelvis'] @ V(k * (.15 + out), -1, .2))
        H[end] = D[hk] @ (HEAD[end] - HEAD[hk]) + H[hk]
        D[end] = turned('pelvis', rot(paw, k * yaw))
    for i, n in enumerate(TAIL):
        fk(n)
        D[n] = between(D[n] @ TAIL_REST[i], p['tail'][i]) @ D[n]
    G, c = rot(*p['g_rot']), V(0, .01, .205)
    for n in NAMES[1:]:
        H[n] = G @ (H[n] - c) + c + p['g_off']
        D[n] = G @ D[n]
    return D, H


def skin(P, W, D, H):
    out = np.zeros_like(P)
    for n, j in IDX.items():
        w = W[:, j]
        m = w > 0
        out[m] += w[m, None] * ((P[m] - HEAD[n]) @ D[n].T + H[n])
    return out


def track(keys):
    """Interpola poses-chave [(t, pose)] com cúbica monótona: não passa do ponto."""
    T = np.array([t for t, _ in keys], float)

    def at(t):
        i = int(np.clip(np.searchsorted(T, t, 'right') - 1, 0, len(T) - 2))
        h = T[i + 1] - T[i]
        x = min(max((t - T[i]) / h, 0), 1)
        r = {}
        for k in keys[0][1]:
            y = [keys[j][1][k] for j in (max(i - 1, 0), i, i + 1, min(i + 2, len(T) - 1))]
            d = (y[2] - y[1]) / h

            def slope(d0, d1):
                return np.where(d0 * d1 > 0, 2 * d0 * d1 / np.where(d0 + d1 == 0, 1, d0 + d1), 0)
            m0 = slope((y[1] - y[0]) / (T[i] - T[i - 1]), d) if i else d * 0
            m1 = slope(d, (y[3] - y[2]) / (T[i + 2] - T[i + 1])) if i + 2 < len(T) else d * 0
            r[k] = ((1 + 2 * x) * (1 - x) ** 2 * y[1] + x * (1 - x) ** 2 * h * m0
                    + x * x * (3 - 2 * x) * y[2] + x * x * (x - 1) * h * m1)
        r['tail'] = np.stack([unit(v) for v in r['tail']])
        return r
    return at


TAU = math.tau
sin, cos = math.sin, math.cos
bump = lambda t, c, w: math.exp(-((t - c) / w) ** 2)
smooth = lambda a, b, t: (lambda x: x * x * (3 - 2 * x))(min(max((t - a) / (b - a), 0), 1))


def tail_arc(el0, el1, az0=0., az1=0., power=1.):
    """Direções da cauda da base à ponta. Elevação e azimute em radianos, azimute 0 = para trás."""
    r = []
    for i in range(TAIL_N):
        x = (i / (TAIL_N - 1)) ** power
        e, a = el0 + (el1 - el0) * x, az0 + (az1 - az0) * x
        r.append(V(sin(a) * cos(e), cos(a) * cos(e), sin(e)))
    return np.stack(r)


def sway(tail, ang):
    """Balanço lateral que cresce da base para a ponta."""
    return np.stack([rot(yaw=ang(i / (TAIL_N - 1)) * (i + 1) / TAIL_N) @ v for i, v in enumerate(tail)])


# ---------------------------------------------------------------- clips
STAND = pose(neck=(-.05, 0, 0), head=(-.02, 0, 0))  # queixo erguido: é a pose dela


def clip_idle(t, T):
    a = TAU * t / T
    br = sin(2 * a)  # duas respirações por ciclo
    p = pose(STAND, off=(.0035 * sin(a), 0, -.0015 + .0022 * br), pelvis=(-.012 * br, 0, .018 * sin(a)),
             spine_01=(.02 * br, 0, 0), spine_02=(.016 * br, 0, 0), chest=(-.028 * br, 0, -.012 * sin(a)),
             neck=(-.05 + .018 * br, .07 * sin(a - .6), 0),
             head=(-.02 - .012 * br + .03 * sin(a + 1), .15 * sin(a - .9), .05 * sin(a - .3)))
    tw = bump(t, .95, .045) - .6 * bump(t, 1.07, .045) + .8 * bump(t, 1.19, .045)
    p['ear_l'] = V(-.05 * br, .32 * tw, -.3 * tw)
    p['ear_r'] = V(0, .12 * bump(t, 2.2, .16), .24 * bump(t, 2.2, .16))
    p['tail'] = sway(TAIL_REST, lambda x: .34 * sin(a - 1.5 * x))
    return p


def clip_run(t, T):
    ph = t / T
    c = lambda k: cos(TAU * (ph - k))
    flex = c(.86)  # +1 recolhida, -1 esticada
    lift = .5 - .5 * cos(2 * TAU * (ph - .1))
    p = pose(off=(0, .006 * flex, -.02 + .03 * lift), pelvis=(-.26 * flex - .05 * c(.1), 0, .03 * c(.15)),
             spine_01=(.2 * flex, 0, 0), spine_02=(.2 * flex, 0, 0), chest=(.1 * flex + .1 * c(.45), 0, -.03 * c(.55)))
    p['neck'] = V(.16 - .13 * flex - .04 * c(.45), 0, 0)
    p['head'] = V(-.1 - .1 * flex - .04 * c(.45), 0, 0)
    p['ear_l'] = p['ear_r'] = V(-.38 - .06 * c(.4), 0, 0)
    stance = .17

    def foot(start, y0, front, back, z0, keys):
        q = (ph - start) % 1
        if q < stance:
            x = q / stance
            return V(y0 + front + (back - front) * x, z0, 0, 0)
        x = (q - stance) / (1 - stance)
        pts = [V(y0 + back, z0, 0, 0), *keys, V(y0 + front, z0, 0, 0)]
        n = len(pts) - 1
        i = min(int(x * n), n - 1)
        f = x * n - i
        g = [pts[max(i - 1, 0)], pts[i], pts[i + 1], pts[min(i + 2, n)]]
        return .5 * (2 * g[1] + (g[2] - g[0]) * f + (2 * g[0] - 5 * g[1] + 4 * g[2] - g[3]) * f * f
                     + (3 * g[1] - g[0] - 3 * g[2] + g[3]) * f ** 3)
    for s, k in SIDES:
        q = foot(.42 + (.08 if k < 0 else 0), -.1, -.115, .095, .034,
                 [V(.045, .075, 1.1, .15), V(-.06, .098, 1.35, -.1), V(-.17, .1, .5, -.3), V(-.24, .07, -.15, -.35)])
        p[f'f_{s}'] = V(k * .026, q[0], q[1])
        p[f'f_{s}_ang'] = V(q[2], q[3], .12, 0)
        q = foot(.0 + (.07 if k < 0 else 0), .115, -.12, .1, .017,
                 [V(.262, .075, .9, .75), V(.235, .1, 1.1, .8), V(.13, .095, .7, .45), V(.02, .07, .1, .05)])
        p[f'b_{s}'] = V(k * .034, q[0], q[1])
        roll = smooth(.5, 1, ((ph - (.07 if k < 0 else 0)) % 1) / stance) if ((ph - (.07 if k < 0 else 0)) % 1) < stance else 0
        p[f'b_{s}_ang'] = V(q[2] + .25 * roll, q[3] + .45 * roll, .1, 0)
    base = tail_arc(.12, .5, power=1.4)
    p['tail'] = np.stack([unit(v + V(0, 0, .3 * sin(TAU * ph - 2.2 * i / TAIL_N + .5))) for i, v in enumerate(base)])
    p['tail'] = sway(p['tail'], lambda x: .14 * sin(TAU * ph - 2 * x))
    return p


AIR = pose(off=(0, 0, .02), pelvis=(-.3, 0, 0), spine_01=(-.06, 0, 0), spine_02=(-.04, 0, 0), chest=(.02, 0, 0),
           neck=(.12, 0, 0), head=(.16, 0, 0), ear_l=(-.2, 0, 0), ear_r=(-.2, 0, 0),
           f=(.03, -.165, .155), f_ang=(.75, -.35, .1, 0), b=(.037, .235, .07), b_ang=(1.05, .85, .1, 0),
           tail=tail_arc(-.25, .55, power=1.3))
CROUCH = pose(off=(0, .012, -.062), pelvis=(-.06, 0, 0), spine_01=(.1, 0, 0), spine_02=(.06, 0, 0), chest=(-.02, 0, 0),
              neck=(-.12, 0, 0), head=(-.12, 0, 0), ear_l=(-.25, 0, 0), ear_r=(-.25, 0, 0),
              f_ang=(0, .1, .35, 0), b_ang=(0, -.35, .35, 0), tail=tail_arc(-.1, .35))
LAUNCH = pose(off=(0, -.012, .055), pelvis=(-.5, 0, 0), spine_01=(-.1, 0, 0), spine_02=(-.06, 0, 0), chest=(.02, 0, 0),
              neck=(.12, 0, 0), head=(.22, 0, 0), ear_l=(-.3, 0, 0), ear_r=(-.3, 0, 0),
              f=(.03, -.15, .215), f_ang=(.95, -.3, .1, 0), b=(.038, .165, .03), b_ang=(.55, .75, .05, 0),
              tail=tail_arc(-.45, .1))


def clip_jump_start(t, T):
    return track([(0, STAND), (.4 * T, CROUCH), (.78 * T, LAUNCH), (T, AIR)])(t)


def clip_jump_air(t, T):
    a = TAU * t / T
    p = pose(AIR)
    p['off'] = p['off'] + V(0, 0, .003 * sin(a))
    p['pelvis'] = p['pelvis'] + V(.02 * sin(a), 0, .012 * sin(a))
    for s, k in SIDES:
        p[f'f_{s}'] = p[f'f_{s}'] + V(0, .006 * sin(a) * k, .005 * sin(a))
        p[f'b_{s}'] = p[f'b_{s}'] + V(0, -.007 * sin(a) * k, .005 * sin(a))
    p['tail'] = np.stack([unit(v + V(.1 * sin(a - i * .5), 0, .12 * sin(a - i * .45)) * (i / TAIL_N)) for i, v in enumerate(p['tail'])])
    return p


REACH = pose(off=(0, 0, 0), pelvis=(.16, 0, 0), spine_01=(.04, 0, 0), chest=(.02, 0, 0), neck=(-.12, 0, 0), head=(-.12, 0, 0),
             f=(.034, -.125, .034), f_ang=(0, -.1, .1, 0), b=(.04, .15, .06), b_ang=(.35, .3, .1, 0), tail=tail_arc(.35, 1.1))
ABSORB = pose(CROUCH, off=(0, -.004, -.05), pelvis=(.05, 0, 0), f=(.034, -.1, .034), b=(.041, .12, .017),
              neck=(-.02, 0, 0), head=(-.1, 0, 0), tail=tail_arc(.2, 1.3))


def clip_jump_land(t, T):
    return track([(0, AIR), (.2 * T, REACH), (.48 * T, ABSORB), (T, STAND)])(t)


# Deitada de costas: coluna em C, queixo no peito, patas da frente abraçando.
CURL = dict(pelvis=(-.34, 0, 0), spine_01=(.42, 0, 0), spine_02=(.42, 0, 0), chest=(.36, 0, 0), neck=(.5, 0, 0),
            head=(.52, 0, 0), ear_l=(-.55, .2, 0), ear_r=(-.55, -.2, 0), f=(.024, -.125, .098),
            f_ang=(1.2, -.1, .9, -.4), tail=tail_arc(-.35, -.6, 0, .5), ground=1, hold=1)
ROLL = 2.86  # 164 graus: levemente de lado, para a câmera ver barriga e patas
TUCK = pose(**CURL, b=(.05, .06, .1), b_ang=(-.1, -.45, .5, 0), g_rot=(0, 0, ROLL))
KICK = pose(**CURL, b=(.036, .1, -.03), b_ang=(.3, .35, .1, 0), g_rot=(0, 0, ROLL))
LUNGE = pose(off=(0, -.03, .012), pelvis=(-.12, 0, 0), spine_01=(-.05, 0, 0), chest=(.05, 0, 0), neck=(.05, 0, 0), head=(-.05, 0, 0),
             ear_l=(-.45, 0, 0), ear_r=(-.45, 0, 0), f=(.045, -.215, .12), f_ang=(-.2, -.4, .3, 0), b=(.04, .17, .025),
             b_ang=(.45, .6, .1, 0), tail=tail_arc(0, .3), ground=0)
HALF = pose(LUNGE, g_rot=(0, 0, ROLL * .52), b=(.04, .08, .06), b_ang=(.2, 0, .2, 0), f=(.03, -.18, .1),
            spine_01=(.12, 0, 0), spine_02=(.12, 0, 0), chest=(.15, 0, 0), neck=(.2, 0, 0), head=(.2, 0, 0), ground=1)


def clip_special_attack(t, T):
    par = COELHINHO['params']
    s0, dt, n = par['startup_s'], par['kick_interval_s'], len(COELHINHO['damage_by_hit'])
    last = s0 + (n - 1) * dt  # a finalização, com as duas patas
    upright = pose(CROUCH, g_rot=(0, 0, TAU), off=(0, 0, -.025))
    exit_ = pose(HALF, g_rot=(0, 0, ROLL + (TAU - ROLL) * .5))
    base = track([(0, CROUCH), (.05, LUNGE), (.11, HALF), (s0 - .02, TUCK), (last - .05, TUCK), (last, KICK), (last + .05, KICK),
                  (last + .13, exit_), (last + .21, upright), (T, pose(STAND, g_rot=(0, 0, TAU)))])
    p = base(t)
    on = smooth(s0 - .05, s0, t) * (1 - smooth(last - 1.1 * dt, last - .4 * dt, t))
    if on > 0:
        for s, k in SIDES:  # chutes alternados, um a cada dt
            x = .5 + .5 * cos(math.pi * (t - s0) / dt + (0 if k > 0 else math.pi))
            x = x * x * (3 - 2 * x) * on
            for f in ('', '_ang'):
                p[f'b_{s}{f}'] = TUCK[f'b_{s}{f}'] * (1 - x) + KICK[f'b_{s}{f}'] * x if on > .99 else \
                    p[f'b_{s}{f}'] * (1 - x) + KICK[f'b_{s}{f}'] * x
        w = sin(math.pi * (t - s0) / dt)
        p['pelvis'] = p['pelvis'] + V(.05 * w, .05 * w, 0) * on
        p['head'] = p['head'] + V(.05 * w, .04 * w, .05 * w) * on
        for s, k in SIDES:
            p[f'f_{s}'] = p[f'f_{s}'] + V(0, .004 * w * k, .004 * w) * on
    p['tail'] = sway(p['tail'], lambda x: .35 * sin(TAU * t / .37 - 2 * x) * smooth(0, .15, t) * (1 - smooth(T - .25, T, t)))
    return p


def loaf_tail():
    """Desce, encosta no chão e contorna o corpo pelo lado L até a frente."""
    az = np.array([.75, 1.35, 1.95, 2.5, 2.85, 3.05, 3.2, 3.4])
    el = np.array([-.4, -.5, -.35, -.05, 0, 0, 0, 0])
    return np.stack([V(sin(a) * cos(e), cos(a) * cos(e), sin(e)) for a, e in zip(az, el)])


LOAF = pose(off=(0, .0, -.12), pelvis=(-.03, 0, 0), spine_01=(.06, 0, 0), spine_02=(0, 0, 0), chest=(-.03, 0, 0),
            neck=(-.06, .3, 0), head=(.04, .55, .1), ear_l=(-.06, 0, 0), ear_r=(-.06, 0, 0),
            f=(.024, -.128, .026), f_ang=(2.9, 0, .3, -.25), b=(.064, .088, .017), b_ang=(0, -1.05, 1.1, .1), tail=loaf_tail(), seat=1)


def clip_victory(t, T):
    half = pose(CROUCH, neck=(-.1, .1, 0), head=(-.05, .1, 0),
                tail=np.stack([unit(a + b) for a, b in zip(tail_arc(0, .2, .2, 1.4), loaf_tail())]))
    low = pose(LOAF, off=(.004, .004, -.122), neck=(-.05, .05, 0), head=(.1, .05, 0))
    p = track([(0, STAND), (.4, half), (.85, low), (1.45, LOAF), (T, LOAF)])(t)
    k = smooth(1.0, 1.6, t)
    br = sin(TAU * (t - 1.0) / 1.5) * k
    p['spine_01'] = p['spine_01'] + V(.012 * br, 0, 0)
    p['chest'] = p['chest'] + V(-.02 * br, 0, 0)
    p['head'] = p['head'] + V(-.05 * bump(t, 2.3, .35), 0, 0)  # empina o queixo e espera os aplausos
    p['ear_l'] = p['ear_l'] + V(0, .2, -.2) * (bump(t, 2.05, .05) + bump(t, 2.2, .05))
    p['off'][0] += .006 * sin(TAU * t / .5) * smooth(.4, .6, t) * (1 - smooth(1.0, 1.3, t))  # ajeita o quadril
    return p


ANIM = {'idle': clip_idle, 'run': clip_run, 'jump_start': clip_jump_start, 'jump_air': clip_jump_air,
        'jump_land': clip_jump_land, 'special_attack': clip_special_attack, 'victory': clip_victory}


def stretch(P, W, E, name, n=9):
    """Maior esticamento das arestas da guia no clip: rasgo ou vinco aparece aqui."""
    L0 = np.linalg.norm(P[E[:, 0]] - P[E[:, 1]], axis=1)
    E, L0 = E[L0 > .0015], L0[L0 > .0015]
    T, worst = CLIPS[name]['duration_s'], (0, 0, '')
    for t in np.linspace(0, T, n):
        Q = skin(P, W, *solve(ANIM[name](float(t), T)))
        r = np.linalg.norm(Q[E[:, 0]] - Q[E[:, 1]], axis=1) / L0
        i = r.argmax()
        if r[i] > worst[0]:
            worst = (r[i], np.quantile(r, .999), f'{t:.2f} s, {NAMES[W[E[i, 0]].argmax()]}/{NAMES[W[E[i, 1]].argmax()]}')
    return worst


def bake(arm, P, W):
    """Grava uma Action por clip e devolve medidas de chão e esticamento."""
    arm.animation_data_create()
    rest_m = {n: arm.data.bones[n].matrix_local.copy() for n in NAMES}
    paws = {f'{a}_{s}': (f'paw_{a}_{s}', np.nonzero(W[:, IDX[f'paw_{a}_{s}']] > .6)[0]) for a in 'fb' for s, _ in SIDES}
    trunk = W[:, [IDX[n] for n in ('pelvis', 'spine_01', 'spine_02', 'chest')]].sum(1) > .8
    report = {}
    tail_w = W[:, IDX[TAIL[0]]:IDX[TAIL[-1]] + 1].sum(1)
    for name, fn in ANIM.items():
        T = CLIPS[name]['duration_s']
        frames = round(T * FPS)
        act = bpy.data.actions.new(name)
        act.use_fake_user = True
        arm.animation_data.action = act
        lows, prev = [], {}
        for f in range(frames + 1):
            p = fn(f / FPS, T)
            soft = (tail_w > .5) * p['ground'][0]
            D, H = solve(p)
            if p['seat'][0] > 0:  # deitada: o tronco encosta no chão, afundando 3 mm
                p['off'][2] -= (skin(P[trunk], W[trunk], D, H)[:, 2].min() + .003) * p['seat'][0]
                D, H = solve(p)
            for _ in range(2 if p['ground'][0] == 0 else 0):  # pata que furaria o chão sobe
                for key, (bone, vs) in paws.items():
                    dip = ((P[vs] - HEAD[bone]) @ D[bone].T + H[bone])[:, 2].min()
                    p[key][2] += max(0, -dip)
                D, H = solve(p)
            z = skin(P, W, D, H)[:, 2] + 9 * soft  # a cauda deita, não serve de apoio
            if p['ground'][0] > 0:  # rolando: o ponto mais baixo encosta no chão
                dz = z.min() * min(p['ground'][0], 1)
                z = z - dz
                for n in NAMES[1:]:
                    H[n] = H[n] - V(0, 0, dz)
            lows.append((z.min(), f, NAMES[W[z.argmin()].argmax()]))
            S = {}
            for n in NAMES:
                m = Matrix(D[n].tolist()).to_4x4()
                m.translation = Vector(H[n] - D[n] @ HEAD[n])
                S[n] = m
                if n == 'root':
                    continue
                basis = (S[BONES[n][0]] @ rest_m[n]).inverted() @ (m @ rest_m[n])
                pb = arm.pose.bones[n]
                q = basis.to_quaternion()
                if n in prev and q.dot(prev[n]) < 0:
                    q.negate()
                prev[n] = q
                pb.rotation_quaternion = q
                pb.keyframe_insert('rotation_quaternion', frame=f)
                if n == 'pelvis':
                    pb.location = basis.translation
                    pb.keyframe_insert('location', frame=f)
        for ev in CLIPS[name].get('events', []):
            t = {'impact': COELHINHO['params']['startup_s'], 'recover': COELHINHO['params']['startup_s']
                 + (len(COELHINHO['damage_by_hit']) - 1) * COELHINHO['params']['kick_interval_s']}[ev]
            act.pose_markers.new(ev).frame = round(t * FPS)
        report[name] = (frames, min(lows), max(lows))
        # glTF exporta uma faixa NLA por clip
        tr = arm.animation_data.nla_tracks.new()
        tr.name = name
        tr.strips.new(name, 0, act).name = name
        tr.mute = True
    arm.animation_data.action = None
    for pb in arm.pose.bones:
        pb.matrix_basis = Matrix()
    return report


def export(arm, body, path):
    bpy.ops.object.select_all(action='DESELECT')
    arm.select_set(True)
    body.select_set(True)
    bpy.context.view_layer.objects.active = arm
    path.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=str(path), export_format='GLB', use_selection=True, export_yup=True, export_apply=False,
        export_skins=True, export_influence_nb=4, export_all_influences=False, export_def_bones=False,
        export_animations=True, export_animation_mode='NLA_TRACKS', export_force_sampling=True,
        export_optimize_animation_size=True, export_image_format='AUTO', export_jpeg_quality=90,
        export_vertex_color='MATERIAL', export_tangents=False, export_morph=False)


def main():
    bpy.context.scene.render.fps = FPS
    parts = load_parts()
    bpy.context.scene.render.fps = FPS
    total = sum(tri_count(o) for o in parts)
    fur, detail = split_fur(parts)
    proxy = make_proxy(fur)
    GP = coords(proxy.data)
    proxy.data.calc_loop_triangles()
    tris = [t.vertices[:] for t in proxy.data.loop_triangles]
    bvh = BVHTree.FromPolygons([Vector(c) for c in GP], tris)
    buried = drop_buried(fur, bvh)
    arm = make_armature()
    GW, _ = heat_weights(proxy, arm)
    GE = np.array([e.vertices[:] for e in proxy.data.edges])
    bpy.data.objects.remove(proxy)
    print(f'MALHA {total} tris, {buried} enterrados removidos, guia {len(GP)} vértices, {len(BONES)} ossos')

    report = bake(arm, GP[::4], limit4(GW)[::4])  # amostra da guia basta para achar o chão
    for n, (f, lo, hi) in report.items():
        print(f'CLIP {n:15s} {f:4d} quadros  mais baixo {lo[0] * 1000:6.1f} mm (quadro {lo[1]}, {lo[2]})  mais alto {hi[0] * 1000:6.1f} mm')

    for n in ANIM:
        m, q, where = stretch(GP, limit4(GW), GE, n)
        print(f'PELE {n:15s} esticamento 99,9%: {q:.2f}x  máximo: {m:.2f}x ({where})')
    for name, target in TRIS.items():
        if '--rapido' in sys.argv and name != 'ziluzinha':
            continue  # iteração de pose: só o GLB principal
        a, b = fur.copy(), detail.copy()
        a.data, b.data = fur.data.copy(), detail.data.copy()
        for o in (a, b):
            bpy.context.collection.objects.link(o)
        keep = min(tri_count(b), int(target * .22))
        decimate(b, keep)
        decimate(a, target - tri_count(b))
        for o in (a, b):
            write_weights(o, transfer(coords(o.data), bvh, tris, GW, GP))
        # Olhos, focinho e bigodes seguem só o crânio. Orelhas e almofadas ficam com o peso da pele.
        hard = {'nose_black', 'eye_lime', 'eye_iris2', 'eye_pupil', 'eye_glint', 'whisker_grey'}
        vs = {v for f in b.data.polygons if b.data.materials[f.material_index].name in hard for v in f.vertices}
        W = read_weights(b)
        W[list(vs)] = np.eye(len(NAMES))[IDX['head']]
        write_weights(b, W)
        body = join([a, b], name)
        white = body.data.color_attributes.get('Color')
        for f in body.data.polygons:  # o Godot multiplica COLOR_0 pelo albedo
            f.use_smooth = True
            if body.data.materials[f.material_index].name == 'pelo':
                for li in f.loop_indices:
                    white.data[li].color = (1, 1, 1, 1)
        body.parent = arm
        body.modifiers.new('Armature', 'ARMATURE').object = arm
        export(arm, body, OUT / f'{name}.glb')
        W = read_weights(body)
        print(f'GLB {name}.glb {tri_count(body)} tris, {(W > 0).sum(1).max()} influências no máximo, '
              f'{(OUT / f"{name}.glb").stat().st_size / 1e6:.2f} MB')
        body.hide_set(True)
        body.name = body.name + '_ok'
    fur.hide_set(True)
    detail.hide_set(True)
    BUILD.mkdir(exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(BUILD / 'ziluzinha.blend'))


if __name__ == '__main__':
    try:
        main()
    except Exception:
        import traceback
        traceback.print_exc()
        sys.exit(1)  # o Blender devolve 0 mesmo com erro de script
