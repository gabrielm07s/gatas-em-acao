"""Fase 2: móveis e objetos fixos da cozinha, despensa, varanda e quintalzinho. Tampos nas alturas de levels.json."""
from arquitetura import ACO, BRANCO, CLARA, ESCURA, FERRO, LATAO, MADEIRA, MEDIA, plafon, quad, quadro
from casa import CAL, QY, TELHA, TETO, y_telhado
from kit import *  # noqa: F403
from moveis import botao, cadeira, planta, puxador

LOUCA, PALHA, BARRO = '#f6f4ec', '#c9a46a', '#b0603c'
ESMALTE, COBRE, VERMELHAO = '#eceee8', '#c8764a', '#9a3f31'


def pote(p, x, y, z, r, h, cor, tampa='#c9a35c', vidro=False):
    """Pote de mantimento: louça ou vidro com conteúdo, e tampa."""
    if vidro:
        p.add('vidro_copo', '#e8f2ee', torno([(0, 0), (r * .92, 0), (r, .006), (r, h * .80), (r * .70, h * .90), (r * .70, h * .94)], 14, ang=50), x, y, z, varia=0)
        p.add('fosco', cor, torno([(0, .004), (r * .9, .006), (r * .9, h * rr(.45, .72)), (0, h * .62)], 10), x, y, z, varia=.12)
    else:
        p.add('laca', cor, torno([(0, 0), (r * .8, 0), (r, h * .18), (r * 1.02, h * .62), (r * .78, h * .90), (r * .70, h * .94)], 14, ang=50), x, y, z, varia=.08)
    p.add('laca' if vidro else 'madeira', tampa, torno([(0, h * .93), (r * .76, h * .93), (r * .76, h), (r * .2, h * 1.01), (0, h * 1.01)], 10), x, y, z)


def lata(p, x, y, z, r, h, cor, rotulo):
    p.add('metal', cor, torno([(0, 0), (r, 0), (r * 1.03, .004), (r, .008), (r, h - .008), (r * 1.03, h - .004), (r, h), (0, h - .004)], 18, ang=40), x, y, z)
    p.add('fosco', rotulo, torno([(r * 1.015, h * .24), (r * 1.015, h * .76)], 18), x, y, z, varia=.1)


def cesto(p, x, y, z, r, h, cor='#b98a52'):
    p.add('trico', cor, torno([(0, 0), (r * .82, 0), (r * .9, .012), (r, h), (r * 1.05, h + .012), (r * .95, h + .008), (r * .88, .03), (0, .025)], 22, ang=50), x, y, z, varia=.08)
    p.add('tecido', '#8f6a3c', toro(r * 1.01, .011, 26, 6), x, y + h + .006, z)


def saco(p, x, y, z, w, h, d, cor='#d8c49a', giro=0):
    """Saco de estopa cheio: estufado, com costura na boca."""
    with p.em(x, y, z, ry=giro):
        p.cx('tecido', cor, 0, 0, 0, w - .03, h, d - .03, r=min(h, d) * .28, s=3, div=4, fofo=(.014, 0, .014), amassa=.007, varia=.06)
        p.add('tecido', '#a58a5c', tubo([(-w * .42, h * .985, 0), (0, h * 1.0, .006), (w * .42, h * .985, 0)], .005, 6, 4))


def saco_amarrado(p, x, y, z, r, h, cor='#cdb286', giro=0):
    """Saco em pé, bojudo, com a boca amarrada com barbante."""
    with p.em(x, y, z, ry=giro):
        p.add('tecido', cor, torno([(0, 0), (r * .82, 0), (r * 1.02, h * .10), (r * 1.04, h * .40), (r * .86, h * .66), (r * .42, h * .82), (r * .28, h * .87), (r * .50, h * .98), (r * .36, h * 1.01), (0, h * .93)], 20, liso=2, ang=50), s=(1, 1, .86), varia=.05)
        p.add('tecido', '#8f4a3c', toro(r * .30, .008, 18, 5), 0, h * .865, 0, s=(1, 1, .86))


def caixote(p, x, y, z, w=.34, h=.24, d=.30, giro=0):
    """Caixote de feira, de ripas com frestas."""
    with p.em(x, y, z, ry=giro):
        for sx in (-1, 1):
            for sz in (-1, 1):
                p.cx('madeira', '#a98259', sx * (w / 2 - .016), 0, sz * (d / 2 - .016), .030, h, .030, r=.004, fio=1)
        for k in range(3):
            yy = k * h / 3 + .008
            for s in (-1, 1):
                p.cx('madeira', '#c39a6c', 0, yy, s * (d / 2 + .004), w, h / 3 - .022, .010, r=.003, varia=.12)
                p.cx('madeira', '#c39a6c', s * (w / 2 + .004), yy, 0, .010, h / 3 - .022, d, r=.003, varia=.12)
        p.cx('madeira', '#b18a60', 0, 0, 0, w - .02, .012, d - .02, r=.002)


def cacho(p, x, y, z, n, r, cor, sorte):
    for i in range(n):
        q = sorte.normal(size=3); q /= np.linalg.norm(q)
        p.add('laca', cor, esfera(r, 9, 6, .9), x + q[0] * r * 1.7, y + q[1] * r * 1.9, z + q[2] * r * 1.7, varia=.18)


def renda_tira(p, x0, x1, y, z, cai=.075):
    """Bico de crochê pendurado na frente de uma prateleira (face +Z)."""
    n = max(int((x1 - x0) / .11), 2)
    xs = np.linspace(x0, x1, n * 6 + 1)
    baixo = y - cai * (.55 + .45 * np.abs(np.sin((xs - x0) / (x1 - x0) * n * PI)))
    P = np.stack([np.stack([xs, np.full(len(xs), y), np.full(len(xs), z)], -1), np.stack([xs, baixo, np.full(len(xs), z + .006)], -1)])
    p.add('renda', '#ffffff', malha(P, P[..., :2], ang=80), varia=0)


def tabua(p, nome, x0, x1, z0, z1, top, parede, cor=MADEIRA, renda=None):
    """Prateleira de madeira maciça sobre mãos francesas, com o topo exatamente em `top`. parede: lado encostado."""
    w, d = x1 - x0, z1 - z0
    p.cx('madeira', cor, (x0 + x1) / 2, top - .046, (z0 + z1) / 2, w, .046, d, r=.008, s=2)
    p.solido(nome, (x0 + x1) / 2, top - .046, (z0 + z1) / 2, w, .046, d)
    longo_x = parede in ('-z', '+z')
    a, b = (x0, x1) if longo_x else (z0, z1)
    fundo = dict([('-z', z0), ('+z', z1), ('-x', x0), ('+x', x1)])[parede]
    s = 1 if parede[0] == '-' else -1
    alcance = (d if longo_x else w) - .06
    for u in np.linspace(a + .08, b - .08, max(int((b - a) / .55) + 1, 2)):
        pt = lambda q, y, u=u: (u, y, fundo + s * q) if longo_x else (fundo + s * q, y, u)
        p.add('madeira', ESCURA, tubo([pt(.012, top - .30), pt(.012, top - .05)], .017, 6, 1))
        p.add('madeira', ESCURA, tubo([pt(.012, top - .28), pt(alcance * .45, top - .17), pt(alcance, top - .055)], .015, 6, 4))
        p.add('madeira', ESCURA, tubo([pt(.012, top - .058), pt(alcance, top - .058)], .014, 6, 1))
    if renda:
        renda_tira(renda, x0 + .01, x1 - .01, top - .046, z1 + .003)


# ---------- cozinha ----------

