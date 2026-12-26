"""Base comum das gatas: malha da web -> esqueleto, pesos, pose, clips e GLB para o Godot.

Cada gata tem seu script (ziluzinha/rig_ziluzinha.py, bilili/rig_bilili.py), que define juntas, ajustes de peso
e clips, chama setup() e depois main(). Só lê public/assets/models. Grava em v2/game/characters/<id>/.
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

REPO = Path(__file__).resolve().parents[3]
SPEC = json.loads((REPO / 'specs/data/characters.json').read_text(encoding='utf8'))
CLIPS = SPEC['animation_clips']
FPS = 60  # com 30, durações do JSON como 0,45 s e 0,15 s caem no meio de um quadro
TRIS = {'': 45000, '_mobile': 27000}

# ---------------------------------------------------------------- esqueleto
V = lambda *a: np.array(a, float)
unit = lambda v: v / (np.linalg.norm(v) + 1e-12)
SIDES = (('l', 1.0), ('r', -1.0))
TAIL_N = 8
TAIL = [f'tail_{i + 1:02d}' for i in range(TAIL_N)]


def resample(line, n):
    d = np.r_[0, np.cumsum([np.linalg.norm(b - a) for a, b in zip(line, line[1:])])]
    at = np.linspace(0, d[-1], n + 1)
    return np.stack([np.interp(at, d, [p[k] for p in line]) for k in range(3)], 1)


def setup(who, bones, tail_line, center, skull, tune, leg_z, hard, rigid=()):
    """Define a gata atual. Chamar antes de criar qualquer pose.

    bones: nome -> (pai, cabeça, cauda), sem a cauda. center: eixo do rolamento. skull(P): 1 onde o crânio é rígido.
    tune(W, P, IDX): correções de peso. leg_z: (início, faixa) da altura em que a suavização cresce.
    hard: materiais presos só à cabeça. rigid: materiais que não deformam, com o peso médio de onde estão.
    """
    global WHO, BONES, NAMES, IDX, HEAD, TAIL_REST, CENTER, SKULL, TUNE, LEG_Z, HARD, RIGID
    WHO, CENTER, SKULL, TUNE, LEG_Z, HARD, RIGID = who, center, skull, tune, leg_z, set(hard), set(rigid)
    BONES = dict(bones)
    t = resample(tail_line, TAIL_N)
    for i, n in enumerate(TAIL):
        BONES[n] = (TAIL[i - 1] if i else 'pelvis', t[i], t[i + 1])
    NAMES = list(BONES)
    IDX = {n: i for i, n in enumerate(NAMES)}
    HEAD = {n: b[1] for n, b in BONES.items()}
    TAIL_REST = np.stack([unit(BONES[n][2] - BONES[n][1]) for n in TAIL])


# ---------------------------------------------------------------- malha
def load_parts():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(REPO / f'public/assets/models/{WHO}.glb'))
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
    arm = bpy.data.objects.new('Armature', bpy.data.armatures.new(f'{WHO}_rig'))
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
    TUNE(W, P, IDX)
    # Mais suavização no tronco e na cauda, menos nas pernas finas e nada no crânio.
    f = SKULL(P)
    k = (np.clip((P[:, 2] - LEG_Z[0]) / LEG_Z[1], .15, 1) * (1 - f) * .6)[:, None]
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
    p = {'off': V(0, 0, 0), 'g_rot': V(0, 0, 0), 'g_off': V(0, 0, 0), 'ground': V(0), 'hold': V(0), 'seat': V(0),
         'belly': V(0, 0, 0), 'belly_s': V(0, 0, 0), 'tail': TAIL_REST.copy()}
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
    if 'belly' in BONES:  # balança e achata: deslocamento e escala (0 = tamanho normal)
        fk('belly')
        H['belly'] = H['belly'] + D[BONES['belly'][0]] @ p['belly']
        D['belly'] = D['belly'] @ np.diag(1 + p['belly_s'])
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
    G, c = rot(*p['g_rot']), CENTER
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
        if 'tail' in r:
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
                if n == 'belly':
                    pb.location, _, pb.scale = basis.decompose()
                    pb.keyframe_insert('location', frame=f)
                    pb.keyframe_insert('scale', frame=f)
                if n == 'pelvis':
                    pb.location = basis.translation
                    pb.keyframe_insert('location', frame=f)
        for ev in CLIPS[name].get('events', []):
            t = EVENTS[name][ev]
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


def export(arm, bodies, path, morph=False):
    bpy.ops.object.select_all(action='DESELECT')
    arm.select_set(True)
    for o in bodies:
        o.select_set(True)
    bpy.context.view_layer.objects.active = arm
    path.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=str(path), export_format='GLB', use_selection=True, export_yup=True, export_apply=False,
        export_skins=True, export_influence_nb=4, export_all_influences=False, export_def_bones=False,
        export_animations=True, export_animation_mode='NLA_TRACKS', export_force_sampling=True,
        export_optimize_animation_size=True, export_image_format='AUTO', export_jpeg_quality=90,
        export_vertex_color='MATERIAL', export_tangents=False, export_morph=morph)


def main(anim, events):
    """anim: clip -> função(t, duração). events: clip -> {evento: segundo}."""
    global ANIM, EVENTS
    ANIM, EVENTS = anim, events
    out = REPO / 'v2/game/characters' / WHO
    build = REPO / 'v2/assets_src/characters' / WHO / 'build'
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
    for suffix, target in TRIS.items():
        name = WHO + suffix
        if '--rapido' in sys.argv and suffix:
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
        vs = {v for f in b.data.polygons if b.data.materials[f.material_index].name in HARD for v in f.vertices}
        W = read_weights(b)
        W[list(vs)] = np.eye(len(NAMES))[IDX['head']]
        for m in RIGID:
            vs = list({v for f in b.data.polygons if b.data.materials[f.material_index].name == m for v in f.vertices})
            W[vs] = limit4(W[vs].mean(0, keepdims=True))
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
        export(arm, [body], out / f'{name}.glb')
        W = read_weights(body)
        print(f'GLB {name}.glb {tri_count(body)} tris, {(W > 0).sum(1).max()} influências no máximo, '
              f'{(out / f"{name}.glb").stat().st_size / 1e6:.2f} MB')
        body.hide_set(True)
        body.name = body.name + '_ok'
    fur.hide_set(True)
    detail.hide_set(True)
    build.mkdir(exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(build / f'{WHO}.blend'))


def run(anim, events):
    try:
        main(anim, events)
    except Exception:
        import traceback
        traceback.print_exc()
        sys.exit(1)  # o Blender devolve 0 mesmo com erro de script
