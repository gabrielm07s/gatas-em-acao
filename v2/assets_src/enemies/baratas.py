"""As cinco baratas da v2: modelos, esqueleto com IK nas pernas, clips e GLBs para o Godot.

Uso, na raiz do repositório (sem nomes, faz as cinco):
  blender --background --factory-startup --python v2/assets_src/enemies/baratas.py -- [--rapido] [barata_comum ...]

Comum e Voadora reaproveitam os GLBs da web. Cascuda, Entocada e Tóxica partem da Comum, com peças novas.
Medidas em milímetros, como no gerador original. Frente em -Y no Blender, +Z no GLB.
"""
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'characters'))
sys.dont_write_bytecode = True
import json  # noqa: E402

from gata import REPO, V, bump, coords, export, frame, ik, join, rot, select, smooth, track, tri_count, unit  # noqa: E402

CLIPS = json.loads((REPO / 'specs/data/enemies.json').read_text(encoding='utf8'))['animation_clips']
OUT = REPO / 'v2/game/enemies'
FPS = 60
TAU = math.tau
sin, cos, pi = math.sin, math.cos, math.pi
MM = .001

# Quadril, joelho, tornozelo e ponta de cada perna, do gerador tools/oficina-3d/barata.mjs
PERNAS = {'f': [(11, -36, 8.5), (27, -49, 15), (37, -66, 4), (43, -80, .9)],
          'm': [(13, -20, 8), (36, -20, 17.5), (53, -6, 4.5), (62, 6, .9)],
          'b': [(13, -4, 8), (36, 14, 19), (57, 44, 5), (68, 66, .9)]}
LEGS = [(a, s, k) for a in 'fmb' for s, k in (('l', 1), ('r', -1))]
TRIPE = {('f', 'l'): 0, ('m', 'r'): 0, ('b', 'l'): 0, ('f', 'r'): .5, ('m', 'l'): .5, ('b', 'r'): .5}

# base: GLB de origem. k: escala. zoom: deformação (x, y, z). ant: antena mais comprida. cor: fator por material
TIPOS = {
    'barata_comum': dict(base='barata_comum', k=1.0),
    'barata_alada': dict(base='barata_alada', k=1.32),
    'barata_cascuda': dict(base='barata_comum', k=1.22, sem=('wing',), peca='casca', cor={
        'chitin': (.045, .022, .012), 'chitin_amber': (.075, .035, .015), 'chitin_dark': (.02, .012, .01)}),
    'barata_entocada': dict(base='barata_comum', k=1.18, zoom=(1.22, 1.06, .58), ant=1.75, cor={
        'chitin': (.30, .185, .095), 'chitin_amber': (.40, .27, .15), 'chitin_dark': (.12, .07, .04),
        'wing': (.36, .225, .115), 'wing_vein': (.17, .10, .055)}),
    'barata_toxica': dict(base='barata_comum', k=1.15, sem=('wing',), peca='bolsa', cor={
        'chitin': (.035, .045, .012), 'chitin_amber': (.13, .17, .02), 'chitin_dark': (.012, .016, .006)}),
}


