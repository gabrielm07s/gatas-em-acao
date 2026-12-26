"""Dona Baratona, a Rainha do Ralo: modelo, esqueleto, clips e GLBs para o Godot.

Uso, na raiz do repositório:
  blender --background --factory-startup --python v2/assets_src/enemies/dona_baratona.py -- [--rapido]

Tudo em metros, feito por código. Frente em -Y no Blender, +Z no GLB. Lado L em +X.
Malhas do GLB: corpo (com shape key inflada), coroa, carapaca_inteira, carapaca_rachada e asas (com inflada).
"""
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.dont_write_bytecode = True
from baratas import CLIPS, OUT, REPO, anima, armadura, pinta  # noqa: E402
from gata import V, bump, coords, export, frame, ik, rot, select, smooth, track, tri_count, unit  # noqa: E402

sin, cos, pi, TAU = math.sin, math.cos, math.pi, math.tau
SIDES = (('l', 1), ('r', -1))
LEGS = [('m', 'l', 1), ('m', 'r', -1), ('b', 'l', 1), ('b', 'r', -1)]
FASE = {('m', 'l'): 0, ('b', 'r'): 0, ('m', 'r'): .5, ('b', 'l'): .5}
# quadril, joelho, tornozelo
PERNAS = {'m': [(.10, -.02, .28), (.30, -.10, .43), (.34, -.21, .078)], 'b': [(.10, .09, .28), (.35, .20, .42), (.37, .42, .078)]}
OLHO, R_OLHO, BOCA_Z = V(.053, -.366, .636), .045, .560
EIXO_JAW = V(0, -.255, .556)
# Roxo-ameixa e lilás: inseto de fantasia, sem tom de pele humano
VINHO, ESCURO, CLARO, AMBAR = V(.095, .014, .105), V(.024, .005, .034), V(.56, .42, .30), V(.50, .20, .42)
PELE, BATOM, SOMBRA, OURO, PRATA = V(.21, .050, .235), V(.66, .008, .085), V(.01, .33, .38), V(.80, .47, .10), V(.62, .63, .66)
FESTA, CABELO = V(.62, .02, .26), V(.60, .50, .70)
TAMPAS = [V(.62, .02, .02), V(.75, .42, .06), V(.02, .26, .09), V(.02, .13, .42), V(.60, .61, .63), V(.62, .20, .02)]


