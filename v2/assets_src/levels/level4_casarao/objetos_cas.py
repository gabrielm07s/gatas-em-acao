"""Fase 4: os 15 objetos derrubáveis de levels.json e as peças que se mexem nos puzzles. Origem no meio da base, salvo indicação."""
from arq_cas import CARCOMIDA, CINZENTA, FERRUGEM, IMBUIA, JACARANDA
from arquitetura import FERRO, LATAO, SEIS, almofadado, quad
from kit import *  # noqa: F403
from pecas_cas import CHUMBO, ESTANHO, LINHO, VERDE_GARRAFA, AMBAR, barril, bau, caixote_velho, garrafa, vela


def castical():
    p = Peca('')
    p.add('metal', '#b8985a', torno([(0, 0), (.072, 0), (.076, .008), (.060, .020), (.022, .034), (.014, .060), (.026, .085), (.014, .110), (.018, .140), (.030, .152), (.034, .160), (0, .160)], 13, liso=2, ang=60), varia=0)
    for s in (-1, 1):
        p.add('metal', '#b8985a', tubo([(0, .120, 0), (s * .045, .100, 0), (s * .090, .115, 0), (s * .095, .150, 0)], [.009, .008, .008, .010], 6, 3), varia=0)
        p.add('metal', '#b8985a', torno([(0, 0), (.026, .004), (.028, .010), (.014, .014), (0, .014)], 14), s * .095, .148, 0, varia=0)
        vela(p, s * .095, .160, 0, .085, .011)
    vela(p, 0, .160, 0, .105, .012)
    return p, dict(forma='cilindro', raio=.10, alto=.27)


def vaso_porcelana():
    p = Peca('')
    azul, louca = '#3f5f94', '#eef0ea'
    perf = [(0, 0), (.058, 0), (.062, .010), (.056, .020), (.088, .090), (.108, .180), (.096, .260), (.050, .315), (.042, .345), (.058, .372), (.052, .374), (.036, .345), (0, .330)]
    p.add('laca', louca, torno(perf, 18, liso=2, ang=70), varia=0)
    for y, r in ((.022, .060), (.335, .0455), (.372, .058), (.262, .0965)):
        p.add('laca', azul, torno([(r - .001, -.0030), (r + .0030, 0), (r - .001, .0030)], 18, ang=80), 0, y, 0, varia=0)
    for i in range(6):  # ramos pintados em relevo raso
        a = i * TAU / 6
        for k in range(5):
            b = a + math.sin(k * 1.3) * .16
            y = .085 + k * .036
            r = float(np.interp(y, [.02, .09, .18, .26], [.056, .088, .108, .096])) + .0004
            p.add('laca', azul, esfera(.0145 - .0012 * k, 6, 3, .30), r * math.cos(b), y, r * math.sin(b), ry=-b, rz=PI / 2 - .2, varia=.1)
    return p, dict(forma='cilindro', raio=.108, alto=.374)


def enciclopedia(cor, giro):
    p = Peca('')
    w, h, d = .19, .062, .25
    p.cx('fosco', '#dccda4', .004, .004, 0, w - .014, h - .008, d - .014, r=.001, varia=0)
    for y in (0, h - .004):
        p.cx('couro', cor, 0, y, 0, w, .004, d, r=.0015, varia=0)
    p.cx('couro', cor, -w / 2 + .003, 0, 0, .008, h, d, r=.003, s=2, varia=0)
    for z in (-.09, -.05, .05, .09):
        p.cx('metal', LATAO, -w / 2 - .0012, .003, z, .003, h - .006, .006, r=.001, varia=0)
    for x in (-1, 1):
        for z in (-1, 1):
            p.cx('metal', LATAO, x * (w / 2 - .018), h - .0002, z * (d / 2 - .018), .030, .0010, .030, r=0, varia=0)
    p.cx('metal', LATAO, .006, h - .0002, 0, .09, .0010, .13, r=0, varia=0)
    p.cx('couro', cor, .006, h + .0004, 0, .076, .0010, .116, r=0, varia=0)
    return p, dict(forma='caixa', tam=[w, h, d], alto=h, giro=giro)


