"""Fase 4: peças que se repetem pelo casarão: caixote, baú, barril, garrafa, livro, lampião, teia, retrato torto..."""
from arq_cas import CARCOMIDA, CINZENTA, FERRUGEM, IMBUIA, JACARANDA
from arquitetura import FERRO, LATAO, quad, quadro
from kit import *  # noqa: F403

ESTANHO, CHUMBO, VERDE_GARRAFA, AMBAR = '#9aa0a2', '#5a5d60', '#35513a', '#6b4320'
LINHO = '#e4dfd2'
SEPIA = '#c9a574'


def ripa(p, cor, x, y, z, w, h, d, **k):
    """Tábua bruta sem chanfro: 12 triângulos."""
    p.cx('madeira_velha', cor, x, y, z, w, h, d, r=0, **{'varia': .16, **k})


def caixote_velho(p, x, y, z, w, h, d, giro=0, cor=CINZENTA, tampa=True):
    """Caixote de carga: tábuas com fresta por fora de um miolo escuro, sarrafos nas quinas e cravos."""
    with p.em(x, y, z, ry=giro):
        p.cx('fosco', '#1d1712', 0, .012, 0, w - .05, h - .03, d - .05, r=0, varia=0)
        n = max(round(h / .15), 2)
        for k in range(n):
            a, e = h / n, rr(-.003, .003)
            for s in (-1, 1):
                ripa(p, cor, e, k * a + .004, s * (d / 2 - .012), w - .004, a - .011, .020)
                ripa(p, cor, s * (w / 2 - .012), k * a + .004, e, .020, a - .011, d - .046)
        for sx in (-1, 1):
            for sz in (-1, 1):
                p.cx('madeira_velha', cor, sx * (w / 2 - .030), .0, sz * (d / 2 + .004), .058, h - .002, .018, r=.004, fio=1, varia=.12)
            p.cx('madeira_velha', cor, sx * (w / 2 + .004), h * .5 - .03, 0, .018, .060, d - .03, r=0, varia=.12)
        if tampa:
            m = max(round(d / .16), 2)
            for k in range(m):
                p.cx('madeira_velha', cor, rr(-.004, .004), h - .020, -d / 2 + d * (k + .5) / m, w + .014, .020, d / m - .008, r=0, varia=.14)


def caixa_papelao(p, x, y, z, w, h, d, giro=0, aberta=False, cor='#ffffff'):
    with p.em(x, y, z, ry=giro):
        p.cx('papelao', cor, 0, 0, 0, w, h, d, r=.007, s=1, div=2, amassa=.006, varia=.12)
        if aberta:
            for s in (-1, 1):
                p.cx('papelao', cor, s * (w / 2 + d * .16), h - .045, 0, d * .36, .005, d - .02, r=0, rz=-s * .85, varia=.1)
                p.cx('papelao', cor, 0, h + d * .02, s * (d / 2 + .055), w - .02, .005, d * .32, r=0, rx=s * 1.0, varia=.1)
            p.cx('fosco', '#3b2c1c', 0, h - .004, 0, w - .05, .006, d - .05, r=0, varia=0)
        else:
            p.cx('fosco', '#b59a6d', 0, h + .0005, 0, w + .002, .0015, .055, r=0, varia=.05)
            for s in (-1, 1):
                p.cx('fosco', '#b59a6d', s * (w / 2 + .0015), h - .09, 0, .0015, .09, .055, r=0, varia=.05)


