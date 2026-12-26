"""Ziluzinha v2: juntas, ajustes de peso e clips. A base comum está em ../gata.py.

Uso, na raiz do repositório:
  blender --background --factory-startup --python v2/assets_src/characters/ziluzinha/rig_ziluzinha.py
  Com -- --rapido no fim, pula a versão mobile.
"""
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.dont_write_bytecode = True
import comuns  # noqa: E402
import gata as G  # noqa: E402
from comuns import anda, pisca  # noqa: E402
from gata import CLIPS, SIDES, SPEC, TAIL_N, V, bump, pose, rot, smooth, sway, tail_arc, track, unit  # noqa: E402

COELHINHO = SPEC['abilities']['coelhinho']
TAU = math.tau
sin, cos = math.sin, math.cos

TAIL_LINE = [V(0, .158, .224), V(0, .2, .225), V(-.004, .237, .232), V(-.01, .275, .249), V(-.016, .305, .278),
             V(-.024, .325, .316), V(-.028, .333, .355), V(-.027, .322, .4), V(-.018, .298, .44)]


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


def tune(W, P, IDX):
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


def skull(P):
    return np.clip((-.15 - P[:, 1]) / .025, 0, 1) * np.clip((P[:, 2] - .256) / .02, 0, 1)


# Medidas do modelo: olho L (centro, raio, olhar) e linha da boca por ângulo em volta de (0, yc)
FACE = dict(olho=V(.0184, -.1922, .3094), r=.0116, olhar=V(.2616, -.9626, .070), yc=-.185, az=[0, 10, 20, 30, 40, 50],
            z=[.2855, .2820, .2810, .2825, .2855, .2870], raio=[.0346, .0343, .0316, .0284, .0252, .0244],
            palpebra=V(.016, .013, .013), borda=V(.075, .052, .045))
G.setup('ziluzinha', BONES, TAIL_LINE, V(0, .01, .205), skull, tune, (.06, .06),
        ['nose_black', 'eye_lime', 'eye_iris2', 'eye_pupil', 'eye_glint', 'whisker_grey'], face=FACE)
TAIL_REST = G.TAIL_REST


# ---------------------------------------------------------------- clips
STAND = pose(neck=(-.05, 0, 0), head=(-.02, 0, 0), lid=.16)  # queixo erguido e pálpebra a meio: é a pose dela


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
    return pisca(p, t, 2.55, .07)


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
            f_ang=(1.2, -.1, .9, -.4), tail=tail_arc(-.35, -.6, 0, .5), ground=1, hold=1, jaw=.26, lid=.3, lidlow=.35)
ROLL = 2.86  # 164 graus: levemente de lado, para a câmera ver barriga e patas
TUCK = pose(**CURL, b=(.05, .06, .1), b_ang=(-.1, -.45, .5, 0), g_rot=(0, 0, ROLL))
KICK = pose(**CURL, b=(.036, .1, -.03), b_ang=(.3, .35, .1, 0), g_rot=(0, 0, ROLL))
LUNGE = pose(off=(0, -.03, .012), pelvis=(-.12, 0, 0), spine_01=(-.05, 0, 0), chest=(.05, 0, 0), neck=(.05, 0, 0), head=(-.05, 0, 0),
             ear_l=(-.45, 0, 0), ear_r=(-.45, 0, 0), f=(.045, -.215, .12), f_ang=(-.2, -.4, .3, 0), b=(.04, .17, .025),
             b_ang=(.45, .6, .1, 0), tail=tail_arc(0, .3), ground=0, jaw=.34, lid=.1)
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
            f=(.024, -.128, .026), f_ang=(2.9, 0, .3, -.25), b=(.064, .088, .017), b_ang=(0, -1.05, 1.1, .1), tail=loaf_tail(), seat=1, lid=.58)