def globo_terrestre():
    p = Peca('')
    p.add('madeira_velha', JACARANDA, torno([(0, 0), (.088, 0), (.092, .010), (.076, .026), (.030, .040), (.020, .070), (.026, .090), (0, .094)], 20, ang=50), varia=0)
    y, r = .245, .118
    n, m = 24, 14
    t, f = np.linspace(0, TAU, n + 1), np.linspace(-PI / 2, PI / 2, m)
    P = np.stack([r * np.cos(f)[:, None] * np.cos(t), r * np.sin(f)[:, None] * np.ones_like(t), r * np.cos(f)[:, None] * np.sin(t)], -1)
    g = malha(P, np.stack(np.broadcast_arrays(t[None], f[:, None]), -1), ang=80, vira=True)
    c = g[0][g[1]].mean(1) / r  # continentes por faixa de ruído: cada triângulo é mar ou terra
    terra = np.sin(c[:, 0] * 3.1 + 1.0) * np.cos(c[:, 1] * 2.6 + .4) + .6 * np.sin(c[:, 2] * 4.3 + c[:, 1] * 3) > .34
    for mask, cor in ((~terra, '#7f9a94'), (terra, '#b99a5c')):
        p.add('laca', cor, (g[0], g[1][mask], g[2][mask], g[3][mask]), 0, y, 0, rz=.41, varia=0)
    a = np.linspace(-PI / 2, PI / 2, 15)
    p.add('metal', '#b8985a', tubo(np.stack([.132 * np.cos(a), .132 * np.sin(a), 0 * a], -1), .0055, 7, 1), 0, y, 0, rz=.41, varia=0)
    p.add('metal', '#b8985a', tubo([(0, -.140, 0), (0, .140, 0)], .004, 6, 1), 0, y, 0, rz=.41, varia=0)
    return p, dict(forma='cilindro', raio=.125, alto=.375)


def tinteiro():
    p = Peca('')
    p.add('madeira_velha', JACARANDA, tampo(.150, .014, .090, .010, .004, 4), varia=0)
    p.add('vidro_copo', '#3a5570', torno([(0, 0), (.026, 0), (.029, .005), (.029, .034), (.013, .043), (.013, .050), (0, .050)], 16, ang=45), -.030, .014, 0, varia=0)
    p.add('metal', '#b8985a', torno([(0, .050), (.016, .050), (.016, .060), (.006, .066), (0, .067)], 14, ang=50), -.030, .014, 0, varia=0)
    p.add('metal', '#b8985a', cil(.012, .014, .030, 12), .045, .014, 0, varia=0)
    p.add('fosco', '#e6ddca', tubo([(.045, .030, 0), (.055, .090, 0), (.090, .190, .010)], [.0016, .0014, .0008], 5, 5), varia=0)
    v = np.linspace(0, 1, 9)  # a pena
    for s in (-1, 1):
        lw = .017 * np.sin(PI * v ** .8) ** .7
        c = np.stack([.055 + .037 * v ** 1.2, .080 + .118 * v, .010 * v], -1)
        P = np.stack([c, c + np.stack([lw * .8 * s, -lw * .35 * s - .012 * (v > 0), lw * .5], -1)])
        p.add('fosco', '#d9cfb8', malha(P, P[..., :2], ang=80), varia=.03)
        p.add('fosco', '#d9cfb8', malha(P, P[..., :2], ang=80, vira=True), varia=.03)
    return p, dict(forma='caixa', tam=[.15, .08, .09], alto=.08)


def lata_pregos():
    p = Peca('')
    p.add('metal', '#8c6a4a', torno([(0, 0), (.052, 0), (.055, .004), (.052, .008), (.052, .098), (.055, .102), (.050, .102), (.048, .096), (.048, .080), (0, .080)], 22, ang=40), varia=0)
    p.add('fosco', '#a8593a', torno([(.0525, .024), (.0528, .026), (.0528, .078), (.0525, .080)], 22), varia=.04)
    s = np.random.default_rng(6)
    for _ in range(20):
        a, r = s.uniform(0, TAU), s.uniform(0, .032)
        d = s.normal(0, .5, 3) + (0, 1.0, 0)
        d /= np.linalg.norm(d)
        q = np.array([r * math.cos(a), .080, r * math.sin(a)])
        p.add('metal', ESTANHO, tubo([q, q + d * .040], .0022, 4, 1), varia=.15)
        p.add('metal', ESTANHO, cil(.0048, .0048, .002, 6, 0), *(q + d * .040), varia=.15)
    return p, dict(forma='cilindro', raio=.055, alto=.11)


