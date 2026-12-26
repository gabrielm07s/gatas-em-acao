"""Fase 2: os 16 objetos derrubáveis de levels.json. Um GLB cada, com a origem no meio da base."""
from arquitetura import LATAO, MADEIRA, MEDIA, quad
from comodos import BARRO, COBRE, ESMALTE, LOUCA, saco_amarrado
from kit import *  # noqa: F403
from objetos import novelo  # o mesmo novelo da Fase 1


def xicara(cor, flor):
    p = Peca('')
    p.add('laca', LOUCA, torno([(0, 0), (.030, 0), (.055, .009), (.056, .012), (.030, .006), (0, .006)], 26, ang=50), varia=0)
    p.add('laca', LOUCA, torno([(0, .007), (.020, .006), (.022, .010), (.030, .016), (.040, .062), (.0410, .066), (.0385, .066), (.0365, .060), (.027, .018), (0, .014)], 26, ang=50), varia=0)
    p.add('laca', LOUCA, tubo([(.036, .054, 0), (.052, .053, 0), (.059, .040, 0), (.050, .026, 0), (.031, .024, 0)], .0044, 8, 4), varia=0)
    p.add('laca', flor, toro(.0408, .0016, 20, 4), 0, .063, 0, varia=0)
    for i in range(3):  # flores pintadas em volta
        a = i * TAU / 3 + .4
        for k in range(4):
            b = k * TAU / 4
            p.add('laca', flor, esfera(.0046, 6, 4, .5), math.cos(a) * .0357 - math.sin(a) * math.cos(b) * .0062, .040 + math.sin(b) * .0062, math.sin(a) * .0357 + math.cos(a) * math.cos(b) * .0062, ry=-a, rz=PI / 2, varia=0)
        p.add('laca', '#e2b23f', esfera(.0032, 5, 4), math.cos(a) * .0370, .040, math.sin(a) * .0370, varia=0)
    p.add('fosco', '#5a3420', cil(.0362, .0366, .001, 20, 0), 0, .052, 0, varia=0)
    return p, dict(forma='cilindro', raio=.056, alto=.066)


def bule():
    p = Peca('')
    azul = '#2f5590'
    p.add('laca', ESMALTE, torno([(0, 0), (.058, 0), (.062, .006), (.072, .030), (.076, .075), (.066, .120), (.046, .142), (.042, .150), (0, .150)], 22, liso=2, ang=60), varia=0)
    for y, r in ((.004, .063), (.148, .045)):
        p.add('laca', azul, toro(r, .0038, 22, 5), 0, y, 0, varia=0)
    p.add('laca', ESMALTE, torno([(0, .150), (.042, .150), (.030, .168), (0, .172)], 24, ang=60), varia=0)
    p.add('laca', azul, esfera(.011, 12, 8), 0, .181, 0, varia=0)
    p.add('laca', ESMALTE, tubo([(.062, .045, 0), (.105, .075, 0), (.118, .120, 0), (.140, .145, 0)], [.016, .012, .009, .007], 10, 5), varia=0)
    p.add('laca', azul, tubo([(-.062, .120, 0), (-.105, .125, 0), (-.118, .090, 0), (-.100, .045, 0), (-.070, .040, 0)], .0085, 9, 5), varia=0)
    for k in range(5):  # lascas do esmalte
        a, y = k * 2.4, .02 + (k * .037) % .11
        r = .0745 if .04 < y < .1 else .069
        p.add('fosco', '#2a2a2c', esfera(.0030 + (k % 3) * .0012, 6, 4, .35), math.cos(a) * r, y, math.sin(a) * r, ry=-a, rz=PI / 2, varia=0)
    return p, dict(forma='cilindro', raio=.085, alto=.19)