def fogao_lenha(luzes):
    f = Peca('fogao_lenha')
    x0, x1, d = .35, 1.85, .75
    w = x1 - x0
    xc = (x0 + x1) / 2
    # alvenaria em cimento vermelhão, com o vão da lenha
    f.cx('cimento', '#ffffff', xc, 0, d / 2 - .03, w - .02, .075, d - .10, r=.004)
    for a, b in ((x0, .50), (1.07, x1)):
        f.cx('cimento', '#ffffff', (a + b) / 2, .075, d / 2 - .015, b - a, .715, d - .03, r=.022, s=3)
    f.cx('cimento', '#ffffff', .785, .50, d / 2 - .015, .57, .29, d - .03, r=.020, s=2)
    f.cx('fosco', '#2a1d16', .785, .075, .03, .57, .43, .05, r=0)  # fundo preto do vão
    sorte = np.random.default_rng(9)
    for i, (x, y) in enumerate(((.57, .115), (.70, .115), (.84, .112), (.98, .118), (.63, .205), (.77, .208), (.92, .204), (.71, .295), (.85, .292))):
        r = .046 + sorte.uniform(-.006, .008)
        f.add('madeira', '#8a6240', cil(r, r * .94, .62, 9, .004), x, y, .04, rx=PI / 2, ry=sorte.uniform(-.05, .05), varia=.2)
        f.add('madeira', '#d9b684', cil(r * .9, r * .9, .004, 9, 0), x, y, .66, rx=PI / 2, varia=.2)
    # boca da fornalha, de ferro, com brasa atrás da grade
    f.cx('metal', '#3a3836', 1.45, .34, d - .022, .42, .30, .022, r=.008)
    f.cx('brasa', '#ffffff', 1.45, .385, d - .014, .32, .20, .006, r=0)
    for k in range(6):
        f.cx('fosco', '#1d1b1a', 1.45 - .14 + k * .056, .37, d - .004, .016, .24, .012, r=.004)
    for y in (.385, .575):
        f.cx('fosco', '#1d1b1a', 1.45, y, d - .002, .36, .016, .012, r=.004)
    botao(f, 1.63, .49, d + .004, '#3a3836', .014)
    f.cx('metal', '#2f2d2c', 1.45, .20, d - .020, .34, .075, .02, r=.006)  # gaveta de cinza
    # chapa de ferro com três bocas
    f.cx('cimento', '#ffffff', xc, .79, d / 2 - .010, w + .03, .025, d + .01, r=.010, s=2)
    f.cx('metal', '#35332f', xc, .815, d / 2 + .010, w - .16, .035, d - .19, r=.008, s=2, varia=0)
    for x, z, r in ((.66, .40, .115), (1.07, .40, .135), (1.50, .40, .10)):
        for k, q in enumerate((1.0, .66, .34)):
            f.add('metal', ('#2a2826', '#403c38', '#2a2826')[k], cil(r * q, r * q, .0012 + k * .0004, 26, 0), x, .849, z, varia=0)
        f.add('metal', '#57514b', toro(r * .12, .0035, 10, 5), x, .852, z)
    f.add('metal', ACO, tubo([(x0 + .04, .74, d + .045), (x1 - .04, .74, d + .045)], .013, 10, 1))  # varão
    for x in (x0 + .08, xc, x1 - .08):
        f.add('metal', ACO, tubo([(x, .74, d - .02), (x, .74, d + .045)], .007, 8, 1))
    f.add('tecido', '#c9584a', pano([(.787, .50), (.79, .66), (.792, .735), (.803, .757), (.816, .735), (.822, .62), (.826, .47)], .22, 9, .004, 4, 0, 5), .72, 0, 0, ry=-PI / 2, varia=0)
    f.solido('fogao_lenha', xc, 0, d / 2, w, .85, d)
    # chaminé de tijolinho à vista, mais escura de fuligem logo acima da chapa
    f.cx('cimento', '#b9a58e', .172, 0, .172, .336, TETO, .336, r=0, varia=0)
    for k in range(int(TETO / .07)):
        y = .004 + k * .07
        fuligem = max(0, 1 - abs(y - 1.05) / .45)
        for face in (0, 1):
            for u, w in (((0, .165), (.175, .165)) if k % 2 == face else ((0, .08), (.09, .165), (.265, .075))):
                c = linear('#a9553a') * (1 - .6 * fuligem) * rr(.8, 1.15)
                c = np.where(c <= .0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - .055)  # de volta a sRGB
                if face == 0:
                    f.cx('fosco', c, u + w / 2, y, .346, w, .060, .012, r=0, varia=0)
                else:
                    f.cx('fosco', c, .346, y, u + w / 2, .012, .060, w, r=0, varia=0)
    f.cx('cimento', '#ffffff', .185, 0, .185, .38, .10, .38, r=.010)
    f.add('metal', '#3a3836', cil(.05, .05, .03, 16), .20, 1.55, .353, rx=PI / 2)  # registro da chaminé
    f.solido('chamine', .175, 0, .175, .35, TETO, .35)
    luzes.append(('luz_abajur_fogao', 1.45, .50, 1.0))
    return f


def prateleiras_cozinha(leve):
    p = Peca('cozinha_prateleiras')
    tabua(p, 'prateleira_panelas', 2.0, 3.05, .005, .485, 1.55, '-z', renda=leve)
    tabua(p, 'prateleira_doces', 3.20, 4.05, .005, .405, 2.05, '-z', renda=leve)
    # utensílios pendurados sob a prateleira das panelas
    p.add('metal', FERRO, tubo([(2.10, 1.36, .05), (2.98, 1.36, .05)], .008, 8, 1))
    for i, x in enumerate((2.18, 2.36, 2.56, 2.76, 2.92)):
        p.add('metal', ACO, tubo([(x, 1.36, .058), (x, 1.34, .075), (x, 1.31, .060)], .0035, 6, 3))
        if i % 2:  # frigideira pendurada
            p.add('metal', '#4a4742', cil(.085, .095, .028, 22, .004), x, 1.14, .045, rx=PI / 2)
            p.cx('metal', '#4a4742', x, 1.22, .060, .024, .10, .008, r=.004)
        else:  # concha ou escumadeira
            p.add('metal', ACO, tubo([(x, 1.32, .060), (x, 1.14, .062)], .006, 8, 1))
            p.add('metal', ACO, esfera(.045 if i else .038, 14, 8, .45), x, 1.11, .065, rx=PI / 2)
    # doces de enfeite no fundo da prateleira alta
    for x, c, h in ((3.30, '#a4432f', .15), (3.45, '#d99a3c', .13), (3.59, '#7f9a4b', .16)):
        pote(p, x, 2.05, .095, .055, h, c, vidro=True)
        p.add('tecido', '#d8685a', torno([(.050, h - .004), (.046, h + .012), (0, h + .016)], 16), x, 2.05, .095, varia=0)
        p.add('tecido', '#efe6d0', toro(.047, .004, 18, 5), x, 2.05 + h - .006, .095)
    return p


