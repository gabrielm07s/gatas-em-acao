"""Fase 5: o que mobilia o salão. Trono de latas, pilha de pratos, caixotes, estantes interditadas e os canos altos da Ziluzinha.

As alturas são sempre as de levels.json: 0,70 / 0,90 / 1,70 / 1,80 / 2,10 / 3,10. Os degraus de 1,30 a 1,40 m só a Ziluzinha vence.
"""
from arq_cov import *  # noqa: F403

VINHO, CORDA = '#a83048', '#a98d62'
TRONO = (11.0, 1.06)             # centro do assento
CX_NORTE, CX_SUL, PILHA = (9.28, 1.78), (13.12, 9.98), (14.30, 9.62)
LUSTRE = (13.20, 3.10, 8.50)     # centro do tampo
R_CANO = .15


def _latas(p, x0, x1, y0, y1, z, r, h, passo_z=0., giro=0., k=None):
    """Fileiras de latas de frente, alternadas, com uma ou outra fora do lugar."""
    linhas = round((y1 - y0) / h)
    h = (y1 - y0) / linhas
    for j in range(linhas):
        n = int((x1 - x0) / (2 * r + .004))
        folga = (x1 - x0 - 2 * r * n) / max(n, 1)
        for i in range(n):
            u = x0 + r + folga / 2 + i * (2 * r + folga)
            lata_conserva(p, u, y0 + j * h, z + rr(-.012, .012) - passo_z * j, r * .985, h, k, n=9, ry=rr(-.6, .6) + giro)


def trono():
    p = Peca('trono_de_latas_malha')
    X, Z = TRONO
    w, d, topo = 1.80, 1.40, 1.80
    with p.em(X, 0, Z):
        p.cx('fosco', '#16120f', 0, 0, -.02, w - .30, topo - .06, d - .24, r=0, varia=0)
        # corpo: latão grande embaixo, lata média no meio, pequenas em cima; frente e lados
        for (y0, y1, r, h) in ((0, .62, .145, .31), (.62, 1.26, .112, .213), (1.26, 1.735, .090, .158)):
            _latas(p, -w / 2, w / 2, y0, y1, d / 2 - r - .012, r, h)
            for s in (-1, 1):
                with p.em(s * (w / 2), 0, -.10, ry=s * PI / 2):
                    _latas(p, -d / 2 + .12, d / 2 - r * 1.2, y0, y1, -r - .010, r, h)
        # assento: tábua forrada com friso de moedas
        p.cx('madeira_velha', '#7a5638', 0, topo - .062, 0, w + .02, .058, d + .02, r=.010, fio=0)
        p.cx('tecido', VINHO, 0, topo - .010, -.02, w - .10, .010, d - .10, r=.004, varia=0)
        for i in range(26):
            u = -w / 2 + .035 + i * (w - .07) / 25
            p.add('metal', OURO, cil(.026, .026, .006, 10, .001), u, topo - .033, d / 2 + .010, rx=PI / 2)
        # passadeira de veludo que desce do encosto até o chão
        cam = [(-.44, 2.20), (-.43, 2.04), (-.40, 1.84), (-.30, topo + .003), (.20, topo + .003), (.66, topo + .003), (.725, 1.77), (.735, 1.4), (.735, .7), (.75, .12), (.80, .010), (.95, .006), (1.30, .006), (1.50, .006)]
        g = pano(cam, .74, nl=9, onda=.003, k=3, seed=4)
        p.add('tecido', VINHO, g, ry=-PI / 2, varia=0)
        for s in (-1, 1):
            f = pano(cam, .045, nl=3, onda=.0, k=3, esp=.0065, seed=4)
            p.add('tecido', '#d2a344', f, s * .325, 0, 0, ry=-PI / 2, varia=0)
        # encosto: duas colunas de latas, o tampo de panela dourado e o leque de talheres
        for s in (-1, 1):
            for j, (r, h) in enumerate(((.13, .26), (.13, .26), (.115, .22), (.10, .19), (.085, .15))):
                y = topo + sum((.26, .26, .22, .19, .15)[:j])
                lata_conserva(p, s * .72, y, -.50, r, h, n=12, ry=rr(-1, 1))
            p.add('metal', OURO, torno([(0, .0), (.07, 0), (.075, .02), (.05, .04), (.02, .055), (.028, .10), (0, .13)], 12, ang=60), s * .72, topo + 1.08, -.50)
        p.cx('madeira_velha', '#7a5638', 0, topo, -.62, 1.30, 1.05, .06, r=.010, fio=1)
        for i in range(3):  # encosto estofado e claro: a Ziluzinha precisa aparecer na frente dele
            for j in range(2):
                p.add('tecido', '#e3c98f', almofada(.40, .10, .50, 8), (i - 1) * .40, topo + .27 + j * .50, -.575, rx=PI / 2, varia=.04)
        with p.em(0, 2.62, -.50, rx=PI / 2):
            p.add('metal', OURO, torno([(0, .075), (.10, .070), (.30, .040), (.41, .012), (.43, .020), (.45, .012), (.45, -.01), (0, -.01)], 36, ang=30), varia=0)
            p.add('metal', '#b5803a', torno([(0, .070), (.028, .072), (.022, .10), (.050, .125), (.045, .15), (0, .16)], 14, ang=60))
        for i in range(15):
            a = -1.35 + 2.7 * i / 14
            c = .62 if i % 2 == 0 else .50
            f = (concha, garfo, colher, garfo)[i % 4](c)
            r0 = .40
            p.add('metal', (PRATA, OURO)[i % 2], f, r0 * math.sin(a), 2.62 + r0 * math.cos(a), -.535, rz=-a)
        for i in range(9):  # coroa de tampinhas em volta da tampa
            a = TAU * i / 9
            tampinha(p, .355 * math.sin(a), 2.62 + .355 * math.cos(a), -.475, r=.040, rx=PI / 2)
        p.solido('trono_de_latas', 0, 0, 0, w, topo, d)
        p.solido('encosto_do_trono', 0, topo, -.55, 1.70, 1.30, .26)
        # montes de tampinhas e moedas no pé, encostados nas latas
        for s in (-1, 1):
            for k in range(20):
                q, e = rr(0, 1), rr(0, 1)
                y = .10 * (1 - q) * (1 - e * .6)
                f = dict(rx=rr(-.5, .5), rz=rr(-.5, .5)) if y > .02 else {}
                if k % 3:
                    tampinha(p, s * (.46 + .40 * e), y, .74 + .30 * q, r=rr(.036, .050), dentes=8, **f)
                else:
                    p.add('metal', OURO, cil(.027, .027, .005, 9, .001), s * (.46 + .40 * e), y + .004, .74 + .30 * q, **f)
    return p