class Barata:
    """Juntas em metros. Osso: nome -> (pai, cabeça, cauda)."""
    APOIO = ('body', 'head')  # ossos que encostam no chão
    DESLOCA = ('body',)  # ossos com translação animada

    def __init__(self, nome):
        self.nome, self.t = nome, TIPOS[nome]
        z = np.array(self.t.get('zoom', (1, 1, 1))) * self.t['k'] * MM
        self.z = z
        p = lambda *a: np.array(a, float) * z
        ant = self.t.get('ant', 1)
        self.ant0 = {k: p(k * 4.2, -56, 13) for k in (1, -1)}
        a = lambda k, x, y, zz: self.ant0[k] + (np.array([k * x, y, zz]) - np.array([k * 4.2, -56, 13])) * ant * np.array([1, 1, 1]) * z
        self.alada = nome == 'barata_alada'
        B = {'root': (None, V(0, 0, 0), V(0, 0, .012)), 'body': ('root', p(0, 0, 9.5), p(0, 26, 9.5)), 'head': ('body', p(0, -44, 9.5), p(0, -64, 7))}
        for s, k in (('l', 1), ('r', -1)):
            B[f'antenna_{s}'] = ('head', self.ant0[k], a(k, 30, -106, 43))
            B[f'antenna_tip_{s}'] = (f'antenna_{s}', a(k, 30, -106, 43), a(k, 76, -150, 27))
            if 'wing' not in self.t.get('sem', ()):
                B[f'wing_{s}'] = ('body', p(k * 3, -18, 18.5), p(k * (40 if self.alada else 10), 20, 19))
            if self.alada:
                B[f'wing_b_{s}'] = ('body', p(k * 9, -9, 16), p(k * 50, 10, 17))
        for a_, s, k in LEGS:
            h, j, _, t = (p(k * x, y, zz) for x, y, zz in PERNAS[a_])
            B[f'leg_{a_}_{s}'] = ('body', h, j)
            B[f'shin_{a_}_{s}'] = (f'leg_{a_}_{s}', j, t)
        self.bones, self.names = B, list(B)
        self.idx = {n: i for i, n in enumerate(self.names)}
        self.head = {n: b[1] for n, b in B.items()}
        self.tips = np.stack([B[f'shin_{a_}_{s}'][2] for a_, s, _ in LEGS])

    # ------------------------------------------------------------ pose
    def rest(self):
        p = {'off': V(0, 0, 0), 'body': V(0, 0, 0), 'head': V(0, 0, 0), 'hold': V(0), 'ground': V(0), 'roll': V(0, 0, 0), 'up': V(0),
             'feet': self.tips.copy(), 'asa': V(0, 0, 0), 'fundo': V(0, 0, 0), 'dobra': V(0)}
        for s in 'lr':
            p[f'ant_{s}'], p[f'ant2_{s}'] = V(0, 0, 0), V(0, 0, 0)
        if self.alada:  # o GLB nasce de asa entreaberta. Em repouso ela fecha
            p['asa'], p['dobra'] = V(-.24, -.8, 0), V(1)
        return p

    def pose(self, base=None, **kw):
        """ant e ant2 valem para os dois lados, espelhados: (abaixa, abre, torce)."""
        p = {k: v.copy() for k, v in (base or self.rest()).items()}
        for k, v in kw.items():
            v = np.atleast_1d(np.array(v, float))
            if k in ('ant', 'ant2'):
                p[f'{k}_l'], p[f'{k}_r'] = v.copy(), v * V(1, -1, -1)
            else:
                assert k in p, k
                p[k] = v
        return p

    def solve(self, p):
        D, H, h = {'root': np.eye(3)}, {'root': V(0, 0, 0)}, self.head
        D['body'], H['body'] = rot(*p['body']), h['body'] + p['off']

        def fk(n, R):
            q = self.bones[n][0]
            H[n] = D[q] @ (h[n] - h[q]) + H[q]
            D[n] = D[q] @ R
        fk('head', rot(*p['head']))
        for s, k in (('l', 1), ('r', -1)):
            m = V(1, k, k)
            fk(f'antenna_{s}', rot(*p[f'ant_{s}']))
            fk(f'antenna_tip_{s}', rot(*p[f'ant2_{s}']))
            if f'wing_{s}' in h:  # asa: (levanta, abre, torce), espelhado
                a = p['asa'] * m
                fk(f'wing_{s}', rot(yaw=-a[1]) @ rot(-.5 * a[0], 0, a[2] - .8 * k * a[0]))
            if self.alada:
                a, d = p['fundo'] * m, p['dobra'][0]
                fk(f'wing_b_{s}', rot(yaw=k * 1.0 * d - a[1]) @ rot(-.15 * a[0], 0, a[2] - k * (a[0] - .3 * d)) @ np.diag([1 - .84 * d, 1 - .62 * d, 1]))
        hold = p['hold'][0]
        for i, (a, s, k) in enumerate(LEGS):
            up, low = f'leg_{a}_{s}', f'shin_{a}_{s}'
            H[up] = D['body'] @ (h[up] - h['body']) + H['body']
            t = p['feet'][i]
            t = t * (1 - hold) + (D['body'] @ (t - h['body']) + H['body']) * hold
            hint = D['body'] @ V(k * .55, 0, 1)
            s0, m0, e0 = h[up], h[low], self.tips[i]
            u0 = unit(e0 - s0)
            n0 = np.cross(u0, unit((m0 - s0) - ((m0 - s0) @ u0) * u0))
            mid, tip, n1 = ik(H[up], t, np.linalg.norm(m0 - s0), np.linalg.norm(e0 - m0), hint)
            D[up] = frame(mid - H[up], n1) @ frame(m0 - s0, n0).T
            H[low] = mid
            D[low] = frame(tip - mid, n1) @ frame(e0 - m0, n0).T
        G, c = rot(*p['roll']), h['body']
        for n in self.names[1:]:
            H[n] = G @ (H[n] - c) + c + V(0, 0, p['up'][0])
            D[n] = G @ D[n]
        return D, H

    def skin(self, P, W, D, H):
        out = np.zeros_like(P)
        for n, j in self.idx.items():
            w = W[:, j]
            m = w > 0
            out[m] += w[m, None] * ((P[m] - self.head[n]) @ D[n].T + H[n])
        return out

    # ------------------------------------------------------------ clips
    def feet(self, fn):
        """fn(i, perna, lado, ponta de repouso em mm) -> ponta nova em mm."""
        return np.stack([np.array(fn(i, a, k, self.tips[i] / self.z), float) * self.z for i, (a, s, k) in enumerate(LEGS)])

    def antenas(self, p, t, f=1.0, amp=1.0):
        for s, q in (('l', 0), ('r', 1.9)):
            k = 1 if s == 'l' else -1
            p[f'ant_{s}'] = p[f'ant_{s}'] + V(.16 * sin(TAU * f * t + q), .2 * k * sin(TAU * f * t * 2 + q), 0) * amp
            p[f'ant2_{s}'] = p[f'ant2_{s}'] + V(.28 * sin(TAU * f * t + q - .9), .3 * k * sin(TAU * f * t * 2 + q - .9), 0) * amp
        return p

    def idle(self, t, T):
        a = TAU * t / T
        p = self.pose(off=V(0, 0, .5 * sin(2 * a)) * self.z, body=(.02 * sin(2 * a), .03 * sin(a), 0), head=(.06 * sin(a), .12 * sin(a + 1), 0))
        limpa = smooth(.55, .7, t / T) * (1 - smooth(.85, .97, t / T))  # leva uma pata à boca
        p['feet'][0] += (V(9, -70, 9) + V(0, 3, 3) * sin(8 * a) - self.tips[0] / self.z) * limpa * self.z
        if self.alada:
            p['asa'] = p['asa'] + V(.03, .06, 0) * bump(t / T, .3, .03) + V(.03, .05, 0) * bump(t / T, .38, .03)
        return self.antenas(p, t, 1 / T, 1.0)

    def gait(self, t, T, step, lift, bob, lean, ant):
        ph = t / T
        a = TAU * ph
        p = self.pose(off=V(0, 0, bob * cos(2 * a)) * self.z, body=(lean + .015 * sin(2 * a), .05 * sin(a), .035 * cos(a)),
                      head=(-lean, -.05 * sin(a), 0), ant=ant)
        duty = .56

        def fn(i, leg, k, tip):
            q = (ph + TRIPE[(leg, 'l' if k > 0 else 'r')]) % 1
            if q < duty:
                return tip + V(0, step * (q / duty - .5), 0)
            x = (q - duty) / (1 - duty)
            return tip + V(-2 * k * sin(pi * x), step * (.5 - smooth(0, 1, x)), lift * sin(pi * x))
        p['feet'] = self.feet(fn)
        return self.antenas(p, t, 1 / T, .5)

    def walk(self, t, T):
        return self.gait(t, T, 24, 7, .6, 0, (0, 0, 0))

    def run(self, t, T):
        return self.gait(t, T, 38, 9, .9, -.06, (-.25, -.35, 0))

    def attack(self, t, T):
        s = self
        rear = s.pose(off=V(0, 11, 5) * s.z, body=(-.42, 0, 0), head=(.15, 0, 0), ant=(-.5, .35, 0), ant2=(-.3, .3, 0))
        rear['feet'][0:2] = np.stack([V(k * 30, -74, 36) * s.z for k in (1, -1)])
        hit = s.pose(off=V(0, -24, 1) * s.z, body=(.12, 0, 0), head=(-.35, 0, 0), ant=(-.2, -.4, 0), ant2=(-.2, -.3, 0))
        hit['feet'][0:2] = np.stack([V(k * 24, -104, 8) * s.z for k in (1, -1)])
        base = s.pose()
        if s.alada:
            rear['asa'], rear['fundo'], rear['dobra'] = V(.25, .1, 0), V(.2, .1, 0), V(.15)
        p = track([(0, base), (.2, rear), (.4, rear), (.48, hit), (.56, hit), (T, base)])(t)
        k = smooth(.12, .2, t) * (1 - smooth(.4, .44, t))  # tremedeira de aviso
        p['body'] = p['body'] + V(.02 * sin(TAU * 22 * t), .05 * sin(TAU * 17 * t), 0) * k
        p['asa'] = p['asa'] + V(.16 * sin(TAU * 20 * t), 0, 0) * k
        return s.antenas(p, t, 1 / T, .4)

    def stunned(self, t, T):
        a = TAU * t / T
        p = self.pose(off=V(2.5 * sin(a), 2 * cos(a), -2.5) * self.z, body=(.05 * cos(a), .06 * sin(a), .13 * sin(a)),
                      head=(.25 + .1 * cos(a), .35 * sin(a - .6), 0), ant=(.55, .25, 0), ant2=(.35, .2, 0))
        p['feet'] = self.feet(lambda i, leg, k, tip: tip + V(5 * k, 0, 0))
        if self.alada:
            p['asa'], p['dobra'] = V(.12 + .05 * sin(a), -.35, 0), V(.5)
        return self.antenas(p, t, 1 / T, .5)

    def _costas(self, t, f, amp, enrola=0.):
        """De barriga para cima, com as patas no ar (posição presa ao corpo)."""
        p = self.pose(roll=(0, 0, pi - .12), hold=1, ground=1, head=(-.1, 0, 0), ant=(.95, .3, 0), ant2=(.35, .1, 0))

        def fn(i, leg, k, tip):
            q = TAU * (f * t + i * .37)
            aberta = V(k * (30 + 8 * sin(q) * amp), tip[1] * .62 + 9 * cos(q) * amp, -20 + 6 * sin(q * 1 + 1) * amp)
            fechada = V(k * 9, tip[1] * .32 - 8, -13)
            return aberta * (1 - enrola) + fechada * enrola
        p['feet'] = self.feet(fn)
        return p

    def flipped(self, t, T):
        a = TAU * t / T
        p = self._costas(t, 3 / T, 1)
        p['roll'] = V(.05 * sin(2 * a), .1 * sin(a), pi + .2 * sin(a))  # balança tentando desvirar
        return self.antenas(p, t, 2 / T, 1.2)

    def held(self, t, T):
        a = TAU * t / T
        p = self.pose(hold=1, body=(.08 * sin(2 * a), .14 * sin(a), .16 * sin(a + 1)), head=(.2 * sin(2 * a), .3 * sin(a), 0), ant=(-.2, .2, 0))
        p['feet'] = self.feet(lambda i, leg, k, tip: V(k * (40 + 9 * sin(2 * a + i * 1.7)), tip[1] * .8 + 13 * cos(2 * a + i * 1.7), -6 + 9 * sin(a + i)))
        if self.alada:
            p['asa'], p['dobra'] = V(.1 + .1 * sin(2 * a), -.35, 0), V(.5)
        return self.antenas(p, t, 2 / T, 1.4)

    def die(self, t, T):
        p0 = self.pose()
        if self.alada:
            p0['dobra'] = V(1)
        chao = self._costas(t, 5, 1 - smooth(.45, .8, t), smooth(.5, .92, t))
        salto = self.pose(chao, roll=(.1, 0, 1.9), ground=1)
        p = track([(0, p0), (.14, salto), (.28, chao), (T, chao)])(t)
        p['up'] = p['up'] + V(26 * self.z[2] * 1.0) * (max(0, sin(pi * min(t / .3, 1))) + .22 * max(0, sin(pi * min(max(t - .3, 0) / .16, 1))))
        p['body'] = p['body'] + V(0, .05 * sin(TAU * 9 * t), 0) * (1 - smooth(.5, .8, t))
        solta = smooth(.5, .95, t)
        for s, k in (('l', 1), ('r', -1)):
            p[f'ant_{s}'] = p[f'ant_{s}'] + V(-.05, .3 * k, 0) * solta
        return self.antenas(p, t, 2, 1 - solta)

    # só a Voadora
    ABERTA = dict(asa=(.6, .25, 0), fundo=(.3, .2, 0), dobra=0)

    def _voo(self, bate):
        """bate de -1 (embaixo) a 1 (em cima)."""
        s = self
        p = s.pose(asa=(.75 + .12 * bate, .3, 0), fundo=(.3 + .75 * bate, .25, 0), dobra=0, hold=1, body=(-.32, 0, 0),
                   head=(.3, 0, 0), ant=(-.35, -.2, 0), off=V(0, 0, 14 - 2.5 * bate) * s.z)
        p['feet'] = s.feet(lambda i, leg, k, tip: V(k * 30, tip[1] * .55 + (12 if leg != 'f' else 0), -9))
        return p

    def takeoff(self, t, T):
        s = self
        baixa = s.pose(off=V(0, 2, -3) * s.z, body=(-.1, 0, 0), **s.ABERTA)
        p = track([(0, s.pose()), (.2, baixa), (.3, baixa), (T, s._voo(0))])(t)
        k = smooth(.1, .25, t)
        b = sin(TAU * 10 * (t - T))
        p['fundo'] = p['fundo'] + V(.75 * b, 0, 0) * k
        p['asa'] = p['asa'] + V(.16 * b, 0, 0) * k
        p['off'] = p['off'] + V(0, 0, -2.5 * b * smooth(.4, T, t)) * s.z
        return p

    def fly(self, t, T):
        return self._voo(sin(TAU * t / T))

    def land(self, t, T):
        s = self
        toca = s.pose(off=V(0, 0, -4) * s.z, body=(.05, 0, 0), **s.ABERTA)
        p = track([(0, s._voo(0)), (.12, toca), (.18, toca), (T, s.pose())])(t)
        b = sin(TAU * 10 * t) * (1 - smooth(.08, .16, t))
        p['fundo'] = p['fundo'] + V(.75 * b, 0, 0)
        return p


