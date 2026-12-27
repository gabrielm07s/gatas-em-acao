"""Fase 5: os 9 objetos derrubáveis de levels.json e as peças que se mexem (lustre de talheres e portão de grade). Origem no meio da base."""
from moveis_cov import *  # noqa: F403


def lata_solta(k, r=.075, h=.17):
    p = Peca('')
    lata_conserva(p, 0, 0, 0, r, h, k, n=20)
    p.add('ferro_velho', '#8d8b86', torno([(r * .80, h - .006), (r * .82, h - .003), (r * .78, h - .003)], 20, ang=30), varia=0)
    return p, dict(forma='cilindro', raio=r, alto=h)


def prato_lascado(cor, borda, seed):
    """Prato fundo com a aba lascada em dois pontos."""
    p = Peca('')
    r, h = .15, .034
    s = np.random.default_rng(seed)
    a0 = s.uniform(0, TAU)

    def lasca(g):
        v = g[0].copy()
        a, d = np.arctan2(v[:, 2], v[:, 0]), np.hypot(v[:, 0], v[:, 2])
        for q, l, f in ((a0, .34, .80), (a0 + 2.3, .17, .88)):
            m = (np.abs((a - q + PI) % TAU - PI) < l) & (d > r * f)
            k = r * (f + .035 * np.sin(a * 41 + seed)) / np.maximum(d, 1e-6)
            v[m, 0] *= k[m]; v[m, 2] *= k[m]
        return geo(v, g[1], g[2], ang=35)
    p.add('laca', cor, lasca(torno([(0, 0), (.062, 0), (.066, .005), (.100, .012), (r, h - .004), (r, h), (.146, h), (.098, .018), (.062, .010), (0, .009)], 34, ang=35)), varia=0)
    p.add('laca', borda, lasca(torno([(.133, .0305), (.138, .0338), (.1415, .0348), (.1455, h + .0012), (.1512, h + .0002)], 34, ang=60)), varia=0)
    return p, dict(forma='cilindro', raio=r, alto=h)


def vidro_perfume():
    p = Peca('')
    p.add('perfume', '#ffffff', casca([anel(.076, .052, 0, .012, 3), anel(.098, .066, .012, .018, 3), anel(.104, .070, .080, .020, 3), anel(.070, .048, .118, .016, 3), anel(.036, .036, .126, .017, 3)], ang=30), varia=0)
    p.add('laca', '#d9708f', casca([anel(.072, .044, .006, .012, 3), anel(.090, .058, .014, .015, 3), anel(.094, .060, .070, .015, 3)], ang=30), varia=0)
    p.add('metal', OURO, torno([(0, .122), (.021, .122), (.023, .128), (.021, .142), (.012, .146), (.012, .158), (.024, .164), (.028, .182), (.020, .200), (0, .206)], 14, ang=45), varia=0)
    p.add('tecido', VINHO, tubo([(.012, .152, 0), (.045, .158, .004), (.072, .140, .010), (.086, .108, .014)], .0055, 6, 3), varia=0)
    p.add('tecido', VINHO, esfera(.024, 12, 8, 1.1), .092, .088, .016, varia=0)
    p.add('laca', LOUCA, casca([anel(.050, .002, .034, .0008, 2), anel(.050, .002, .066, .0008, 2)]), 0, 0, .0352, varia=0)
    return p, dict(forma='caixa', tam=[.11, .20, .075], alto=.20)


def patinho_borracha():
    p = Peca('')
    am = '#f2c21f'
    corpo = esfera(1, 20, 13)
    v = corpo[0].copy()
    v[:, 2] += .0
    rabo = np.clip(-v[:, 2] - .35, 0, 1)
    v[:, 1] += rabo ** 1.5 * 1.35
    v[:, 1] = np.maximum(v[:, 1], -.82)  # assenta no chão
    p.add('laca', am, geo(v * (.066, .055, .092), corpo[1], corpo[2], ang=70), 0, .0451, 0, varia=0)
    p.add('laca', am, esfera(.050, 18, 12, .98), 0, .124, .048, varia=0)
    p.add('laca', '#e8782a', geo(*[(lambda q: q)(x) for x in (esfera(1, 12, 6)[0] * (.026, .008, .024), *esfera(1, 12, 6)[1:3])], ang=70), 0, .114, .099, varia=0)
    p.add('laca', '#e8782a', geo(esfera(1, 12, 6)[0] * (.021, .006, .017), *esfera(1, 12, 6)[1:3], ang=70), 0, .105, .095, varia=0)
    for s in (-1, 1):
        p.add('laca', am, geo(esfera(1, 12, 8)[0] * (.016, .032, .050), *esfera(1, 12, 8)[1:3], ang=70), s * .062, .056, -.010, rx=.35, varia=.02)
        p.add('laca', '#17130f', esfera(.0085, 9, 6), s * .026, .138, .087, varia=0)
        p.add('laca', '#ffffff', esfera(.0028, 6, 4), s * .0275, .142, .0945, varia=0)
    return p, dict(forma='caixa', tam=[.13, .17, .19], alto=.17)