def lanterna_velha():
    """Lanterna de sinaleiro apagada, com o vidro sujo."""
    p = Peca('')
    p.add('metal', '#4f5a4c', torno([(0, 0), (.070, 0), (.074, .008), (.070, .050), (.050, .060), (0, .060)], 20, ang=40), varia=0)
    p.add('vidro_copo', '#b8b49a', torno([(.050, .060), (.058, .080), (.058, .150), (.046, .168)], 18, ang=60), varia=0)
    for i in range(6):
        a = i * TAU / 6
        p.add('metal', '#4f5a4c', tubo([(.064 * math.cos(a), .056, .064 * math.sin(a)), (.064 * math.cos(a), .172, .064 * math.sin(a))], .0035, 5, 1), varia=0)
    p.add('metal', '#4f5a4c', torno([(.050, .165), (.070, .168), (.072, .176), (.044, .206), (.030, .210), (.030, .228), (.040, .234), (0, .240)], 20, ang=45), varia=0)
    p.add('metal', '#3a4238', tubo([(-.070, .176, 0), (-.066, .260, 0), (0, .300, 0), (.066, .260, 0), (.070, .176, 0)], .0040, 6, 5), varia=0)
    return p, dict(forma='cilindro', raio=.074, alto=.24)


def garrafa_vinho(cor, rotulo):
    p = Peca('')
    garrafa(p, 0, 0, 0, cor, rotulo, 20)
    p.add('fosco', '#7a2a26', quad((-.018, .108, .0392), (.036, 0, 0), (0, .010, 0)), varia=0)
    return p, dict(forma='cilindro', raio=.039, alto=.306)


def caneca_estanho():
    p = Peca('')
    p.add('metal', ESTANHO, torno([(0, .004), (.036, .004), (.044, 0), (.047, .006), (.042, .016), (.038, .108), (.041, .114), (.037, .114), (.034, .106), (.036, .018), (0, .014)], 22, ang=45), varia=0)
    for y in (.040, .084):
        p.add('metal', ESTANHO, toro(.0405, .0022, 22, 4), 0, y, 0, varia=0)
    p.add('metal', ESTANHO, tubo([(.038, .096, 0), (.066, .098, 0), (.076, .070, 0), (.064, .036, 0), (.042, .030, 0)], .0055, 7, 4), varia=0)
    return p, dict(forma='cilindro', raio=.047, alto=.114)


def boneca_antiga():
    """Boneca de porcelana sentada, de vestido rendado: triste, não assustadora."""
    p = Peca('')
    PELE = '#cbb6a2'
    t, q = np.linspace(0, TAU, 31), np.linspace(0, 1, 6)
    R = .040 + .075 * q[:, None] ** .8 + .010 * np.cos(10 * t[None]) * q[:, None] ** 1.5
    P = np.stack([R * np.cos(t)[None], .150 - .148 * q[:, None] ** 1.6 * np.ones_like(t)[None], R * np.sin(t)[None] * .95 + .015 * q[:, None]], -1)
    P[:, -1] = P[:, 0]
    g = malha(P, np.stack(np.broadcast_arrays(t[None] * .10, q[:, None] * .17), -1), ang=80)
    p.add('tecido', '#6b7c92', g, varia=0)
    p.add('tecido', '#efe8d8', tubo(P[-1][:-1][np.r_[0:30, 0]] + (0, .004, 0), .0050, 3, 1, ponta=False), varia=0)
    p.add('tecido', '#6b7c92', torno([(0, .140), (.041, .142), (.036, .175), (.044, .200), (.024, .222), (0, .226)], 10, liso=2, ang=80), varia=0)
    p.add('tecido', '#efe8d8', torno([(.050, .206), (.048, .214), (.020, .228), (0, .230)], 12, ang=80), varia=0)
    for s in (-1, 1):
        p.add('tecido', '#6b7c92', tubo([(s * .038, .205, 0), (s * .066, .180, .018), (s * .070, .150, .040)], [.017, .016, .012], 6, 2), varia=0)
        p.add('laca', PELE, esfera(.011, 6, 4), s * .070, .140, .046, varia=0)
        p.add('tecido', '#efe8d8', tubo([(s * .030, .040, .070), (s * .034, .030, .125)], [.017, .014], 6, 1), varia=0)
        p.add('couro', '#3a2a26', esfera(.017, 7, 4, .8), s * .034, .026, .136, s=(1, 1, 1.35), varia=0)
        p.add('laca', '#2f2a28', esfera(.0050, 6, 4), s * .016, .272, .0405, varia=0)
        p.add('laca', '#d99a8a', esfera(.0085, 6, 3, .5), s * .025, .258, .0355, rx=PI / 2, varia=0)
    p.add('laca', PELE, esfera(.044, 12, 8, 1.08), 0, .268, 0, varia=0)
    p.add('laca', PELE, esfera(.0050, 6, 4), 0, .262, .0445, varia=0)
    p.add('laca', '#a8504a', esfera(.0055, 8, 4, .5), 0, .248, .0400, varia=0)
    p.add('tecido', '#6a4630', torno([(.0470, .262), (.0485, .280), (.0400, .306), (.0180, .322), (0, .324)], 12, ang=80), 0, 0, -.004, varia=0)
    for i in range(9):  # cachos
        a = PI + (i - 4) * .36
        x, z = .045 * math.sin(a), .045 * math.cos(a)
        p.add('tecido', '#6a4630', tubo([(x, .285, z - .004), (x * 1.18, .255, z * 1.18 - .004), (x * 1.10, .222, z * 1.10 - .004)], [.012, .013, .007], 4, 2), varia=.12)
    p.add('tecido', '#a8504a', esfera(.012, 8, 5, .6), .030, .312, .012, varia=0)
    return p, dict(forma='cilindro', raio=.095, alto=.325)