def mesa_da_vo(leve):
    m, c = Peca('mesa_da_vo'), Peca('cadeiras_vo')
    cx, cz, W, D, H = 2.6, 2.55, 1.50, .95, .78
    with m.em(cx, 0, cz):
        for i in (-1, 1):
            for j in (-1, 1):
                m.add('madeira', MEDIA, torno([(0, 0), (.026, 0), (.030, .03), (.034, .14), (.025, .18), (.044, .30), (.032, .44), (.040, .50), (.028, .53), (.042, .57), (.042, .70), (0, .70)], 14, ang=50),
                      i * (W / 2 - .09), 0, j * (D / 2 - .09))
                m.solido('mesa_da_vo_pe', i * (W / 2 - .09), 0, j * (D / 2 - .09), .08, .70, .08)
            m.cx('madeira', MEDIA, i * (W / 2 - .09), .63, 0, .028, .11, D - .20, r=.006)
        for j in (-1, 1):
            m.cx('madeira', MEDIA, 0, .63, j * (D / 2 - .09), W - .20, .11, .028, r=.006)
        m.cx('madeira', CLARA, 0, .73, 0, W, .046, D, r=.012, s=2, fio=0)
        m.solido('mesa_da_vo', 0, .73, 0, W, .05, D)
        # toalha de renda: o tampo e as quatro quedas, com babado
        with leve.em(cx, 0, cz):
            leve.add('renda', '#ffffff', quad((-W / 2, H - .0012, D / 2), (W, 0, 0), (0, 0, -D)), varia=0)
            for lado, (comp, meio) in enumerate(((W, D / 2), (D, W / 2), (W, D / 2), (D, W / 2))):
                with leve.em(r=lado):
                    xs = np.linspace(-comp / 2, comp / 2, 33)
                    queda = .20 - .025 * np.abs(np.sin((xs / comp + .5) * 6 * PI))
                    t = np.linspace(0, 1, 5)
                    infla = .020 * np.sin(np.linspace(0, 1, 33) * 9 * PI)[None] * t[:, None]
                    X_ = np.repeat(xs[None], 5, 0) * (1 + .02 * t[:, None])
                    Y = H - .0012 - t[:, None] * queda[None]
                    Z = meio + .002 + .022 * np.sqrt(t)[:, None] + infla
                    P = np.stack([X_, Y, Z], -1)
                    leve.add('renda', '#ffffff', malha(P, np.stack([X_, -t[:, None] * queda[None]], -1), ang=80, vira=True), varia=0)
        # bolo de fubá no prato, cesto de pão de queijo e o queijo
        m.add('laca', '#e8ece6', torno([(0, 0), (.09, 0), (.17, .012), (.17, .016), (.09, .006), (0, .006)], 30, ang=40), .12, H, -.06)
        m.add('fosco', '#e2a63c', torno([(.035, .006), (.115, .006), (.125, .030), (.108, .072), (.070, .082), (.040, .060), (.035, .006)], 30, ang=50), .12, H, -.06, varia=.04)
        cesto(m, -.35, H, -.12, .11, .05)
        sorte = np.random.default_rng(12)
        for i in range(7):
            a = i * 2.4
            m.add('fosco', '#e3b566', esfera(.033, 10, 7, .85), -.35 + math.cos(a) * .055 * (i > 0), H + .05 + (i == 0) * .022, -.12 + math.sin(a) * .055 * (i > 0), varia=.14)
    for i, (x, z, r) in enumerate(((2.25, 1.90, 0), (3.00, 1.86, 0), (2.25, 3.22, 2), (3.02, 3.26, 2), (3.72, 2.58, 3))):
        cadeira(c, f'cadeira_vo_{i + 1}', x, z, r, 0, MEDIA, PALHA)
    return m, c


def pia(leve):
    """Bancada de alvenaria sob a janela, com cuba funda de louça, torneira curva e cortininha."""
    p = Peca('cozinha_pia')
    # x local corre ao longo de -Z do mundo; +Z local aponta para a sala
    with p.em(.31, 0, 1.80, 1), leve.em(.31, 0, 1.80, 1):
        for x in (-.76, -.28, .76):
            p.cx('azulejo_vo', '#ffffff', x, 0, -.02, .08, .842, .56, r=.006)
        p.cx('cimento', '#ffffff', 0, 0, -.02, 1.56, .07, .56, r=.006)
        # tampo de granito com o recorte da cuba
        p.add('granito', '#ffffff', tampo(.47, .038, .62, .006, .005, 2, 2), -.565, .842, 0, varia=0)
        p.add('granito', '#ffffff', tampo(.43, .038, .62, .006, .005, 2, 2), .585, .842, 0, varia=0)
        n = 8
        fora, dentro = contorno(.70, .62, .004, n), contorno(.50, .38, .07, n)
        A = lambda c, y: np.stack([c[:, 0], np.full(len(c), y), c[:, 1]], -1)
        p.add('granito', '#ffffff', casca([A(fora, .842), A(fora, .880), A(dentro, .880), A(dentro, .842)], ang=30, tampa0=False, tampa1=False), .02, 0, 0, varia=0)
        cuba = [anel(.54, .42, .8805, .08, n), anel(.54, .42, .886, .08, n), anel(.49, .37, .886, .065, n), anel(.48, .36, .875, .064, n), anel(.465, .345, .70, .07, n), anel(.40, .28, .672, .06, n), anel(.08, .08, .664, .039, n)]
        p.add('laca', LOUCA, casca(cuba, ang=50, tampa0=False, inverte=True), .02, 0, 0, varia=0)
        p.add('metal', ACO, cil(.032, .032, .003, 18), .02, .6645, 0)
        # torneira de bica curva
        p.add('metal', LATAO, torno([(0, 0), (.032, 0), (.032, .008), (.022, .016), (.018, .060), (0, .064)], 18), .02, .88, -.245)
        p.add('metal', LATAO, tubo([(.02, .93, -.245), (.02, 1.08, -.245), (.02, 1.17, -.20), (.02, 1.18, -.13), (.02, 1.13, -.075), (.02, 1.07, -.065)], .0125, 12, 6))
        for s in (-1, 1):
            p.add('metal', LATAO, tubo([(.02, .945, -.245), (.02 + s * .06, .955, -.235)], [.009, .007], 8, 1))
            p.add('laca', LOUCA, esfera(.014, 10, 7), .02 + s * .068, .957, -.233)
        for x, w in ((-.565, .47), (.585, .43)):
            p.solido('pia', x, 0, 0, w, .88, .62)
        for x, z, w, d in ((-.295, 0, .07, .62), (.355, 0, .03, .62), (.02, -.265, .62, .09), (.02, .265, .62, .09)):
            p.solido('pia', x, 0, z, w, .88, d)
        p.solido('cuba_da_pia', .02, 0, 0, .52, .67, .40)
        # cortininha florida presa num arame
        p.add('metal', LATAO, tubo([(-.72, .80, .235), (.72, .80, .235)], .005, 6, 1))
        for x, w, s in ((-.52, .40, 1), (.24, .94, 2)):
            xs = np.linspace(-w / 2, w / 2, int(w * 60))
            t = np.linspace(0, 1, 6)
            Z = .240 + .034 * np.sin(xs * 46 + s)[None] * (.35 + .65 * t[:, None])
            P = np.stack([np.repeat(xs[None], 6, 0), np.repeat((.805 - t * .70)[:, None], len(xs), 1), Z], -1)
            leve.add('cortina', '#d9705a', malha(P, P[..., :2], ang=80, vira=True), x, 0, 0, varia=0)
        # sobre a bancada: escorredor com louça, pano, bucha e o filtro de barro
        for i in range(5):
            p.add('laca', ('#e8ece6', '#bcd3cd')[i % 2], torno([(0, 0), (.055, 0), (.095, .012), (.095, .016), (.055, .005), (0, .005)], 20, ang=50), .50 + i * .036, .975, -.04, rz=PI / 2 - .12)
        p.cx('madeira', MEDIA, .57, .88, -.04, .26, .02, .26, r=.006)
        for q in (-1, 1):
            p.add('madeira', MEDIA, tubo([(.45, .90, -.04 + q * .11), (.45, .955, -.04 + q * .11), (.69, .955, -.04 + q * .11), (.69, .90, -.04 + q * .11)], .008, 6, 1))
        p.cx('tecido', '#e8c24e', .34, .88, -.20, .075, .028, .10, r=.010, s=2)
        with p.em(-.60, .88, -.08):
            p.add('fosco', BARRO, torno([(0, 0), (.105, 0), (.112, .008), (.116, .185), (.124, .196), (.124, .218), (.116, .226), (.118, .400), (.126, .412), (.122, .428), (.056, .455), (.020, .463), (.017, .476), (.026, .494), (0, .500)], 30, ang=30))
            p.add('metal', LATAO, tubo([(0, .055, .11), (0, .055, .14), (0, .040, .148)], [.009, .008, .007], 8, 3))
    p.solido('filtro_de_barro', .23, .88, 2.40, .25, .48, .25)
    # pano de prato num gancho ao lado da janela
    p.add('metal', LATAO, tubo([(.008, 1.50, 2.80), (.050, 1.495, 2.80), (.055, 1.52, 2.80)], .005, 6, 3))
    t, v = np.linspace(-.5, .5, 11), np.linspace(0, 1, 9)
    Z = 2.80 + t[None] * (.04 + .24 * v[:, None] ** .8)
    X_ = .048 + .018 * np.sin(t[None] * 16 + 1) * v[:, None]
    P = np.stack([X_, np.repeat(1.50 - .50 * v[:, None], 11, 1), Z], -1)
    leve.add('cortina', '#e9dcc0', malha(P, P[..., [2, 1]], ang=80), varia=0)
    for y in (1.06, 1.11):
        P2 = np.stack([X_[-3:-1] + .003, np.repeat(np.array([y + .025, y])[:, None], 11, 1), Z[-3:-1]], -1)
        leve.add('cortina', '#41699f', malha(P2, P2[..., [2, 1]], ang=80), varia=0)
    return p