def clip_victory(t, T):
    half = pose(CROUCH, neck=(-.1, .1, 0), head=(-.05, .1, 0),
                tail=np.stack([unit(a + b) for a, b in zip(tail_arc(0, .2, .2, 1.4), loaf_tail())]))
    low = pose(LOAF, off=(.004, .004, -.122), neck=(-.05, .05, 0), head=(.1, .05, 0))
    p = track([(0, STAND), (.4, half), (.85, low), (1.45, LOAF), (T, LOAF)])(t)
    k = smooth(1.0, 1.6, t)
    br = sin(TAU * (t - 1.0) / 1.5) * k
    p['spine_01'] = p['spine_01'] + V(.012 * br, 0, 0)
    p['chest'] = p['chest'] + V(-.02 * br, 0, 0)
    pisca(p, t, 1.75, .09)
    p['head'] = p['head'] + V(-.05 * bump(t, 2.3, .35), 0, 0)  # empina o queixo e espera os aplausos
    p['ear_l'] = p['ear_l'] + V(0, .2, -.2) * (bump(t, 2.05, .05) + bump(t, 2.2, .05))
    p['off'][0] += .006 * sin(TAU * t / .5) * smooth(.4, .6, t) * (1 - smooth(1.0, 1.3, t))  # ajeita o quadril
    return p


def clip_crawl(t, T):
    """Passagem Estreita: barriga no chão, orelhas coladas, cotovelos acima das costas. Cabe em 22 cm."""
    a = TAU * t / T
    p = pose(off=(.005 * sin(a), 0, -.102 + .002 * cos(2 * a)), pelvis=(-.02, .07 * sin(a), .05 * cos(a)), spine_01=(.03, -.06 * sin(a), 0), spine_02=(.03, -.05 * sin(a), 0),
             chest=(.10, -.03 * sin(a), -.06 * cos(a)), neck=(.70, .04 * sin(a), 0), head=(-.58, .05 * sin(a), 0), ear_l=(-.95, .35, 0), ear_r=(-.95, -.35, 0), lid=.22, lidlow=.2)
    anda(p, t / T, .095, .022, .66, abre=.75)
    p['tail'] = sway(tail_arc(-.30, .02), lambda x: .22 * sin(a - 2 * x))
    return p


def clip_pounce(t, T):
    """Bote Aéreo: recolhe, estica as garras no impacto e volta ao salto."""
    hit = comuns.eventos('ziluzinha')['pounce']['impact'][0]
    junta = pose(AIR, off=(0, .012, .026), pelvis=(-.22, 0, 0), spine_01=(.14, 0, 0), spine_02=(.12, 0, 0), neck=(-.02, 0, 0), head=(.02, 0, 0), ear_l=(-.5, 0, 0), ear_r=(-.5, 0, 0),
                 f=(.040, -.130, .165), f_ang=(.4, -.1, .5, 0), b=(.040, .130, .085), b_ang=(.4, .1, .3, 0), lid=.25, lidlow=.3)
    crava = pose(AIR, off=(0, -.016, .012), pelvis=(.10, 0, 0), spine_01=(-.05, 0, 0), spine_02=(-.05, 0, 0), chest=(.06, 0, 0), neck=(-.05, 0, 0), head=(-.16, 0, 0),
                 ear_l=(-.6, 0, 0), ear_r=(-.6, 0, 0), f=(.044, -.238, .118), f_ang=(-.35, -.45, .35, 0), b=(.040, .245, .115), b_ang=(1.1, .9, .1, 0), jaw=.40, lid=.08,
                 tail=tail_arc(.2, .8))
    return track([(0, AIR), (hit - .14, junta), (hit, crava), (hit + .06, crava), (T, AIR)])(t)


# Sono de pose: o pãozinho desmonta e o queixo pousa nas patas
SONO = pose(LOAF, off=(0, 0, -.124), chest=(.04, 0, 0), neck=(.46, .22, 0), head=(.10, .30, .16), ear_l=(-.18, .05, 0), ear_r=(-.18, -.05, 0), lid=1, lidlow=.55)


def clip_nap(t, T):
    a = TAU * t / T
    br = sin(2 * a)
    p = pose(SONO)
    p['spine_01'], p['chest'] = p['spine_01'] + V(.050 * br, 0, 0), p['chest'] + V(-.060 * br, 0, 0)
    p['neck'], p['head'] = p['neck'] + V(.040 * br, 0, 0), p['head'] + V(-.020 * br, 0, .02 * sin(a))
    p['ear_l'] = p['ear_l'] + V(0, .25, -.2) * (bump(t, 2.6, .05) + .6 * bump(t, 2.75, .05))
    return p


ANIM = comuns.clips(STAND, True) | {'crawl': clip_crawl, 'pounce': clip_pounce, 'nap': clip_nap, 'idle': clip_idle, 'run': clip_run, 'jump_start': clip_jump_start, 'jump_air': clip_jump_air,
        'jump_land': clip_jump_land, 'special_attack': clip_special_attack, 'victory': clip_victory}

if __name__ == '__main__':
    G.run(ANIM)