def bau(p, x, y, z, w, h, d, giro=0, cor=IMBUIA, abaulado=False, couro=None):
    """Baú de viagem: corpo de tábuas, cintas e cantoneiras de ferro com cravos, fecho de latão e alças de couro. Topo exato em h."""
    mat = 'couro' if couro else 'madeira_velha'
    cor = couro or cor
    ht = h * .30
    with p.em(x, y, z, ry=giro):
        for sx in (-1, 1):
            for sz in (-1, 1):
                p.cx('madeira_velha', JACARANDA, sx * (w / 2 - .05), 0, sz * (d / 2 - .05), .07, .04, .07, r=0)
        p.cx(mat, cor, 0, .030, 0, w - .012, h - ht - .036, d - .012, r=.008, fio=0, varia=.03)
        if abaulado:
            t = np.linspace(0, PI, 9)
            perf = [(-math.cos(q) * d / 2, h - ht + (ht - .008) * math.sin(q) ** .7) for q in t]
            p.add(mat, cor, perfilado(perf, w, ang=40), varia=.03)
        else:
            p.cx(mat, cor, 0, h - ht, 0, w, ht, d, r=.022, s=2, fio=0, varia=.03)
        for sx in (-1, 0, 1):
            xx = sx * (w / 2 - .055)
            p.cx('metal', FERRUGEM, xx, .032, d / 2 - .004, .042, h - ht - .036, .006, r=0)
            p.cx('metal', FERRUGEM, xx, h - ht + .006, d / 2 + .001, .042, ht - .030, .006, r=0)
            if not abaulado:
                p.cx('metal', FERRUGEM, xx, h - .0035, 0, .042, .0035, d - .05, r=0)
            for k in range(4):
                p.add('metal', LATAO, esfera(.0075, 5, 3), xx, .06 + k * (h - .10) / 3.4, d / 2 + .002, s=(1, 1, .6))
        for sx in (-1, 1):
            for sz in (-1, 1):
                p.cx('metal', FERRUGEM, sx * (w / 2 - .018), .030, sz * (d / 2 - .018), .042, .07, .042, r=0)
                if not abaulado:
                    p.cx('metal', FERRUGEM, sx * (w / 2 - .016), h - .066, sz * (d / 2 - .016), .044, .064, .044, r=0)
            p.add('couro', '#6a4632', tubo([(sx * (w / 2 - .004), h * .42, -.075), (sx * (w / 2 + .030), h * .40, -.045), (sx * (w / 2 + .034), h * .39, .045), (sx * (w / 2 - .004), h * .42, .075)], .011, 5, 2))
        p.cx('metal', LATAO, 0, h - ht - .060, d / 2 - .001, .085, .115, .009, r=0)
        p.add('fosco', '#141210', cil(.008, .008, .003, 6, 0), 0, h - ht - .030, d / 2 + .008, rx=PI / 2)


def perfil_barril(r, c, n=9):
    t = np.linspace(-1, 1, n)
    return [(r * (.80 + .20 * math.cos(q * 1.35)), c / 2 * (q + 1)) for q in t]


def barril(p, x, y, z, r, c, eixo='y', giro=0, cor=IMBUIA, torneira=False):
    """Barril de aduelas: r é o raio da barriga e c o comprimento. eixo 'y' em pé, 'x' ou 'z' deitado com a base em y."""
    perf = perfil_barril(r, c)
    k = r / max(q[0] for q in perf)
    perf = [(a * k, b) for a, b in perf]
    g = torno([(perf[0][0] - .022, 0), *perf, (perf[-1][0] - .022, c)], 22, ang=13)  # quina viva entre as aduelas
    fundo = [cil(perf[0][0] - .020, perf[0][0] - .020, .008, 18, 0)]
    aros = []
    for q in (.045, .20, .80, .955):
        yy = c * q
        ra = float(np.interp(yy, [b for _, b in perf], [a for a, _ in perf]))
        aros.append(move(torno([(ra + .0015, -.016), (ra + .0055, -.015), (ra + .0055, .015), (ra + .0015, .016)], 22, ang=30), 0, yy))
    with p.em(x, y + (0 if eixo == 'y' else r), z, ry=giro):
        with p.em(**({} if eixo == 'y' else dict(rz=PI / 2, x=c / 2) if eixo == 'x' else dict(rx=PI / 2, z=-c / 2))):
            p.add('madeira_velha', cor, g, varia=.05)
            for yy in (.020, c - .028):
                p.add('madeira_velha', cor, fundo[0], 0, yy, 0, varia=.08)
            for a in aros:
                p.add('metal', FERRUGEM, a, varia=.05)
        if torneira and eixo == 'x':
            p.add('madeira_velha', JACARANDA, tubo([(-c / 2 + .02, -r * .55, 0), (-c / 2 - .10, -r * .55, 0)], .016, 7, 1))
            p.add('madeira_velha', JACARANDA, tubo([(-c / 2 - .07, -r * .55 + .055, 0), (-c / 2 - .07, -r * .55 - .045, 0)], .010, 6, 1))