def cristaleira(leve):
    p = Peca('cristaleira')
    w, d, h = 1.56, .44, 2.0
    verde = '#a9c6b4'
    with p.em(5.21, 0, 3.52, 3), leve.em(5.21, 0, 3.52, 3):
        for s in (-1, 1):
            for q in (-1, 1):
                p.add('madeira', ESCURA, torno([(0, 0), (.018, 0), (.030, .04), (.024, .09), (.034, .12), (0, .12)], 12), s * (w / 2 - .06), 0, q * (d / 2 - .06))
            p.cx('laca', verde, s * (w / 2 - .015), .11, 0, .030, h - .15, d, r=.004, varia=0)
        p.cx('laca', verde, 0, .11, -d / 2 + .008, w - .04, h - .15, .012, r=0, varia=0)
        p.cx('laca', verde, 0, .11, 0, w - .04, .72, d - .03, r=.004, varia=0)  # corpo de baixo
        p.cx('madeira', CLARA, 0, .83, .012, w + .03, .035, d + .05, r=.008, s=2)
        for y in (1.25, 1.60):
            p.cx('laca', verde, 0, y, -.02, w - .05, .022, d - .07, r=.003, varia=0)
        p.cx('laca', verde, 0, h - .055, 0, w - .02, .03, d, r=.004, varia=0)
        p.add('madeira', CLARA, tampo(w + .08, .045, d + .08, .02, .012, 4, 3), 0, h - .03, .01)
        for i in (-1, 0, 1):  # três portas com almofada embaixo e vidro em cima
            px = i * (w - .06) / 3
            lp = (w - .06) / 3 - .006
            p.cx('laca', verde, px, .14, d / 2 - .012, lp, .66, .022, r=.004, varia=0)
            p.cx('laca', '#bcd6c5', px, .20, d / 2 + .002, lp - .12, .54, .012, r=.004, varia=0)
            botao(p, px + (lp / 2 - .045), .52, d / 2 + .006, LATAO, .016)
            for s in (-1, 1):
                p.cx('laca', verde, px + s * (lp / 2 - .026), .87, d / 2 - .012, .052, h - .93, .022, r=.004, varia=0)
            for y, hh in ((.87, .055), (h - .115, .055), (1.42, .022)):
                p.cx('laca', verde, px, y, d / 2 - .012, lp - .10, hh, .020, r=.003, varia=0)
            leve.add('vidro', '#ffffff', quad((px - lp / 2 + .05, .92, d / 2 - .016), (lp - .10, 0, 0), (0, h - 1.03, 0)), varia=0)
            botao(p, px + (lp / 2 - .028), 1.30, d / 2 - .002, LATAO, .010)
        # louça lá dentro
        for i in range(7):
            x = -w / 2 + .16 + i * .207
            p.add('laca', ('#f6f4ec', '#f6f4ec', '#8fb0c6')[i % 3], torno([(0, 0), (.048, 0), (.090, .012), (.092, .016), (.050, .006), (0, .006)], 22, ang=50), x, 1.71, -.15, rx=PI / 2 - .14)
            p.add('vidro_copo', '#d8ecf0', torno([(0, 0), (.022, 0), (.006, .008), (.006, .045), (.030, .065), (.034, .11)], 14), x, .865, -.03, varia=0)
        for x, c in ((-.52, '#e6a3a0'), (-.38, '#f6f4ec'), (-.24, '#e6a3a0'), (.24, '#8fb0c6'), (.38, '#f6f4ec'), (.52, '#8fb0c6')):
            p.add('laca', c, torno([(0, 0), (.028, 0), (.040, .012), (.044, .055), (.040, .056), (.036, .016), (0, .010)], 16, ang=50), x, 1.272, -.02)
            p.add('laca', c, toro(.018, .004, 12, 5), x + .048, 1.30, -.02, rx=PI / 2)
        p.add('vidro_copo', '#f0c9c4', torno([(0, 0), (.060, 0), (.014, .02), (.014, .075), (.090, .10), (.115, .14), (.108, .14), (0, .105)], 24, ang=50), 0, 1.272, -.02, varia=0)
        p.add('laca', LOUCA, torno([(0, 0), (.06, 0), (.085, .05), (.075, .12), (.045, .15), (.05, .165), (0, .175)], 20, liso=2, ang=60), 0, 1.622, -.02)
        p.solido('cristaleira', 0, 0, 0, w, h, d)
    return p


def cozinha_cantos(leve, luzes):
    p = Peca('cozinha_objetos')
    # geladeira antiga, arredondada
    with p.em(.35, 0, 3.55, 1):
        verde = '#b9d6c6'
        for s in (-1, 1):
            for q in (-1, 1):
                p.add('metal', ACO, cil(.018, .024, .09, 10), s * .25, 0, q * .22)
        p.cx('laca', verde, 0, .09, -.02, .66, 1.45, .58, r=.11, s=6, div=1, fofo=(.006, .004, .004), varia=0)
        p.cx('laca', verde, 0, .13, .285, .62, 1.36, .060, r=.028, s=5, div=1, fofo=(0, 0, .012), varia=0)
        p.add('metal', ACO, tubo([(-.235, .92, .318), (-.235, .93, .358), (-.235, 1.12, .362), (-.235, 1.16, .318)], .014, 10, 4))
        p.cx('metal', ACO, .06, 1.30, .328, .16, .028, .006, r=.003)
        for a, b, c in ((.15, 1.05, '#c9503f'), (.20, 1.18, '#e0aa4e'), (.08, .98, '#41699f')):
            p.add('laca', c, cil(.020, .019, .008, 14), a, b, .322, rx=PI / 2)
        p.cx('fosco', '#f7f4ec', .13, .72, .3235, .15, .19, .0014, r=0, rz=-.08)
        p.solido('geladeira', 0, 0, .02, .68, 1.54, .66)
        cesto(p, -.08, 1.54, -.05, .14, .09)
    # banquinho ao lado da pia fica solto (objeto derrubável); tapete de retalhos
    for r_, c_ in ((.42, '#8f4a3c'), (.34, '#d8b46a'), (.26, '#5f7f72'), (.17, '#e6d9bd'), (.09, '#8f4a3c')):
        p.add('trico', c_, torno([(0, .0075 + (.42 - r_) * .006), (r_ - .004, .0075 + (.42 - r_) * .006), (r_, .004), (r_, 0)], 40, ang=50), 1.12, 0, 1.80, s=(.82, 1, 1.25), varia=0)
    planta(p, leve, 5.14, 0, 2.42, .66, '#7fa86a', 15, ('fosco', BARRO), .12, 'espada', nome='planta_cozinha_1')
    planta(p, leve, .17, 0, .68, .55, '#8fbd72', 12, ('laca', '#e6ddc8'), .10, nome='planta_cozinha_2')
    # relógio, calendário, quadros, réstia de alho e ramos de ervas
    with p.em(3.30, 2.42, 4.43, 2):
        p.add('madeira', MEDIA, torno([(0, 0), (.13, 0), (.14, .012), (.132, .030), (.116, .034), (.112, .018), (0, .018)], 36, ang=30), rx=PI / 2)
        p.add('fosco', '#f7f1e2', cil(.112, .112, .002, 36, 0), 0, 0, .018, rx=PI / 2, varia=0)
        for h_ in range(12):
            a = h_ * TAU / 12
            p.cx('fosco', '#2a2522', math.sin(a) * .095, math.cos(a) * .095 - .006, .021, .004, .012 if h_ % 3 else .020, .001, r=0)
        for a, l, lw in ((-.9, .058, .007), (.55, .086, .005)):
            p.add('fosco', '#201c1a', tubo([(0, 0, .024), (math.sin(a) * l, math.cos(a) * l, .024)], lw / 2, 4, 1))
    with p.em(3.45, 1.62, 4.43, 2):
        p.cx('fosco', '#f4efe2', 0, -.20, .004, .28, .40, .005, r=.002)
        p.cx('fosco', '#b9503f', 0, .10, .008, .28, .09, .004, r=0)
        for i in range(5):
            for j in range(6):
                p.cx('fosco', '#3a352f', -.10 + j * .04, -.14 + i * .038, .0075, .018, .014, .001, r=0)
    quadro(p, 0, 1.95, 3.45, 1, .34, .34, 7, MADEIRA)
    quadro(p, 4.55, 1.90, .005, 0, .36, .36, 4, MADEIRA)
    quadro(p, 5.43, 2.32, 1.95 + .45, 3, .26, .26, 1, ESCURA)
    with p.em(4.25, 2.2, .02):  # réstia de alho
        p.add('tecido', '#b99a62', tubo([(0, .35, .01), (0, 0, .03), (0, -.30, .03)], .010, 6, 4))
        for i in range(12):
            p.add('fosco', '#ece3d2', esfera(.030, 10, 7, .85), math.sin(i * 2.4) * .034, -i * .052, .035 + math.cos(i * 2.4) * .014, varia=.08)
    sorte = np.random.default_rng(13)
    for x, c in ((4.62, '#7f8f54'), (4.82, '#9a7a5a'), (5.02, '#6f8a5c')):
        p.add('metal', LATAO, tubo([(x, 2.45, .004), (x, 2.44, .05)], .004, 6, 1))
        for i in range(14):
            d = np.array([sorte.uniform(-.07, .07), -sorte.uniform(.18, .34), sorte.uniform(-.01, .06)])
            p.add('madeira', c, tubo([(x, 2.43, .04), (x + d[0] * .5, 2.43 + d[1] * .6, .04 + d[2]), (x + d[0], 2.43 + d[1], .04 + d[2])], [.0025, .001], 3, 2, ponta=False), varia=.25)
            p.add('madeira', c, esfera(.012, 6, 4, 1.6), x + d[0], 2.43 + d[1], .04 + d[2], varia=.3)
    luzes.append(('luz_cozinha', 2.6, plafon(p, 2.6, TETO, 2.55, .42), 2.55))
    return p