# ---------------------------------------------------------------- malha
def carrega(b, leve):
    """Peças do GLB da web, já na escala e cor do tipo, com o peso de cada vértice."""
    src = REPO / 'public/assets/models' / ('mobile' if leve else '') / f"{b.t['base']}.glb"
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = FPS
    bpy.ops.import_scene.gltf(filepath=str(src))
    bpy.context.scene.render.fps = FPS
    parts = [o for o in bpy.data.objects if o.type == 'MESH']
    base_k = {'barata_alada': 1.32}.get(b.t['base'], 1.0)
    world = [o.matrix_world.copy() for o in parts]
    out = []
    for o, m in zip(parts, world):
        o.parent = None
        o.data.transform(m)
        o.matrix_world = Matrix()
        if any(o.name.startswith(x) for x in b.t.get('sem', ())):
            bpy.data.objects.remove(o)
            continue
        select([o])
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.mesh.remove_doubles(threshold=1e-6)
        bpy.ops.object.mode_set(mode='OBJECT')
        P = coords(o.data) / (base_k * MM)  # volta para mm do gerador
        W = pesos(b, o, P)
        if o.name.startswith('antenna'):
            k = 1 if o.name.startswith('antenna_l') else -1
            a0 = np.array([k * 4.2, -56, 13])
            Q = b.ant0[k] + (P - a0) * b.t.get('ant', 1) * b.z
        else:
            Q = P * b.z
        o.data.vertices.foreach_set('co', Q.astype(np.float32).ravel())
        o.data.update()
        grava_pesos(b, o, W)
        out.append(o)
    for o in [o for o in bpy.data.objects if o.type == 'EMPTY']:
        bpy.data.objects.remove(o)
    for m in bpy.data.materials:
        if m.name in b.t.get('cor', {}):
            pinta(m, b.t['cor'][m.name])
    return out