def pilha():
    """Pilha de pratos, com a travessa por cima. O tampo é a travessa: 1,70 m."""
    p = Peca('pilha_de_pratos_malha')
    x, z = PILHA
    with p.em(x, 0, z):
        for s in (-1, 0, 1):
            p.cx('madeira_velha', CARCOMIDA, 0, 0, s * .42, 1.00, .09, .10, r=0)
        for k in range(6):
            ripa(p, CARCOMIDA, -.42 + k * .168, .09, 0, .145, .028, 1.00, fio=2)
        for i, (a, b, r) in enumerate(((-.265, -.265, .232), (.265, -.27, .225), (-.27, .265, .222), (.265, .262, .235), (0, .02, .20))):
            pilha_pratos(p, a, b, .118, 1.655, r)
        for a, b in ((.0, -.40), (.42, .02), (-.02, .43)):  # xícaras penduradas entre as colunas
            p.add('laca', ('#d98f8a', '#8fb0c0', LOUCA)[int(rng.integers(3))], torno([(0, 0), (.030, 0), (.055, .05), (.060, .075), (.054, .073), (.028, .01), (0, .01)], 12, ang=60), a * .92, .118, b * .92)
        p.add('laca', LOUCA, casca([anel(.84, .84, 1.652, .16), anel(1.00, 1.00, 1.688, .20), anel(1.02, 1.02, 1.700, .20), anel(.99, .99, 1.7000, .19), anel(.90, .90, 1.6985, .16)], ang=40), varia=0)
        p.add('laca', '#4f7fa6', casca([anel(1.012, 1.012, 1.6945, .20), anel(1.030, 1.030, 1.699, .20), anel(1.020, 1.020, 1.7025, .20), anel(.965, .965, 1.7012, .18)], ang=40, tampa0=False, tampa1=False), varia=0)
        p.solido('pilha_de_pratos', 0, 0, 0, 1.0, 1.70, 1.0)
    return p


