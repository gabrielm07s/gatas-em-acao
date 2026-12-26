"""Belinha (id bilili) v2: juntas, ajustes de peso e clips. A base comum está em ../gata.py.

Uso, na raiz do repositório:
  blender --background --factory-startup --python v2/assets_src/characters/bilili/rig_bilili.py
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
from gata import SIDES, SPEC, TAIL_N, V, bump, pose, smooth, sway, tail_arc, track, unit  # noqa: E402

BARRIGADA = SPEC['abilities']['barrigada_sismica']
TAU = math.tau
sin, cos = math.sin, math.cos
IMPACTO = .55  # segundo do clip em que a pança bate. Depois vêm recovery_s do JSON e a volta à pose

TAIL_LINE = [V(0, .188, .236), V(0, .23, .234), V(.002, .263, .243), V(.006, .29, .255), V(.01, .317, .273),
             V(.014, .336, .3), V(.018, .348, .335), V(.021, .348, .366), V(.022, .335, .4), V(.021, .308, .432)]
BONES = {  # nome: (pai, cabeça, cauda)
    'root': (None, V(0, 0, 0), V(0, 0, .06)),
    'pelvis': ('root', V(0, .135, .205), V(0, .08, .21)),
    'spine_01': ('pelvis', V(0, .08, .21), V(0, .02, .208)),
    'spine_02': ('spine_01', V(0, .02, .208), V(0, -.045, .21)),
    'chest': ('spine_02', V(0, -.045, .21), V(0, -.115, .245)),
    'neck': ('chest', V(0, -.115, .245), V(0, -.158, .28)),
    'head': ('neck', V(0, -.158, .28), V(0, -.228, .305)),
    'belly': ('spine_01', V(0, .02, .125), V(0, .02, .05)),
}
for s, k in SIDES:
    BONES |= {
        f'ear_{s}': ('head', V(k * .026, -.177, .334), V(k * .043, -.175, .386)),
        f'scapula_{s}': ('chest', V(k * .042, -.078, .226), V(k * .05, -.112, .165)),
        f'upper_{s}': (f'scapula_{s}', V(k * .05, -.112, .165), V(k * .054, -.066, .105)),
        f'lower_{s}': (f'upper_{s}', V(k * .054, -.066, .105), V(k * .05, -.092, .036)),
        f'paw_f_{s}': (f'lower_{s}', V(k * .05, -.092, .036), V(k * .051, -.14, .01)),
        f'thigh_{s}': ('pelvis', V(k * .05, .13, .185), V(k * .068, .074, .1)),
        f'shin_{s}': (f'thigh_{s}', V(k * .068, .074, .1), V(k * .063, .155, .055)),
        f'hock_{s}': (f'shin_{s}', V(k * .063, .155, .055), V(k * .063, .13, .017)),
        f'paw_b_{s}': (f'hock_{s}', V(k * .063, .13, .017), V(k * .063, .08, .01)),
    }


def tune(W, P, IDX):
    """Perna curta em corpo redondo: o membro manda na pata e no quadril, a barriga manda no resto."""
    x, y, z = P.T
    clip = lambda v: np.clip(v, 0, 1)
    for s, k in SIDES:
        high = clip((z - .05) / .05)  # acima da canela a pele é do corpo
        front = high * .8
        rear = clip((z - .065) / .085)  # atrás a canela sobe mais, senão o jarrete dobra e rasga
        back = rear * .62
        for n, to, f in ((f'lower_{s}', 'chest', high), (f'upper_{s}', 'chest', front), (f'scapula_{s}', 'chest', front * .6),
                         (f'shin_{s}', 'pelvis', rear * .9), (f'hock_{s}', 'pelvis', rear), (f'thigh_{s}', 'pelvis', back)):
            W[:, IDX[to]] += W[:, IDX[n]] * f
            W[:, IDX[n]] *= 1 - f
    # Linha do meio: sem perna, senão L e R disputam a mesma pele
    m = clip((.036 - abs(x)) / .022)
    for s, _ in SIDES:
        for n, to in ((f'thigh_{s}', 'pelvis'), (f'shin_{s}', 'pelvis'), (f'hock_{s}', 'pelvis'), (f'lower_{s}', 'chest'), (f'upper_{s}', 'chest')):
            W[:, IDX[to]] += W[:, IDX[n]] * m
            W[:, IDX[n]] *= 1 - m
    # Barriga: metade de baixo do tronco, sumindo antes do peito, da virilha e das patas
    b = clip((.15 - z) / .07) * clip((y + .15) / .06) * clip((.19 - y) / .06) * clip((z - .03) / .012)
    legs = sum(W[:, IDX[f'{n}_{s}']] for s, _ in SIDES for n in ('lower', 'paw_f', 'shin', 'hock', 'paw_b'))
    b = b * (1 - clip(legs * 1.4)) * .85
    W *= (1 - b)[:, None]
    W[:, IDX['belly']] += b


def skull(P):
    return np.clip((-.172 - P[:, 1]) / .025, 0, 1) * np.clip((P[:, 2] - .254) / .02, 0, 1)


# Medidas do modelo: olho L (centro, raio, olhar) e linha da boca por ângulo em volta de (0, yc)
FACE = dict(olho=V(.02156, -.2136, .31316), r=.01288, olhar=V(.2595, -.9630, .0735), yc=-.205, az=[0, 10, 20, 30, 40, 50],
            z=[.2875, .2845, .2835, .2835, .2860, .2885], raio=[.0368, .0368, .0357, .0324, .0301, .0289],
            palpebra=V(.016, .015, .018), borda=V(.070, .062, .066))
G.setup('bilili', BONES, TAIL_LINE, V(0, .02, .16), skull, tune, (.005, .045),
        ['nose', 'eye_green', 'eye_iris', 'eye_pupil', 'eye_glint', 'whisker'], rigid=['bell'], face=FACE)
TAIL_REST = G.TAIL_REST


# ---------------------------------------------------------------- clips
STAND = pose()


def wobble(t, t0, freq=5.5, decay=5.):
    """Mola amortecida: a pança continua depois que o corpo para."""
    return math.exp(-decay * (t - t0)) * sin(TAU * freq * (t - t0)) if t > t0 else 0.


def clip_idle(t, T):
    a = TAU * t / T
    br = sin(2 * a)
    look = sin(a) + .5 * sin(2 * a + .7)  # nunca fica imóvel: olha para um lado, para o outro, inclina
    p = pose(STAND, off=(.006 * sin(a), 0, -.003 + .002 * br), pelvis=(-.01 * br, 0, .03 * sin(a)), spine_01=(.012 * br, 0, 0),
             chest=(-.012 * br, 0, -.02 * sin(a)), neck=(.03 * sin(2 * a + 1), .1 * look, 0),
             head=(.05 * sin(2 * a + 2), .17 * look, .16 * sin(a + .5)),
             belly=(-.007 * sin(a - .7), 0, -.002 * br), belly_s=(.03 * br, .015 * br, .025 * br))
    tw = bump(t, .55, .04) - .5 * bump(t, .66, .04)
    tw2 = bump(t, 2.05, .04) + bump(t, 2.2, .04)
    p['ear_l'], p['ear_r'] = V(0, .3 * tw, -.25 * tw), V(0, -.3 * tw2, .25 * tw2)
    p['tail'] = sway(TAIL_REST, lambda x: .3 * sin(2 * a - 1.8 * x) + .25 * x * sin(4 * a - 2 * x))  # ponta inquieta
    return pisca(pisca(p, t, 1.30, .045), t, 1.48, .045)


def clip_run(t, T):
    ph = t / T
    c = lambda k: cos(TAU * (ph - k))
    flex = c(.86)
    lift = .5 - .5 * cos(2 * TAU * (ph - .1))
    p = pose(off=(0, .004 * flex, -.012 + .032 * lift), pelvis=(-.13 * flex - .07 * c(.1), 0, .05 * c(.15)),
             spine_01=(.09 * flex, 0, 0), spine_02=(.09 * flex, 0, 0), chest=(.05 * flex + .08 * c(.45), 0, -.05 * c(.55)),
             neck=(.06 - .05 * flex, 0, 0), head=(-.05 - .08 * flex - .04 * c(.45), 0, .04 * c(.2)),
             ear_l=(-.25 - .08 * c(.4), 0, 0), ear_r=(-.25 - .08 * c(.4), 0, 0), jaw=.20 + .06 * c(.45))
    # A pança atrasa em relação ao corpo e bate embaixo duas vezes por ciclo
    lag = cos(2 * TAU * (ph - .1) - 1.1)
    p['belly'] = V(.008 * c(.3), .008 * c(.6), .003 + .009 * lag)
    p['belly_s'] = V(-.05 * lag, -.03 * lag, .08 * lag)
    stance = .24

    def foot(start, y0, front, back, z0, keys):
        q = (ph - start) % 1
        if q < stance:
            return V(y0 + front + (back - front) * q / stance, z0, 0, 0)
        x = (q - stance) / (1 - stance)
        pts = [V(y0 + back, z0, 0, 0), *keys, V(y0 + front, z0, 0, 0)]
        n = len(pts) - 1
        i = min(int(x * n), n - 1)
        f = x * n - i
        g = [pts[max(i - 1, 0)], pts[i], pts[i + 1], pts[min(i + 2, n)]]
        return .5 * (2 * g[1] + (g[2] - g[0]) * f + (2 * g[0] - 5 * g[1] + 4 * g[2] - g[3]) * f * f
                     + (3 * g[1] - g[0] - 3 * g[2] + g[3]) * f ** 3)
    for s, k in SIDES:
        q = foot(.42 + (.1 if k < 0 else 0), -.1, -.07, .055, .036,
                 [V(-.028, .062, .8, .1), V(-.09, .078, .9, -.1), V(-.165, .078, .2, -.25), V(-.195, .058, -.2, -.25)])
        p[f'f_{s}'] = V(k * .046, q[0], q[1])
        p[f'f_{s}_ang'] = V(q[2], q[3], .15, 0)
        q = foot(.0 + (.09 if k < 0 else 0), .13, -.075, .07, .017,
                 [V(.235, .05, .8, .6), V(.215, .068, .9, .6), V(.13, .06, .4, .25), V(.055, .045, .05, 0)])
        p[f'b_{s}'] = V(k * .06, q[0], q[1])
        p[f'b_{s}_ang'] = V(q[2], q[3], .1, 0)
    base = tail_arc(.5, 1.1, power=1.2)  # cauda em pé, de quem está se divertindo
    p['tail'] = np.stack([unit(v + V(0, .28 * sin(2 * TAU * ph - 2.4 * i / TAIL_N), 0)) for i, v in enumerate(base)])
    p['tail'] = sway(p['tail'], lambda x: .2 * sin(TAU * ph - 2 * x))
    return p


CROUCH = pose(off=(0, .012, -.03), pelvis=(-.05, 0, 0), spine_01=(.05, 0, 0), neck=(-.08, 0, 0), head=(-.1, 0, 0),
              ear_l=(-.2, 0, 0), ear_r=(-.2, 0, 0), f_ang=(0, .05, .3, 0), b_ang=(0, -.3, .3, 0),
              belly_s=(.07, .04, -.08), tail=tail_arc(.1, .7))
LAUNCH = pose(off=(0, -.008, .04), pelvis=(-.38, 0, 0), spine_01=(-.05, 0, 0), spine_02=(-.04, 0, 0), neck=(.08, 0, 0), head=(.15, 0, 0),
              ear_l=(-.3, 0, 0), ear_r=(-.3, 0, 0), f=(.05, -.165, .15), f_ang=(.7, -.25, .2, 0), b=(.06, .165, .03), b_ang=(.5, .6, .1, 0),
              belly=(0, .01, -.014), belly_s=(-.07, -.03, .1), tail=tail_arc(-.3, .3))
AIR = pose(off=(0, 0, .035), pelvis=(-.2, 0, 0), spine_01=(-.04, 0, 0), spine_02=(-.03, 0, 0), neck=(.08, 0, 0), head=(.1, 0, 0),
           ear_l=(-.15, 0, 0), ear_r=(-.15, 0, 0), f=(.058, -.16, .085), f_ang=(.35, -.2, .4, .2), b=(.068, .195, .055), b_ang=(.8, .55, .3, .2),
           belly=(0, 0, .006), belly_s=(.03, .02, -.04), tail=tail_arc(.2, .95))


def clip_jump_start(t, T):
    return track([(0, STAND), (.45 * T, CROUCH), (.8 * T, LAUNCH), (T, AIR)])(t)


def clip_jump_air(t, T):
    a = TAU * t / T
    p = pose(AIR)
    p['off'] = p['off'] + V(0, 0, .003 * sin(a))
    p['pelvis'] = p['pelvis'] + V(.025 * sin(a), 0, .03 * sin(a))
    p['belly'] = p['belly'] + V(.005 * sin(a - .8), 0, .006 * sin(a - 1))
    for s, k in SIDES:  # remando no ar, elétrica
        p[f'f_{s}'] = p[f'f_{s}'] + V(0, .014 * sin(a) * k, .01 * cos(a) * k)
        p[f'b_{s}'] = p[f'b_{s}'] + V(0, -.014 * sin(a) * k, .008 * cos(a) * k)
    p['tail'] = sway(p['tail'], lambda x: .25 * sin(a - 2 * x))
    return p


REACH = pose(off=(0, 0, .008), pelvis=(.1, 0, 0), neck=(-.08, 0, 0), head=(-.1, 0, 0), f=(.052, -.115, .036), b=(.063, .15, .045),
             b_ang=(.3, .25, .1, 0), belly=(0, 0, -.006), belly_s=(-.03, 0, .06), tail=tail_arc(.6, 1.3))
ABSORB = pose(CROUCH, off=(0, 0, -.042), pelvis=(.03, 0, 0), neck=(.05, 0, 0), head=(.06, 0, 0),
              belly_s=(.16, .1, -.12), tail=tail_arc(.4, 1.4))


def clip_jump_land(t, T):
    p = track([(0, AIR), (.2 * T, REACH), (.45 * T, ABSORB), (T, STAND)])(t)
    return p


# Barrigada Sísmica: abre as quatro patas no ar e cai de pança.
STAR = pose(off=(0, 0, .115), pelvis=(-.05, 0, 0), spine_01=(-.05, 0, 0), spine_02=(-.05, 0, 0), chest=(-.05, 0, 0), neck=(-.12, 0, 0),
            head=(-.15, 0, 0), ear_l=(.1, .1, 0), ear_r=(.1, -.1, 0), f=(.105, -.16, .175), f_ang=(-.35, -.15, 1.2, .7),
            b=(.106, .17, .15), b_ang=(.4, .2, .9, .7), belly=(0, 0, -.01), belly_s=(.03, .02, .1), tail=tail_arc(.6, 1.2), jaw=.42)
FALL = pose(STAR, off=(0, 0, .03), pelvis=(.03, 0, 0), f=(.108, -.15, .125), b=(.108, .16, .095), belly=(0, 0, .008), belly_s=(.03, .02, -.03),
            ear_l=(.35, .1, 0), ear_r=(.35, -.1, 0), tail=tail_arc(.9, 1.5))
SPLAT = pose(off=(0, 0, -.092), pelvis=(.02, 0, 0), spine_01=(.03, 0, 0), spine_02=(.02, 0, 0), chest=(.02, 0, 0), neck=(.1, 0, 0), head=(.1, 0, 0),
             ear_l=(-.35, .2, 0), ear_r=(-.35, -.2, 0), f=(.112, -.155, .034), f_ang=(0, -.1, 1.2, .9), b=(.114, .15, .02), b_ang=(.1, -.45, 1, .6),
             belly_s=(.4, .2, -.6), tail=tail_arc(-.1, .1), lid=1, lidlow=.7, jaw=.22)
SETTLE = pose(SPLAT, off=(0, 0, -.076), neck=(-.05, 0, 0), head=(-.08, 0, 0), belly_s=(.27, .14, -.42), tail=tail_arc(0, .5), lid=.15, jaw=.18)


def clip_special_attack(t, T):
    rec = BARRIGADA['params']['recovery_s']
    p = track([(0, STAND), (.09, CROUCH), (.17, LAUNCH), (.31, STAR), (.43, STAR), (IMPACTO - .03, FALL), (IMPACTO + .03, SPLAT),
               (IMPACTO + .13, SETTLE), (IMPACTO + rec, SETTLE), (T - .08, CROUCH), (T, STAND)])(t)
    w = wobble(t, IMPACTO + .03) * (1 - smooth(T - .12, T, t))
    p['belly_s'] = p['belly_s'] + V(.12, .08, -.12) * w  # onda da pancada
    p['off'] = p['off'] + V(0, 0, .022 * abs(w))  # quica na própria pança
    p['head'] = p['head'] + V(.12 * w, 0, 0)
    return p


# De costas: patas moles, cabeça tombada e a pança no alto.
ROLL = .2 - math.pi  # negativo: a pança passa virada para o lado L, o da câmera
LIMP = pose(pelvis=(.2, 0, 0), spine_01=(.08, 0, 0), spine_02=(.08, 0, 0), chest=(.1, 0, 0), neck=(.2, -.3, 0), head=(.16, -.55, -.25),
            ear_l=(-.1, .1, 0), ear_r=(-.1, -.1, 0), f=(.062, -.128, .05), f_ang=(1.3, -.05, .8, .3), b=(.078, .135, .034),
            b_ang=(.6, .1, 1.0, .4), belly=(0, 0, .006), belly_s=(.1, .05, -.1), g_rot=(0, 0, ROLL), hold=1, ground=1,
            tail=tail_arc(-.1, -.08, -.5, -1.7), lid=1, lidlow=.6, jaw=.14)  # cauda largada para o lado da câmera
SIDE = pose(CROUCH, off=(0, 0, 0), g_rot=(0, 0, -1.45), f=(.055, -.15, .05), f_ang=(.4, -.1, .3, 0), b=(.066, .13, .035), b_ang=(.4, .2, .3, 0),
            hold=1, ground=1, tail=tail_arc(0, .2), belly=(-.012, 0, 0), belly_s=(0, 0, 0))


def clip_victory(t, T):
    wind = pose(CROUCH, g_rot=(0, 0, .1), head=(-.05, 0, .15))
    over = pose(LIMP, g_rot=(0, 0, ROLL - .2))
    p = track([(0, STAND), (.25, wind), (.6, SIDE), (.95, over), (1.3, LIMP), (T, LIMP)])(t)
    k = smooth(1.0, 1.5, t)
    br = sin(TAU * (t - 1.0) / 1.0 - 1.2)  # respiração funda, de quem já está dormindo
    w = wobble(t, .8, 3.5, 3.2)
    p['belly'] = p['belly'] + V(.016 * w, 0, -.007 * br * k)
    p['belly_s'] = p['belly_s'] + V(.03, .02, .1) * br * k
    for s, sx in SIDES:  # as patas caem moles, cada uma no seu tempo
        d = bump(t, 1.75 + .25 * sx, .16) + bump(t, 2.6 - .2 * sx, .12) * .6
        p[f'f_{s}_ang'] = p[f'f_{s}_ang'] + V(.35 * d, 0, 0, 0)
        p[f'b_{s}'] = p[f'b_{s}'] + V(.012 * d * sx, 0, 0)
    p['ear_r'] = p['ear_r'] + V(0, -.3, .3) * bump(t, 2.3, .05)
    p['tail'] = sway(p['tail'], lambda x: .3 * x * sin(TAU * t / 1.5) * smooth(1.2, 1.6, t))
    return p


def clip_push(t, T):
    """Empurrão Pesado: patas e testa no objeto, traseiras cavando o chão."""
    a = TAU * t / T
    forca = cos(2 * a - .4)
    p = pose(off=(.004 * sin(a), -.016 - .005 * forca, -.018), pelvis=(.10, .05 * sin(a), .05 * cos(a)), spine_01=(.03, 0, 0), chest=(-.02, -.04 * sin(a), 0), neck=(.22, 0, 0),
             head=(.24 + .03 * forca, .03 * sin(a), .04 * sin(a)), ear_l=(-.45, .15, 0), ear_r=(-.45, -.15, 0), f=(.056, -.196, .098), f_ang=(-1.0, -.30, .45, 0),
             lid=.72 + .2 * forca, lidlow=.55, jaw=.10 + .05 * forca)
    anda(p, t / T, .085, .024, .60, quais='b', recuo=.030)
    for s, k in SIDES:  # trava na ponta dos dedos
        p[f'b_{s}_ang'] = p[f'b_{s}_ang'] + V(.12, .25, .1, 0)
    p['belly'], p['belly_s'] = V(.007 * sin(a - .8), .004 * forca, .003 * forca), V(-.03, -.02, .05) * cos(2 * a - 1.4)
    p['tail'] = sway(tail_arc(.4, 1.2), lambda x: .2 * sin(a - 2 * x) + .06 * sin(TAU * 7 * t / T))
    return p


def clip_swat(t, T):
    """Tapa Arremessador: recua o ombro e gira o corpo inteiro no objeto."""
    hit = comuns.eventos('bilili')['swat']['impact'][0]
    arma = pose(STAND, off=(-.008, .014, -.014), pelvis=(-.05, -.08, 0), chest=(-.10, -.26, -.12), neck=(0, .10, 0), head=(.04, .18, -.10), ear_l=(-.2, 0, 0), ear_r=(-.2, 0, 0), lid=.35, lidlow=.2,
                tail=tail_arc(.3, .8, 0, .5))
    bate = pose(STAND, off=(.010, -.016, -.006), pelvis=(-.02, .10, 0), chest=(-.04, .30, .12), neck=(0, -.06, 0), head=(.02, -.12, .14), jaw=.34, lid=0, belly=(.012, 0, 0), tail=tail_arc(.4, 1, 0, -.6))
    segue = pose(bate, chest=(0, .38, .12), jaw=.26)
    for q, pos, ang in ((arma, (-.116, -.128, .158), (-.4, .1, 1.1, 0)), (bate, (.012, -.234, .112), (.1, -.4, .6, 0)), (segue, (.066, -.186, .100), (.4, -.2, .4, 0))):
        q['f_r'], q['f_r_ang'] = V(*pos), V(*ang)
    p = track([(0, STAND), (hit - .08, arma), (hit, bate), (hit + .06, segue), (T, STAND)])(t)
    p['belly'] = p['belly'] + V(.02 * wobble(t, hit, 6, 9), 0, 0)
    return p


def clip_nap(t, T):
    """Barriga para cima, roncando de boca aberta. Aqui ela fica imóvel."""
    a = TAU * t / T
    br = sin(2 * a - 1.2)
    p = pose(LIMP)
    p['belly'], p['belly_s'] = p['belly'] + V(0, 0, -.007 * br), p['belly_s'] + V(.03, .02, .1) * br
    p['jaw'] = p['jaw'] + .07 * br
    p['f_l_ang'] = p['f_l_ang'] + V(.35, 0, 0, 0) * (bump(t, 2.5, .06) + .7 * bump(t, 2.68, .06))  # corre no sonho
    p['ear_r'] = p['ear_r'] + V(0, -.25, .25) * bump(t, 1.2, .05)
    return p


ANIM = comuns.clips(STAND, False) | {'push': clip_push, 'swat': clip_swat, 'nap': clip_nap, 'idle': clip_idle, 'run': clip_run, 'jump_start': clip_jump_start, 'jump_air': clip_jump_air,
        'jump_land': clip_jump_land, 'special_attack': clip_special_attack, 'victory': clip_victory}

if __name__ == '__main__':
    G.run(ANIM)
