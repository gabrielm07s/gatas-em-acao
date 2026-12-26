"""Fase 1: os 17 objetos derrubáveis de levels.json. Um GLB cada, com a origem no meio da base, prontos para virar corpo físico."""
from arquitetura import CLARA, LATAO
from kit import *  # noqa: F403


def caneca(cor, faixa=None):
    p = Peca('')
    p.add('laca', cor, torno([(0, .004), (.030, .004), (.031, 0), (.034, 0), (.040, .006), (.0425, .020), (.0425, .082), (.0415, .086), (.0390, .086), (.0380, .082), (.0375, .016), (.030, .010), (0, .009)], 26, ang=50), varia=0)
    p.add('laca', cor, tubo([(.040, .070, 0), (.056, .072, 0), (.068, .060, 0), (.068, .038, 0), (.056, .022, 0), (.040, .022, 0)], .0052, 8, 4), varia=0)
    if faixa:
        p.add('laca', faixa, torno([(.0428, .040), (.0430, .041), (.0430, .056), (.0428, .057)], 26), varia=0)
    p.add('fosco', '#4a2d1c', cil(.0372, .0374, .001, 20, 0), 0, .066, 0, varia=0)  # café
    return p, dict(forma='cilindro', raio=.043, alto=.086)


def copo(cor):
    p = Peca('')
    p.add('vidro_copo', cor, torno([(0, 0), (.026, 0), (.029, .003), (.036, .098), (.0350, .100), (.0335, .098), (.0268, .010), (0, .008)], 26, ang=50), varia=0)
    p.add('vidro_copo', cor, torno([(0, .009), (.0268, .010), (.0312, .060), (0, .060)], 20), varia=0)
    return p, dict(forma='cilindro', raio=.036, alto=.10)


def novelo(cor):
    p = Peca('')
    r = .058
    p.add('trico', cor, esfera(r - .003, 14, 9), 0, r, 0, varia=0)
    for i in range(8):  # voltas de linha em grandes círculos inclinados
        p.add('tecido', cor, toro(r - .0015, .0036, 18, 3), 0, r, 0, rx=rr(0, PI), ry=rr(0, PI), varia=.18)
    p.add('tecido', cor, tubo([(.035, .012, .045), (.060, .004, .070), (.085, .003, .060), (.110, .003, .085)], .0025, 4, 4))
    return p, dict(forma='esfera', raio=r, alto=2 * r)


def almofadinha(cor, vivo):
    p = Peca('')
    p.add('tecido', cor, almofada(.42, .17, .42, 13, .10, .007), varia=0)
    t = np.sin(np.linspace(-1, 1, 13) * PI / 2)
    e = [(u * .21, .085, v * .21) for u, v in [(q, -1) for q in t[:-1]] + [(1, q) for q in t[:-1]] + [(-q, 1) for q in t[:-1]] + [(-1, -q) for q in t]]
    p.add('trico', vivo, tubo(e, .0055, 5, 1, ponta=False), varia=0)
    return p, dict(forma='caixa', tam=[.40, .15, .40], alto=.17)