def pinta(m, rgb):
    n = next(n for n in m.node_tree.nodes if n.type == 'MIX')
    next(i for i in n.inputs if i.name == 'B' and i.type == 'RGBA').default_value = (*rgb, 1)


def pesos(b, o, P):
    """Peça rígida por osso, com transição curta no pescoço, no joelho e no meio da antena."""
    W = np.zeros((len(P), len(b.names)))
    clip = lambda v: np.clip(v, 0, 1)
    n = o.name.split('_mesh')[0].split('.')[0]
    if n == 'body':
        mats = [m.name for m in o.data.materials]
        amb = np.zeros(len(P), bool)
        for f in o.data.polygons:
            if mats[f.material_index] == 'chitin_amber':
                amb[list(f.vertices)] = True
        h = clip((-40 - P[:, 1]) / 6)
        h[amb & (P[:, 1] > -56)] = 0  # o escudo não acompanha a cabeça
        W[:, b.idx['head']], W[:, b.idx['body']] = h, 1 - h
    elif n.startswith('antenna'):
        s = n[-1]
        d = clip((-88 - P[:, 1]) / 34)
        W[:, b.idx[f'antenna_tip_{s}']], W[:, b.idx[f'antenna_{s}']] = d, 1 - d
    elif n.startswith('wing'):
        W[:, b.idx[n]] = 1
        if b.alada:
            fundo = np.zeros(len(P), bool)
            # nervuras da asa de trás: ilhas cuja base sai do pivô de trás, abaixo do élitro
            for f in o.data.polygons:
                if o.data.materials[f.material_index].name == 'wing_clear':
                    fundo[list(f.vertices)] = True
            par = ilhas(o.data)
            for l in np.unique(par):
                m = par == l
                if P[m][:, 2].min() < 18.0 and P[m][:, 0].__abs__().min() > 8.5 and not fundo[m].any():
                    fundo |= m
            W[fundo] = 0
            W[fundo, b.idx[f'wing_b_{n[-1]}']] = 1
    else:  # legs_l, legs_r: cada ponto vai para o segmento mais próximo
        s, k = n[-1], 1 if n[-1] == 'l' else -1
        best = np.full(len(P), 1e9)
        for a, j in PERNAS.items():
            J = [np.array([k * x, y, z]) for x, y, z in j]
            d = [segdist(P, J[i], J[i + 1]) for i in range(3)]
            dm = np.minimum(np.minimum(d[0], d[1]), d[2])
            femur, tibia = d[0], np.minimum(d[1], d[2])
            w = clip(.5 + (femur - tibia) / 3)  # dobra macia no joelho
            m = dm < best
            W[m] = 0
            W[m, b.idx[f'leg_{a}_{s}']], W[m, b.idx[f'shin_{a}_{s}']] = 1 - w[m], w[m]
            best = np.minimum(best, dm)
    return W