class Baratona:
    APOIO = ('body', 'abdomen', 'abdomen_tip', 'chest', 'neck', 'head')
    DESLOCA = ('body', 'coroa', 'brow_l', 'brow_r', 'lip_l', 'lip_r')
    nome = 'dona_baratona'

    def __init__(self):
        B = {'root': (None, V(0, 0, 0), V(0, 0, .15)), 'body': ('root', V(0, .05, .33), V(0, .2, .33)),
             'abdomen': ('body', V(0, .10, .33), V(0, .45, .31)), 'abdomen_tip': ('abdomen', V(0, .48, .31), V(0, .80, .27)),
             'chest': ('body', V(0, -.02, .345), V(0, -.19, .45)), 'neck': ('chest', V(0, -.215, .485), V(0, -.24, .55)),
             'head': ('neck', V(0, -.245, .555), V(0, -.28, .72)), 'jaw': ('head', EIXO_JAW, V(0, -.39, .545)),
             'coroa': ('head', V(0, -.262, .768), V(0, -.262, .83))}
        for s, k in SIDES:
            m = V(k, 1, 1)
            o = OLHO * m
            B[f'eye_{s}'] = ('head', o, o + V(0, -.05, 0))
            B[f'lid_up_{s}'] = ('head', o, o + V(0, -.04, .04))
            B[f'lid_low_{s}'] = ('head', o, o + V(0, -.04, -.04))
            B[f'brow_{s}'] = ('head', V(k * .058, -.385, .694), V(k * .10, -.375, .694))
            B[f'lip_{s}'] = ('head', V(k * .046, -.378, BOCA_Z), V(k * .070, -.36, BOCA_Z))
            A = self.antena(k)
            B[f'antenna_{s}'] = ('head', A[0], A[2])
            B[f'antenna_mid_{s}'] = (f'antenna_{s}', A[2], A[3])
            B[f'antenna_tip_{s}'] = (f'antenna_mid_{s}', A[3], A[5])
            B[f'arm_{s}'] = ('chest', V(.115, -.155, .435) * m, V(.255, -.12, .335) * m)
            B[f'fore_{s}'] = (f'arm_{s}', V(.255, -.12, .335) * m, V(.285, -.30, .345) * m)
            B[f'hand_{s}'] = (f'fore_{s}', V(.285, -.30, .345) * m, V(.29, -.37, .35) * m)
            B[f'wing_{s}'] = ('body', V(k * .05, .0, .505), V(k * .12, .35, .53))
            B[f'wing_b_{s}'] = ('body', V(k * .07, .05, .50), V(k * .35, .2, .50))
        B['shell'] = ('abdomen', V(0, .10, .45), V(0, .4, .5))
        for a, s, k in LEGS:
            h, j, t = (V(k * x, y, z) for x, y, z in PERNAS[a])
            B[f'leg_{a}_{s}'] = ('body', h, j)
            B[f'shin_{a}_{s}'] = (f'leg_{a}_{s}', j, t)
            B[f'foot_{a}_{s}'] = (f'shin_{a}_{s}', t, t + V(0, -.08, -.05))
        self.bones, self.names = B, list(B)
        self.idx = {n: i for i, n in enumerate(self.names)}
        self.head = {n: b[1] for n, b in B.items()}
        self.tips = np.stack([self.head[f'foot_{a}_{s}'] for a, s, _ in LEGS])

    @staticmethod
    def antena(k):
        return np.array([(.040, -.350, .700), (.10, -.42, .765), (.19, -.44, .80), (.30, -.36, .79), (.38, -.20, .71), (.42, -.04, .61)]) * V(k, 1, 1)

    # ------------------------------------------------------------ pose
    def rest(self):
        z = lambda: V(0, 0, 0)
        p = {n: z() for n in ('off', 'body', 'abdomen', 'abdomen_tip', 'chest', 'neck', 'head', 'coroa', 'coroa_off', 'eye', 'roll', 'asa')}
        p |= {n: V(0) for n in ('jaw', 'boca', 'hold', 'ground', 'up', 'fundo')}
        p |= {'dobra': V(1), 'lid': V(.33, .33), 'lidlow': V(.1, .1), 'feet': self.tips.copy(), 'pe': np.zeros(4)}
        for s, k in SIDES:
            p |= {f'brow_{s}': V(0, 0), f'arm_{s}': V(k * .285, -.30, .345), f'cot_{s}': V(k, .3, -.5), f'pulso_{s}': z(), f'ant_{s}': z(), f'ant2_{s}': z()}
        return p

    def pose(self, base=None, **kw):
        """arm, cot, pulso, ant, ant2 e brow valem para os dois lados, espelhados."""
        p = {k: v.copy() for k, v in (base or self.rest()).items()}
        for k, v in kw.items():
            v = np.atleast_1d(np.array(v, float))
            if k in ('arm', 'cot', 'pulso', 'ant', 'ant2', 'brow'):
                p[f'{k}_l'] = v.copy()
                p[f'{k}_r'] = v * {'arm': V(-1, 1, 1), 'cot': V(-1, 1, 1), 'brow': V(1, 1)}.get(k, V(1, -1, -1))
            else:
                assert k in p, k
                p[k] = np.full(2, v[0]) if k in ('lid', 'lidlow') and len(v) == 1 else v
        return p

    def solve(self, p):
        D, H, h = {'root': np.eye(3)}, {'root': V(0, 0, 0)}, self.head
        D['body'], H['body'] = rot(*p['body']), h['body'] + p['off']

        def fk(n, R=np.eye(3), d=V(0, 0, 0)):
            q = self.bones[n][0]
            H[n] = D[q] @ (h[n] - h[q] + d) + H[q]
            D[n] = D[q] @ R

        def limb(up, low, end, t, hint):
            s0, m0, e0 = h[up], h[low], h[end]
            u0 = unit(e0 - s0)
            n0 = np.cross(u0, unit((m0 - s0) - ((m0 - s0) @ u0) * u0))
            mid, tip, n1 = ik(H[up], t, np.linalg.norm(m0 - s0), np.linalg.norm(e0 - m0), hint)
            D[up] = frame(mid - H[up], n1) @ frame(m0 - s0, n0).T
            H[low], H[end] = mid, tip
            D[low] = frame(tip - mid, n1) @ frame(e0 - m0, n0).T
        for n in ('abdomen', 'abdomen_tip', 'chest', 'neck', 'head'):
            fk(n, rot(*p[n]))
        fk('shell')
        fk('jaw', rot(p['jaw'][0]))
        fk('coroa', rot(*p['coroa']), p['coroa_off'])
        for i, (s, k) in enumerate(SIDES):
            m = V(1, k, k)
            fk(f'eye_{s}', rot(p['eye'][0], p['eye'][1]))
            fk(f'lid_up_{s}', rot(1.12 * p['lid'][i]))
            fk(f'lid_low_{s}', rot(-.75 * p['lidlow'][i]))
            b = p[f'brow_{s}']
            fk(f'brow_{s}', rot(roll=-k * b[1]), V(0, 0, .02 * b[0]))
            fk(f'lip_{s}', d=V(k * (.006 * p['boca'][0] - .016 * p['jaw'][0]), 0, .013 * p['boca'][0] - .050 * p['jaw'][0]))
            fk(f'antenna_{s}', rot(*p[f'ant_{s}']))
            fk(f'antenna_mid_{s}', rot(*(.6 * p[f'ant2_{s}'])))
            fk(f'antenna_tip_{s}', rot(*p[f'ant2_{s}']))
            up, low, end = f'arm_{s}', f'fore_{s}', f'hand_{s}'
            fk(up)
            limb(up, low, end, D['chest'] @ (p[f'arm_{s}'] - h['chest']) + H['chest'], D['chest'] @ p[f'cot_{s}'])
            D[end] = D[low] @ rot(*p[f'pulso_{s}'])
            a, d = p['asa'], p['dobra'][0]  # (levanta, abre, torce)
            fk(f'wing_{s}', rot(yaw=-k * a[1]) @ rot(a[0]) @ rot(roll=-k * a[2]))
            fk(f'wing_b_{s}', rot(roll=-k * p['fundo'][0]) @ rot(yaw=k * .9 * d) * (1 - .95 * d))
        hold = p['hold'][0]
        for i, (a, s, k) in enumerate(LEGS):
            up, low, end = f'leg_{a}_{s}', f'shin_{a}_{s}', f'foot_{a}_{s}'
            fk(up)
            t = p['feet'][i]
            t = t * (1 - hold) + (D['body'] @ (t - h['body']) + H['body']) * hold
            limb(up, low, end, t, D['body'] @ V(k * .8, 0, 1))
            D[end] = (D['body'] if hold > .5 else np.eye(3)) @ rot(p['pe'][i])
        G, c = rot(*p['roll']), h['body']
        for n in self.names[1:]:
            H[n] = G @ (H[n] - c) + c + V(0, 0, p['up'][0])
            D[n] = G @ D[n]
        return D, H

    def skin(self, P, W, D, H):
        out = np.zeros_like(P)
        for n, j in self.idx.items():
            m = W[:, j] > 0
            out[m] += W[m, j, None] * ((P[m] - self.head[n]) @ D[n].T + H[n])
        return out

    # ------------------------------------------------------------ clips
    CINTURA = dict(arm=(.200, -.13, .315), cot=(1, .30, -1.1), pulso=(.9, 0, 0))

    def antenas(self, p, a, amp=1.):
        for s, k, q in (('l', 1, 0), ('r', -1, 1.6)):
            p[f'ant_{s}'] = p[f'ant_{s}'] + V(.10 * sin(a + q), .06 * k * sin(a + q), 0) * amp
            p[f'ant2_{s}'] = p[f'ant2_{s}'] + V(.16 * sin(a + q - .8), .12 * k * sin(a + q - .8), 0) * amp
        return p

    def pisca(self, p, t, c, w=.07):
        p['lid'] = p['lid'] + (1 - p['lid']) * bump(t, c, w)
        return p

    def idle(self, t, T):
        """Síndica à espera: mãos na cintura, salto batendo no chão, olhar de cima."""
        a = TAU * t / T
        p = self.pose(**self.CINTURA, off=(.012 * sin(a), 0, .004 * sin(2 * a)), body=(.0, .03 * sin(a), .035 * sin(a)),
                      chest=(-.04 + .02 * sin(2 * a), -.05 * sin(a), 0), head=(-.10 + .03 * sin(2 * a + .6), .16 * sin(a + .5), .09 * sin(a)),
                      abdomen=(.03 * sin(2 * a - .8), .07 * sin(a - .7), 0), abdomen_tip=(.05 * sin(2 * a - 1.4), .09 * sin(a - 1.2), 0),
                      eye=(.10, .2 * sin(a + .9)), boca=-.35, lid=.42, brow=(.35, -.12))
        bate = smooth(.05, .1, t / T) * (1 - smooth(.5, .56, t / T))
        p['pe'][1] = -.42 * bate * max(0, sin(TAU * 4 * t)) ** .7
        return self.antenas(self.pisca(p, t, .72 * T), a)

    def gait(self, t, T, step, lift, bob):
        ph = t / T
        p = {'off': V(0, 0, bob * cos(2 * TAU * ph)), 'feet': self.tips.copy(), 'pe': np.zeros(4)}
        duty = .58
        for i, (leg, s, k) in enumerate(LEGS):
            q = (ph + FASE[(leg, s)]) % 1
            if q < duty:
                p['feet'][i] += V(0, step * (q / duty - .5), 0)
            else:
                x = (q - duty) / (1 - duty)
                p['feet'][i] += V(-.02 * k * sin(pi * x), step * (.5 - smooth(0, 1, x)), lift * sin(pi * x))
                p['pe'][i] = .45 * sin(pi * x) * (1 - 1.4 * x)
        return p

    def walk(self, t, T):
        """Desfile: rebola, uma mão na cintura e a outra balançando."""
        a = TAU * t / T
        p = self.pose(**self.CINTURA, **self.gait(t, T, .22, .06, .010), body=(0, .07 * sin(a), .07 * cos(a)), abdomen=(0, .16 * sin(a - .7), 0),
                      abdomen_tip=(0, .18 * sin(a - 1.3), 0), chest=(-.07, -.10 * sin(a), -.05 * cos(a)), head=(-.10, .05 * sin(a), -.04 * cos(a)),
                      boca=.35, lid=.42, brow=(.4, -.1))
        p['arm_r'], p['cot_r'], p['pulso_r'] = V(-.30, -.27 + .07 * sin(a), .40 + .02 * cos(2 * a)), V(-1, .3, -.6), V(-.7, .3 * sin(a), 0)
        return self.antenas(p, a, .8)

    # Bulldozer: corpo baixo, testa à frente
    ARIETE = dict(body=(.10, 0, 0), chest=(.42, 0, 0), neck=(-.10, 0, 0), head=(-.18, 0, 0), arm=(.24, -.05, .30), cot=(1, .7, .4), pulso=(.4, 0, 0),
                  ant=(-.5, -.5, 0), jaw=.12, boca=-.8, lid=.45, lidlow=.5, brow=(-.5, .45), eye=(-.15, 0, 0))

    def run(self, t, T):
        a = TAU * t / T
        p = self.pose(**self.ARIETE, **self.gait(t, T, .30, .08, .014))
        p['off'] = p['off'] + V(0, -.02, -.035)
        p['body'] = p['body'] + V(.03 * sin(2 * a), .05 * sin(a), .04 * cos(a))
        p['abdomen'] = V(.05 * sin(2 * a - 1), .10 * sin(a - .8), 0)
        return self.antenas(p, a, .8)

    def charge(self, t, T):
        s = self
        fim = s.run(0, .3)
        arma = s.pose(off=(0, .07, -.02), body=(-.05, 0, 0), chest=(.15, 0, 0), head=(-.05, 0, 0), arm=(.27, -.10, .30), cot=(1, .7, .4), lid=.5, lidlow=.5,
                      brow=(-.5, .5), boca=-.8, jaw=.1, ant=(-.5, -.5, 0))
        p = track([(0, s.pose(**s.CINTURA)), (.18, arma), (.72, arma), (T, fim)])(t)
        k = smooth(.15, .22, t) * (1 - smooth(.68, .75, t))
        c = max(0, sin(TAU * (t - .18) / .27))  # raspa o salto no chão, como touro
        p['feet'][1] += V(0, .10 * sin(TAU * (t - .18) / .27 + pi), .05 * c) * k
        p['pe'][1] += .5 * c * k
        p['off'] = p['off'] + V(.004 * sin(TAU * 13 * t), 0, 0) * k
        return s.antenas(p, TAU * 3 * t, .5 * k)

    def roar(self, t, T):
        s = self
        puxa = s.pose(off=(0, .03, -.03), body=(.04, 0, 0), chest=(.16, 0, 0), head=(.30, 0, 0), arm=(.16, -.24, .42), cot=(1, .4, -.6), lid=.8, brow=(-.6, .5), boca=-.8)
        berro = s.pose(off=(0, -.02, .035), body=(-.10, 0, 0), chest=(-.30, 0, 0), head=(-.12, 0, 0), arm=(.36, -.27, .62), cot=(1, .5, -.3), pulso=(-.5, 0, 0),
                       jaw=.62, boca=-.6, lid=0., lidlow=.25, brow=(.2, .5), ant=(-.35, .5, 0), abdomen=(-.12, 0, 0))
        p = track([(0, s.pose(**s.CINTURA)), (.28, puxa), (.36, puxa), (.5, berro), (1.08, berro), (T, s.pose(**s.CINTURA))])(t)
        k = smooth(.42, .52, t) * (1 - smooth(1.0, 1.12, t))
        p['head'] = p['head'] + V(.03 * sin(TAU * 19 * t), .09 * sin(TAU * 7 * t), .03 * sin(TAU * 15 * t)) * k
        p['jaw'] = p['jaw'] + .06 * sin(TAU * 16 * t) * k
        p['coroa'] = p['coroa'] + V(.06 * sin(TAU * 14 * t), 0, .08 * sin(TAU * 11 * t)) * k
        return s.antenas(p, TAU * 9 * t, .9 * k)

    def stomp(self, t, T):
        s = self
        sobe = s.pose(off=(0, .10, .05), body=(-.34, 0, 0), chest=(-.12, 0, 0), head=(.32, 0, 0), arm=(.34, -.24, .60), cot=(1, .5, -.3), pulso=(-.5, 0, 0),
                      jaw=.25, boca=-.6, lid=.15, brow=(0, .5), ant=(-.3, .4, 0))
        bate = s.pose(off=(0, -.03, -.045), body=(.09, 0, 0), chest=(.20, 0, 0), head=(-.12, 0, 0), arm=(.28, -.30, .26), cot=(1, .3, .4), pulso=(.5, 0, 0),
                      jaw=.4, boca=-.7, lid=.1, brow=(-.4, .6), ant=(.4, -.2, 0))
        for i, k in ((0, 1), (1, -1)):
            sobe['feet'][i], sobe['pe'][i] = V(k * .27, -.30, .34), .35
        p = track([(0, s.pose(**s.CINTURA)), (.38, sobe), (.5, sobe), (.6, bate), (.7, bate), (T, s.pose(**s.CINTURA))])(t)
        p['abdomen'] = p['abdomen'] + V(.10, 0, 0) * bump(t, .68, .09) - V(.08, 0, 0) * bump(t, .5, .1)
        return s.antenas(p, TAU * 2 * t, .4)

    def stunned(self, t, T):
        a = TAU * t / T
        p = self.pose(off=(.03 * sin(a), .015 * cos(a), -.05), body=(.05 * cos(a), .05 * sin(a), .10 * sin(a)), chest=(.10 + .06 * cos(a - .5), 0, .10 * sin(a - .5)),
                      head=(.10 + .14 * cos(a - 1), .16 * sin(a - 1), .20 * sin(a - 1)), abdomen=(.05 * cos(a - .8), .08 * sin(a - .8), 0),
                      arm=(.27, -.26 + .02 * sin(a), .22), cot=(1, .5, .2), pulso=(.8, 0, 0), jaw=.22 + .06 * sin(2 * a), boca=-.3, lid=(.62, .30), lidlow=.2,
                      brow=(.6, -.5), eye=(.35 * cos(a), .4 * sin(a), 0), ant=(.22, .3, 0), ant2=(.06, .1, 0), coroa=(0, 0, .22 + .05 * sin(a)))
        return self.antenas(p, a, 1.)

    # voo: no lugar, com folga para as patas. A altura é do jogo
    def voo(self, t, **kw):
        b = sin(TAU * t / .2)
        base = dict(off=(0, 0, .16 - .012 * b), body=(-.20, 0, 0), chest=(.02, 0, 0), head=(.12, 0, 0), abdomen=(.10 + .03 * b, 0, 0), abdomen_tip=(.12, 0, 0),
                    asa=(.55 + .06 * b, .95, .25), fundo=.35 + .55 * b, dobra=0, hold=1, arm=(.25, -.27, .47), cot=(1, .5, -.4), pulso=(-.4, 0, 0), boca=.4, lid=.3, brow=(.3, .15),
                    ant=(-.25, -.2, 0))
        p = self.pose(**(base | kw))
        for i, (leg, s, k) in enumerate(LEGS):
            p['feet'][i] = V(k * .17, -.12 if leg == 'm' else .26, .10)
            p['pe'][i] = .75
        return p

    def fly(self, t, T):
        return self.antenas(self.voo(t), TAU * t / T, .25)

    def _bate(self, p, t, k=1.):
        """Soma a batida de asa a uma pose-chave interpolada."""
        b = sin(TAU * t / .2) * k
        p['asa'], p['fundo'] = p['asa'] + V(.06 * b, 0, 0), p['fundo'] + .55 * b
        p['off'] = p['off'] - V(0, 0, .012 * b)
        return p

    def fly_attack(self, t, T):
        s, z = self, .05  # z: instante com a batida em zero
        base = s.voo(0)
        arma = s.voo(0, off=(0, .10, .22), body=(-.55, 0, 0), chest=(-.1, 0, 0), head=(.45, 0, 0), arm=(.30, -.22, .62), pulso=(-.8, 0, 0), jaw=.15, boca=-.6, lid=.45, lidlow=.4, brow=(-.4, .5))
        mergulho = s.voo(0, off=(0, -.16, .10), body=(.34, 0, 0), chest=(.10, 0, 0), head=(-.35, 0, 0), arm=(.13, -.46, .40), cot=(1, .1, -.3), pulso=(.3, 0, 0), jaw=.55, boca=-.6,
                         lid=0., lidlow=.3, brow=(0, .6), asa=(.35, .75, .1), abdomen=(-.15, 0, 0))
        p = track([(0, base), (.35, arma), (.8, arma), (1.0, mergulho), (1.14, mergulho), (T, base)])(t)
        p = s._bate(p, t)
        k = smooth(.3, .4, t) * (1 - smooth(.76, .82, t))
        p['off'] = p['off'] + V(.006 * sin(TAU * 11 * t), 0, 0) * k
        return s.antenas(p, TAU * t / .2, .25)

    def cap_rain(self, t, T):
        s = self
        base = s.voo(0)
        junta = s.voo(0, chest=(.22, 0, 0), head=(.10, 0, 0), arm=(.07, -.33, .43), cot=(1, .2, -.5), pulso=(.6, -.5, 0), lid=.55, boca=.9, brow=(.3, .3), off=(0, .02, .12))
        joga = s.voo(0, chest=(-.28, 0, 0), head=(-.05, 0, 0), arm=(.38, -.25, .64), cot=(1, .5, -.3), pulso=(-.9, 0, 0), jaw=.5, boca=.9, lid=.05, brow=(.6, .3), off=(0, .02, .22),
                     abdomen=(.25, 0, 0))
        p = s._bate(track([(0, base), (.35, junta), (.85, junta), (1.0, joga), (1.2, joga), (T, base)])(t), t)
        k = smooth(.3, .4, t) * (1 - smooth(.8, .88, t))  # chacoalha as tampinhas nas mãos
        for q in 'lr':
            p[f'arm_{q}'] = p[f'arm_{q}'] + V(0, 0, .022 * sin(TAU * 9 * t)) * k
        p['roll'] = p['roll'] + V(0, .10 * sin(TAU * 2.5 * t), 0) * k
        return s.antenas(p, TAU * t / .2, .25)

    def costas(self, t, T):
        a = TAU * t / T
        p = self.pose(roll=(-.15, 0, pi + .10 * sin(a)), ground=1, hold=1, chest=(.54, 0, 0), neck=(.2, 0, 0), head=(.16, .14 * sin(a), 0), abdomen=(.03 * sin(2 * a), 0, 0),
                      jaw=.30 + .10 * sin(2 * a), boca=-.7, lid=.05, lidlow=0., brow=(.9, -.45), ant=(-.2, .3, 0), eye=(-.2, .3 * sin(a), 0), coroa=(0, 0, .3))
        for i, (leg, s, k) in enumerate(LEGS):
            q = 2 * a + i * 1.7
            p['feet'][i] = V(k * (.27 + .05 * sin(q)), (-.12 if leg == 'm' else .30) + .09 * cos(q), .03 + .05 * sin(q + 1))
            p['pe'][i] = .4 * sin(q)
        for s, k in SIDES:
            q = 2 * a + (0 if k > 0 else pi)
            p[f'arm_{s}'], p[f'cot_{s}'] = V(k * (.27 + .03 * cos(q)), -.33 + .05 * sin(q), .28 + .06 * cos(q)), V(k, .4, .2)
        return self.antenas(p, a, .8)

    flipped = costas

    def fall(self, t, T):
        s = self
        voo, chao = s.voo(0), s.costas(0, 1.2)
        susto = s.voo(0, off=(0, 0, .22), body=(-.35, 0, 0), arm=(.36, -.25, .58), jaw=.6, boca=-.7, lid=0., brow=(1, -.5), asa=(.9, .8, .3), fundo=1.0)
        gira = s.pose(chao, roll=(.15, 0, 2.2), up=.16)
        p = track([(0, voo), (.16, susto), (.36, gira), (.5, chao), (T, chao)])(t)
        p['up'] = p['up'] + .05 * max(0, sin(pi * min(max(t - .5, 0) / .2, 1)))  # quica uma vez
        k = smooth(.55, .7, t)
        vivo = s.costas(max(0, t - T), 1.2)
        for q in ('feet',):
            p[q] = p[q] + .03 * np.sin(TAU * 4 * t + np.arange(4))[:, None] * (1 - smooth(.8, T, t)) * k
        p['jaw'] = p['jaw'] * (1 - bump(t, .52, .08)) + .7 * bump(t, .52, .08)
        p['dobra'] = p['dobra'] * (1 - smooth(.3, .5, t)) + vivo['dobra'] * smooth(.3, .5, t)
        return s.antenas(p, TAU * 2 * t, .6 * (1 - smooth(.8, T, t)))

    def summon(self, t, T):
        """Bate palma duas vezes e aponta: "Portaria!" """
        s = self
        abre = s.pose(arm=(.20, -.33, .50), cot=(1, .3, -.6), pulso=(-.3, -.4, 0), chest=(-.12, 0, 0), head=(-.18, 0, 0), lid=.45, brow=(.6, .1), boca=-.3)
        fecha = s.pose(abre, arm=(.035, -.36, .50))
        aponta = s.pose(chest=(.06, -.10, 0), head=(-.10, -.12, 0), jaw=.55, boca=-.5, lid=.05, brow=(0, .5), off=(0, -.03, -.01), body=(.04, 0, 0), ant=(-.3, .2, 0), **s.CINTURA)
        aponta['arm_r'], aponta['cot_r'], aponta['pulso_r'] = V(-.17, -.47, .50), V(-1, .2, -.4), V(0, 0, 0)
        alto = s.pose(aponta, chest=(-.16, .10, 0), jaw=.2)
        alto['arm_r'], alto['cot_r'] = V(-.30, -.20, .70), V(-1, .5, -.2)
        fim = s.pose(**s.CINTURA)
        p = track([(0, fim), (.16, abre), (.24, fecha), (.33, abre), (.41, fecha), (.62, alto), (.8, aponta), (1.15, aponta), (T, fim)])(t)
        return s.antenas(p, TAU * 2 * t, .5)

    def gas_burst(self, t, T):
        """Prende o fôlego, treme inteira e solta tudo."""
        s = self
        segura = s.pose(off=(0, .03, -.06), body=(.12, 0, 0), chest=(.10, 0, 0), head=(.10, 0, 0), abdomen=(-.28, 0, 0), abdomen_tip=(-.22, 0, 0), arm=(.17, -.21, .37), cot=(1, .6, .2),
                        pulso=(.6, .5, 0), boca=-1, lid=.95, lidlow=.6, brow=(-.7, .55), ant=(-.6, .1, 0))
        solta = s.pose(off=(0, -.04, .02), body=(.16, 0, 0), chest=(-.42, 0, 0), head=(-.20, 0, 0), abdomen=(-.42, 0, 0), abdomen_tip=(-.38, 0, 0), arm=(.37, -.20, .55), cot=(1, .5, -.3),
                       pulso=(-.6, 0, 0), jaw=.5, boca=.6, lid=.05, brow=(1, -.3), ant=(.1, .5, 0))
        alivio = s.pose(**s.CINTURA, head=(-.15, 0, .10), boca=1, lid=.75, brow=(.8, -.2))
        p = track([(0, s.pose(**s.CINTURA)), (.35, segura), (1.1, segura), (1.2, solta), (1.4, solta), (1.62, alivio), (T, s.pose(**s.CINTURA))])(t)
        k = smooth(.3, .5, t) * (.4 + .6 * smooth(.5, 1.1, t)) * (1 - smooth(1.12, 1.18, t))
        p['off'] = p['off'] + V(.007 * sin(TAU * 17 * t), 0, .004 * sin(TAU * 23 * t)) * k
        p['head'] = p['head'] + V(0, .04 * sin(TAU * 15 * t), .03 * sin(TAU * 19 * t)) * k
        j = bump(t, 1.3, .13)
        p['abdomen_tip'] = p['abdomen_tip'] + V(0, .12 * sin(TAU * 13 * t), 0) * j
        return s.antenas(p, TAU * 6 * t, .4 * k)

    def tantrum(self, t, T):
        """Chilique: treme até 0,7 s e depois sapateia esmurrando o ar."""
        s = self
        ferve = s.pose(off=(0, .02, -.03), chest=(.12, 0, 0), head=(.14, 0, 0), arm=(.20, -.27, .37), cot=(1, .5, .1), pulso=(.6, 0, 0), boca=-1, lid=.6, lidlow=.6, brow=(-.7, .6), ant=(-.6, .2, 0))
        surta = s.pose(off=(0, 0, .015), chest=(-.12, 0, 0), head=(-.12, 0, 0), arm=(.29, -.31, .50), cot=(1, .5, -.2), jaw=.5, boca=-.7, lid=.0, lidlow=.3, brow=(0, .6), ant=(-.2, .4, 0))
        p = track([(0, s.pose(**s.CINTURA)), (.25, ferve), (.66, ferve), (.78, surta), (1.9, surta), (T, s.pose(**s.CINTURA))])(t)
        k = smooth(.2, .3, t) * (1 - smooth(.64, .7, t))
        p['off'] = p['off'] + V(.008 * sin(TAU * 15 * t), 0, 0) * k
        k = smooth(.7, .82, t) * (1 - smooth(1.86, 2.0, t))
        w = TAU * 4 * (t - .7)
        for i, (leg, q, x) in enumerate(LEGS):
            u = sin(w + (0 if FASE[(leg, q)] == 0 else pi))
            p['feet'][i] += V(0, 0, .11 * max(0, u)) * k
            p['pe'][i] += .3 * max(0, u) * k
        for q, x in SIDES:
            p[f'arm_{q}'] = p[f'arm_{q}'] + V(0, -.03 * sin(w), .12 * sin(w + (0 if x > 0 else pi))) * k
        p['off'] = p['off'] + V(.012 * sin(w), 0, .012 * abs(cos(w))) * k
        p['body'] = p['body'] + V(0, .05 * sin(w / 2), .07 * sin(w)) * k
        p['head'] = p['head'] + V(.05 * cos(2 * w), .30 * sin(w / 2 + .4), .14 * sin(w - .5)) * k
        p['abdomen'] = p['abdomen'] + V(.06 * sin(2 * w), .14 * sin(w - .8), 0) * k
        p['jaw'] = p['jaw'] + .12 * sin(2 * w) * k
        p['coroa'] = p['coroa'] + V(.05 * sin(2 * w), 0, .10 * sin(w - 1)) * k
        return s.antenas(p, w, .9 * k)

    def hurt(self, t, T):
        s = self
        dor = s.pose(off=(0, .06, -.02), body=(-.08, 0, .05), chest=(-.20, .12, 0), head=(-.18, .25, .12), arm=(.30, -.32, .52), cot=(1, .4, -.4), pulso=(-.7, 0, 0), jaw=.4, boca=-.8,
                     lid=(1, .7), lidlow=.5, brow=(.3, .5), ant=(.5, .4, 0), abdomen=(.15, -.1, 0), coroa=(0, 0, .15))
        base = s.pose(**s.CINTURA)
        return s.antenas(track([(0, base), (.08, dor), (.15, dor), (T, base)])(t), TAU * 5 * t, .5 * bump(t, .2, .1))

    def dialogue_talk(self, t, T):
        """Fala com o corpo: dedo em riste, mão no peito e boca marcando sílabas."""
        s = self
        a = TAU * t / T
        base = dict(chest=(-.05, 0, 0), head=(-.08, 0, 0), lid=.3, brow=(.4, 0), boca=.1)
        dedo = s.pose(**(s.CINTURA | base | dict(head=(-.02, -.10, .08), brow=(0, .3))))
        dedo['arm_r'], dedo['cot_r'], dedo['pulso_r'] = V(-.19, -.37, .54), V(-1, .2, -.7), V(-.6, 0, 0)
        peito = s.pose(**(s.CINTURA | base | dict(head=(-.24, .16, -.08), chest=(-.14, .05, 0), lid=.75, brow=(.9, -.3))))
        peito['arm_r'], peito['cot_r'], peito['pulso_r'] = V(-.06, -.27, .44), V(-1, 0, -.4), V(.3, 1.1, 0)
        p = track([(0, dedo), (.5, dedo), (.8, peito), (1.3, peito), (T, dedo)])(t)
        k = 1 - smooth(.5, .7, t) + smooth(1.4, T, t)
        p['arm_r'] = p['arm_r'] + V(.035 * sin(3 * a), 0, .015 * sin(6 * a)) * k
        fala = abs(sin(4 * a)) * (.62 + .38 * sin(3 * a + .5))
        p['jaw'] = p['jaw'] + .36 * fala
        p['boca'] = p['boca'] + .4 * sin(5 * a)
        p['head'] = p['head'] + V(.05 * sin(4 * a), 0, .03 * sin(2 * a))
        p['body'], p['abdomen'] = V(0, .03 * sin(a), .03 * sin(a)), V(0, .06 * sin(a - .8), 0)
        return s.antenas(p, a, 1.)

    def defeat(self, t, T):
        """Desmaio de novela: mão na testa, cambaleia, cai de costas e a coroa escorrega para o olho."""
        s = self
        testa = s.pose(chest=(-.20, .10, .06), head=(-.30, .15, .16), lid=1, boca=-.7, brow=(1, -.6), jaw=.25, **s.CINTURA)
        testa['arm_r'], testa['cot_r'], testa['pulso_r'] = V(-.075, -.385, .665), V(-1, -.1, -.5), V(-.4, -.6, 0)
        outro = s.pose(testa, body=(0, 0, .16), off=(.05, 0, -.02), chest=(-.12, -.10, .10), head=(-.25, -.10, .20))
        volta = s.pose(testa, body=(-.05, 0, -.14), off=(-.05, .02, -.03), chest=(-.22, .15, -.08), head=(-.35, .10, -.05), lid=.6)
        chao = s.pose(roll=(-.30, 0, pi + .06), ground=1, hold=1, chest=(-.03, 0, 0), head=(.10, .12, 0), lid=(1, .85), lidlow=.2, boca=-.5, jaw=.32, brow=(.5, -.5), arm=(.36, -.22, .42), cot=(1, .3, -.3),
                      pulso=(-.5, 0, 0), ant=(.5, .4, 0), ant2=(.3, .3, 0), coroa=(.55, 0, .35), coroa_off=(.03, -.055, -.012))
        for i, (leg, q, k) in enumerate(LEGS):
            chao['feet'][i], chao['pe'][i] = V(k * .17, -.02 if leg == 'm' else .24, .06), .6
        duro = s.pose(chao)
        for i, (leg, q, k) in enumerate(LEGS):
            duro['feet'][i] = V(k * .24, -.12 if leg == 'm' else .34, -.03)
        gira = s.pose(duro, roll=(0, 0, 1.75), up=.03, jaw=.5, coroa=(.1, 0, .2), coroa_off=(0, 0, 0))
        p = track([(0, s.pose(**s.CINTURA)), (.35, testa), (.7, outro), (1.05, volta), (1.4, gira), (1.62, duro), (1.95, duro), (2.3, chao), (T, chao)])(t)
        p['up'] = p['up'] + .035 * max(0, sin(pi * min(max(t - 1.62, 0) / .16, 1)))
        p['feet'][3] += V(0, .03 * sin(TAU * 6 * t), .03 * sin(TAU * 6 * t)) * bump(t, 2.1, .12)  # último espasmo, para constar em ata
        return s.antenas(p, TAU * 2 * t, .6 * (1 - smooth(1.4, 2.2, t)))