def berco_de_barril(p, x, y, z, w, d, h):
    """Calço de madeira que segura o barril deitado."""
    for s in (-1, 1):
        p.cx('madeira_velha', CARCOMIDA, x + s * w / 2, y, z, .08, h, d, r=.010, fio=2)
        for q in (-1, 1):
            p.cx('madeira_velha', CARCOMIDA, x + s * w / 2, y + h - .01, z + q * d * .36, .08, .10, .09, r=.012, rx=-q * .5)


GARRAFA = [(0, .012), (.022, .004), (.034, 0), (.038, .005), (.038, .185), (.030, .212), (.0150, .232), (.0135, .290), (.0165, .292), (.0165, .302), (0, .302)]


def garrafa(p, x, y, z, cor=VERDE_GARRAFA, rotulo=None, n=12, lacre='#7a2a26', s=1, **k):
    p.add('laca', cor, torno(GARRAFA, n, ang=45), x, y, z, s=s, varia=.10, **k)
    p.add('fosco', lacre, torno([(.0140, .262), (.0145, .264), (.0178, .290), (.0178, .304), (0, .306)], n, ang=50), x, y, z, s=s, **k)
    if rotulo:
        p.add('fosco', rotulo, torno([(.0385, .060), (.0388, .062), (.0388, .140), (.0385, .142)], n), x, y, z, s=s, varia=.05, **k)


def garrafa_deitada(p, x, y, z, cor):
    """Só o que aparece no nicho: gargalo e ombro, com o fundo para dentro. O gargalo aponta para +Z."""
    p.add('laca', cor, torno([(.036, 0), (.036, .13), (.014, .19), (.013, .235)], 7, ang=60), x, y + .037, z, rx=PI / 2, varia=.25)
    p.add('fosco', ('#7a2a26', '#8a7440', '#2d2b2a')[int(rng.integers(3))], torno([(.0145, .20), (.017, .24), (0, .242)], 7, ang=60), x, y + .037, z, rx=PI / 2)


CAPAS = ('#6e2f2a', '#2f4a40', '#4a3524', '#2c3a52', '#7a5a2c', '#51283a', '#8a7a5c', '#3a3a34')


def livros(p, x, y, z, larg, hmax, prof=.17, cheio=.86):
    """Fileira de livros antigos em pé, de frente para +Z: 16 triângulos cada, com filetes dourados. Deixa vãos e livros caídos."""
    u = 0
    while u < larg - .05:
        if rng.random() > cheio:
            if rng.random() < .5 and larg - u > .22:  # pilha deitada
                yy = y
                for _ in range(int(rng.integers(2, 5))):
                    h = rr(.022, .042)
                    ripa_livro(p, x + u + .10, yy, z, rr(.15, .19), h, rr(.12, .15), deitado=True)
                    yy += h
                u += .21
            else:
                u += rr(.05, .14)
            continue
        w = rr(.020, .048)
        if u + w > larg:
            break
        ripa_livro(p, x + u + w / 2, y, z, w, min(rr(.17, .27), hmax - .015), prof * rr(.78, 1), rz=rr(-.02, .02) if rng.random() > .12 else .13)
        u += w + .001


def ripa_livro(p, x, y, z, w, h, d, deitado=False, rz=0):
    cor = CAPAS[int(rng.integers(len(CAPAS)))]
    p.cx('couro', cor, x, y, z, w, h, d, r=0, rz=rz, varia=.18)
    if not deitado:
        for q in (.14, .80):
            g = quad((-w / 2 * .92, h * q, d / 2 + .0012), (w * .92, 0, 0), (0, h * .035, 0))
            p.add('metal', LATAO, g, x, y, z, rz=rz, varia=.1)