def ilhas(me):
    par = list(range(len(me.vertices)))

    def f(a):
        while par[a] != a:
            par[a] = par[par[a]]
            a = par[a]
        return a
    for e in me.edges:
        par[f(e.vertices[0])] = f(e.vertices[1])
    return np.array([f(i) for i in range(len(par))])


def segdist(P, a, b):
    t = np.clip((P - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1)
    return np.linalg.norm(P - a - t[:, None] * (b - a), axis=1)


def grava_pesos(b, o, W):
    o.vertex_groups.clear()
    for j, n in enumerate(b.names):
        idx = np.nonzero(W[:, j] > .003)[0]
        if n != 'root' and len(idx):
            g = o.vertex_groups.new(name=n)
            for i in idx:
                g.add([int(i)], float(W[i, j]), 'REPLACE')


# ---------------------------------------------------------------- peças novas
def material(nome, rgb, rough, coat=0., brilho=0.):
    m = bpy.data.materials.new(nome)
    m.use_nodes = True
    n = m.node_tree.nodes['Principled BSDF']
    n.inputs['Base Color'].default_value = (*rgb, 1)
    n.inputs['Roughness'].default_value, n.inputs['Coat Weight'].default_value = rough, coat
    if brilho:
        n.inputs['Emission Color'].default_value, n.inputs['Emission Strength'].default_value = (*rgb, 1), brilho
    m.use_backface_culling = True
    return m


def malha(b, nome, verts, faces, mats, idx=None, angulo=40):
    me = bpy.data.meshes.new(nome)
    me.from_pydata([tuple(np.array(v) * b.z) for v in verts], [], faces)
    o = bpy.data.objects.new(nome, me)
    bpy.context.collection.objects.link(o)
    for m in mats:
        me.materials.append(m)
    if idx:
        me.polygons.foreach_set('material_index', idx)
    select([o])
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.normals_make_consistent(inside=False)
    bpy.ops.object.mode_set(mode='OBJECT')
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(angulo))
    return o