# ---------------------------------------------------------------- malha
class Malha:
    """Junta peças em uma malha: posição, cor por vértice, material, peso e se incha."""

    def __init__(self, b):
        self.b, self.P, self.C, self.W, self.F, self.M, self.I, self.n = b, [], [], [], [], [], [], 0

    def add(self, verts, faces, cor, osso, mat='verniz', infla=False):
        P = np.array(verts, float)
        c = P.mean(0)
        vol = sum(np.dot(P[f[0]] - c, np.cross(P[f[i]] - c, P[f[i + 1]] - c)) for f in faces for i in range(1, len(f) - 1))
        if vol < 0:
            faces = [f[::-1] for f in faces]
        cor = np.array(cor, float)
        W = np.zeros((len(P), len(self.b.names)))
        if isinstance(osso, str):
            W[:, self.b.idx[osso]] = 1
        else:
            for n, w in osso.items():
                W[:, self.b.idx[n]] += w
        self.P.append(P)
        self.C.append(np.broadcast_to(cor, P.shape).copy())
        self.W.append(W / W.sum(1, keepdims=True))
        self.F += [tuple(int(i) + self.n for i in f) for f in faces]
        self.M += [mat] * len(faces)
        self.I.append(np.full(len(P), bool(infla)))
        self.n += len(P)

    def monta(self, nome, inflada=False):
        P, C, W = np.vstack(self.P), np.vstack(self.C), np.vstack(self.W)
        me = bpy.data.meshes.new(nome)
        me.from_pydata(P.tolist(), [], self.F)
        o = bpy.data.objects.new(nome, me)
        bpy.context.collection.objects.link(o)
        mats = list(dict.fromkeys(self.M))
        for m in mats:
            me.materials.append(material(m))
        me.polygons.foreach_set('material_index', [mats.index(m) for m in self.M])
        me.color_attributes.new('Color', 'FLOAT_COLOR', 'POINT').data.foreach_set('color', np.hstack([C, np.ones((len(C), 1))]).astype(np.float32).ravel())
        select([o])
        bpy.ops.object.shade_smooth_by_angle(angle=math.radians(42))
        for j, n in enumerate(self.b.names):
            idx = np.nonzero(W[:, j] > .003)[0]
            if len(idx):
                g = o.vertex_groups.new(name=n)
                for i in idx:
                    g.add([int(i)], float(W[i, j]), 'REPLACE')
        if inflada:
            uv = me.uv_layers.new(name='UVMap')  # o Godot exige UV em malha com shape key
            uv.data.foreach_set('uv', np.stack([P[:, 0] + .5, P[:, 1]], 1)[[l.vertex_index for l in me.loops]].astype(np.float32).ravel())
            o.shape_key_add(name='Basis')
            o.shape_key_add(name='inflada').data.foreach_set('co', np.where(np.concatenate(self.I)[:, None], incha(P), P).astype(np.float32).ravel())
        return o, P, W