def caixotes():
    p = Peca('caixotes')
    for nome, (x, z) in (('caixote_norte', CX_NORTE), ('caixote_sul', CX_SUL)):
        caixote_sabao(p, x, 0, z, .90)
        p.solido(nome, x, 0, z, .90, .90, .90)
    return p


def cano_alto(p):
    """O cano grosso que dá a volta no canto sudeste: a passarela da Ziluzinha, com o alto a 3,10 m."""
    y = 3.10 - R_CANO
    cano(p, [(16.70, y, .10), (16.70, y, 11.70), (11.32, y, 11.70), (11.32, y, 12.0)], R_CANO, '#7f9c92', n=16, R=.32)
    for z in (1.6, 4.3, 7.7, 10.3):
        bracadeira(p, (16.70, y, z), 'z', R_CANO, (17.0, y, z))
    for x in (15.2, 12.6):
        bracadeira(p, (x, y, 11.70), 'x', R_CANO, (x, y, 12.0))
    flange(p, (16.70, y, 3.0), 'z', R_CANO * .86, e=.026)
    flange(p, (16.70, y, 8.9), 'z', R_CANO * .86, e=.026)
    flange(p, (13.9, y, 11.70), 'x', R_CANO * .86, e=.026)
    p.solido('cano_alto', 16.70, 2.84, 5.92, .26, .26, 11.80)
    p.solido('cano_alto', 13.98, 2.84, 11.70, 5.20, .26, .26)


def tambor(p, x, z, cor, h=.90, r=.29, giro=0):
    perf = [(0, 0), (r * .98, 0), (r * 1.02, .008), (r, .022), (r, h * .32), (r * 1.035, h * .335), (r, h * .35), (r, h * .65), (r * 1.035, h * .665), (r, h * .68), (r, h - .022), (r * 1.02, h - .008), (r * 1.02, h), (r * .95, h), (r * .94, h - .012), (0, h - .012)]
    with p.em(x, 0, z, ry=giro):
        p.add('ferro_velho', cor, torno(perf, 22, ang=35))
        p.add('ferro_velho', '#5f5c57', cil(.034, .034, .014, 10), r * .62, h - .013, 0)
        adesivo(p, DEDETIZACAO, 0, h * .50, r + .006, .34, .115)


def norte(leve, luzes):
    p = Peca('norte')
    # estante do noroeste, tampo a 2,10: sobe-se pelo cano baixo da parede oeste
    estante(p, 'prateleira_noroeste', 7.02, .43, 0, 2.60, .56, 2.10, (.14, .62, 1.10, 1.58), cheio=.84)
    # estante do nordeste em dois lances: 2,10 e 3,10
    estante(p, 'prateleira_nordeste', 13.82, .43, 0, 2.10, .56, 2.10, (.14, .62, 1.10, 1.58), cor='#8d8468', cheio=.84)
    estante(p, 'prateleira_alta', 15.68, .43, 0, 1.58, .56, 3.10, (.14, .72, 1.30, 1.88, 2.46), cor='#8d8468', cheio=.78)
    for i, c in enumerate(('#b5382e', '#d59b2a')):
        engradado(p, 13.18 + i * .47, 0, 1.02, .45, .35, .42, c, garrafas=False)
        engradado(p, 13.18 + i * .47, .35, 1.02, .45, .35, .42, ('#2f6b8a', '#b5382e')[i], giro=.0)
    p.solido('engradados_nordeste', 13.415, 0, 1.02, .92, .70, .42)
    # tambores encostados na parede leste, sob o cano alto
    tambor(p, 16.52, 1.42, '#5f7f8c', giro=-1.2)
    tambor(p, 16.50, 2.86, '#b98a35', giro=-1.7)
    p.solido('tambores_leste', 16.51, 0, 1.42, .56, .90, .56)
    p.solido('tambores_leste', 16.50, 0, 2.86, .56, .90, .56)
    tartaruga(p, 16.995, 2.02, 2.14, 3, luzes, 'canto_nordeste', .95, 1.5)
    tartaruga(p, 9.55, 3.30, .005, 0, luzes, 'norte_oeste', 1.25, 1.6)
    tartaruga(p, 12.45, 3.30, .005, 0, luzes, 'norte_leste', 1.25, 1.6)
    tartaruga(p, 5.95, 3.05, .005, 0, luzes, 'canto_noroeste', .9, 1.5)
    fita_zebrada(leve, [(5.68, 1.42, .735), (8.36, 1.18, .735)], .16, seed=1, n=12)
    fita_zebrada(leve, [(12.80, 1.30, .735), (14.86, 1.52, .735), (16.46, 1.36, .735)], .13, seed=2, n=9)
    return p