def caixote_solto():
    p = Peca('')
    caixote_sabao(p, 0, 0, 0, .60)
    return p, dict(forma='caixa', tam=[.62, .60, .62], alto=.60)


def constroi():
    return dict(lata_1=lata_solta(0), lata_2=lata_solta(3), lata_3=lata_solta(2), lata_4=lata_solta(1, .070, .15),
                prato_lascado_1=prato_lascado(LOUCA, '#4f7fa6', 3), prato_lascado_2=prato_lascado('#dfe6e2', '#b5505a', 8),
                vidro_perfume=vidro_perfume(), patinho_borracha=patinho_borracha(), caixote_solto=caixote_solto())


def lustre():
    """Lustre de talheres. Origem no centro do tampo: y = 0 é onde as patas pisam. As correntes ficam no teto."""
    p, luz = Peca('lustre_de_talheres'), Peca('brilho_do_lustre')
    R = .80
    # bandeja de prata que serve de tampo, com a borda em cordão
    p.add('metal', PRATA, torno([(0, 0), (.60, 0), (.62, -.003), (.74, -.001), (R - .02, 0), (R, -.004), (R + .008, -.020), (R - .01, -.040), (.60, -.055), (.30, -.075), (0, -.080)], 48, ang=35), varia=0)
    p.add('metal', OURO, torno([(R - .012, -.012), (R + .012, -.006), (R + .024, -.022), (R + .012, -.040), (R - .012, -.034)], 48, ang=60), varia=0)
    p.add('metal', OURO, torno([(.52, .0004), (.53, .0018), (.545, .0018), (.555, .0004)], 40, ang=60), varia=0)
    # aro de baixo, preso por hastes
    p.add('ferro_velho', '#8f8a7f', toro(.52, .016, 36, 7), 0, -.36, 0)
    for i in range(6):
        a = TAU * i / 6 + .2
        p.add('ferro_velho', '#8f8a7f', tubo([(.56 * math.cos(a), -.05, .56 * math.sin(a)), (.52 * math.cos(a), -.36, .52 * math.sin(a))], .008, 5, 1))
    for n, r, y, c, desl in ((22, .755, -.040, .30, 0), (16, .52, -.365, .26, .1), (6, .20, -.075, .34, .3)):
        for i in range(n):
            a = TAU * i / n + desl
            f = (colher, faca, garfo, faca)[i % 4] if n > 6 else concha
            with p.em(r * math.cos(a), y, r * math.sin(a), ry=PI / 2 - a):
                p.add('metal', (PRATA, OURO, PRATA)[i % 3], f(c * rr(.92, 1.08)), 0, 0, 0, rx=PI + rr(-.05, .05), rz=rr(-.04, .04), ry=rr(-.35, .35), varia=.04)
    # xícaras com lâmpada na borda
    for i in range(8):
        a = TAU * (i + .5) / 8
        x, z = (R + .085) * math.cos(a), (R + .085) * math.sin(a)
        p.add('metal', OURO, tubo([((R - .01) * math.cos(a), -.030, (R - .01) * math.sin(a)), ((R + .05) * math.cos(a), -.062, (R + .05) * math.sin(a)), (x, -.040, z)], .008, 6, 3))
        p.add('laca', (LOUCA, '#d98f8a', '#8fb0c0')[i % 3], torno([(0, -.040), (.022, -.040), (.044, -.005), (.048, .020), (.043, .018), (.018, -.028), (0, -.028)], 12, ang=60), x, 0, z)
        luz.add('luz', '#ffd79a', torno([(0, -.020), (.016, -.012), (.024, .012), (.018, .036), (.005, .062), (0, .064)], 9, ang=80), x, 0, z, varia=0)
    return p, luz


def portao():
    """Grade que cai atrás das gatas. Origem no pé, no meio do vão; corre em Y pelas guias."""
    p = Peca('portao_de_grade')
    l, h = PORTAO['l'], PORTAO['h']
    f, g = '#77736d', '#8d877f'
    n = 13
    for i in range(n):
        z = -l / 2 + .03 + i * (l - .06) / (n - 1)
        borda = i in (0, n - 1)
        p.cx('ferro_velho', f, 0, .11, z, .040 if borda else .030, h - .11, .046 if borda else .030, r=0)
        p.add('ferro_velho', g, casca([anel(.032, .032, .12, .002, 2), anel(.044, .044, .085, .002, 2), anel(.003, .003, 0, .001, 2)], ang=30), 0, 0, z)
    for y in (.20, .92, 1.64, h - .06):
        p.cx('ferro_velho', g, 0, y, 0, .052, .058, l, r=.004)
        for i in range(1, n - 1, 2):
            for s in (-1, 1):
                p.add('ferro_velho', f, esfera(.013, 6, 4), s * .026, y + .029, -l / 2 + .03 + i * (l - .06) / (n - 1))
    adesivo(p, INTERDITADO, .034, 1.32, 0, .92, .305, ry=PI / 2)
    adesivo(p, INTERDITADO, -.034, 1.32, 0, .92, .305, ry=-PI / 2)
    return p, [[-.045, 0, -l / 2, .045, h, l / 2]]