def chapeleira():
    p = Peca('')
    p.add('fosco', '#b59a86', torno([(0, 0), (.170, 0), (.174, .006), (.174, .165)], 30, ang=50), varia=0)
    for i in range(15):  # listras do papel
        a = i * TAU / 15
        p.add('fosco', '#8a5f5c', quad((-.013, .008, .1746), (.026, 0, 0), (0, .150, 0)), ry=a, varia=.05)
    p.add('fosco', '#8a5f5c', torno([(.178, .150), (.183, .152), (.183, .205), (.176, .212), (0, .214)], 30, ang=50), varia=0)
    p.add('tecido', '#d8cba8', torno([(.1838, .164), (.1842, .166), (.1842, .184), (.1838, .186)], 30), varia=0)
    for s in (-1, 1):
        p.add('tecido', '#d8cba8', tubo([(0, .216, 0), (s * .040, .238, .020), (s * .062, .222, .030), (s * .020, .217, .010)], .007, 6, 4), varia=0)
    p.add('tecido', '#d8cba8', tubo([(-.16, .2155, 0), (0, .2160, 0), (.16, .2155, 0)], .006, 5, 1), varia=0)
    return p, dict(forma='cilindro', raio=.183, alto=.214)


def bau_pesado():
    """Preenche o vão da barricada: 82 cm na largura, 70 de altura. Reforçado de ferro, para a Belinha."""
    p = Peca('')
    bau(p, 0, 0, 0, .80, .70, .54, 0, '#a06c46')
    for y in (.16, .40):
        p.cx('metal', FERRUGEM, 0, y, .2665, .80, .045, .007, r=0, varia=0)
        p.cx('metal', FERRUGEM, 0, y, -.2665, .80, .045, .007, r=0, varia=0)
    return p, dict(forma='caixa', tam=[.82, .70, .55], alto=.70, giro=-PI / 2)


def caixote_pesado():
    p = Peca('')
    caixote_velho(p, 0, 0, 0, .76, .70, .70, 0, '#8a7252')
    for s in (-1, 1):  # sarrafo em diagonal e cintas de ferro
        p.cx('madeira_velha', '#8a7252', 0, .335, s * .356, .82, .058, .018, r=.004, rz=s * .72)
        for x in (-.23, .23):
            p.cx('metal', FERRUGEM, x, .004, s * .362, .040, .694, .005, r=0, varia=0)
    for x in (-.23, .23):
        p.cx('metal', FERRUGEM, x, .6995, 0, .040, .004, .72, r=0, varia=0)
    return p, dict(forma='caixa', tam=[.78, .70, .72], alto=.70, giro=PI / 2)