MATS = {'verniz': (.27, 0, .8), 'metal': (.30, .85, .3), 'cabelo': (.36, 0, .35), 'asa': (.22, .15, .6)}


def material(nome):
    m = bpy.data.materials.get(nome)
    if m:
        return m
    m = bpy.data.materials.new(nome)
    m.use_nodes = True
    nt, (rough, metal, coat) = m.node_tree, MATS[nome]
    n = nt.nodes['Principled BSDF']
    n.inputs['Roughness'].default_value, n.inputs['Metallic'].default_value, n.inputs['Coat Weight'].default_value = rough, metal, coat
    cor, mix = nt.nodes.new('ShaderNodeVertexColor'), nt.nodes.new('ShaderNodeMix')
    cor.layer_name, mix.data_type, mix.blend_type = 'Color', 'RGBA', 'MULTIPLY'
    next(i for i in mix.inputs if i.name == 'Factor' and i.enabled).default_value = 1
    nt.links.new(cor.outputs['Color'], next(i for i in mix.inputs if i.name == 'A' and i.type == 'RGBA'))
    nt.links.new(next(i for i in mix.outputs if i.type == 'RGBA'), n.inputs['Base Color'])
    pinta(m, (1, 1, 1))
    if nome == 'asa':
        n.inputs['Alpha'].default_value = .82
        m.surface_render_method = 'BLENDED'
    m.use_backface_culling = False
    return m