def leste(leve, luzes):
    p = Peca('leste')
    # porta da despensa, interditada
    with p.em(17.0, 0, 6.0, 3):
        for s in (-1, 1):
            p.cx('madeira_velha', '#4f6b5c', s * .93, 0, .035, .16, 2.62, .11, r=.010, fio=1)
        p.cx('madeira_velha', '#4f6b5c', 0, 2.54, .035, 2.02, .18, .12, r=.010, fio=0)
        for s in (-1, 1):
            p.cx('madeira_velha', '#67897a', s * .425, .01, .030, .835, 2.52, .045, r=.004, fio=1, varia=.06)
            for y, h in ((.16, .92), (1.24, 1.12)):
                for q in ((-.30, 0, .07, h), (.30, 0, .07, h), (0, 0, .67, .07), (0, h - .07, .67, .07)):
                    p.cx('madeira_velha', '#587767', s * .425 + q[0], y + q[1], .058, q[2], q[3], .022, r=.004)
            p.add('metal', '#a08243', esfera(.030, 10, 6), s * .07, 1.12, .10)
        for (x, y, a, c) in ((0, .62, .10, 2.10), (.03, 1.50, -.13, 2.14), (-.04, 2.06, .06, 2.06)):  # tábuas pregadas
            p.cx('madeira_velha', '#b3946c', x, y, .092, c, .165, .026, r=.003, fio=0, rz=a, varia=.10)
            for s in (-1, 1):
                for e in (-.035, .035):
                    p.add('metal', '#77736c', esfera(.010, 6, 4), x + s * c * .44, y + .082 + s * c * .44 * math.tan(a) + e, .108)
        adesivo(p, INTERDITADO, 0, 1.92, .118, .86, .285, rz=.05)
        p.cx('fosco', '#0d0b0a', 0, .0, .010, 1.72, 2.54, .012, r=0, varia=0)
        p.solido('porta_interditada', 0, 0, .06, 2.0, 2.7, .12)
    fita_zebrada(leve, [(16.84, 2.36, 4.94), (16.80, .86, 7.06)], .06, larg=.09, seed=3, n=10)
    fita_zebrada(leve, [(16.84, 1.02, 4.94), (16.79, 2.22, 7.06)], .07, larg=.09, seed=6, n=10)
    tartaruga(p, 16.995, 3.02 + .62, 6.0, 3, luzes, 'porta', 1.35, 1.7)
    # bancada com cuba, tampo a 0,90
    x0, z0, z1 = 16.32, 7.98, 11.02
    zc, w = (z0 + z1) / 2, z1 - z0
    with p.em(17.0, 0, zc, 3):
        d = 17.0 - x0
        for i in range(4):
            u = -w / 2 + .05 + i * (w - .10) / 3
            p.cx('madeira_velha', '#6f8577', u, 0, d / 2 + .02, .07, .86, d - .10, r=.006, fio=1)
        p.cx('madeira_velha', '#6f8577', 0, .22, d / 2, w - .06, .030, d - .12, r=.004, fio=0)
        p.cx('lajeado', '#d0cabb', 0, .845, d / 2, w, .055, d, r=.012, s=2, fio=0)
        for u in (-.98, -.50):
            lata_conserva(p, u, .25, .34, .14, .30, n=14, ry=.4 * u)
        saco_de_pano(p, .10, .25, .36, .19, .50, giro=.3)
        saco_de_pano(p, .92, .25, .34, .17, .46, '#c0a884', giro=1.1)
        # torneira e cuba esmaltada rente ao tampo
        p.add('laca', LOUCA, torno([(.225, .003), (.215, .005), (.200, -.002), (.19, -.03), (0, -.05)], 24, ang=40), .55, .902, d / 2 + .02)
        p.add('ferro_velho', '#a9a7a0', tubo([(.55, .90, .07), (.55, 1.22, .07), (.55, 1.30, .13), (.55, 1.28, .22), (.55, 1.20, .24)], .016, 8, 4))
        volante(p, .72, 1.02, .02, .045, '#2f6db0', rx=PI / 2)
        for u, c in ((-1.38, '#c9862f'), (-1.24, '#8f2f22'), (1.36, '#6d7a35')):
            pote(p, u, .90, .10, .055, .19, c)
        p.solido('bancada_leste', 0, 0, d / 2, w, .90, d)
    cano(p, [(16.93, .10, 7.6), (16.93, 2.4, 7.6), (17.0, 2.4, 7.6)], .045, '#a06b4a', R=.06)
    valvula(p, 16.93, 1.35, 7.6, 'y', .045, alto=.085, rz=PI / 2)
    cano_alto(p)
    tartaruga(p, 16.995, 2.20, 9.45, 3, luzes, 'bancada', 1.2, 1.6)
    return p