def panela_ferro():
    p = Peca('')
    preto = '#3a3735'
    p.add('metal', preto, torno([(0, 0), (.070, 0), (.095, .020), (.100, .060), (.094, .092), (.100, .096), (.098, .100), (0, .100)], 28, ang=45), varia=0)
    p.add('metal', preto, torno([(.101, .098), (.096, .108), (.060, .124), (0, .130)], 28, ang=60), varia=0)
    p.add('madeira', MEDIA, torno([(0, .126), (.012, .128), (.018, .142), (.012, .152), (0, .153)], 14, ang=60), varia=0)
    for s in (-1, 1):
        p.add('metal', preto, tubo([(s * .095, .082, -.028), (s * .122, .086, 0), (s * .095, .082, .028)], .0075, 8, 4), varia=0)
    return p, dict(forma='cilindro', raio=.11, alto=.15)


def tacho():
    p = Peca('')
    p.add('metal', COBRE, torno([(0, 0), (.085, 0), (.112, .020), (.128, .075), (.136, .082), (.134, .088), (.124, .082), (.106, .024), (.082, .010), (0, .008)], 34, ang=50), varia=.02)
    for k in range(10):  # marcas de martelo
        a, y = k * 2.4, .025 + (k % 4) * .012
        r = .1135 + (y - .020) * .29
        p.add('metal', '#d98a5c', esfera(.011, 6, 4, .25), math.cos(a) * r, y, math.sin(a) * r, ry=-a, rz=PI / 2 - .3, varia=.1)
    for s in (-1, 1):
        p.add('metal', LATAO, tubo([(s * .128, .070, -.030), (s * .158, .088, -.018), (s * .160, .090, .018), (s * .128, .070, .030)], .0075, 8, 4), varia=0)
    return p, dict(forma='cilindro', raio=.136, alto=.092)


def pote_doce():
    p = Peca('')
    p.add('laca', '#a8693c', torno([(0, 0), (.052, 0), (.074, .020), (.082, .070), (.072, .118), (.054, .136), (.056, .146), (0, .146)], 22, liso=2, ang=60), varia=.04)
    p.add('laca', '#e9dcc2', torno([(.0822, .055), (.0830, .058), (.0830, .085), (.0812, .088)], 28), varia=0)
    p.add('fosco', '#7a3f2a', quad((-.030, .060, .0838), (.060, 0, 0), (0, .022, 0)), varia=0)
    p.add('tecido', '#d8685a', torno([(.084, .128), (.070, .148), (.056, .164), (.020, .175), (0, .176)], 28, ang=60), varia=.04)
    p.add('tecido', '#efe6d0', toro(.060, .0045, 26, 6), 0, .150, 0, varia=0)
    for s in (-1, 1):
        p.add('tecido', '#efe6d0', tubo([(.060, .150, .004 * s), (.085, .134, .018 * s), (.092, .112, .028 * s)], .0032, 5, 3), varia=0)
    return p, dict(forma='cilindro', raio=.084, alto=.176)


def lata_biscoito():
    p = Peca('')
    p.add('metal', '#c9cccb', torno([(0, 0), (.080, 0), (.083, .005), (.081, .010), (.081, .130), (.084, .132), (.084, .156), (.080, .160), (0, .160)], 30, ang=35), varia=0)
    p.add('laca', '#41699f', torno([(.0818, .012), (.0820, .014), (.0820, .126), (.0818, .128)], 30), varia=0)
    p.add('laca', '#41699f', cil(.072, .072, .003, 28, 0), 0, .1595, 0, varia=0)
    p.add('laca', '#e9dcc2', torno([(.0826, .040), (.0828, .042), (.0828, .098), (.0826, .100)], 30), varia=0)
    for i in range(8):  # florzinhas do rótulo
        a = i * TAU / 8
        p.add('laca', '#c9503f', esfera(.012, 8, 5, .25), math.cos(a) * .0828, .070, math.sin(a) * .0828, ry=-a, rz=PI / 2, varia=0)
        p.add('laca', '#e2b23f', esfera(.005, 6, 4, .5), math.cos(a) * .0848, .070, math.sin(a) * .0848, ry=-a, rz=PI / 2, varia=0)
    return p, dict(forma='cilindro', raio=.084, alto=.163)