def incha(P):
    """Balão: o tronco cresce em volta do próprio eixo. Para cima mais, para baixo menos."""
    y = P[:, 1]
    w = np.array([smooth(-.16, .12, v) * (1 - .75 * smooth(.62, .86, v)) for v in y])
    c = np.stack([y * 0, y, np.full(len(y), .32)], 1)
    d = P - c
    return c + d * np.stack([1 + .30 * w, 1 + 0 * w, 1 + np.where(d[:, 2] > 0, .62, .18) * w], 1)


def catmull(C, n):
    C = np.array(C, float)
    Q = np.vstack([2 * C[0] - C[1], C, 2 * C[-1] - C[-2]])
    out = []
    for i in range(n + 1):
        x = i / n * (len(C) - 1)
        j = min(int(x), len(C) - 2)
        x -= j
        a, b, c, d = Q[j:j + 4]
        out.append(.5 * (2 * b + (c - a) * x + (2 * a - 5 * b + 4 * c - d) * x * x + (3 * b - a - 3 * c + d) * x ** 3))
    return np.array(out)


def loft(ctrl, nu, nv, ref=(1, 0, 0), forma=None):
    """Tubo por pontos (x, y, z, raio A, raio B). A segue ref. Devolve vértices, faces, t e ângulo por vértice."""
    S = catmull(ctrl, nv)
    c, r = S[:, :3], np.maximum(S[:, 3:], 1e-4)
    T = np.gradient(c, axis=0)
    ref = np.array(ref, float)
    verts, ts, th = [], [], []
    for i in range(nv + 1):
        t = unit(T[i])
        A = unit(ref - (ref @ t) * t)
        B = np.cross(t, A)
        for j in range(nu):
            q = TAU * j / nu
            f = forma(i / nv, q) if forma else 1
            verts.append(c[i] + f * (r[i, 0] * cos(q) * A + r[i, 1] * sin(q) * B))
            ts.append(i / nv)
            th.append(q)
    at = lambda i, j: i * nu + j % nu
    faces = [(at(i, j), at(i, j + 1), at(i + 1, j + 1), at(i + 1, j)) for i in range(nv) for j in range(nu)]
    for i in (0, nv):
        verts.append(c[i])
        ts.append(i / nv)
        th.append(0)
        faces += [(at(i, j), at(i, j + 1), len(verts) - 1) for j in range(nu)]
    return np.array(verts), faces, np.array(ts), np.array(th)


def bola(aneis, nu, eixo=(0, 0, 1)):
    """Esfera unitária com polo no eixo e anéis nos ângulos dados (graus). Aberta se não chega a 180."""
    e = unit(np.array(eixo, float))
    a = unit(np.cross(e, V(1, 0, 0) if abs(e[0]) < .9 else V(0, 1, 0)))
    b = np.cross(e, a)
    verts, faces = [e], []
    for g in aneis:
        g = math.radians(g)
        verts += [cos(g) * e + sin(g) * (cos(TAU * j / nu) * a + sin(TAU * j / nu) * b) for j in range(nu)]
    at = lambda i, j: 1 + i * nu + j % nu
    faces += [(0, at(0, j), at(0, j + 1)) for j in range(nu)]
    faces += [(at(i, j), at(i + 1, j), at(i + 1, j + 1), at(i, j + 1)) for i in range(len(aneis) - 1) for j in range(nu)]
    if aneis[-1] > 170:
        verts.append(-e)
        faces += [(len(verts) - 1, at(len(aneis) - 1, j + 1), at(len(aneis) - 1, j)) for j in range(nu)]
    return np.array(verts), faces


def gomos(n):
    return list(np.linspace(0, 180, n + 2)[1:-1])[:-1] + [178]


def base_de(n):
    """Dois eixos tangentes a n."""
    a = unit(np.cross(n, V(1, 0, 0) if abs(n[0]) < .8 else V(0, 1, 0)))
    return a, np.cross(n, a)


def tampinha(r, seg, cor, dentes=21):
    """Tampa de garrafa deitada, com a face em +Z e a saia pregueada."""
    perfil = [(.30, .0155, 0), (.62, .015, 0), (.80, .0142, 0), (.93, .0105, .25), (1.04, .0, 1)]
    verts, cores = [V(0, 0, .0155)], [cor * .55 + V(.35, .33, .28)]
    for i, (f, z, prega) in enumerate(perfil):
        for j in range(seg):
            a = TAU * j / seg
            verts.append(V(r * f * (1 + .055 * prega * cos(dentes * a)) * cos(a), r * f * (1 + .055 * prega * cos(dentes * a)) * sin(a), z * r / .047))
            cores.append(cor * .55 + V(.35, .33, .28) if i == 0 else cor)
    at = lambda i, j: 1 + i * seg + j % seg
    faces = [(0, at(0, j), at(0, j + 1)) for j in range(seg)]
    faces += [(at(i, j), at(i + 1, j), at(i + 1, j + 1), at(i, j + 1)) for i in range(len(perfil) - 1) for j in range(seg)]
    return np.array(verts), faces, np.array(cores)


def anel_de_lata(q, n, desce, escala=1.):
    """Argola de latinha em q, virada para n, pendurada em desce."""
    lado = np.cross(desce, n)
    partes = []
    for ctr, rx, ry, m in ((V(0, 0), .0145, .0195, 16), (V(0, -.004), .0085, .0085, 12)):
        verts, faces = [], []
        for i in range(m):
            a = TAU * i / m
            for j in range(5):
                b = TAU * j / 5
                f = .0032 * cos(b)
                x, y, z = ctr[0] + (rx + f) * cos(a), ctr[1] + (ry + f) * sin(a), .0022 * sin(b)
                verts.append(q + escala * (x * lado + (y + .015) * desce + z * n))
        faces = [(i * 5 + j, (i + 1) % m * 5 + j, (i + 1) % m * 5 + (j + 1) % 5, i * 5 + (j + 1) % 5) for i in range(m) for j in range(5)]
        partes.append((verts, faces))
    return partes


