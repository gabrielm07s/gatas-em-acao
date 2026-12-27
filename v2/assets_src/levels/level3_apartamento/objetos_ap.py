"""Fase 3: os 14 objetos derrubáveis de levels.json, o robô aspirador e a base dele. Origem no meio da base."""
from kit import *  # noqa: F403

INOX, PRETO, BRANCO = '#c9ccd0', '#1d1e21', '#f4f2ee'


def caneca(cor, dentro='#4a2d1c', r=.042, h=.088, mat='laca'):
    p = Peca('')
    p.add(mat, cor, torno([(0, .004), (r * .72, .004), (r * .74, 0), (r * .92, .004), (r, .016), (r, h - .004), (r - .001, h), (r - .004, h), (r - .005, h - .004), (r - .006, .014), (0, .010)], 26, ang=50), varia=0)
    p.add(mat, cor, tubo([(r - .002, h * .80, 0), (r + .018, h * .80, 0), (r + .026, h * .58, 0), (r + .018, h * .30, 0), (r - .002, h * .28, 0)], .0052, 8, 4), varia=0)
    p.add('fosco', dentro, cil(r - .0055, r - .0053, .001, 20, 0), 0, h - .022, 0, varia=0)
    return p, dict(forma='cilindro', raio=r, alto=h)


def vaso_pampas():
    p = Peca('')
    p.add('laca', '#efebe3', torno([(0, 0), (.040, 0), (.046, .006), (.068, .060), (.060, .115), (.028, .160), (.024, .192), (.031, .200), (.024, .200), (.019, .175), (0, .16)], 18, liso=2, ang=70), varia=0)
    sorte = np.random.default_rng(5)
    for i in range(5):  # capim seco
        a, abre = i * 1.3, sorte.uniform(.02, .06)
        topo = (math.cos(a) * abre, .27 + sorte.uniform(0, .05), math.sin(a) * abre)
        p.add('fosco', '#c9ae82', tubo([(0, .17, 0), (topo[0] * .5, .23, topo[2] * .5), topo], .0022, 5, 4), varia=.1)
        p.add('tecido', '#e2cfa8', esfera(.012, 6, 4, 2.2), *topo, varia=.12)
    return p, dict(forma='cilindro', raio=.068, alto=.32)


def livro_capa(cor, w, h, d, giro):
    p = Peca('')
    p.cx('fosco', '#f1e6c8', .003, .003, 0, w - .012, h - .006, d - .014, r=.001, varia=0)
    for y in (0, h - .003):
        p.cx('tecido', cor, 0, y, 0, w, .003, d, r=.0012, varia=0)
    p.cx('tecido', cor, -w / 2 + .0025, 0, 0, .005, h, d, r=.0024, s=2, varia=0)
    p.cx('metal', '#c9a35c', .004, h, -d * .2, w * .5, .0008, d * .18, r=0, varia=0)
    return p, dict(forma='caixa', tam=[w, h, d], alto=h, giro=giro)


def almofada_cinza():
    p = Peca('')
    p.add('tecido', '#b9bbc0', almofada(.34, .13, .29, 13, .10, .007, vivo=.004), varia=0)
    return p, dict(forma='caixa', tam=[.32, .11, .27], alto=.13)


def taca():
    p = Peca('')
    p.add('vidro_copo', '#eef6f8', torno([(0, .002), (.034, 0), (.035, .004), (.006, .008), (.0045, .085), (.012, .095), (.033, .125), (.036, .160), (.031, .185), (.029, .185), (.033, .160), (.030, .128), (.010, .100), (0, .098)], 26, ang=50), varia=0)
    p.add('vidro_copo', '#8c2f46', torno([(0, .1005), (.009, .102), (.029, .130), (0, .130)], 22), varia=0)
    return p, dict(forma='cilindro', raio=.036, alto=.185)


def garrafa_termica():
    p = Peca('')
    p.add('metal', INOX, torno([(0, 0), (.042, 0), (.046, .006), (.046, .170), (.038, .192), (.028, .200), (0, .200)], 28, ang=40), varia=0)
    p.add('laca', PRETO, torno([(0, .200), (.031, .200), (.031, .230), (.024, .238), (0, .240)], 24, ang=50), varia=0)
    p.add('laca', PRETO, torno([(.0465, .040), (.0468, .042), (.0468, .085), (.0465, .087)], 28), varia=0)
    return p, dict(forma='cilindro', raio=.047, alto=.24)