def vela(p, x, y, z, h=.10, r=.014, acesa=True):
    p.add('fosco', '#efe6cf', torno([(0, 0), (r * 1.5, 0), (r * 1.3, .006), (r, .012), (r, h * .86), (r * .8, h), (0, h * .95)], 9, ang=60), x, y, z)
    p.add('fosco', '#1a1512', cil(.0015, .0015, .012, 5, 0), x, y + h * .95, z)
    if acesa:
        p.add('chama', '#ffd08a', torno([(0, 0), (.0052, .007), (.0060, .013), (.0030, .026), (0, .038)], 8, ang=80), x, y + h * .95 + .008, z, varia=0)


def lampiao(p, x, y, z, luzes, nome, comodo, alca=True, forca=1.0):
    """Lampião a querosene aceso, com a base em y. Grava a luz fixa, que vai para o lightmap."""
    p.add('metal', '#8a6a3e', torno([(0, 0), (.066, 0), (.070, .008), (.066, .044), (.040, .058), (.034, .078), (.044, .084), (.044, .094), (0, .094)], 16, ang=45), x, y, z)
    p.add('vidro_copo', '#ffe9c4', torno([(.040, .094), (.056, .130), (.052, .170), (.034, .210), (.034, .232)], 14, ang=70), x, y, z, varia=0)
    p.add('chama', '#ffd08a', torno([(0, .100), (.011, .114), (.013, .126), (.006, .156), (0, .176)], 8, ang=80), x, y, z, varia=0)
    p.add('metal', '#8a6a3e', torno([(.036, .230), (.050, .236), (.044, .254), (.022, .268), (.022, .284), (0, .286)], 14, ang=45), x, y, z)
    for s in (-1, 1):
        p.add('metal', '#6a5230', tubo([(x + s * .050, y + .050, z), (x + s * .072, y + .14, z), (x + s * .048, y + .244, z)], .0045, 5, 3))
    if alca:
        p.add('metal', '#6a5230', tubo([(x - .052, y + .236, z), (x - .040, y + .33, z), (x, y + .362, z), (x + .040, y + .33, z), (x + .052, y + .236, z)], .0032, 5, 3))
    luzes.append(dict(nome=nome, tipo='chama', comodo=comodo, pos=[x, y + .135, z], forca=forca))


def lampada(p, brilho, x, y_teto, y, z, luzes, nome, comodo, interruptor, prato=True, forca=1.0):
    """Lâmpada de fio torcido com prato de ágata. O bulbo aceso fica em `brilho`, que o interruptor liga e desliga."""
    p.add('metal', FERRO, cil(.034, .040, .022, 12), x, y_teto - .022, z)
    p.add('fosco', '#3a2c20', tubo([(x, y_teto - .02, z), (x, y + .10, z)], .0042, 5, 1))
    p.add('metal', '#8a6a3e', torno([(0, 0), (.017, 0), (.020, .020), (.014, .055), (0, .060)], 10, ang=45), x, y + .045, z)
    if prato:
        p.add('laca', '#4e6158', torno([(.030, .098), (.060, .092), (.150, .040), (.156, .036), (.150, .032), (.056, .080), (.026, .086)], 20, ang=50), x, y, z)
    bulbo = torno([(0, -.036), (.020, -.030), (.031, -.008), (.028, .014), (.015, .038), (.013, .048)], 12, ang=80)
    p.add('vidro_copo', '#e8e2d0', bulbo, x, y, z, s=1.03, varia=0)
    brilho.add('luz', '#ffd79a', bulbo, x, y, z, varia=0)
    luzes.append(dict(nome=nome, tipo='lampada', comodo=comodo, pos=[x, y - .02, z], interruptor=interruptor, forca=forca))


