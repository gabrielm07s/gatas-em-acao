"""Clips que as duas gatas têm em comum. A estrutura é a mesma, a atitude não: a Zilu posa, a Belinha quica.

Cada script de gata chama clips(STAND, eventos) depois de G.setup() e junta o resultado aos clips próprios.
"""
import numpy as np

import gata as G
from gata import SIDES, SPEC, TAU, V, bump, cos, math, pose, sin, smooth, sway, tail_arc, track

APOIO = {('b', 'l'): 0, ('f', 'l'): .25, ('b', 'r'): .5, ('f', 'r'): .75}  # passo de gato: traseira e dianteira do mesmo lado


def eventos(who):
    return next(c for c in SPEC['characters'] if c['id'] == who)['clip_events']


def pisca(p, t, c, w=.055):
    k = bump(t, c, w)
    p['lid'] = p['lid'] + (1 - p['lid']) * k
    p['lidlow'] = p['lidlow'] + (.6 - p['lidlow']) * k
    return p


def anda(p, ph, passo, sobe, duty=.62, abre=0., quais='fb', recuo=0.):
    """Patas no passo. passo: metros entre apoiar e soltar. abre: cotovelo e joelho para fora. recuo: traseiras mais atrás."""
    for s, k in SIDES:
        for a in quais:
            q = (ph - APOIO[(a, s)]) % 1
            base = G.HEAD[f'paw_{a}_{s}'] + V(0, recuo if a == 'b' else 0, 0)
            if q < duty:
                x = q / duty
                dy, dz, solta = passo * (x - .5), 0, smooth(.72, 1, x)
            else:
                x = (q - duty) / (1 - duty)
                dy, dz, solta = passo * (.5 - smooth(0, 1, x)), sobe * sin(math.pi * x), (1 - x) ** 2 * (1 + 3 * x)
            p[f'{a}_{s}'] = base + V(0, dy, dz + (.004 * solta if a == 'b' else 0))
            p[f'{a}_{s}_ang'] = V(.85 * solta, .5 * dy / passo, .1 + abre, 0) if a == 'f' else V(.42 * solta, .45 * solta - .4 * abre, .1 + abre, 0)
    return p


def fala(p, a, abre=.26):
    """Boca marcando sílabas irregulares em um ciclo."""
    p['jaw'] = p['jaw'] + abre * abs(sin(4 * a)) * (.6 + .4 * sin(3 * a + .5))
    return p