def conserva(cor, pano_):
    p = Peca('')
    sorte = np.random.default_rng(int(cor[1:3], 16))
    p.add('vidro_copo', '#e8f2ee', torno([(0, 0), (.054, 0), (.058, .006), (.058, .118), (.044, .134), (.044, .146)], 24, ang=50), varia=0)
    for i in range(18):  # legumes em conserva
        a, r = sorte.uniform(0, TAU), sorte.uniform(0, .038)
        y = .018 + (i % 5) * .021
        if i % 3:
            p.add('fosco', cor, esfera(.0165, 6, 4, 1.2), math.cos(a) * r, y, math.sin(a) * r, rx=sorte.uniform(-1, 1), rz=sorte.uniform(-1, 1), varia=.2)
        else:
            p.add('fosco', '#e2d3a5', esfera(.014, 6, 4), math.cos(a) * r, y, math.sin(a) * r, varia=.1)
    p.add('tecido', pano_, torno([(.058, .136), (.048, .150), (.030, .160), (0, .162)], 24, ang=60), varia=.04)
    p.add('madeira', MADEIRA, toro(.047, .0035, 22, 5), 0, .145, 0)
    return p, dict(forma='cilindro', raio=.058, alto=.162)


def lata_milho():
    p = Peca('')
    p.add('metal', '#d2d5d4', torno([(0, 0), (.042, 0), (.044, .004), (.0415, .008), (.0415, .102), (.044, .106), (.042, .110), (0, .107)], 26, ang=35), varia=0)
    p.add('fosco', '#e8b93f', torno([(.0420, .012), (.0422, .014), (.0422, .096), (.0420, .098)], 26), varia=0)
    p.add('fosco', '#4d7447', torno([(.0424, .070), (.0424, .088)], 26), varia=0)
    p.add('fosco', '#c9813c', esfera(.018, 8, 6, 1.6), 0, .045, .0425, s=(.8, 1, .15), varia=0)
    return p, dict(forma='cilindro', raio=.044, alto=.11)


def samambaia():
    p = Peca('')
    p.add('fosco', BARRO, torno([(0, 0), (.055, 0), (.062, .008), (.082, .090), (.092, .096), (.092, .112), (.078, .112), (.076, .098), (0, .096)], 26, ang=35), varia=0)
    p.add('fosco', '#3b2a1e', torno([(0, .104), (.076, .098)], 16), varia=0)
    sorte = np.random.default_rng(22)
    for i in range(22):
        a = i * 2.39996
        comp = sorte.uniform(.17, .30)
        p.add('folha', '#7fae5c', folha_planta(comp, comp * .24, 1.5 + sorte.uniform(0, .8), 7, .25), math.sin(a) * .02, .11, math.cos(a) * .02, ry=a, varia=.25)
    return p, dict(forma='cilindro', raio=.092, alto=.112)


def regador():
    p = Peca('')
    cor = '#6fa0a0'
    p.add('laca', cor, torno([(0, 0), (.070, 0), (.074, .006), (.072, .135), (.066, .142), (.062, .140), (.060, .012), (0, .010)], 28, ang=40), varia=0)
    for y in (.020, .120):
        p.add('metal', '#c9cccb', toro(.0735, .0035, 30, 6), 0, y, 0, varia=0)
    p.add('laca', cor, tubo([(.066, .035, 0), (.110, .085, 0), (.150, .150, 0)], [.015, .011, .009], 10, 4), varia=0)
    p.add('metal', '#c9cccb', torno([(0, -.012), (.009, -.012), (.024, .008), (.024, .014), (0, .016)], 18), .155, .158, 0, rz=-.65, varia=0)
    p.add('laca', cor, tubo([(-.060, .135, 0), (-.050, .195, 0), (.005, .210, 0), (.055, .165, 0), (.062, .135, 0)], .0075, 9, 5), varia=0)
    p.add('laca', cor, tubo([(-.070, .110, 0), (-.104, .100, 0), (-.104, .050, 0), (-.070, .035, 0)], .007, 8, 4), varia=0)
    return p, dict(forma='cilindro', raio=.095, alto=.215)