def xicara_espresso():
    p = Peca('')
    p.add('laca', '#2f4a4f', torno([(0, 0), (.030, 0), (.052, .008), (.053, .011), (.028, .006), (0, .006)], 26, ang=50), varia=0)
    p.add('laca', '#2f4a4f', torno([(0, .007), (.018, .006), (.022, .012), (.029, .052), (.030, .056), (.027, .056), (.026, .052), (.019, .016), (0, .014)], 24, ang=50), varia=0)
    p.add('laca', '#2f4a4f', tubo([(.027, .046, 0), (.042, .045, 0), (.045, .032, 0), (.038, .022, 0), (.023, .022, 0)], .0038, 8, 4), varia=0)
    p.add('fosco', '#5a3420', cil(.0255, .0257, .001, 18, 0), 0, .040, 0, varia=0)
    return p, dict(forma='cilindro', raio=.053, alto=.056)


def frasco_amaciante():
    p = Peca('')
    p.add('laca', '#4d8fd0', torno([(0, 0), (.050, 0), (.056, .012), (.052, .10), (.056, .155), (.040, .195), (.022, .208), (.022, .222), (0, .222)], 26, liso=2, ang=60), varia=0)
    p.add('laca', BRANCO, torno([(0, .222), (.027, .222), (.027, .258), (.022, .262), (0, .262)], 22, ang=50), varia=0)
    p.add('fosco', '#f6f2e6', torno([(.0535, .045), (.0533, .046), (.0533, .100), (.0535, .101)], 30), varia=0)
    return p, dict(forma='cilindro', raio=.056, alto=.262)


def lata_tinta():
    p = Peca('')
    p.add('metal', INOX, torno([(0, 0), (.078, 0), (.082, .004), (.078, .008), (.078, .150), (.082, .154), (.080, .160), (.072, .158), (.072, .152), (0, .152)], 30, ang=40), varia=0)
    p.add('laca', '#e88fa0', torno([(.0787, .030), (.0790, .032), (.0790, .118), (.0787, .120)], 30), varia=0)
    p.add('laca', '#e88fa0', tubo([(.070, .157, .02), (.082, .150, .025), (.083, .11, .028)], [.008, .007, .004], 6, 3), varia=0)  # tinta escorrida
    p.add('metal', '#8b8f94', tubo([(-.080, .135, 0), (-.060, .200, 0), (0, .218, 0), (.060, .200, 0), (.080, .135, 0)], .003, 6, 5), varia=0)
    return p, dict(forma='cilindro', raio=.084, alto=.16)


def luminaria_mesa():
    p = Peca('')
    p.add('metal', '#e0a13f', torno([(0, 0), (.075, 0), (.078, .006), (.070, .018), (0, .022)], 28), varia=0)
    p.add('metal', PRETO, tubo([(0, .018, 0), (-.035, .175, 0), (.055, .285, 0)], .006, 8, 1), varia=0)
    p.add('metal', INOX, esfera(.011, 10, 8), -.035, .175, 0, varia=0)
    cupula = torno([(.052, 0), (.050, .008), (.030, .045), (.012, .060), (0, .062), (0, .055), (.010, .053), (.026, .040), (.046, .006)], 24, ang=50)
    p.add('metal', '#e0a13f', cupula, .070, .248, 0, rz=.55, varia=0)
    p.add('luz', '#ffe3b8', esfera(.016, 10, 8), .066, .268, 0, varia=0)
    return p, dict(forma='cilindro', raio=.08, alto=.31)


def caixa_som():
    p = Peca('')
    p.add('tecido', '#4a4d55', torno([(.080, .014), (.083, .030), (.083, .195), (.080, .212)], 32, ang=50), varia=0)
    p.add('laca', PRETO, torno([(0, 0), (.074, 0), (.082, .008), (.080, .016), (0, .016)], 32, ang=50), varia=0)
    p.add('laca', PRETO, torno([(0, .210), (.081, .210), (.080, .222), (.070, .230), (0, .230)], 32, ang=50), varia=0)
    p.add('neon_ciano', '#6fe8ff', toro(.052, .003, 32, 5), 0, .231, 0, varia=0)
    for x, z in ((0, 0), (.025, 0), (-.025, 0)):
        p.add('metal', INOX, cil(.007, .007, .003, 12), x, .229, z, varia=0)
    return p, dict(forma='cilindro', raio=.084, alto=.232)


def puff():
    p = Peca('')
    p.add('tecido', '#d8a24a', torno([(0, .02), (.17, .02), (.215, .06), (.225, .19), (.215, .32), (.17, .36), (.06, .372), (0, .365)], 24, liso=2, ang=80), varia=0)
    for y in (.065, .315):
        p.add('tecido', '#c58f38', toro(.2165, .006, 24, 4), 0, y, 0, varia=0)
    p.add('tecido', '#c58f38', esfera(.02, 10, 7, .5), 0, .368, 0, varia=0)
    for i in range(4):
        a = i * PI / 2 + PI / 4
        p.add('madeira', '#7a5238', cil(.016, .022, .022, 10), .13 * math.cos(a), 0, .13 * math.sin(a))
    return p, dict(forma='cilindro', raio=.225, alto=.375)