def corpo(b, L):
    """L: detalhe, 1 no PC."""
    M = Malha(b)
    N = lambda x, lo=5: max(lo, int(round(x * L)))
    mix = lambda a, c, k: a[None] * (1 - k[:, None]) + c[None] * k[:, None]
    S = np.vectorize(smooth)

    # abdômen com 8 anéis
    nv = N(64, 24)
    an = lambda t, q: 1 + .045 * ((t * 8) % 1) ** 2 * (1 if .06 < t < .97 else 0) * (1 if sin(q) < .5 else .5)
    P, F, t, q = loft([(0, .02, .33, .12, .11), (0, .12, .33, .185, .155), (0, .28, .325, .232, .182), (0, .46, .31, .225, .172), (0, .62, .29, .18, .135), (0, .75, .275, .105, .075),
                       (0, .82, .268, .015, .012)], N(40, 14), nv, forma=an)
    baixo = S(-.1, .6, np.sin(q))
    faixa = S(.55, 1, (t * 8) % 1)
    cor = mix(VINHO, ESCURO, .75 * faixa) * (1 - baixo[:, None]) + mix(CLARO, CLARO * .45, faixa) * baixo[:, None]
    tip, ab = S(.40, .75, t), S(.05, .22, t)
    M.add(P, F, cor, {'body': 1 - ab, 'abdomen': ab * (1 - tip), 'abdomen_tip': ab * tip}, infla=True)
    for k in (1, -1):  # cercos
        P, F, *_ = loft([(k * .05, .74, .275, .013, .013), (k * .09, .80, .285, .010, .010), (k * .115, .85, .305, .002, .002)], N(8), N(7, 4))
        M.add(P, F, ESCURO, 'abdomen_tip')

    # tórax erguido e pescoço
    tor = [(0, .16, .33, .12, .12), (0, .06, .335, .165, .145), (0, -.05, .355, .165, .14), (0, -.13, .395, .14, .118), (0, -.195, .45, .105, .092), (0, -.23, .505, .068, .066), (0, -.25, .56, .055, .055)]
    P, F, t, q = loft(tor, N(36, 14), N(34, 14), forma=lambda t, q: 1 + .03 * cos(TAU * 5 * t) * smooth(.9, .75, t) if t > .75 else 1 + .025 * cos(TAU * 6 * t))
    frente = S(.25, .85, -np.sin(q))
    cor = mix(VINHO, CLARO, frente)
    ch, ne = S(.22, .52, t), S(.68, .86, t)
    M.add(P, F, cor, {'body': 1 - ch, 'chest': ch * (1 - ne), 'neck': ch * ne}, infla=True)

    # gola real: o escudo do pronoto em pé atrás da cabeça, com borda em ondas
    D, F = bola(gomos(N(22, 10)), N(56, 24), (0, 1, 0))
    onda = 1 + .05 * np.cos(9 * np.arctan2(D[:, 0], D[:, 2])) * np.hypot(D[:, 0], D[:, 2]) ** 3
    G = np.stack([D[:, 0] * .185 * onda, D[:, 1] * .030 - .05 * (D[:, 0] ** 2) + .02, D[:, 2] * .150 * onda], 1) @ rot(-.22).T + V(0, -.075, .520)
    raio = np.hypot(D[:, 0], D[:, 2])
    mancha = 1 - S(.45, .66, raio + .10 * np.cos(2 * np.arctan2(D[:, 0], D[:, 2])))
    M.add(G, F, mix(AMBAR, ESCURO, mancha) * (1 - .5 * S(.93, 1, raio))[:, None], 'chest')

    # cabeça: pera larga nos olhos, com chão plano para a mandíbula
    D, F = bola(gomos(N(26, 12)), N(40, 16))
    baixo = np.clip(-D[:, 2], 0, 1)
    P = np.stack([D[:, 0] * .112 * (1 - .30 * baixo), D[:, 1] * .096 * (1 + .10 * baixo * (D[:, 1] < 0)), D[:, 2] * .104], 1) + V(0, -.292, .620)
    P[:, 2] = np.where(P[:, 2] < BOCA_Z, BOCA_Z + (P[:, 2] - BOCA_Z) * .18, P[:, 2])
    dentro = (P[:, 2] < BOCA_Z - .0015).astype(float)
    cor = mix(PELE, V(.10, .004, .008), dentro)
    for k in (1, -1):  # blush
        d = np.linalg.norm(P - V(k * .083, -.350, .585), axis=1)
        cor = cor + (V(.55, .06, .26) - cor) * (.45 * (1 - S(.010, .032, d)) * (1 - dentro))[:, None]
    M.add(P, F, cor, 'head')
    D, F = bola(gomos(6), 8)
    M.add(D * .0055 + V(.047, -.386, .585), F, V(.02, .006, .004), 'head')  # pinta

    # mandíbula
    D, F = bola(gomos(N(16, 9)), N(30, 14))
    P = np.stack([D[:, 0] * .068, D[:, 1] * .078, D[:, 2] * .040], 1) + V(0, -.312, .550)
    dentro = (P[:, 2] > .5575).astype(float)
    P[:, 2] = np.where(P[:, 2] > .5565, .5565 + (P[:, 2] - .5565) * .1, P[:, 2])
    M.add(P, F, mix(PELE, V(.16, .006, .012), dentro), 'jaw')
    D, F = bola(gomos(N(9, 6)), N(14, 8))
    M.add(D * V(.030, .042, .009) + V(0, -.335, .558), F, V(.50, .06, .07), 'jaw')  # língua
    for i, x in enumerate((-.027, -.0135, 0, .0135, .027)):
        D, F = bola(gomos(N(7, 5)), N(10, 6))
        M.add(D * V(.0070, .005, .0105) + V(x, -.3870 + 8 * x * x, .5570), F, OURO if i == 3 else V(.80, .74, .60), 'head', 'metal' if i == 3 else 'verniz')

    # lábios: arco do cupido em cima, mais cheio embaixo. Os cantos seguem lip_l e lip_r
    xs = np.linspace(-1, 1, 13)
    for osso, z0, grosso, cupido in (('head', .5640, .0074, 1), ('jaw', .5500, .0086, 0)):
        ctrl = [(.050 * x, -.4000 + .026 * x * x, z0 - (.004 if cupido else -.010) * x * x + (.0040 * (math.exp(-((abs(x) - .22) / .16) ** 2)) if cupido else 0),
                 grosso * (1 - .72 * x * x) + .001, grosso * .72 * (1 - .6 * x * x) + .001) for x in xs]
        P, F, t, q = loft(ctrl, N(14, 8), N(30, 14), ref=(0, 0, 1))
        c = 1 - np.sqrt(np.clip(1 - (2 * t - 1) ** 2, 0, 1))  # aberta, a boca vira um O e não um losango
        M.add(P, F, BATOM, {osso: 1 - c, 'lip_l': c * (P[:, 0] > 0), 'lip_r': c * (P[:, 0] <= 0)})
    for k in (1, -1):  # palpos
        P, F, *_ = loft([(k * .040, -.355, .535, .006, .006), (k * .062, -.385, .515, .0055, .0055), (k * .058, -.415, .500, .005, .005), (k * .050, -.430, .497, .003, .003)], N(7), N(10, 5))
        M.add(P, F, ESCURO, 'jaw')

    for s, k in SIDES:
        o = OLHO * V(k, 1, 1)
        D, F = bola([9, 17, 17.5, 26, 32, 33.5, 50, 75, 100, 130, 178], N(30, 14), (k * .10, -1, 0))
        an = np.concatenate([[0], np.repeat([9, 17, 17.5, 26, 32, 33.5, 50, 75, 100, 130, 178], N(30, 14)), [180]])
        cor = np.where((an < 17.2)[:, None], V(.004, .003, .004), np.where((an < 33)[:, None], V(.55, .30, .02), V(.86, .80, .62)))
        M.add(D * R_OLHO + o, F, cor, f'eye_{s}')
        for nome, eixo, tinta, r in ((f'lid_up_{s}', V(0, sin(.98), cos(.98)), SOMBRA, 1.085), (f'lid_low_{s}', V(0, .80, -.60), PELE * .9, 1.06)):
            D, F = bola([20, 40, 58, 72, 82, 89, 90], N(28, 14), eixo)
            P = D * R_OLHO * r
            P[-N(28, 14):] *= .97  # dobra da borda
            M.add(P + o, F, tinta, nome)
        e0 = V(0, -cos(.98), sin(.98))  # borda da pálpebra, no meio
        for i in range(6):  # cílios, mais longos no canto de fora
            f = (-.35 + i * .27)
            d = unit(e0 * cos(f) + V(k * sin(f), 0, 0))
            c = 1 + .30 * i / 5
            p0 = o + d * R_OLHO * 1.07
            p1 = p0 + (d * .013 + V(0, 0, .003)) * c
            p2 = p1 + (d * .008 + V(k * .004, 0, .012)) * c
            P, F, *_ = loft([(*p0, .0022, .0022), (*p1, .0017, .0017), (*p2, .0004, .0004)], 5, N(6, 3), ref=(.3, .2, 1))
            M.add(P, F, V(.006, .004, .006), f'lid_up_{s}')
        ctrl = [(k * (.022 + .080 * x), -.391 + .030 * x * x, .690 + .026 * sin(pi * min(1, x * .80 + .08)), .0062 * (1 - .75 * x), .0042 * (1 - .6 * x)) for x in np.linspace(0, 1, 7)]
        P, F, *_ = loft(ctrl, N(9, 6), N(16, 8), ref=(0, 0, 1))
        M.add(P, F, V(.018, .006, .006), f'brow_{s}')

        # antena
        A = b.antena(k)
        P, F, t, q = loft([(*a, r, r) for a, r in zip(A, (.0085, .0072, .0062, .0052, .0040, .0015))], N(9, 6), N(40, 18), ref=(0, 0, 1),
                          forma=lambda t, q: 1 + .10 * cos(TAU * 26 * t) if L > .8 else 1)
        a1, a2 = S(.30, .50, t), S(.52, .70, t)
        M.add(P, F, mix(ESCURO, VINHO, t), {f'antenna_{s}': 1 - a1, f'antenna_mid_{s}': a1 * (1 - a2), f'antenna_tip_{s}': a1 * a2})
        # brinco de argola
        for v, f in anel_de_lata(V(k * .108, -.292, .588), V(k, -.25, 0) / math.hypot(1, .25), V(0, 0, -1), 1.25):
            M.add(v, f, OURO, 'head', 'metal')

        # braço, antebraço e mão com unhas
        h, e, w = (b.head[f'{n}_{s}'] for n in ('arm', 'fore', 'hand'))
        segmento(M, h, e, (.030, .036, .022), VINHO, f'arm_{s}', N)
        segmento(M, e, w, (.022, .026, .014), VINHO, f'fore_{s}', N, espinhos=4, lado=k)
        D, F = bola(gomos(N(9, 6)), N(12, 8))
        M.add(D * V(.018, .026, .014) + w + V(0, -.018, .002), F, VINHO * .8, f'hand_{s}')
        for dx, dy, dz in ((-.019, -.052, .008), (.0, -.060, .010), (.019, -.052, .008), (-k * .030, -.022, -.010)):
            p = w + V(0, -.020, .002)
            P, F, t, _ = loft([(*(p + V(dx * .5, dy * .25, dz * .4)), .0085, .0085), (*(p + V(dx * .95, dy * .65, dz * 1.3)), .0078, .0078),
                               (*(p + V(dx * 1.05, dy, dz * .7)), .0070, .0070), (*(p + V(dx * 1.05, dy * 1.32, -.004)), .0010, .0010)], N(8, 6), N(12, 7), ref=(0, 0, 1))
            M.add(P, F, mix(VINHO * .8, BATOM, S(.60, .66, t)), f'hand_{s}')

    # penteado de laquê
    D, F = bola(gomos(N(24, 11)), N(66, 26), (0, 0, 1))
    a = np.arctan2(D[:, 0], -D[:, 1])
    mecha = 1 + .022 * np.cos(17 * a + 11 * D[:, 2]) * np.sqrt(np.clip(1 - D[:, 2] ** 2, 0, 1))
    P = np.stack([D[:, 0] * .126 * mecha * (1 - .16 * np.clip(D[:, 2], 0, 1)), D[:, 1] * (.098 + .016 * (D[:, 1] > 0)) * mecha, D[:, 2] * np.where(D[:, 2] > 0, .062, .058 + .055 * np.clip(D[:, 1], 0, 1))], 1) + V(0, -.250, .706)
    M.add(P, F, mix(CABELO * .50, CABELO * 1.15, S(.982, 1.018, mecha)), 'head', 'cabelo')
    for k in (1, -1):  # cachos nas laterais
        ctrl = [(k * (.112 + .012 * cos(x * 7)), -.296 + .014 * sin(x * 7) + .02 * x, .700 - .085 * x, .020 * (1 - .9 * x) + .002, .020 * (1 - .9 * x) + .002) for x in np.linspace(0, 1, 9)]
        P, F, *_ = loft(ctrl, N(9, 6), N(26, 12), ref=(0, 1, 0))
        M.add(P, F, CABELO, 'head', 'cabelo')

    # colar de argolas de latinha, na base do pescoço
    T = catmull(tor, 100)
    i0 = 66
    c0, r0 = T[i0, :3], T[i0, 3:]
    tg = unit(T[i0 + 2, :3] - T[i0 - 2, :3])
    B = np.cross(tg, V(1, 0, 0))
    for i in range(13):
        a = -pi / 2 + (i - 6) * .335
        n = unit(r0[1] * cos(a) * V(1, 0, 0) + r0[0] * sin(a) * B)
        q = c0 + 1.05 * (r0[0] * cos(a) * V(1, 0, 0) + r0[1] * sin(a) * B)
        for v, f in anel_de_lata(q + n * .003, n, unit(-tg + .12 * n), 1.35 if i == 6 else 1.12):
            M.add(v, f, OURO if i == 6 else PRATA, 'chest', 'metal')

    # pernas de caminhar, com sapato de salto
    for leg, s, k in LEGS:
        h, j, w = (V(k * x, y, z) for x, y, z in PERNAS[leg])
        segmento(M, h, j, (.036, .046, .027), VINHO, f'leg_{leg}_{s}', N)
        segmento(M, j, w, (.027, .030, .013), VINHO, f'shin_{leg}_{s}', N, espinhos=6, lado=k)
        sapato(M, w, f'foot_{leg}_{s}', N)
    return M