def interruptor(p, x, y, z, r):
    """Interruptor de porcelana de girar, sobre roseta de madeira, com o fio subindo."""
    with p.em(x, y, z, r):
        p.add('madeira_velha', JACARANDA, torno([(0, 0), (.052, 0), (.050, .010), (.040, .018), (0, .018)], 18, ang=40), rx=PI / 2)
        p.add('laca', '#efe9da', torno([(0, .018), (.034, .018), (.036, .026), (.026, .040), (0, .043)], 18, ang=50), rx=PI / 2, varia=0)
        p.cx('metal', LATAO, 0, -.016, .050, .010, .032, .020, r=.004, rz=.5)


def retrato(p, x, y, z, r, w, h, i, torto=0.0, cor=JACARANDA, tom=SEPIA):
    """Quadro antigo escurecido e torto: a pintura do atlas da Fase 1 recebe o tom sépia pela cor de vértice."""
    class Envelhece:
        def __init__(self, q): self.q = q
        def em(self, *a, **k): return self.q.em(*a, **k)
        def add(self, mat, c, *a, **k):
            c = {'quadros': tom, 'fosco': '#b9a582'}.get(mat, c)
            return self.q.add({'madeira': 'madeira_velha'}.get(mat, mat), c, *a, **k)
    with p.em(x, y, z, r, rz=torto):
        quadro(Envelhece(p), 0, 0, 0, 0, w, h, i, cor, .028)
        for sx in (-1, 1):  # florões dourados nos cantos
            for sy in (-1, 1):
                p.add('metal', '#9a7a42', esfera(.017, 8, 5), sx * (w / 2 + .040), sy * (h / 2 + .040), .018, s=(1.3, 1.3, .7))


def teia(p, x, y, z, a, b, raio=.42, fios=6, voltas=5):
    """Teia de canto entre as direções a e b, com os fios afundados. Só linhas finas."""
    a, b = np.array(a, float), np.array(b, float)
    o = np.array([x, y, z], float)
    t = np.linspace(0, 1, fios)
    d = np.stack([a * math.cos(q * PI / 2) + b * math.sin(q * PI / 2) for q in t])
    c = raio * (1 - .25 * np.sin(t * PI)) * (1 + .12 * np.sin(np.arange(fios) * 2.3))
    for i in range(fios):
        p.add('teia', '#ffffff', tubo([o, o + d[i] * c[i]], .0011, 3, 1, ponta=False), varia=0)
    for k in range(1, voltas + 1):
        q = (k / (voltas + .4)) ** .85
        for i in range(fios - 1):
            A, B = o + d[i] * c[i] * q, o + d[i + 1] * c[i + 1] * q
            p.add('teia', '#ffffff', tubo([A, (A + B) / 2 * .97 + o * .03, B], .0009, 3, 1, ponta=False), varia=0)


def corda(p, pts, r=.012, cor='#a98d62', k=1):
    p.add('tecido', cor, tubo(pts, r, 7, k), varia=.05)


def roldana(p, x, y, z, r=.05, eixo='z'):
    with p.em(x, y, z, 0 if eixo == 'z' else 1):
        p.add('madeira_velha', IMBUIA, torno([(0, -.016), (r, -.016), (r * .82, -.004), (r * .82, .004), (r, .016), (0, .016)], 16, ang=40), rx=PI / 2)
        for s in (-1, 1):
            p.cx('metal', FERRO, 0, -.012, s * .022, .022, r + .07, .005, r=.001)


def mala(p, x, y, z, w, h, d, cor, giro=0):
    with p.em(x, y, z, ry=giro):
        p.cx('couro', cor, 0, 0, 0, w, h, d, r=.024, s=2, varia=.05)
        p.cx('metal', LATAO, 0, h * .50, 0, w + .003, .006, d + .003, r=.001)
        for s in (-1, 1):
            p.cx('couro', '#4a3020', s * w * .28, -.001, 0, .032, h + .003, d + .005, r=.004)
            p.cx('metal', LATAO, s * w * .28, h * .46, d / 2 + .004, .040, .034, .006, r=.002)
        p.add('couro', '#4a3020', tubo([(-.06, h * .5, d / 2), (-.05, h * .5, d / 2 + .03), (.05, h * .5, d / 2 + .03), (.06, h * .5, d / 2)], .007, 6, 3))