def constroi():
    out = dict(caneca_design=caneca('#26272c', r=.043, h=.092), vaso_minimalista=vaso_pampas(), livro_decoracao=livro_capa('#3f6b73', .15, .032, .20, .2),
               almofada_cinza=almofada_cinza(), taca=taca(), garrafa_termica=garrafa_termica(), xicara_espresso=xicara_espresso(),
               frasco_amaciante=frasco_amaciante(), lata_tinta=lata_tinta(), luminaria_mesa=luminaria_mesa(),
               caneca_cafe_frio=caneca('#e88fa0', '#6b4a32'), livro_pesado=livro_capa('#8c3a2a', .16, .060, .20, -.1), caixa_som=caixa_som(), puff=puff())
    p, forma = out['caneca_design']
    p.add('laca', '#e88fa0', torno([(.0434, .040), (.0436, .041), (.0436, .056), (.0434, .057)], 26), varia=0)
    for k, (p, _) in out.items():
        p.nome = k
    return out


def robo():
    """Disco de 40 cm com tampa plana (dá para montar), torre do laser, para-choque, sensores e duas escovinhas soltas."""
    p = Peca('robo_corpo')
    p.add('laca', '#e9eaec', torno([(0, .016), (.180, .016), (.196, .024), (.200, .040), (.200, .080), (.192, .096), (.176, .102), (0, .102)], 48, ang=35), varia=0)
    p.add('laca', '#24262b', torno([(0, .102), (.150, .102), (.150, .108), (.144, .110), (0, .110)], 48, ang=35), varia=0)
    p.add('neon_ciano', '#6fe8ff', toro(.163, .0032, 56, 5), 0, .103, 0, varia=0)
    a = np.linspace(.12, PI - .12, 14)  # para-choque na frente (+Z)
    p.add('fosco', '#3a3c41', tubo(np.stack([.200 * np.cos(a), 0 * a + .058, .200 * np.sin(a)], -1), .013, 8, 2), varia=0)
    p.add('laca', '#24262b', torno([(0, .110), (.048, .110), (.048, .124), (.040, .132), (0, .134)], 28, ang=40), 0, 0, -.045, varia=0)  # torre do laser
    p.add('tela', '#101820', torno([(.0485, .114), (.0485, .121)], 28), 0, 0, -.045, varia=0)
    for x in (-.035, .035):
        p.add('tela', '#0b1014', cil(.012, .011, .008, 16), x, .058, .208, rx=PI / 2, varia=0)
    for x, c in ((-.03, '#6fe8ff'), (0, '#c9ccd0'), (.03, '#c9ccd0')):  # botões
        p.add('neon_ciano' if x < 0 else 'metal', c, cil(.010, .009, .004, 14), x, .110, .070, varia=0)
    for x in (-.155, .155):  # rodas
        p.add('fosco', '#18191c', cil(.034, .034, .026, 20), x - .013, .034, -.02, rz=-PI / 2, varia=0)
    escovas = {}
    for nome, lado in (('escovinha_esq', -1), ('escovinha_dir', 1)):
        e = Peca(nome)
        e.add('metal', '#3a3c41', cil(.016, .012, .010, 14), 0, .006, 0, varia=0)
        for i in range(3):
            a = i * TAU / 3 + (0 if lado < 0 else .5)
            for d in (-.16, 0, .16):
                e.add('fosco', '#e88fa0', tubo([(0, .010, 0), (math.cos(a + d) * .045, .008, math.sin(a + d) * .045), (math.cos(a + d * 1.6) * .082, .003, math.sin(a + d * 1.6) * .082)], [.0028, .0015], 4, 3), varia=.08)
        escovas[nome] = e, (lado * .125, 0, .140)
    return p, escovas


def base_do_robo():
    """Estação de carga com torre autolimpante. Origem no meio, no chão; a frente é -Z (para o corredor)."""
    p = Peca('robo_base')
    p.add('laca', '#e9eaec', tampo(.72, .012, .27, .05, .005, 4), 0, 0, -.005, varia=0)
    for x in (-.11, -.07):
        p.cx('metal', '#c9a35c', x, .012, .06, .018, .004, .05, r=.001, varia=0)
    p.cx('laca', '#e9eaec', .17, .012, .02, .36, .45, .235, r=.035, s=3, varia=0)
    p.cx('laca', '#24262b', .17, .09, -.094, .30, .24, .016, r=.008, s=2, varia=0)
    p.cx('neon_ciano', '#6fe8ff', .17, .40, -.0995, .12, .010, .002, r=0, varia=0)
    p.add('tela', '#101820', torno([(0, .012), (.018, .008), (.024, 0)], 18, ang=60), .17, .21, -.104, rx=-PI / 2, varia=0)
    return p, [(-.36, 0, -.14, .36, .012, .13), (-.01, 0, -.10, .35, .46, .14)]