def sul(leve, luzes):
    p = Peca('sul')
    estante(p, 'prateleira_sul', 9.18, 11.58, 2, 3.10, .56, 1.70, (.14, .60, 1.06), cor='#8b7560', cheio=.84)
    for i, c in enumerate(('#2f6b8a', '#b5382e')):
        for j in range(3):
            engradado(p, 11.05 + i * .47, j * .30, 11.50, .45, .30, .40, (c, '#d59b2a', '#3f7a55')[(i + j) % 3], garrafas=j == 2)
    p.solido('engradados_sul', 11.285, 0, 11.50, .92, .90, .40)
    # sacos e caixotes de feira no canto sudeste
    saco_de_pano(p, 16.55, 0, 11.52, .27, .66, giro=.5)
    saco_de_pano(p, 16.02, 0, 11.66, .22, .52, '#c0a884', giro=1.6)
    p.solido('sacos', 16.55, 0, 11.52, .46, .50, .42)
    p.solido('sacos', 16.02, 0, 11.66, .38, .40, .34)
    tartaruga(p, 9.2, 2.62, 11.995, 2, luzes, 'sul_oeste', 1.25, 1.6)
    tartaruga(p, 13.3, 2.22, 11.995, 2, luzes, 'sul_leste', 1.25, 1.6)
    fita_zebrada(leve, [(10.72, 1.24, 11.275), (9.18, 1.36, 11.275), (7.64, 1.20, 11.275)], .14, seed=8, n=9)
    fita_zebrada(leve, [(7.4, 4.55, 11.70), (5.14, 3.10, 9.7)], .42, larg=.09, seed=9, n=12)
    fita_zebrada(leve, [(14.6, 4.55, 11.70), (16.86, 3.75, 9.7)], .30, larg=.09, seed=10, n=12)
    return p