# ---------- despensa ----------

def despensa(leve, luzes):
    p, o = Peca('despensa_prateleiras'), Peca('despensa_objetos')
    # sacos empilhados: o primeiro degrau
    saco(p, 5.86, 0, .33, .50, .235, .52)
    saco(p, 5.865, .232, .33, .46, .218, .46, '#cfb98c', .06)
    p.solido('saco_de_arroz', 5.86, 0, .33, .48, .45, .50)
    for y, z, w in ((.075, .592, .36), (.300, .568, .32)):  # faixa impressa e orelhas da costura
        p.add('fosco', '#8f4a3c', quad((5.86 - w / 2, y, z), (w, 0, 0), (0, .060, 0)), varia=0)
        p.add('fosco', '#e6d5ae', quad((5.86 - w / 2 + .03, y + .018, z + .001), (w - .06, 0, 0), (0, .022, 0)), varia=0)
    for x in (5.64, 6.08):
        for y, z in ((.22, .33), (.44, .33)):
            p.add('tecido', '#c9ad78', tubo([(x, y, z), (x + (x - 5.86) * .16, y + .03, z)], [.028, .006], 7, 1))
    tabua(p, 'prateleira_despensa_baixa', 6.15, 7.35, .005, .445, .95, '-z', CLARA)
    tabua(p, 'prateleira_despensa_media', 7.56, 7.995, .45, 1.85, 1.55, '+x', CLARA)
    tabua(p, 'prateleira_despensa_alta', 6.25, 7.45, 2.09, 2.525, 2.15, '+z', CLARA)
    # prateleiras de cima, fora do alcance, só de enfeite
    for y, x0, x1 in ((2.50, 5.60, 6.20), (2.38, 7.45, 7.97)):
        o.cx('madeira', CLARA, (x0 + x1) / 2, y - .03, .14, x1 - x0, .03, .26, r=.006)
        x = x0 + .09
        k = 0
        while x < x1 - .08:
            pote(o, x, y, .13, rr(.055, .075), rr(.16, .24), ('#d9a066', '#8fb0a6', '#e8d7ac', '#c9584a')[k % 4], vidro=k % 2 == 0)
            x += rr(.16, .19); k += 1
    # mantimentos no fundo das prateleiras
    for x, c in ((6.26, '#d9b25f'), (6.40, '#7a3f2a')):
        pote(o, x, .95, .10, .055, .17, c, vidro=True)
    pote(o, 7.20, .95, .11, .075, .22, '#8fb0a6')
    for z, c in ((.58, '#c9584a'), (1.62, '#e8d7ac'), (1.76, '#d9a066')):
        pote(o, 7.90, 1.55, z, .056, rr(.16, .20), c, vidro=True)
    for x, c, rot in ((7.02, '#c9cccb', '#41699f'), (7.19, '#c9cccb', '#a4432f')):
        lata(o, x, 2.15, 2.42, .060, .14, c, rot)
    pote(o, 7.34, 2.15, 2.40, .07, .20, '#b0603c')
    # embaixo: barril, caixotes, cestos com cebola e batata, garrafões e abóbora
    with o.em(6.45, 0, .22):
        o.add('madeira', MEDIA, torno([(0, 0), (.15, 0), (.178, .12), (.180, .28), (.150, .42), (.14, .43), (0, .43)], 22, ang=50))
        for y in (.06, .21, .37):
            o.add('metal', FERRO, toro(.164 if y != .21 else .181, .008, 28, 6), 0, y, 0)
        o.solido('barril', 0, 0, 0, .36, .43, .36)
    sorte = np.random.default_rng(14)
    for x, z, c, rr_ in ((6.95, .22, '#c9813c', .046), (7.70, .25, '#b9935e', .040)):
        cesto(o, x, 0, z, .17, .16)
        for i in range(16):
            a, r = sorte.uniform(0, TAU), sorte.uniform(0, .11)
            o.add('fosco', c, esfera(rr_, 8, 5, .85), x + math.cos(a) * r, .13 + sorte.uniform(0, .06), z + math.sin(a) * r, varia=.18)
        o.solido('cesto_mantimento', x, 0, z, .34, .2, .34)
    for i, (x, z, r) in enumerate(((7.80, .72, .10), (7.80, .96, .085), (7.82, 1.18, .075))):
        o.add('vidro_copo', '#7fb89a', torno([(0, 0), (r, 0), (r * 1.05, .02), (r, r * 2.1), (r * .3, r * 2.7), (r * .26, r * 3.3), (r * .34, r * 3.35)], 18, ang=50), x, 0, z, varia=0)
        o.add('madeira', CLARA, cil(r * .24, r * .24, .03, 10), x, r * 3.33, z)
        o.solido('garrafao', x, 0, z, r * 2, r * 3.3, r * 2)
    with o.em(7.72, 0, 2.28):  # abóboras
        for x, z, r in ((0, 0, .17), (-.26, .09, .11)):
            for k in range(9):
                a = k * TAU / 9
                o.add('fosco', '#d9822f', esfera(r * .62, 9, 7, 1.05), x + math.cos(a) * r * .46, r * .65, z + math.sin(a) * r * .46, varia=.06)
            o.add('madeira', '#6f7a3c', tubo([(x, r * 1.2, z), (x + .01, r * 1.42, z), (x + .045, r * 1.50, z)], [.016, .010], 6, 3))
        o.solido('abobora', 0, 0, 0, .36, .22, .36)
    for x, z, r, h, c, giro in ((6.55, 2.30, .17, .42, '#cdb286', .3), (6.96, 2.33, .15, .34, '#d9c49a', -.5)):  # milho e farinha
        saco_amarrado(o, x, 0, z, r, h, c, giro)
        o.solido('saco_mantimento', x, 0, z, r * 2, h, r * 1.7)
    # caixotes de feira com frutas
    for x, y, z, gi in ((6.14, 0, 2.34, .06), (6.15, .245, 2.35, -.09), (7.76, 0, 1.60, 1.62)):
        caixote(o, x, y, z, giro=gi)
    for cx_, cy, cz, c in ((6.15, .50, 2.35, '#c9503f'), (7.76, .255, 1.60, '#e8a32f')):
        for k in range(14):
            o.add('laca', c, esfera(.040, 8, 5, .92), cx_ + sorte.uniform(-.10, .10), cy + sorte.uniform(-.03, .015), cz + sorte.uniform(-.09, .09), varia=.16)
    o.solido('caixote_1', 6.14, 0, 2.35, .34, .49, .30)
    o.solido('caixote_2', 7.76, 0, 1.60, .30, .26, .34)
    # réstia de cebola na parede e uma prateleirinha de compotas em cima da porta
    o.add('tecido', '#b99a62', tubo([(7.46, 2.20, .012), (7.46, 1.55, .035)], .009, 6, 1))
    for k in range(10):
        o.add('laca', '#b9713f' if k % 3 else '#8f4a6a', esfera(.036, 8, 5, .9), 7.46 + math.sin(k * 2.4) * .036, 2.10 - k * .055, .045 + math.cos(k * 2.4) * .012, varia=.14)
    o.cx('madeira', CLARA, 5.66, 2.26, 1.20, .18, .028, 1.05, r=.006)
    for k, z in enumerate((.78, .96, 1.15, 1.34, 1.52, 1.66)):
        pote(o, 5.66, 2.288, z, .055 + (k % 3) * .006, .15 + (k % 2) * .05, ('#a4432f', '#d99a3c', '#7f9a4b', '#6b2f52')[k % 4], vidro=True)
    # mais mantimentos no fundo das prateleiras, sem tomar a frente
    for x, y, z, r, h, c in ((6.57, .95, .095, .046, .13, '#e8d7ac'), (6.99, .95, .095, .046, .15, '#a4432f'), (7.915, 1.55, .74, .046, .17, '#7f9a4b'),
                             (7.915, 1.55, 1.11, .044, .12, '#d99a3c'), (6.46, 2.15, 2.44, .052, .18, '#d9a066'), (6.84, 2.15, 2.44, .048, .15, '#8fb0a6')):
        pote(o, x, y, z, r, h, c, vidro=h > .14)
    # linguiça, cacho de banana e peneira na parede
    o.add('madeira', MEDIA, tubo([(5.75, 2.30, 2.45), (6.20, 2.30, 2.45)], .016, 8, 1))
    for k in range(3):
        x = 5.80 + k * .13
        o.add('laca', '#8a3f30', tubo([(x, 2.30, 2.45), (x - .012, 2.10, 2.45), (x + .012, 1.92, 2.45), (x + .055, 1.90, 2.45), (x + .075, 2.10, 2.45), (x + .065, 2.30, 2.45)], .019, 9, 5), varia=.14)
    with o.em(7.76, 1.95, .20):
        o.add('tecido', '#b99a62', tubo([(0, .50, 0), (0, .06, 0)], .006, 5, 1))
        o.add('madeira', '#6f7a3c', tubo([(0, .08, 0), (0, -.14, 0)], .020, 6, 1))
        for anel_, y in enumerate((0, -.075, -.145)):
            for k in range(7):
                a = k * TAU / 7 + anel_ * .4
                q = np.array([math.cos(a), 0, math.sin(a)])
                o.add('fosco', '#e3c04a', tubo([q * .02 + (0, y, 0), q * .065 + (0, y - .025, 0), q * .085 + (0, y + .035, 0)], [.012, .019, .008], 5, 3), varia=.14)
    with o.em(5.58, 1.95, .95 + 1.2, 1):
        o.add('madeira', '#c9a574', toro(.19, .022, 34, 8), 0, 0, .022, rx=PI / 2)
        o.add('trico', '#d9bd8a', cil(.18, .18, .006, 30, 0), 0, 0, .014, rx=PI / 2)
    # lâmpada pelada com prato esmaltado: a luz aconchegante da despensa
    o.add('fosco', '#2a2522', tubo([(6.75, TETO, 1.30), (6.752, 2.66, 1.302), (6.75, 2.52, 1.30)], .006, 6, 3))
    o.add('laca', '#e8ece6', torno([(.19, 0), (.185, .012), (.06, .060), (.028, .075), (0, .075)], 26, ang=50), 6.75, 2.47, 1.30)
    o.add('metal', LATAO, cil(.024, .024, .05, 12), 6.75, 2.475, 1.30)
    o.add('luz', '#ffd9a0', esfera(.040, 14, 10, 1.15), 6.75, 2.45, 1.30, varia=0)
    luzes.append(('luz_despensa', 6.75, 2.37, 1.30))
    return p, o