def constroi():
    out = dict(castical=castical(), vaso_porcelana=vaso_porcelana(), enciclopedia_1=enciclopedia('#6e2f2a', .15), enciclopedia_2=enciclopedia('#2f4a40', -.2),
               globo_terrestre=globo_terrestre(), tinteiro=tinteiro(), lata_pregos=lata_pregos(), lanterna_velha=lanterna_velha(),
               garrafa_vinho_1=garrafa_vinho(VERDE_GARRAFA, '#d9caa0'), garrafa_vinho_2=garrafa_vinho(AMBAR, '#c9b48c'), caneca_estanho=caneca_estanho(),
               boneca_antiga=boneca_antiga(), chapeleira=chapeleira(), bau_pesado=bau_pesado(), caixote_pesado=caixote_pesado())
    for k, (p, _) in out.items():
        p.nome = k
    return out


# ---------- peças dos puzzles ----------

COMP_ESCADA = 4.34


def escada_do_sotao():
    """Escada recolhida, com a origem na dobradiça e o corpo ao longo de +X. O plano de andar fica 6 cm acima do eixo."""
    p = Peca('escada_do_sotao')
    L, w = COMP_ESCADA, .70
    for s in (-1, 1):
        p.cx('madeira_velha', IMBUIA, L / 2, -.075, s * (w / 2 - .022), L, .125, .044, r=.008, fio=0, varia=.03)
        p.cx('metal', FERRUGEM, .06, -.05, s * (w / 2 + .004), .14, .07, .008, r=.002)
    n = 17
    for i in range(n):
        x = .14 + i * (L - .22) / (n - 1)
        p.cx('madeira_velha', '#9a7450', x, .014, 0, .175, .044, w - .09, r=.010, fio=2, varia=.13)
        p.cx('madeira_velha', CARCOMIDA, x + .06, -.050, 0, .030, .062, w - .09, r=.005, fio=2, varia=.12)
    p.add('metal', FERRUGEM, cil(.018, .018, w + .06, 10), 0, 0, -w / 2 - .03, rx=PI / 2)
    p.add('metal', FERRO, toro(.030, .007, 14, 6), L - .05, -.085, 0, rx=PI / 2)  # argola da corda
    return p, [(0, -.075, -w / 2, L, .06, w / 2)]


def porta_da_adega():
    """Porta de pranchas com cintas de ferro. Origem na dobradiça, folha para +Z."""
    p = Peca('porta_da_adega')
    w, h = .97, 2.03
    with p.em(r=3):  # local +X vira +Z do jogo
        for k in range(5):
            p.cx('madeira_velha', IMBUIA, w * (k + .5) / 5, 0, 0, w / 5 - .006, h - .004 * (k % 2), .046, r=.006, fio=1, varia=.12)
        for s in (-1, 1):
            for y in (.30, 1.62):
                p.cx('metal', FERRUGEM, w * .44, y, s * .027, w * .84, .070, .008, r=.002)
                p.add('metal', FERRUGEM, esfera(.036, 10, 6, .3), w * .88, y + .035, s * .027, rx=PI / 2)
                for k in range(5):
                    p.add('metal', FERRO, esfera(.011, 6, 4), .06 + k * .17, y + .035, s * .032)
            p.add('metal', FERRO, toro(.060, .009, 18, 6), w - .13, .92, s * .046, rx=PI / 2)
            p.cx('metal', FERRO, w - .13, .965, s * .032, .07, .09, .016, r=.006)
    return p, [(-.028, 0, 0, .028, h, w)]


def alavanca():
    """Alavanca pesada do quadro, com a origem no eixo. O punho aponta para cima e a peça gira em Z."""
    p = Peca('alavanca')
    p.add('metal', FERRUGEM, cil(.040, .040, .13, 14), 0, 0, -.065, rx=PI / 2)
    p.add('metal', '#7a6a5c', tubo([(0, 0, 0), (-.05, .16, 0), (-.13, .34, 0)], [.022, .019, .016], 9, 3))
    p.add('laca', '#a8372c', tubo([(-.13, .33, -.13), (-.13, .33, .13)], .023, 10, 1), varia=0)
    p.add('metal', '#7a6a5c', cil(.034, .034, .05, 12), -.13, .33, -.025, rx=PI / 2)
    return p