def segmento(M, a, c, r, cor, osso, N, espinhos=0, lado=1):
    d = unit(c - a)
    ref = V(0, 0, 1) if abs(d[2]) < .85 else V(0, 1, 0)
    p = lambda x: a + (c - a) * x
    P, F, t, _ = loft([(*p(-.03), r[0] * .75, r[0] * .75), (*p(.12), r[1], r[1] * .85), (*p(.45), r[1] * .92, r[1] * .8), (*p(.85), r[2], r[2]), (*p(1.03), r[2] * .9, r[2] * .9)], N(14, 8), N(16, 8), ref=ref)
    k = np.vectorize(smooth)(.55, 1, t)[:, None]
    M.add(P, F, cor * (1 - k) + ESCURO * k, osso)
    lat = unit(np.cross(d, ref)) * lado
    for i in range(espinhos):
        q = p(.22 + .62 * i / espinhos)
        o = unit(lat * (1 if i % 2 else -1) + .5 * ref + .5 * d)
        P, F, *_ = loft([(*(q + o * r[2] * .7), .0045, .0045), (*(q + o * (r[2] + .020)), .0025, .0025), (*(q + o * (r[2] + .034) + d * .006), .0004, .0004)], 5, 3, ref=ref + V(.1, .2, .1))
        M.add(P, F, ESCURO, osso)


def sapato(M, w, osso, N):
    """Scarpin: bico na frente, salto agulha sob o tornozelo. O tornozelo fica a 7,8 cm do chão."""
    z = lambda x, y, h: V(w[0] + x, w[1] + y, h)
    P, F, t, q = loft([(*z(0, .030, .060), .014, .016), (*z(0, .012, .058), .024, .024), (*z(0, -.022, .043), .024, .021), (*z(0, -.056, .021), .029, .017), (*z(0, -.088, .014), .024, .013),
                       (*z(0, -.112, .010), .006, .006)], N(16, 9), N(20, 10))
    M.add(P, F, BATOM * .95, osso)
    P, F, *_ = loft([(*z(0, .020, .056), .016, .013), (*z(0, .024, .034), .008, .008), (*z(0, .026, .0), .0055, .0055)], N(9, 6), N(8, 5), ref=(1, 0, 0))
    M.add(P, F, V(.02, .008, .008), osso)
    D, F = bola(gomos(6), N(10, 6))
    M.add(D * .008 + z(0, -.070, .036), F, OURO, osso, 'metal')


def coroa(b, L):
    """Tampinha de garrafa virada para cima, com a saia recortada em oito pontas."""
    M = Malha(b)
    seg, base = (96 if L > .8 else 48), b.head['coroa']
    R = rot(-.10, 0, .16)  # torta de propósito
    fora, dentro, cores = [], [], []
    perfil = (0, .25, .5, .75, 1)
    for x in perfil:
        for j in range(seg):
            a = TAU * j / seg
            ponta = abs(((j / seg * 8) % 1) * 2 - 1)
            h = -.010 + x * (.024 + .036 * ponta ** 1.3)
            r = .064 * (1 + .13 * x) * (1 + .025 * cos(24 * a))
            fora.append(V(r * sin(a), -r * cos(a), h))
            dentro.append(V((r - .004) * sin(a), -(r - .004) * cos(a), max(h, 0)))
    n = len(perfil)
    at = lambda c, i, j: c * n * seg + i * seg + j % seg
    F = []
    for i in range(n - 1):
        for j in range(seg):
            F += [(at(0, i, j), at(0, i, j + 1), at(0, i + 1, j + 1), at(0, i + 1, j)), (at(1, i, j), at(1, i + 1, j), at(1, i + 1, j + 1), at(1, i, j + 1))]
    F += [(at(0, n - 1, j), at(0, n - 1, j + 1), at(1, n - 1, j + 1), at(1, n - 1, j)) for j in range(seg)]
    F += [tuple(at(0, 0, j) for j in range(seg))]
    M.add(np.array(fora + dentro) @ R.T + base, F, OURO, 'coroa', 'metal')
    D, G = bola([30, 60, 90], 14)
    M.add((D * V(.060, .060, .024) + V(0, 0, -.004)) @ R.T + base, G, V(.45, .01, .06), 'coroa', 'cabelo')  # forro de veludo
    D, G = bola(gomos(6), 10)
    for i in range(8):
        a = TAU * i / 8
        r = .0735
        M.add((D * .0062 + V(r * sin(a), -r * cos(a), .052)) @ R.T + base, G, PRATA, 'coroa', 'metal')
        a += TAU / 16
        M.add((D * V(.0055, .0055, .0065) + V(.0680 * sin(a), -.0680 * cos(a), .006)) @ R.T + base, G, (TAMPAS[0], V(.01, .40, .30))[i % 2], 'coroa')
    return M


CASCA = (V(0, .385, .335), V(.268, .425, .232))  # centro e raios da cúpula
fenda = lambda y: .20 * ((y * 9.3) % 1 - .5) + .10 * sin(y * 23)