# ---------- varanda ----------

def varanda_moveis(leve, luzes):
    p = Peca('varanda_moveis')
    with p.em(.62, 0, 5.02, 1):  # cadeira de balanço com almofada e manta
        for s in (-1, 1):
            x = s * .25
            p.add('madeira', MEDIA, tubo([(x, .12, -.46), (x, .035, -.25), (x, .022, 0), (x, .035, .24), (x, .09, .42)], .024, 8, 5))
            p.add('madeira', MEDIA, tubo([(x, .04, -.22), (x, .42, -.20), (x, .72, -.27), (x, 1.10, -.38)], [.022, .022, .020, .017], 8, 4))
            p.add('madeira', MEDIA, tubo([(x, .04, .20), (x, .40, .21), (x, .62, .21)], .020, 8, 2))
            p.add('madeira', MEDIA, tubo([(x, .62, .28), (x, .635, .10), (x, .625, -.10), (x, .66, -.25)], .022, 8, 4))
        p.add('madeira', MADEIRA, tampo(.52, .030, .46, .05, .010, 5), 0, .385, .01)
        p.add('tecido', '#8fb0a6', almofada(.46, .07, .42, 11, .06, .004, .004), 0, .41, .01)
        for k in range(5):
            p.add('madeira', MADEIRA, tubo([(-.17 + k * .085, .42, -.215), (-.17 + k * .085, .74, -.285), (-.17 + k * .085, 1.03, -.37)], .011, 7, 4))
        p.add('madeira', MADEIRA, tubo([(-.25, 1.09, -.385), (0, 1.13, -.415), (.25, 1.09, -.385)], .030, 8, 5))
        p.add('trico', '#e0a35d', pano([(-.30, .78), (-.375, 1.07), (-.405, 1.165), (-.44, 1.12), (-.43, .86)], .36, 14, .008, 5, 0, 6), 0, 0, 0, ry=-PI / 2, varia=0)
        p.solido('cadeira_de_balanco', 0, 0, -.02, .56, .48, .60)
        p.solido('cadeira_de_balanco_encosto', 0, .45, -.33, .54, .70, .16)
    with p.em(6.05, 0, 4.78):  # banco de madeira encostado na fachada
        for s in (-1, 1):
            p.cx('madeira', MEDIA, s * .52, 0, 0, .06, .40, .34, r=.010)
            p.cx('madeira', MEDIA, s * .52, .40, -.15, .055, .42, .045, r=.008)
        for k in range(3):
            p.cx('madeira', MADEIRA, 0, .40, -.11 + k * .115, 1.20, .035, .105, r=.008, s=2)
        for y in (.57, .72):
            p.cx('madeira', MADEIRA, 0, y, -.175, 1.20, .085, .028, r=.008, s=2)
        p.add('tecido', '#c9707c', almofada(.34, .11, .32, 11, .09, .006, .004), -.36, .432, .0, ry=.15)
        p.solido('banco_da_varanda', 0, 0, 0, 1.20, .435, .34)
        p.solido('banco_da_varanda_encosto', 0, .435, -.17, 1.20, .38, .05)
    for x, z, h, r, c, tipo, nome in ((2.75, 4.80, .62, .13, '#8fbd72', 'larga', 'vaso_varanda_1'), (5.15, 4.78, .75, .12, '#7fa86a', 'espada', 'vaso_varanda_2'),
                                     (.32, 6.02, .60, .13, '#6f9c5c', 'larga', 'vaso_varanda_3')):
        planta(p, leve, x, 0, z, h, c, 15, ('fosco', BARRO), r, tipo, nome)
    # samambaias penduradas no frechal
    sorte = np.random.default_rng(15)
    for x, z in ((1.55, 6.38), (2.65, 4.78), (7.52, 6.38)):
        topo = y_telhado(z) - .16
        y = 1.98
        for s in (-1, 0, 1):
            p.add('tecido', '#efe6d0', tubo([(x, topo, z), (x + s * .11, y + .13, z + abs(s) * .04)], .0035, 4, 1))
        p.add('fosco', BARRO, torno([(0, 0), (.07, 0), (.13, .08), (.14, .13), (.12, .13), (0, .10)], 20, ang=50), x, y, z)
        for i in range(34):
            a = i * 2.39996
            comp = sorte.uniform(.28, .52)
            leve.add('folha', '#7fae5c', folha_planta(comp, comp * .17, 2.3 + sorte.uniform(0, .5), 8, .25), x + math.sin(a) * .04, y + .12, z + math.cos(a) * .04, ry=a, varia=.25)
    # lampião na fachada e capacho
    with p.em(5.25, 2.20, 4.57):
        p.add('metal', FERRO, tubo([(0, .10, 0), (0, .15, .10), (0, .08, .15)], .008, 8, 4))
        p.add('metal', FERRO, torno([(0, .04), (.085, .035), (.06, .075), (.02, .095), (0, .095)], 8), 0, 0, .15)
        p.add('luz', '#ffdca8', torno([(0, -.12), (.040, -.115), (.058, 0), (.050, .035), (0, .04)], 8), 0, 0, .15, varia=0)
        p.add('metal', FERRO, cil(.046, .044, .018, 8), 0, -.135, .15)
    luzes.append(('luz_abajur_varanda', 5.25, 2.12, 4.85))
    p.add('trico', '#8c6a45', tampo(.80, .012, .46, .03, .004, 4), 4.375, 0, 4.88)
    p.add('trico', '#c9a06a', tampo(.66, .003, .34, .02, .001, 3, 1), 4.375, .011, 4.88)
    # cesto de crochê ao lado do novelo, chapéu de palha e um guarda-chuva
    cesto(p, 1.55, 0, 4.82, .17, .17)
    p.solido('cesto_de_croche', 1.55, 0, 4.82, .34, .19, .34)
    for i, c in enumerate(('#c9707c', '#41699f', '#e2a94f')):
        p.add('trico', c, esfera(.062, 14, 9), 1.50 + i * .055, .19 + (i == 1) * .03, 4.80 + (i % 2) * .06)
    p.add('metal', ACO, tubo([(1.42, .16, 4.90), (1.72, .34, 4.74)], .0035, 6, 1))
    p.add('metal', ACO, tubo([(1.70, .17, 4.90), (1.46, .36, 4.76)], .0035, 6, 1))
    with p.em(.02, 1.72, 5.95, 1):
        p.add('madeira', CLARA, cil(.012, .012, .08, 8), 0, .05, 0, rx=PI / 2)
        p.add('trico', PALHA, torno([(0, .085), (.085, .075), (.10, .02), (.23, .0), (.235, .008), (.105, .032), (.095, .09), (0, .105)], 30, ang=50), 0, .03, .03, rx=PI / 2)
        p.add('tecido', '#8f4a3c', toro(.10, .012, 28, 6), 0, .03, .055, rx=PI / 2)
    # tapetinho sob a caixa de areia
    p.add('trico', '#e7a7a5', tampo(.64, .008, .74, .05, .003, 6), 7.40, 0, 5.02)
    p.solido('caixa_de_areia', 7.40, 0, 5.02, .56, .10, .45)
    return p