def constroi():
    out = {}
    out['caneca_creme'], out['caneca_mesa'] = caneca('#f2ead9', '#c9707c'), caneca('#f2ead9', '#4d7f8c')
    out['caneca_verde'], out['caneca_rosa'] = caneca('#7fa9a0'), caneca('#f4738f', '#f7e3d8')
    out['copo_azul'], out['copo_pia'] = copo('#a9cfd6'), copo('#cfe3c0')
    out['almofada_amarela'], out['almofada_creme'] = almofadinha('#e2a94f', '#c98744'), almofadinha('#f1e2cf', '#c4705c')
    out['novelo_rosa'], out['novelo_amarelo'] = novelo('#f4738f'), novelo('#e2a94f')
    p = Peca('')  # rolo de papel, com a ponta solta
    p.add('fosco', '#f8f6f0', torno([(.020, 0), (.050, 0), (.052, .002), (.052, .098), (.050, .100), (.020, .100)], 26, ang=30), varia=0)
    p.add('fosco', '#a88560', torno([(.020, .100), (.0185, .101), (.0185, -.001), (.020, 0)], 18), varia=0)
    p.add('fosco', '#f8f6f0', caixa(.0012, .096, .060, 0), .0525, .002, .028, varia=0)
    out['rolo_papel'] = p, dict(forma='cilindro', raio=.052, alto=.10)
    p = Peca('')  # sabonete líquido com válvula
    p.add('laca', '#5f8f98', torno([(0, 0), (.029, 0), (.032, .004), (.032, .108), (.026, .122), (.013, .126), (.013, .132), (0, .132)], 24), varia=0)
    p.add('fosco', '#f3ead8', torno([(.0324, .035), (.0326, .036), (.0326, .088), (.0324, .089)], 24), varia=0)
    p.add('laca', '#f4f1ea', torno([(0, .130), (.015, .130), (.015, .142), (.005, .144), (.005, .158), (0, .158)], 16), varia=0)
    p.add('laca', '#f4f1ea', tubo([(-.010, .163, 0), (.004, .164, 0), (.026, .162, 0), (.034, .154, 0)], [.007, .007, .005, .004], 8, 3), varia=0)
    out['frasco_sabonete'] = p, dict(forma='cilindro', raio=.032, alto=.17)
    p = Peca('')  # porta-lápis
    p.add('laca', '#e2a94f', torno([(0, 0), (.035, 0), (.038, .003), (.038, .097), (.0365, .100), (.0345, .098), (.034, .010), (0, .008)], 24), varia=0)
    for i, c in enumerate(('#b8403a', '#2f5d73', '#4d7447', '#d39d4a', '#2a2b2f')):
        a = i * 1.25
        q = np.array([math.cos(a), 0, math.sin(a)])
        b, t = q * .012 + (0, .012, 0), q * .031 + (0, .135 + .008 * (i % 3), 0)
        d = (t - b) / np.linalg.norm(t - b)
        p.add('laca', c, tubo([b, t], .0038, 6, 1), varia=0); p.add('madeira', CLARA, tubo([t, t + d * .008], [.0036, .0015], 6, 1)); p.add('fosco', c, tubo([t + d * .008, t + d * .011], [.0015, .0004], 5, 1))
    out['porta_lapis'] = p, dict(forma='cilindro', raio=.038, alto=.10)
    p = Peca('')  # vaso de cerâmica com friso
    p.add('laca', '#4d7f8c', torno([(0, 0), (.036, 0), (.042, .006), (.060, .045), (.058, .080), (.036, .116), (.028, .132), (.035, .148), (.032, .150), (.024, .134), (.030, .115), (0, .09)], 22, liso=2, ang=70), varia=0)
    p.add('laca', '#e9dcc2', torno([(.0606, .046), (.0612, .049), (.0612, .058), (.0606, .061)], 30), varia=0)
    for i in range(12):
        p.add('laca', '#d39d4a', esfera(.0035, 5, 4), math.cos(i * TAU / 12) * .0600, .070, math.sin(i * TAU / 12) * .0600)
    out['vaso_ceramica'] = p, dict(forma='cilindro', raio=.060, alto=.15)
    p = Peca('')  # controle remoto
    p.cx('fosco', '#24262c', 0, 0, 0, .048, .020, .175, r=.008, s=2, varia=0)
    for i in range(12):
        p.add('fosco', '#d8574b' if i == 0 else '#b8bbc5', cil(.0036, .0034, .0022, 6, .0006), (i % 3 - 1) * .0135, .0195, .022 + (i // 3) * .0135)
    p.add('fosco', '#484a56', torno([(.009, .0195), (.0165, .0195), (.0160, .0222), (.0095, .0222)], 20)); p.add('fosco', '#adaeb6', cil(.0070, .0068, .003, 14, .0008), 0, .0195, 0)
    for i, (a, c) in enumerate(((-.012, '#d8574b'), (.012, '#7fb46a'))):
        p.add('fosco', c, cil(.0045, .0042, .0024, 10, .0006), a, .0195, -.070)
    p.cx('laca', '#0d0e10', 0, .004, -.0860, .022, .010, .004, r=.002)
    out['controle_remoto'] = p, dict(forma='caixa', tam=[.048, .022, .175], alto=.022, giro=.5)
    p = Peca('')  # livro de capa dura
    p.cx('fosco', '#f3e6c4', .003, .003, 0, .140, .030, .190, r=.001, varia=0)
    for y in (0, .033):
        p.cx('tecido', '#a84a35', 0, y, 0, .152, .003, .204, r=.0012, varia=0)
    p.cx('tecido', '#8c3a2a', -.0745, 0, 0, .005, .036, .204, r=.0024, s=2, varia=0)
    p.cx('metal', LATAO, .004, .0358, -.040, .080, .0006, .040, r=0); p.cx('metal', LATAO, .004, .0358, .070, .050, .0006, .004, r=0)
    out['livro_comoda'] = p, dict(forma='caixa', tam=[.152, .036, .204], alto=.036, giro=.25)
    p = Peca('')  # cesto de roupa trançado, com alças e roupa por cima
    n, linhas = 34, 15
    t = np.linspace(0, TAU, n + 1)
    v = np.linspace(0, 1, linhas * 2 + 1)
    raio = .165 + .030 * v
    tranca = .0045 * np.sin(np.arange(len(v)) * PI / 1)[:, None] + .0050 * np.where((np.arange(n + 1)[None] + (np.arange(len(v))[:, None] // 2)) % 2, 1, -1) * (np.arange(len(v))[:, None] % 2)
    R = raio[:, None] + tranca
    P = np.stack([R * np.cos(t), .012 + v[:, None] * .47 + 0 * t[None], R * np.sin(t)], -1)
    P[:, -1] = P[:, 0]
    g = malha(P, np.stack(np.broadcast_arrays(t[None] * .18, v[:, None] * .47), -1), ang=60, vira=True)
    p.add('tecido', '#c99d63', g, varia=0)
    p.add('madeira', CLARA, torno([(0, 0), (.160, 0), (.168, .008), (.166, .018), (0, .018)], 30)); p.add('tecido', '#a87c48', toro(.198, .0105, 36, 8), 0, .488, 0)
    p.add('fosco', '#7a5a34', torno([(.188, .47), (.170, .05)], 24))
    for s in (-1, 1):
        p.add('tecido', '#a87c48', tubo([(s * .200, .44, -.055), (s * .222, .485, -.045), (s * .228, .515, 0), (s * .222, .485, .045), (s * .200, .44, .055)], .0085, 7, 4))
    for i, (x, z, y, c, w, giro) in enumerate(((-.05, .03, .415, '#e8dcc6', .25, .3), (.06, -.04, .425, '#5d8487', .23, 1.2), (.0, .05, .465, '#c9707c', .20, 2.2))):
        p.add('tecido', c, almofada(w, .11, w * .9, 11, .05, .020), x, y, z, ry=giro)
    out['cesto_roupa'] = p, dict(forma='cilindro', raio=.205, alto=.50, posicao=[6.17, 2.905, 2.75])
    for k, (p, _) in out.items():
        p.nome = k
    return out