def oeste(leve, luzes):
    p = Peca('oeste')
    # cano baixo da parede oeste: degrau de 0,70 para a estante do noroeste
    r = .16
    y = .70 - r
    cano(p, [(5.0, y, 3.70), (5.40, y, 3.70), (5.40, y, .92), (5.40, 0, .92)], r, '#a0705a', n=16, R=.22)
    for z in (1.35, 2.92):
        flange(p, (5.40, y, z), 'z', r * .80, e=.022)
        p.cx('lajeado', '#a39d90', 5.40, 0, z, .30, .40, .16, r=.012)
    valvula(p, 5.40, y, 2.12, 'z', r * .62, alto=.10, rz=-PI / 2)
    p.solido('cano_baixo', 5.40, .30, 2.25, .25, .40, 2.70)
    # quadro de registros da parede oeste, perto da caixa de areia
    for i, (z, c) in enumerate(((8.35, '#7f9088'), (8.72, '#a06b4a'), (9.09, '#7f9c92'))):
        cano(p, [(5.07, 0, z), (5.07, 3.1 + .25 * i, z), (5.0, 3.1 + .25 * i, z)], .050, c, R=.06)
        valvula(p, 5.07, 1.25 + .22 * i, z, 'y', .050, ('#b23a2c', '#2f6db0', '#d0a030')[i], alto=.09, rz=-PI / 2)
        bracadeira(p, (5.07, 2.4, z), 'y', .050, (5.0, 2.4, z))
    # canto sudoeste: o cantinho da caixa de areia, com papelão, tapete de saco e vassoura
    caixa_papelao(p, 5.36, 0, 11.56, .60, .46, .56, giro=.10)
    caixa_papelao(p, 5.34, .46, 11.60, .46, .34, .42, giro=-.22, aberta=True)
    caixa_papelao(p, 6.02, 0, 11.70, .48, .34, .40, giro=-.08)
    adesivo(p, FRAGIL, 5.42, .24, 11.845 - .565, .34, .11, ry=PI + .10)
    p.solido('caixas_de_papelao', 5.36, 0, 11.60, .62, .78, .60)
    p.solido('caixas_de_papelao', 6.02, 0, 11.70, .48, .34, .42)
    g = tampo(1.25, .008, .95, .05, .003, 4, 1)
    p.add('tecido', '#b59a6d', g, 6.30, 0, 10.35, ry=.16, varia=0)
    for s in (-1, 1):
        p.add('tecido', '#8a3a34', caixa(.05, .0095, .86, 0, 1), 6.30 + s * .50 * math.cos(.16), 0, 10.35 - s * .50 * math.sin(.16), ry=.16)
    p.add('madeira_velha', '#b3946c', tubo([(6.72, .16, 11.62), (6.80, 1.42, 11.94)], .013, 7, 1))
    p.add('tecido', '#c9a552', torno([(.035, .20), (.075, .13), (.115, .02), (.10, 0), (0, 0)], 12, ang=60), 6.715, 0, 11.61, s=(1, 1, .5), rx=-.22)
    tartaruga(p, 5.135, 2.30, 9.7, 1, luzes, 'caixa_de_areia', 1.3, 1.6)
    tartaruga(p, 5.135, 2.60, 2.3, 1, luzes, 'oeste', 1.1, 1.6)
    # fita arrebentada na passagem: uma ponta de cada lado, caída até o chão
    fita_zebrada(leve, [(5.07, 1.62, 4.50), (5.13, .95, 4.40), (5.22, .30, 4.34), (5.42, .030, 4.22), (5.80, .012, 4.30), (6.15, .012, 4.12)], .0, seed=11, n=4, torce=.9)
    fita_zebrada(leve, [(5.07, 1.62, 7.50), (5.12, .85, 7.62), (5.24, .16, 7.70), (5.52, .020, 7.80), (6.02, .012, 7.66)], .0, seed=12, n=4, torce=.9)
    return p


def agua(leve):
    """Poças rasas do salão e o filete do túnel."""
    for i, (x, z, r) in enumerate(POCAS):
        f = np.random.default_rng(40 + i).uniform(0, TAU, 4)
        t = np.linspace(0, TAU, 41)
        b = r * (1 + .13 * np.sin(2 * t + f[0]) + .09 * np.sin(3 * t + f[1]) + .05 * np.sin(7 * t + f[2]))
        P2 = np.stack([np.stack([x + b * k * np.cos(t), z + b * k * np.sin(t)], -1) for k in (.001, .5, 1)])
        leve.add('esgoto', '#ffffff', plano(P2, lambda a, c: (a, .004, c), (0, 1, 0)), varia=0)
    xs = np.linspace(0, 4.9, 22)
    lado = .15 + .05 * np.sin(xs * 2.3) + .03 * np.sin(xs * 5.1 + 1)
    meio = 6.05 + .07 * np.sin(xs * 1.3)
    P2 = np.stack([np.stack([xs, meio + s * lado], -1) for s in (-1, 1)])
    leve.add('esgoto', '#ffffff', plano(P2, lambda a, c: (a, .004, c), (0, 1, 0)), varia=0)