def clips(STAND, zilu):
    ev = eventos('ziluzinha' if zilu else 'bilili')
    R = G.TAIL_REST
    larg = G.HEAD['paw_f_l'][0]
    P = lambda x, y, z: V(x, y, z)

    def barriga(p, x, z, s=0.):  # só a Belinha tem o osso. Na Zilu o campo é ignorado
        p['belly'] = p['belly'] + V(x, 0, z)
        p['belly_s'] = p['belly_s'] + V(-.6 * s, -.4 * s, s)
        return p

    def walk(t, T):
        a = TAU * t / T
        passo, sobe, g = (.115, .034, .05) if zilu else (.092, .026, .085)
        p = pose(STAND, off=(.003 * sin(a) if zilu else .008 * sin(a), 0, -.010 + (.0025 if zilu else .005) * cos(2 * a - .6)),
                 pelvis=(.012 * cos(2 * a), .05 * sin(a), g * cos(a - .5)), spine_01=(0, -.04 * sin(a), 0), spine_02=(0, -.03 * sin(a), 0),
                 chest=(.012 * sin(2 * a), -.03 * sin(a), -g * cos(a - .5) * .8))
        anda(p, t / T, passo, sobe)
        p['neck'] = p['neck'] + V(.02 * cos(2 * a), 0, 0)
        if zilu:  # desfila: cabeça parada no espaço, queixo alto e cauda de bandeira
            p['head'] = p['head'] + V(-.05 - .02 * cos(2 * a), 0, .02 * sin(a))
            p['tail'] = sway(tail_arc(.75, 1.45, power=.8), lambda x: .26 * sin(a - 1.6 * x))
        else:  # passeia: cabeça balança, orelhas trabalham, pança atrasa
            p['head'] = p['head'] + V(.05 * cos(2 * a + .5), .06 * sin(a), .07 * sin(a + .4))
            p['ear_l'], p['ear_r'] = V(-.06 * cos(2 * a), .05, 0), V(-.06 * cos(2 * a), -.05, 0)
            p['jaw'] = V(.06)
            p['tail'] = sway(tail_arc(.6, 1.3), lambda x: .34 * sin(a - 2 * x) + .15 * x * sin(2 * a))
            barriga(p, .009 * sin(a - .9), .004 * cos(2 * a - 1.4), .04 * cos(2 * a - 1.4))
        return p

    def basic_attack(t, T):
        h1, h2, h3 = (ev['basic_attack'][f'hit_{i}'][0] for i in (1, 2, 3))
        B = pose(STAND, off=(0, .016, -.012), pelvis=(-.10, 0, 0), chest=(-.08, 0, 0), head=(.05, 0, 0), ear_l=(-.35, .1, 0), ear_r=(-.35, -.1, 0),
                 lid=.22, lidlow=.25, jaw=.12, tail=tail_arc(.1, .6))

        def golpe(k):
            s = 'l' if k > 0 else 'r'
            arma = pose(B, chest=(-.16, k * .20, k * .08), head=(.10, -k * .12, 0))
            bate = pose(B, off=(0, -.012, -.006), chest=(-.04, -k * .22, -k * .10), neck=(.03, 0, 0), head=(.04, k * .14, 0), jaw=.24, lid=.3)
            segue = pose(bate, chest=(.03, -k * .26, -k * .10), jaw=.16)
            for q, pos, ang in ((arma, P(k * (larg + .045), -.135, .188), (-.7, -.25, .9, 0)), (bate, P(-k * .004, -.228, .148), (-.15, -.40, .5, 0)),
                                (segue, P(-k * .045, -.190, .078), (.5, -.25, .3, 0))):
                q[f'f_{s}'], q[f'f_{s}_ang'] = pos, V(*ang)
            return arma, bate, segue
        d, e = golpe(-1), golpe(1)
        alto = pose(B, off=(0, .022, .008), pelvis=(-.46, 0, 0), spine_01=(-.05, 0, 0), chest=(-.05, 0, 0), neck=(.12, 0, 0), head=(.32, 0, 0),
                    f=(larg + .012, -.150, .262), f_ang=(-.8, -.4, .6, 0), jaw=.34, lid=.05, tail=tail_arc(-.2, .4))
        desce = pose(B, off=(0, -.020, -.030), pelvis=(.06, 0, 0), chest=(.10, 0, 0), neck=(.05, 0, 0), head=(.02, 0, 0), f=(larg, -.205, .034), f_ang=(0, -.3, .3, 0),
                     jaw=.30, lid=.35, tail=tail_arc(.6, 1.1))
        p = track([(0, STAND), (h1 - .06, d[0]), (h1, d[1]), (h1 + .07, d[2]), (h2 - .07, e[0]), (h2, e[1]), (h2 + .07, e[2]), (h3 - .10, alto), (h3, desce),
                   (h3 + .07, desce), (T, STAND)])(t)
        p['tail'] = sway(p['tail'], lambda x: .30 * sin(TAU * t / .33 - 2 * x) * smooth(0, .1, t) * (1 - smooth(T - .15, T, t)))
        return barriga(p, .010 * sin(TAU * t / .33), 0, .05 * bump(t, h3 + .03, .05))

    def interact_eat(t, T):
        m = ev['interact_eat']['bite']
        baixa = pose(STAND, off=(0, -.004, -.040), pelvis=(.12, 0, 0), spine_01=(.06, 0, 0), spine_02=(.05, 0, 0), chest=(.26, 0, 0), neck=(.58, 0, 0), head=(-.04, 0, 0),
                     f_ang=(0, .15, .55, 0), b_ang=(0, -.2, .25, 0), ear_l=(-.12, 0, 0), ear_r=(-.12, 0, 0), lid=.45, tail=tail_arc(-.1, .5) if zilu else tail_arc(.5, 1.2))
        fim = pose(STAND, neck=(-.08, 0, 0), head=(-.16, 0, .08), lid=.95, lidlow=.5, jaw=.05)
        a, b = m[0] - .18, m[-1] + .08
        p = track([(0, STAND), (a, baixa), (b, baixa), (b + .16, fim), (T - .06, fim if zilu else STAND), (T, STAND)])(t)
        for x in m:
            p['jaw'] = p['jaw'] + .42 * bump(t, x - .055, .035)
            p['head'] = p['head'] + V(.10 * bump(t, x, .045), .05 * bump(t, x + .03, .04) * (-1) ** m.index(x), 0)
        k = smooth(b + .04, b + .10, t) * (1 - smooth(T - .12, T, t))
        p['jaw'] = p['jaw'] + .07 * abs(sin(TAU * 4 * t)) * k  # lambe os beiços
        if not zilu:  # come sacudindo tudo
            k = smooth(.1, a, t) * (1 - smooth(b, b + .1, t))
            p['tail'] = sway(p['tail'], lambda x: .4 * sin(TAU * 3.3 * t - 2 * x) * k)
            barriga(p, .010 * sin(TAU * 3.3 * t) * k, 0)
        return p

    def interact_litter(t, T):
        digs = [(x, 1) for x in ev['interact_litter']['dig_l']] + [(x, -1) for x in ev['interact_litter']['dig_r']]
        olha = pose(STAND, off=(0, .010, -.022), pelvis=(-.04, 0, 0), chest=(.16, 0, 0), neck=(.38, 0, 0), head=(.24, 0, 0), ear_l=(-.05, .1, 0), ear_r=(-.05, -.1, 0),
                    f_ang=(0, .05, .2, 0), b_ang=(0, -.2, .3, 0), lid=.30, tail=tail_arc(.2, .9))
        ini, ult = min(digs)[0] - .2, max(digs)[0] + .16
        if zilu:  # termina ofendida: sacode a pata e vira a cara
            nojo = pose(STAND, off=(.006, .010, -.004), neck=(-.10, .22, 0), head=(-.22, .30, .10), lid=.62, chest=(-.03, .05, .04))
            nojo['f_r'], nojo['f_r_ang'] = P(-larg - .006, -.165, .115), V(.5, -.3, .2, 0)
        else:  # termina orgulhosa da obra
            nojo = pose(STAND, off=(0, -.006, .004), neck=(-.05, 0, 0), head=(-.15, -.15, .18), jaw=.28, tail=tail_arc(.8, 1.5))
        p = track([(0, STAND), (ini, olha), (ult, olha), (ult + .17, nojo), (T - .14, nojo), (T, STAND)])(t)
        d = .27 if zilu else .24
        for c, k in digs:  # estica, crava e puxa a areia para trás
            u = (t - c) / d + .5
            if 0 < u < 1:
                dy = -.075 * smooth(0, .38, u) + .150 * smooth(.42, .80, u) - .075 * smooth(.80, 1, u)
                dz = .045 * max(0, sin(math.pi * min(u / .42, 1))) + .018 * max(0, sin(math.pi * min(max(u - .78, 0) / .22, 1)))
                s = 'l' if k > 0 else 'r'
                p[f'f_{s}'] = p[f'f_{s}'] + V(-k * .006, dy, dz)
                p[f'f_{s}_ang'] = p[f'f_{s}_ang'] + V(.8 * smooth(.45, .75, u) * (1 - smooth(.8, 1, u)), 2.2 * dy, 0, 0)
                w = sin(math.pi * u)
                p['chest'] = p['chest'] + V(.03 * w, -k * .10 * w, k * .06 * w)
                p['head'] = p['head'] + V(0, k * .08 * w, 0)
                if not zilu:
                    p['pelvis'] = p['pelvis'] + V(0, k * .10 * w, k * .10 * w)
                    barriga(p, k * .010 * w, 0)
        k = smooth(ult + .14, ult + .19, t) * (1 - smooth(T - .20, T - .13, t))
        if zilu:
            p['f_r'] = p['f_r'] + V(.010 * sin(TAU * 11 * t), 0, .006 * cos(TAU * 11 * t)) * k
            p['f_r_ang'] = p['f_r_ang'] + V(.5 * sin(TAU * 11 * t), 0, 0, 0) * k
        else:
            p['pelvis'] = p['pelvis'] + V(0, .08 * sin(TAU * 5 * t), .10 * sin(TAU * 5 * t)) * k
            p['tail'] = sway(p['tail'], lambda x: .4 * sin(TAU * 5 * t - 2 * x) * k)
        return p

    def meow(t, T):
        v = ev['meow']['voice'][0]
        if zilu:  # ária: olhos fechados, queixo ao céu
            puxa = pose(STAND, chest=(.04, 0, 0), neck=(.08, 0, 0), head=(.06, 0, 0), lid=.6)
            canta = pose(STAND, off=(0, -.004, .004), chest=(-.06, 0, 0), neck=(-.16, 0, 0), head=(-.30, 0, .06), jaw=.42, lid=1, lidlow=.6, ear_l=(-.2, .1, 0), ear_r=(-.2, -.1, 0))
        else:  # berro: corpo inteiro para a frente, olhos arregalados
            puxa = pose(STAND, off=(0, .010, -.012), chest=(.06, 0, 0), neck=(.10, 0, 0), head=(.08, 0, 0), lid=.5, belly_s=(.05, .03, .06))
            canta = pose(STAND, off=(0, -.014, .004), chest=(-.05, 0, 0), neck=(-.02, 0, 0), head=(-.24, 0, -.08), jaw=.52, lid=0, ear_l=(.12, .1, 0), ear_r=(.12, -.1, 0), belly_s=(-.06, -.04, -.05))
        p = track([(0, STAND), (v * .55, puxa), (v, canta), (T - .22, canta), (T, STAND)])(t)
        k = smooth(v, v + .04, t) * (1 - smooth(T - .24, T - .14, t))
        p['jaw'] = p['jaw'] + (.05 * sin(TAU * 9 * t) - .16 * smooth(v + .15, T - .2, t)) * k  # "miAAau"
        p['head'] = p['head'] + V(.015 * sin(TAU * 9 * t), 0, 0) * k
        p['tail'] = sway(p['tail'], lambda x: .3 * x * sin(TAU * t / T))
        return p

    def hurt(t, T):
        dor = pose(STAND, off=(.006, .024, -.022), pelvis=(.05, -.05, 0), spine_01=(.08, 0, 0), chest=(-.05, .12, .06), neck=(.05, .16, 0), head=(.06, .22, .16), f_ang=(0, .1, .3, 0),
                   b_ang=(0, -.3, .3, 0), ear_l=(-.6, .2, 0), ear_r=(-.6, -.2, 0), lid=1, lidlow=.8, jaw=.30, tail=tail_arc(-.3, .6), belly_s=(.08, .05, -.10))
        p = track([(0, STAND), (.07, dor), (.14, dor), (T, STAND)])(t)
        p['off'] = p['off'] + V(.005 * sin(TAU * 16 * t), 0, 0) * bump(t, .1, .06)
        return p

    def dialogue_talk(t, T):
        a = TAU * t / T
        if zilu:  # entrevista: queixo alto, pálpebra a meio mastro e uma pata que dispensa o repórter
            p = pose(STAND, off=(.004 * sin(a), .004, -.002), neck=(-.09, .06 * sin(a), 0), head=(-.12 + .04 * sin(2 * a), .14 * sin(a - .4), .06 * sin(a + .8)), lid=.42 + .10 * sin(a), lidlow=.1)
            k = smooth(.12, .30, t / T) * (1 - smooth(.52, .68, t / T))
            alvo = P(larg + .012, -.176, .120)
            p['f_l'] = p['f_l'] + (alvo - p['f_l']) * k
            p['f_l_ang'] = p['f_l_ang'] + V(.5 + .7 * sin(3 * a), -.3, .25, 0) * k
            p['chest'], p['off'] = p['chest'] + V(-.03, 0, -.03) * k, p['off'] + V(-.008, .006, 0) * k
            p['tail'] = sway(R, lambda x: .22 * sin(a - 1.6 * x))
            pisca(p, t, .80 * T)
            return fala(p, a, .20)
        p = pose(STAND, off=(.005 * sin(a), 0, .004 * abs(sin(2 * a)) - .003), pelvis=(0, .03 * sin(2 * a), .04 * sin(2 * a)), neck=(-.02, .10 * sin(a), 0),
                 head=(-.08 + .07 * sin(2 * a), .16 * sin(a + .5), .20 * sin(a)), ear_l=(.05 * sin(4 * a), .1 * sin(2 * a), 0), ear_r=(.05 * sin(4 * a), .1 * sin(2 * a), 0))
        k = smooth(.45, .55, t / T) * (1 - smooth(.90, .99, t / T))  # cutuca o ar
        alvo = P(-larg - .004, -.190 - .018 * max(0, sin(TAU * 4 * t / T * 1.5)), .105)
        p['f_r'] = p['f_r'] + (alvo - p['f_r']) * k
        p['f_r_ang'] = p['f_r_ang'] + V(-.2, -.35, .3, 0) * k
        p['off'] = p['off'] + V(.010, .004, 0) * k
        p['tail'] = sway(R, lambda x: .34 * sin(2 * a - 2 * x))
        barriga(p, .008 * sin(2 * a - .9), .003 * cos(4 * a), .03 * cos(4 * a))
        pisca(p, t, .30 * T, .04)
        return fala(p, a, .32)

    # deitada de lado: L fica por cima. As patas de cima caem para o chão e a cauda também
    LADO = pose(g_rot=(0, 0, -1.47), hold=1, ground=1, spine_01=(.10, 0, 0), spine_02=(.08, 0, 0), chest=(.05, 0, 0), neck=(.12, 0, 0), head=(.05, 0, -.12), lid=1, lidlow=.6, jaw=.13,
                f=(larg, -.160, .058), f_ang=(.7, -.2, .15, 0), b=(G.HEAD['paw_b_l'][0], .165, .040), b_ang=(.6, .4, .1, 0), ear_l=(-.2, .1, 0), ear_r=(-.2, -.1, 0), tail=tail_arc(-.1, -.8, -.25, -.03))
    LADO['f_l'], LADO['b_l'] = P(larg * .15, -.142, .072), P(G.HEAD['paw_b_l'][0] * .2, .150, .058)

    def faint(t, T):
        if zilu:  # pata no peito, suspiro, chão
            testa = pose(STAND, off=(0, .018, -.004), pelvis=(-.10, 0, 0), chest=(-.16, .06, 0), neck=(.34, -.04, 0), head=(.20, .10, -.22), lid=.8, lidlow=.4, jaw=.22)
            testa['f_l'], testa['f_l_ang'] = P(.014, -.182, .256), V(-.6, -.45, .5, 0)
            balanca = pose(testa, off=(.012, .012, -.010), pelvis=(0, 0, .10), chest=(-.08, .1, .08), lid=1, lidlow=.6)
            k = [(0, STAND), (.24, testa), (.46, testa), (.60, balanca)]
        else:  # as quatro patas desistem ao mesmo tempo
            mole = pose(STAND, off=(.005, 0, -.030), pelvis=(0, 0, .06), neck=(.12, 0, 0), head=(.18, 0, .15), lid=.6, jaw=.1, f_ang=(0, .1, .6, 0), b_ang=(0, -.4, .6, 0))
            poca = pose(mole, off=(0, 0, -.070), neck=(.20, 0, 0), head=(.12, 0, .20), lid=.9, lidlow=.5, belly_s=(.25, .12, -.40), f_ang=(0, .1, 1.1, .3), b_ang=(0, -.7, 1.1, .3))
            k = [(0, STAND), (.18, mole), (.42, poca), (.60, poca)]
        meio = pose(LADO, g_rot=(0, 0, -.75), f=(larg, -.150, .045), b=(G.HEAD['paw_b_l'][0], .140, .030), jaw=.2)
        p = track([*k, (.76, meio), (.90, LADO), (T, LADO)])(t)
        q = bump(t, .97, .05)
        p['neck'], p['jaw'] = p['neck'] + V(0, 0, .10 * q), p['jaw'] + .10 * q  # a cabeça quica
        for s, x in SIDES:
            p[f'f_{s}'] = p[f'f_{s}'] + V(0, -.010, .014) * bump(t, .94 + .05 * x, .05)
        p['tail'] = sway(p['tail'], lambda x: .5 * x * bump(t, 1.04, .07))
        return barriga(p, -.012 * bump(t, .96, .04), 0, .08 * bump(t, .96, .05))

    return {'walk': walk, 'basic_attack': basic_attack, 'interact_eat': interact_eat, 'interact_litter': interact_litter, 'meow': meow, 'hurt': hurt,
            'dialogue_talk': dialogue_talk, 'faint': faint}