def casca(b, leve, rachada):
    """Seis placas sobrepostas em cúpula, com dentes na borda. Rachada: fenda em zigue-zague, metades abertas e um buraco."""
    rng = np.random.default_rng(7)
    n, nu, nv = 6, (12 if leve else 20), (2 if leve else 5)
    ys = np.linspace(-50, 74, n + 1)
    A, verts, faces, idx = 1.2, [], [], []
    fenda = rng.uniform(-.3, .3, n * nv + 2)

    def ponto(u, y, k, v, fora):
        f = math.sqrt(max(0, 1 - ((y - 11) / 68) ** 2))
        dente = 1 + (.24 * v) * smooth(.8, 1, abs(u) / A)
        r = fora + 5.5 * v ** 1.6  # cada placa sobe até a borda de trás e cobre a próxima
        r += 7 * smooth(.45, 1, v) * math.exp(-(u / .11) ** 2) * f  # espinho no dorso
        return np.array([(34 * f ** .8 + r) * dente * sin(u), y, 5 + (31 * f + r) * cos(u)])
    for k in range(n):
        lados = [(-A, A)] if not rachada else [(-A, None), (None, A)]
        for h, (u0, u1) in enumerate(lados):
            if rachada and (k, h) in ((2, 1), (4, 0)):
                continue  # placas que caíram
            i0 = len(verts)
            m = nu if not rachada else nu // 2
            hinge = np.array([(1 if h else -1) * 31, 0, 14.])
            abre = (.13 + .12 * rng.random()) * (1 if h else -1)
            for fora in (0, -2.2):
                for j in range(nv + 1):
                    v = j / nv
                    y = ys[k] + (ys[k + 1] - ys[k] + 5) * v
                    meio = fenda[k * nv + j]
                    a, z = (u0 if u0 is not None else meio + .05), (u1 if u1 is not None else meio - .05)
                    for i in range(m + 1):
                        q = ponto(a + (z - a) * i / m, min(y, 76), k, v, fora)
                        if rachada:
                            q = (rot(roll=abre) @ (q - hinge)) + hinge
                        verts.append(q)
            L, off = m + 1, (nv + 1) * (m + 1)
            at = lambda j, i, c: i0 + c * off + j * L + i
            for j in range(nv):
                for i in range(m):
                    faces += [(at(j, i, 0), at(j, i + 1, 0), at(j + 1, i + 1, 0), at(j + 1, i, 0)),
                              (at(j, i, 1), at(j + 1, i, 1), at(j + 1, i + 1, 1), at(j, i + 1, 1))]
                    idx += [int(j == nv - 1 and nv > 2), 1]
                for i in (0, m):
                    faces.append((at(j, i, 0), at(j + 1, i, 0), at(j + 1, i, 1), at(j, i, 1)))
                    idx.append(1)
            for i in range(m):
                for j in (0, nv):
                    faces.append((at(j, i, 0), at(j, i + 1, 0), at(j, i + 1, 1), at(j, i, 1)))
                    idx.append(1)
    ferro = bpy.data.materials.get('casca') or material('casca', (.055, .062, .075), .34, .8)
    ferro.node_tree.nodes['Principled BSDF'].inputs['Metallic'].default_value = .55
    borda = bpy.data.materials.get('casca_borda') or material('casca_borda', (.30, .19, .085), .5, .2)
    o = malha(b, 'casca_rachada' if rachada else 'casca_inteira', verts, faces, [ferro, borda], idx, 34)
    if rachada:  # carne clara no vão, para ler "aberta" de longe
        v2, f2 = esfera(8 if leve else 18, 6 if leve else 12, lambda d: V(0, 13, 13) + d * V(24, 52, 17))
        c = malha(b, 'carne', v2, f2, [bpy.data.materials.get('carne') or material('carne', (.62, .30, .20), .45, .5)])
        o = join([o, c], 'casca_rachada')
    return o