def carapaca(b, L, rachada, parte=None):
    """Armadura de tampinhas sobre uma cúpula. Rachada: fenda em zigue-zague, metades abertas e tampas a menos. parte: só um lado."""
    M = Malha(b)
    rng = np.random.default_rng(11)
    (c, r), seg = CASCA, (28 if L > .8 else 14)
    ponto = lambda u, y: c + V(r[0] * sin(u), 0, r[2] * cos(u)) * math.sqrt(max(0, 1 - ((y - c[1]) / r[1]) ** 2)) + V(0, y - c[1], 0)
    U = 1.24
    if rachada and not parte:  # carne clara no vão, para ler "quebrada" de longe
        D, F = bola(gomos(14 if L > .8 else 8), 24 if L > .8 else 12, (0, 1, 0))
        M.add(c + D * r * V(.80, .93, .90), F, V(.80, .34, .36) * (1 - .35 * np.vectorize(smooth)(.2, 1, np.cos(26 * D[:, 1])))[:, None], 'shell')
    for lado in ((0,) if not rachada else (1, -1)):
        if parte and lado != parte:
            continue
        gira = rot(roll=.27 * lado)
        eixo = c + V(lado * r[0] * .95, 0, r[2] * .35)
        mexe = lambda P: (P - eixo) @ gira.T + eixo if lado else P
        # forro escuro
        nu, nv = (24, 26) if L > .8 else (12, 14)
        verts = []
        for esp in (0, .010):
            for i in range(nv + 1):
                y = c[1] + r[1] * .985 * sin(pi * (i / nv - .5))
                a0, a1 = (-U, U) if not lado else ((fenda(y) + .10, U) if lado > 0 else (-U, fenda(y) - .10))
                verts += [c + (ponto(a0 + (a1 - a0) * j / nu, y) - c) * (.985 - esp * 4) for j in range(nu + 1)]
        w = nu + 1
        at = lambda e, i, j: e * (nv + 1) * w + i * w + j
        F = []
        for i in range(nv):
            F += [(at(0, i, j), at(0, i, j + 1), at(0, i + 1, j + 1), at(0, i + 1, j)) for j in range(nu)] + [(at(1, i, j), at(1, i + 1, j), at(1, i + 1, j + 1), at(1, i, j + 1)) for j in range(nu)]
            F += [(at(0, i, j), at(0, i + 1, j), at(1, i + 1, j), at(1, i, j)) if j else (at(0, i, j), at(1, i, j), at(1, i + 1, j), at(0, i + 1, j)) for j in (0, nu)]
        verts = np.array(verts)  # por dentro, vedante claro: a fenda lê de longe
        M.add(mexe(verts), F, np.where((np.arange(len(verts)) >= len(verts) // 2)[:, None], V(.55, .30, .24), V(.05, .035, .03)), 'shell')
        # tampinhas em fileiras desencontradas, inclinadas como telhas
        linhas = 11
        for i in range(linhas):
            y = c[1] + r[1] * .93 * sin(pi * .5 * ((i + .5) / linhas * 2 - 1))
            f = math.sqrt(1 - ((y - c[1]) / r[1]) ** 2)
            m = max(1, round(2 * U * .25 * f / .077))
            for j in range(m):
                u = (-U + 2 * U * (j + .5 + (.22 if i % 2 else -.22) * (m > 2)) / m) * .97
                cor = TAMPAS[int(rng.integers(len(TAMPAS)))] * rng.uniform(.8, 1.1)
                torto, azar = rng.normal(0, .05, 2), rng.random()
                if lado:
                    d = u - fenda(y)
                    if d * lado < .13 or azar < .13:
                        continue
                    if d * lado < .42:
                        torto = torto + rng.normal(0, .28, 2)
                q = ponto(u, y)
                nrm = unit((q - c) / r ** 2)
                nrm = unit(nrm + V(0, -.16, 0))
                A, B = base_de(nrm)
                nrm = unit(nrm + torto[0] * A + torto[1] * B)
                A, B = base_de(nrm)
                P, F, C = tampinha(.0465, seg, cor, seg // 2)
                g = rng.uniform(0, TAU)
                X, Y = A * cos(g) + B * sin(g), B * cos(g) - A * sin(g)
                M.add(mexe(q + P[:, :1] * X + P[:, 1:2] * Y + P[:, 2:] * nrm), F, C, 'shell', 'metal')
    return M


def asas(b, L):
    """Asas de festa: élitros magenta com lantejoulas e leques dourados por baixo."""
    M = Malha(b)
    nu, nv = (16, 40) if L > .8 else (8, 18)
    rng = np.random.default_rng(5)
    S = np.vectorize(smooth)
    for s, k in SIDES:
        verts, cores = [], []
        for esp in (0, 1):
            for i in range(nv + 1):
                x = i / nv
                y = -.005 + .83 * x
                f = math.sqrt(max(0, 1 - ((y - .36) / .50) ** 2))
                abre = 1.02 * (min(1, (x + .03) / .20) ** .6) * max(0, 1 - x ** 6) ** .55
                for j in range(nu + 1):
                    v = j / nu
                    u = -.03 + abre * v
                    R = (.243 * f + .012, .195 * f + .012)
                    verts.append(V(k * (R[0] - .004 * esp) * sin(u), y, .325 + (R[1] - .004 * esp) * cos(u)))
                    borda = max(smooth(.90, .97, v), 1 - smooth(.03, .07, v), smooth(.93, .97, x))
                    nerv = smooth(.80, 1, abs(cos(v * pi * 6 + x * 1.5)))
                    brilho = rng.random() ** 6 * .9
                    base = FESTA * (1 - .6 * x) + V(.20, .02, .42) * .6 * x
                    cores.append((base * (1 - .45 * nerv) + brilho * V(.9, .7, .8)) * (1 - borda) + OURO * borda)
        w = nu + 1
        at = lambda e, i, j: e * (nv + 1) * w + i * w + j
        F = [(at(0, i, j), at(0, i, j + 1), at(0, i + 1, j + 1), at(0, i + 1, j)) for i in range(nv) for j in range(nu)]
        F += [(at(1, i, j), at(1, i + 1, j), at(1, i + 1, j + 1), at(1, i, j + 1)) for i in range(nv) for j in range(nu)]
        M.add(verts, F, cores, f'wing_{s}', 'asa', infla=True)
        # leque de trás, aberto para o lado
        verts, cores = [], []
        na, nr = (30, 8) if L > .8 else (16, 4)
        o = b.head[f'wing_b_{s}']
        for i in range(na + 1):
            a = -.15 + 1.55 * i / na
            R = .56 * (1 - .16 * (i / na)) * (1 + .035 * cos(i / na * TAU * 6))
            for j in range(nr + 1):
                q = R * j / nr
                verts.append(o + V(k * q * cos(a), q * sin(a), .018 * cos(i * pi) * j / nr))
                g = smooth(.8, 1, j / nr)
                cores.append(V(.80, .36, .10) * (.75 + .25 * (i % 2)) * (1 - g) + FESTA * g)
        w = nr + 1
        F = [(i * w + j, i * w + j + 1, (i + 1) * w + j + 1, (i + 1) * w + j) for i in range(na) for j in range(nr)]
        M.add(verts, F, cores, f'wing_b_{s}', 'asa')
    return M


def sombra(M, raios=20, alcance=.13):
    """Oclusão por vértice, multiplicada na cor."""
    P = np.vstack(M.P)
    bvh = BVHTree.FromPolygons(P.tolist(), M.F)
    n = np.zeros_like(P)
    for f in M.F:
        x = np.cross(P[f[1]] - P[f[0]], P[f[2]] - P[f[0]])
        for i in f:
            n[i] += x
    g = (1 + 5 ** .5) / 2
    dirs = [V(cos(TAU * i / g) * math.sqrt(1 - z * z), sin(TAU * i / g) * math.sqrt(1 - z * z), z) for i in range(raios) for z in [1 - (i + .5) / raios]]
    ao = np.ones(len(P))
    for i, (p, m) in enumerate(zip(P, n)):
        if not m.any():
            continue
        m = unit(m)
        A, B = base_de(m)
        hits = 0
        for d in dirs:
            loc, _, _, dist = bvh.ray_cast(Vector(p + m * .0015), Vector(d[0] * A + d[1] * B + d[2] * m), alcance)
            if loc is not None:
                hits += 1 - dist / alcance
        ao[i] = 1 - .8 * hits / raios
    i = 0
    for C in M.C:
        C *= ao[i:i + len(C), None]
        i += len(C)
    return M


def solta(b, L, leve):
    """Restos da carapaça para o chão: duas metades e uma tampinha avulsa, cada uma com a origem no próprio centro."""
    objs = []
    for nome, lado in (('metade_l', 1), ('metade_r', -1), ('tampinha', 0)):
        if lado:
            M = carapaca(b, L, True, lado)
        else:
            M = Malha(b)
            P, F, C = tampinha(.0465, 42 if L > .8 else 21, TAMPAS[1])
            M.add(P, F, C, 'shell', 'metal')
        o, P, _ = M.monta(nome)
        o.vertex_groups.clear()
        c = (P.min(0) + P.max(0)) / 2
        o.data.vertices.foreach_set('co', (P - c).astype(np.float32).ravel())
        o.location = c if lado else (0, 0, 0)
        objs.append(o)
    select(objs)
    path = OUT / f"dona_baratona_carapaca_solta{'_mobile' if leve else ''}.glb"
    bpy.ops.export_scene.gltf(filepath=str(path), use_selection=True, export_animations=False)
    print(f"GLB {path.name}: {' + '.join(f'{o.name} {tri_count(o)}' for o in objs)} tris, {path.stat().st_size / 1e6:.2f} MB")


def monta(leve):
    b = Baratona()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = 60
    L = .5 if leve else .9
    solta(b, L, leve)
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    pecas = [sombra(corpo(b, L), 10 if leve else 20).monta('corpo', True), coroa(b, L).monta('coroa'), carapaca(b, L, False).monta('carapaca_inteira'),
             carapaca(b, L, True).monta('carapaca_rachada'), asas(b, L).monta('asas', True)]
    arm = armadura(b)
    for o, *_ in pecas:
        o.parent = arm
        o.modifiers.new('Armature', 'ARMATURE').object = arm
    e = next(x for x in json.loads((REPO / 'specs/data/enemies.json').read_text(encoding='utf8'))['bosses'] if x['id'] == b.nome)
    n = 1 if leve else 4
    P, W = (np.vstack([pecas[0][i][::n], pecas[4][i][::n]]) for i in (1, 2))
    anima(b, arm, P, W, e['animation_clips'], CLIPS | e['clip_overrides'])
    path = OUT / f"{b.nome}{'_mobile' if leve else ''}.glb"
    objs = [o for o, *_ in pecas]
    export(arm, objs, path, morph=True)
    print(f"GLB {path.name}: {' + '.join(f'{o.name} {tri_count(o)}' for o in objs)} = {sum(map(tri_count, objs))} tris, {len(b.names)} ossos, {path.stat().st_size / 1e6:.2f} MB")


if __name__ == '__main__':
    try:
        for leve in ([False] if '--rapido' in sys.argv else [False, True]):
            monta(leve)
    except Exception:
        import traceback
        traceback.print_exc()
        sys.exit(1)  # o Blender devolve 0 mesmo com erro de script