def vaso_barro():
    p = Peca('')
    p.add('fosco', BARRO, torno([(0, 0), (.052, 0), (.058, .006), (.076, .090), (.086, .094), (.086, .116), (.072, .116), (.070, .100), (0, .098)], 26, ang=35), varia=.03)
    p.add('fosco', '#3b2a1e', torno([(0, .108), (.070, .102)], 16), varia=0)
    sorte = np.random.default_rng(23)
    for i in range(10):  # gerânio
        a = i * 2.39996
        comp = sorte.uniform(.07, .12)
        x, z = math.sin(a) * .04, math.cos(a) * .04
        p.add('folha', '#8fbd72', folha_planta(comp, comp * .85, 1.0, 5, .3), x * .4, .11, z * .4, ry=a, varia=.25)
    for k in range(5):
        a = k * 1.9
        x, z = math.cos(a) * .045, math.sin(a) * .045
        topo = .19 + sorte.uniform(-.02, .035)
        p.add('madeira', '#7fa35c', tubo([(0, .10, 0), (x * .6, topo * .75, z * .6), (x, topo, z)], .0026, 5, 3))
        for j in range(5):
            d = sorte.normal(0, .012, 3)
            p.add('laca', '#d9443a', esfera(.012, 6, 4, .7), x + d[0], topo + d[1] * .6, z + d[2], varia=.2)
    return p, dict(forma='cilindro', raio=.086, alto=.116)


def saco_solto():
    p = Peca('')
    saco_amarrado(p, 0, 0, 0, .17, .40)
    p.add('fosco', '#8f4a3c', quad((-.07, .12, .1505), (.14, 0, 0), (0, .075, 0)), varia=0)
    return p, dict(forma='cilindro', raio=.17, alto=.40)


def banquinho():
    p = Peca('')
    p.add('madeira', MADEIRA, tampo(.36, .034, .30, .05, .012, 6), 0, .366, 0)
    for i in (-1, 1):
        for j in (-1, 1):
            p.add('madeira', MEDIA, tubo([(i * .150, 0, j * .120), (i * .118, .368, j * .095)], [.017, .022], 9, 1))
        p.add('madeira', MEDIA, tubo([(i * .137, .13, -.108), (i * .137, .13, .108)], .011, 7, 1))
    p.add('madeira', MEDIA, tubo([(-.137, .17, 0), (.137, .17, 0)], .011, 7, 1))
    p.add('trico', '#5f7f72', torno([(0, .414), (.10, .412), (.125, .402), (.128, .398)], 30, ang=60))
    return p, dict(forma='caixa', tam=[.36, .41, .30], alto=.41, giro=-.2)


def constroi():
    out = dict(xicara_flor_1=xicara(LOUCA, '#c9503f'), xicara_flor_2=xicara(LOUCA, '#41699f'), bule_esmaltado=bule(), panela_ferro=panela_ferro(),
               tacho_cobre=tacho(), pote_doce_leite=pote_doce(), lata_biscoito=lata_biscoito(), vidro_conserva_1=conserva('#7f9a4b', '#d8685a'),
               vidro_conserva_2=conserva('#c9503f', '#41699f'), lata_milho=lata_milho(), novelo_croche=novelo('#e2a94f'), vaso_samambaia=samambaia(),
               regador=regador(), vaso_barro=vaso_barro(), saco_arroz_solto=saco_solto(), banquinho_vo=banquinho())
    for k, (p, _) in out.items():
        p.nome = k
    return out