def esfera(nu, nv, fn):
    verts = [fn(V(0, 0, 1))]
    for j in range(1, nv):
        for i in range(nu):
            a, e = TAU * i / nu, pi * j / nv
            verts.append(fn(V(sin(e) * cos(a), sin(e) * sin(a), cos(e))))
    verts.append(fn(V(0, 0, -1)))
    at = lambda j, i: 1 + (j - 1) * nu + i % nu
    faces = [(0, at(1, i), at(1, i + 1)) for i in range(nu)] + [(len(verts) - 1, at(nv - 1, i + 1), at(nv - 1, i)) for i in range(nu)]
    faces += [(at(j, i), at(j + 1, i), at(j + 1, i + 1), at(j, i + 1)) for j in range(1, nv - 1) for i in range(nu)]
    return verts, faces


def bolsa(b, leve):
    """Bolsa de gás com verrugas. Base murcha e enrugada, shape key inflada."""
    rng = np.random.default_rng(3)
    dirs = [unit(V(rng.normal(), rng.normal(), abs(rng.normal()) * .9 + .1)) for _ in range(15)]
    tam = rng.uniform(.10, .2, 15)
    nu, nv = (14, 9) if leve else (44, 28)
    calor = lambda d: sum(h * math.exp(-((1 - d @ w) / .028)) for w, h in zip(dirs, tam))

    def cheia(d):
        bico = .35 * max(0, d[1]) ** 9
        return V(0, 23, 27) + d * V(33, 41, 29) * (1 + calor(d) + bico)

    def murcha(d):
        rug = .10 * sin(7 * math.atan2(d[1], d[0]) + 4 * d[2]) + .07 * sin(13 * d[1] + 5 * d[0])
        return V(0, 20, 13.5) + d * V(25, 39, 9.5) * (1 + rug * (1 - d[2] ** 4) + .35 * calor(d))
    v0, faces = esfera(nu, nv, murcha)
    v1, _ = esfera(nu, nv, cheia)
    verde = bpy.data.materials['chitin'].copy()  # cor por vértice, para a verruga não ficar quadriculada
    verde.name = 'bolsa_toxica'
    pinta(verde, (1, 1, 1))
    verde.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = .24
    dv, _ = esfera(nu, nv, lambda d: d)
    o = malha(b, 'bolsa', v0, faces, [verde], None, 180)
    cor = o.data.color_attributes.new('Color', 'FLOAT_COLOR', 'CORNER')
    for li in o.data.loops:
        d = dv[li.vertex_index]
        q = smooth(.03, .15, calor(d))
        baixo = 1 - smooth(-.6, .5, d[2])
        c = V(.10, .36, .015) * (1 - q) + V(.62, .72, .05) * q
        cor.data[li.index].color = (*(c * (1 - .65 * baixo)), 1)
    uv = o.data.uv_layers.new(name='UVMap')  # o Godot exige UV para importar malha com shape key
    for li in o.data.loops:
        d = dv[li.vertex_index]
        uv.data[li.index].uv = (math.atan2(d[1], d[0]) / TAU + .5, d[2] * .5 + .5)
    o.shape_key_add(name='Basis')
    k = o.shape_key_add(name='inflada')
    for i, v in enumerate(v1):
        k.data[i].co = tuple(v * b.z)
    k.value = 1  # estado inicial do jogo
    return o


# ---------------------------------------------------------------- montagem
def armadura(b):
    arm = bpy.data.objects.new('Armature', bpy.data.armatures.new(f'{b.nome}_rig'))
    bpy.context.collection.objects.link(arm)
    select([arm])
    bpy.ops.object.mode_set(mode='EDIT')
    for n, (pai, h, t) in b.bones.items():
        e = arm.data.edit_bones.new(n)
        e.head, e.tail = h, t
        e.align_roll(Vector((0, 0, 1)) if abs(unit(t - h)[2]) < .9 else Vector((1, 0, 0)))
        if pai:
            e.parent = arm.data.edit_bones[pai]
        e.use_deform = n != 'root'
    bpy.ops.object.mode_set(mode='OBJECT')
    for pb in arm.pose.bones:
        pb.rotation_mode = 'QUATERNION'
    return arm