def cabine():
    """Cabine vazia do monta-cargas, com a origem no meio do fundo. Aberta para -Z."""
    p = Peca('monta_cargas_cabine')
    w, h, d = .80, .84, .80
    for k in range(5):
        p.cx('madeira_velha', CARCOMIDA, -w / 2 + w * (k + .5) / 5, 0, 0, w / 5 - .006, .045, d, r=.005, fio=2, varia=.14)
        p.cx('madeira_velha', CARCOMIDA, -w / 2 + w * (k + .5) / 5, .04, d / 2 - .012, w / 5 - .006, h - .05, .022, r=.003, fio=1, varia=.14)
        for s in (-1, 1):
            p.cx('madeira_velha', CARCOMIDA, s * (w / 2 - .012), .04, -d / 2 + d * (k + .5) / 5, .022, h * (.40 if k < 4 else 1) - .02, d / 5 - .006, r=.003, fio=1, varia=.14)
    for sx in (-1, 1):
        for sz in (-1, 1):
            p.cx('madeira_velha', IMBUIA, sx * (w / 2 - .028), .02, sz * (d / 2 - .028), .050, h - .02, .050, r=.007, fio=1)
        p.cx('madeira_velha', IMBUIA, sx * (w / 2 - .028), h - .05, 0, .050, .055, d - .06, r=.006, fio=2)
    for sz in (-1, 1):
        p.cx('madeira_velha', IMBUIA, 0, h - .05, sz * (d / 2 - .028), w - .06, .055, .050, r=.006, fio=0)
    p.cx('madeira_velha', IMBUIA, 0, h, 0, .11, .06, d - .02, r=.008, fio=2)
    p.add('metal', FERRUGEM, toro(.035, .009, 16, 6), 0, h + .085, 0, rx=PI / 2)
    p.add('tecido', '#a98d62', cil(.014, .014, .30, 7), 0, h + .10, 0)
    p.cx('metal', LATAO, 0, h - .040, -d / 2 - .001, .26, .036, .004, r=.001, varia=0)
    cx = [(-w / 2, 0, -d / 2, w / 2, .045, d / 2), (-w / 2, .045, d / 2 - .025, w / 2, h, d / 2),
          (-w / 2, .045, -d / 2, -w / 2 + .025, h, d / 2), (w / 2 - .025, .045, -d / 2, w / 2, h, d / 2), (-w / 2, h - .05, -d / 2, w / 2, h, d / 2)]
    return p, cx


def barril_do_contrapeso():
    p = Peca('barril_do_contrapeso')
    barril(p, 0, 0, 0, .29, .78, 'y', cor=IMBUIA)
    p.cx('fosco', '#d9cba8', 0, .36, .2885, .16, .11, .004, r=.001, varia=0)
    return p, dict(forma='cilindro', raio=.29, alto=.78)


def trava():
    """Trava de ferro da cabine, no sótão: cai com uma patada."""
    p = Peca('trava_do_monta_cargas')
    p.cx('madeira_velha', IMBUIA, 0, 0, 0, .10, .045, .07, r=.006)
    p.add('metal', FERRUGEM, tubo([(0, .045, 0), (0, .15, 0), (.035, .19, 0)], [.014, .012, .010], 8, 3))
    p.add('laca', '#a8372c', esfera(.026, 12, 8), .035, .20, 0, varia=0)
    return p, dict(forma='caixa', tam=[.10, .20, .07], alto=.20)


def ratoeira():
    p = Peca('ratoeira')
    p.cx('madeira', '#b48a58', 0, 0, 0, .14, .016, .26, r=.003, varia=0)
    p.add('metal', '#a9adb0', tubo([(-.052, .022, 0), (-.052, .026, .108), (0, .028, .114), (.052, .026, .108), (.052, .022, 0)], .0038, 6, 2), varia=0)
    for s in (-1, 1):
        p.add('metal', '#a9adb0', tubo([(s * (.012 + .0055 * k / 5), .022 + .008 * math.sin(k * 1.7), .008 * math.cos(k * 1.7)) for k in range(26)], .0022, 4, 1), s * .014, 0, 0, varia=0)
    p.add('metal', '#a9adb0', tubo([(0, .018, -.115), (0, .030, -.02), (0, .030, .10)], .0024, 5, 1), varia=0)
    p.cx('metal', '#c0a060', 0, .017, -.075, .045, .003, .045, r=.001, varia=0)
    p.cx('laca', '#e2b23f', 0, .020, -.075, .032, .020, .026, r=.004, s=2, rz=.1, varia=0)
    return p, [(-.07, 0, -.13, .07, .035, .13)]