# ---------- quintal ----------

def quintal_moveis(leve):
    p = Peca('quintal_moveis')
    # tanque de roupa, encostado no muro oeste: batedor ao sul do fogo e bacia funda ao norte
    top = QY + .85
    with p.em(.18, 0, 0):  # a face do muro
        for z in (8.58, 8.97, 9.47):
            p.cx('reboco', '#bdb8ae', .31, QY, z, .56, .60, .075, r=.008)
        p.cx('reboco', '#bdb8ae', .31, top - .24, 8.75, .62, .232, .40, r=.014, s=2)  # batedor
        for k in range(9):
            p.cx('reboco', '#a19c92', .33, top - .010, 8.585 + k * .042, .50, .010, .024, r=.004, s=2)
        for x, w in ((.03, .06), (.59, .06)):
            p.cx('reboco', '#bdb8ae', x, top - .34, 9.225, w, .34, .55, r=.016, s=2)
        for z, d in ((8.965, .03), (9.485, .03)):
            p.cx('reboco', '#bdb8ae', .31, top - .34, z, .50, .34, d, r=.008)
        p.cx('reboco', '#a19c92', .31, top - .36, 9.225, .52, .05, .52, r=.006)
        p.add('metal', ACO, cil(.025, .025, .004, 14), .31, top - .31, 9.225)
        p.add('metal', LATAO, tubo([(.004, top + .30, 9.225), (.10, top + .30, 9.225), (.14, top + .27, 9.225), (.145, top + .21, 9.225)], .014, 10, 5))
        for s in (-1, 1):
            p.add('metal', LATAO, tubo([(.07, top + .31, 9.225), (.07, top + .355, 9.225 + s * .02)], .007, 8, 1))
        p.cx('laca', '#e8c24e', .10, top, 9.49, .10, .045, .035, r=.012, s=3)  # sabão na borda
        p.solido('tanque', .31, QY, 8.75, .62, .85, .40)
        for x, z, w, d in ((.04, 9.225, .08, .55), (.58, 9.225, .08, .55), (.31, 9.47, .46, .06)):
            p.solido('tanque', x, QY, z, w, .85, d)
        p.solido('tanque_fundo', .31, QY, 9.21, .46, .53, .46)
    # forno de barro
    with p.em(11.15, QY, 7.25, 3):
        p.cx('reboco', CAL, 0, 0, 0, 1.0, .62, .95, r=.03, s=2)
        p.cx('fosco', BARRO, 0, .62, 0, 1.06, .07, 1.0, r=.012)
        p.add('cimento', '#e8b090', torno([(.44, 0), (.44, .12), (.40, .27), (.30, .39), (.15, .46), (0, .48)], 30, liso=2, ang=70), 0, .69, -.02)
        p.add('fosco', '#1c1512', casca([np.stack([np.cos(np.linspace(0, PI, 14)) * .16, np.sin(np.linspace(0, PI, 14)) * .20, np.full(14, z)], -1) for z in (0, .05)], ang=30), 0, .69, .385)
        p.add('fosco', BARRO, tubo([(-.19, .69, .43), (-.17, .84, .43), (-.09, .92, .43), (0, .935, .43), (.09, .92, .43), (.17, .84, .43), (.19, .69, .43)], .045, 8, 3))
        p.add('fosco', BARRO, torno([(0, 0), (.075, 0), (.065, .20), (.085, .22), (0, .23)], 14), .02, 1.13, -.16)
        sorte = np.random.default_rng(16)
        for i in range(12):
            p.add('madeira', '#8a6240', cil(.038, .035, .55, 8, .004), -.26 + (i % 5) * .13, .07 + (i // 5) * .075, .10, rx=PI / 2, ry=sorte.uniform(-.1, .1), varia=.25)
        p.solido('forno', 0, 0, 0, 1.0, 1.15, .95)
    # banco de jardim de cimento, diante do muro do fundo
    with p.em(5.95, QY, 10.48, 2):
        for s in (-1, 1):
            p.cx('reboco', '#c9c3b8', s * .50, 0, 0, .12, .40, .36, r=.03, s=3)
        p.cx('reboco', '#d5cfc3', 0, .40, 0, 1.30, .065, .42, r=.022, s=3)
        for k in range(3):
            p.cx('madeira', '#3f7268', 0, .56 + k * .11, -.20 - k * .012, 1.30, .085, .03, r=.008, s=2)
        for s in (-1, 1):
            p.add('metal', FERRO, tubo([(s * .52, .44, -.17), (s * .52, .90, -.235)], .018, 8, 1))
        p.solido('banco_de_jardim', 0, 0, 0, 1.30, .465, .42)
        p.solido('banco_de_jardim_encosto', 0, .465, -.22, 1.30, .44, .06)
    # jabuticabeira
    sorte = np.random.default_rng(17)
    tx, tz = 10.75, 10.15
    galhos = []
    p.add('madeira', '#8f7258', tubo([(tx, QY, tz), (tx - .03, QY + .5, tz + .02), (tx + .02, QY + 1.0, tz - .02)], [.13, .095, .075], 10, 4))
    for i in range(6):
        a = i * TAU / 6 + .4
        r = sorte.uniform(.45, .80)
        pts = [(tx + .01, QY + 1.0, tz), (tx + math.cos(a) * r * .45, QY + 1.45, tz + math.sin(a) * r * .4), (tx + math.cos(a) * r, QY + 1.9 + sorte.uniform(-.1, .35), tz + math.sin(a) * r * .8)]
        galhos.append(pts)
        p.add('madeira', '#8f7258', tubo(pts, [.055, .032, .012], 7, 4))
    for pts in galhos + [[(tx, QY, tz), (tx, QY + .6, tz), (tx, QY + 1.0, tz)]]:
        curva_ = curva(pts, 8)
        for i in range(22):  # jabuticabas no tronco e nos galhos
            q = curva_[int(sorte.integers(3, len(curva_) - 3))]
            a = sorte.uniform(0, TAU)
            raio = .085 if pts is galhos[-1] else .045
            p.add('laca', '#2c1830', esfera(.017, 6, 4), q[0] + math.cos(a) * raio, q[1] + sorte.uniform(-.04, .04), q[2] + math.sin(a) * raio, varia=.2)
    for pts in galhos:
        for j in range(62):
            q = np.array(pts[-1]) + sorte.normal(0, .19, 3) * (1.0, .75, 1.0)
            if sorte.uniform() < .35:
                q = (np.array(pts[1]) + np.array(pts[2])) / 2 + sorte.normal(0, .14, 3)
            leve.add('folha', '#6f9a4c', folha_planta(sorte.uniform(.15, .25), sorte.uniform(.085, .13), .8, 4), *q, rx=sorte.uniform(-.8, .8), ry=sorte.uniform(0, TAU), varia=.35)
    p.solido('jabuticabeira', tx, QY, tz, .24, 1.3, .24)
    # horta de couve e cebolinha
    for i in range(7):
        x, z = 1.0 + i * .55, 10.35 + .22 * (i % 2)
        for k in range(9):
            a = k * 2.39996 + i
            comp = sorte.uniform(.16, .30)
            leve.add('folha', '#8fbf8a', folha_planta(comp, comp * .72, 1.0 + k * .06, 6, .45), x + math.sin(a) * .02, QY + .04 + .006 * k, z + math.cos(a) * .02, ry=a, rx=-.15, varia=.18)
        p.add('madeira', '#7fa35c', tubo([(x, QY, z), (x, QY + .12, z)], .012, 6, 1))
    for i in range(26):  # cebolinha
        x, z = 7.3 + (i % 13) * .075 + sorte.uniform(-.015, .015), 10.45 + (i // 13) * .22
        for k in range(4):
            d = sorte.normal(0, .035, 2)
            leve.add('folha', '#7fae5c', tubo([(x, QY, z), (x + d[0] * .5, QY + .14, z + d[1] * .5), (x + d[0] * 1.6, QY + .24 + sorte.uniform(-.04, .03), z + d[1] * 1.6)], [.0055, .002], 4, 2, ponta=False), varia=.2)
    # tufos de grama nos canteiros e junto dos muros
    for _ in range(220):
        x = sorte.uniform(.24, 11.76)
        z = sorte.uniform(9.85, 10.78) if sorte.uniform() < .8 else sorte.uniform(6.74, 6.80) if x > 8.1 else sorte.uniform(10.68, 10.78)
        if 5.0 < x < 6.9:
            continue
        for k in range(3):
            d = sorte.normal(0, .03, 2)
            leve.add('folha', '#8fae5c', folha_planta(sorte.uniform(.07, .15), .016, .7, 3, .2), x + d[0], QY, z + d[1], ry=sorte.uniform(0, TAU), varia=.3)
    for x, z, h, r, c, tipo, nome in ((2.95, 6.86, .66, .13, '#7fa86a', 'espada', 'vaso_quintal_1'), (5.15, 6.84, .66, .13, '#7fa86a', 'espada', 'vaso_quintal_2'),
                                     (9.0, 10.55, .80, .17, '#8fbd72', 'larga', 'vaso_quintal_3'), (.55, 7.35, .70, .16, '#6f9c5c', 'larga', 'vaso_quintal_4')):
        planta(p, leve, x, QY, z, h, c, 16, ('fosco', BARRO), r, tipo, nome)
    # flores em latas pintadas, penduradas no muro
    for i, (z, c) in enumerate(((7.75, '#41699f'), (8.10, '#c9584a'), (10.0, '#e2a94f'))):
        x, y = .255, QY + 1.30
        p.add('laca', c, cil(.062, .070, .13, 16), x, y, z)
        for k in range(12):
            a, r = sorte.uniform(0, TAU), sorte.uniform(0, .06)
            leve.add('folha', '#7fae5c', folha_planta(sorte.uniform(.08, .14), .05, 1.2, 4), x + math.cos(a) * r * .5, y + .11, z + math.sin(a) * r * .5, ry=a, varia=.25)
            p.add('laca', ('#e8c24e', '#d9506a', '#f4f1ea')[i], esfera(.018, 7, 5, .7), x + math.cos(a) * r + .03, y + .17 + sorte.uniform(0, .06), z + math.sin(a) * r, varia=.1)
    # varal entre dois mourões, com lençol, vestido e pano
    for x in (2.2, 4.9):
        p.cx('madeira', MEDIA, x, QY, 9.62, .075, 1.95, .075, r=.012, s=2, fio=1)
        p.solido('mourao_do_varal', x, QY, 9.62, .08, 1.95, .08)
    fio = lambda x: QY + 1.90 - .09 * (1 - ((x - 3.55) / 1.35) ** 2)
    p.add('tecido', '#efe6d0', tubo([(x, fio(x), 9.62) for x in np.linspace(2.2, 4.9, 9)], .005, 5, 2))
    for x0, x1, comp, c, s in ((2.35, 3.25, .88, '#f4efe4', 1), (3.40, 3.95, .70, '#d9707c', 2), (4.10, 4.75, .52, '#9fc0d0', 3)):
        xs = np.linspace(x0, x1, 25)
        t = np.linspace(0, 1, 9)
        Y = np.array([fio(x) for x in xs])[None] - t[:, None] * comp * (1 + .05 * np.sin(xs * 9 + s))[None]
        Z = 9.62 + (.035 * np.sin(xs * 17 + s)[None] + .05 * np.sin(xs * 5)[None]) * t[:, None]
        P = np.stack([np.repeat(xs[None], 9, 0), Y, Z], -1)
        leve.add('cortina', c, malha(P, P[..., :2], ang=80, vira=True), varia=0)
        for x in (x0 + .04, x1 - .04):
            leve.cx('madeira', CLARA, x, fio(x) - .03, 9.62, .018, .065, .022, r=.004)
    # tampas de pedra no caminho até o banco
    for k, (x, z) in enumerate(((4.3, 7.6), (4.7, 8.25), (5.35, 8.85), (5.75, 9.5), (5.95, 10.1))):
        p.add('reboco', '#bdb6ab', torno([(0, 0), (.26, 0), (.25, .014), (0, .016)], 11), x, QY, z, ry=k, varia=.1)
    return p