def anima(b, arm, P, W, clips, catalogo=CLIPS):
    arm.animation_data_create()
    rest = {n: arm.data.bones[n].matrix_local.copy() for n in b.names}
    corpo = (W[:, [i for n, i in b.idx.items() if n in b.APOIO or n.startswith('wing')]].sum(1) > .5)
    for clip in clips:
        T = catalogo[clip]['duration_s']
        act = bpy.data.actions.new(clip)
        act.use_fake_user = True
        arm.animation_data.action = act
        prev, lows = {}, []
        n_frames = round(T * FPS)
        for f in range(n_frames + 1):
            p = getattr(b, clip)(f / FPS, T)
            D, H = b.solve(p)
            Q = b.skin(P, W, D, H)[:, 2]
            if p['ground'][0] == 0 and Q[corpo].min() < .0004:  # barriga não atravessa o piso: o corpo sobe, as patas ficam
                p['off'][2] += .0004 - Q[corpo].min()
                D, H = b.solve(p)
                Q = b.skin(P, W, D, H)[:, 2]
            if p['ground'][0] > 0:  # rolando ou de costas: o corpo encosta, as antenas não seguram
                dz = (Q[corpo].min() - p['up'][0]) * min(p['ground'][0], 1)
                for n in b.names[1:]:
                    H[n] = H[n] - V(0, 0, dz)
                Q = Q - dz
            lows.append(Q[corpo].min())
            S = {}
            for n in b.names:
                m = Matrix(D[n].tolist()).to_4x4()
                m.translation = Vector(H[n] - D[n] @ b.head[n])
                S[n] = m
                if n == 'root':
                    continue
                loc, q, sc = ((S[b.bones[n][0]] @ rest[n]).inverted() @ (m @ rest[n])).decompose()
                pb = arm.pose.bones[n]
                if n in prev and q.dot(prev[n]) < 0:
                    q.negate()
                prev[n] = q
                pb.rotation_quaternion = q
                pb.keyframe_insert('rotation_quaternion', frame=f)
                if n in b.DESLOCA:
                    pb.location = loc
                    pb.keyframe_insert('location', frame=f)
                if n.startswith('wing_b'):
                    pb.scale = sc
                    pb.keyframe_insert('scale', frame=f)
        tr = arm.animation_data.nla_tracks.new()
        tr.name = clip
        tr.strips.new(clip, 0, act).name = clip
        tr.mute = True
        print(f'CLIP {b.nome} {clip:8s} {n_frames:3d} quadros, corpo entre {min(lows) * 1000:.1f} e {max(lows) * 1000:.1f} mm do chão')
    arm.animation_data.action = None
    for pb in arm.pose.bones:
        pb.matrix_basis = Matrix()


def monta(nome, leve):
    b = Barata(nome)
    partes = carrega(b, leve)
    corpo = join(partes, nome)
    objs = [corpo]
    if b.t.get('peca') == 'casca':
        objs += [casca(b, leve, False), casca(b, leve, True)]
    if b.t.get('peca') == 'bolsa':
        objs.append(bolsa(b, leve))
    arm = armadura(b)
    W = np.zeros((len(corpo.data.vertices), len(b.names)))
    gi = {g.index: b.idx[g.name] for g in corpo.vertex_groups}
    for v in corpo.data.vertices:
        for g in v.groups:
            W[v.index, gi[g.group]] = g.weight
    P = coords(corpo.data)
    for o in objs[1:]:
        g = o.vertex_groups.new(name='body')
        g.add(range(len(o.data.vertices)), 1, 'REPLACE')
        q = np.array([v.co for v in (o.data.shape_keys.key_blocks['inflada'].data if o.data.shape_keys else o.data.vertices)])
        w = np.zeros((len(q), len(b.names)))
        w[:, b.idx['body']] = 1
        if o.name != 'casca_rachada':
            P, W = np.vstack([P, q]), np.vstack([W, w])
    for o in objs:
        o.parent = arm
        o.modifiers.new('Armature', 'ARMATURE').object = arm
    spec = json.loads((REPO / 'specs/data/enemies.json').read_text(encoding='utf8'))['enemies']
    clips = next(e['animation_clips'] for e in spec if e['model'] == f'{nome}.glb')
    n = 1 if len(P) < 4000 else 3
    anima(b, arm, P[::n], W[::n], clips)
    path = OUT / f"{nome}{'_mobile' if leve else ''}.glb"
    export(arm, objs, path, morph=True)
    print(f"GLB {path.name}: {' + '.join(f'{o.name} {tri_count(o)}' for o in objs)} tris, {len(b.names)} ossos, {path.stat().st_size / 1e6:.2f} MB")


if __name__ == '__main__':
    try:
        args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
        nomes = [a for a in args if not a.startswith('--')] or list(TIPOS)
        for nome in nomes:
            for leve in ([False] if '--rapido' in args else [False, True]):
                monta(nome, leve)
    except Exception:
        import traceback
        traceback.print_exc()
        sys.exit(1)  # o Blender devolve 0 mesmo com erro de script
