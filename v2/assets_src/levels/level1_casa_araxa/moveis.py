"""Fase 1: móveis e objetos fixos. Medidas e posições da v1, tampos nas alturas de levels.json."""
from arquitetura import (ACO, BRANCO, CLARA, ESCURA, F2, FERRO, LATAO, MADEIRA, MEDIA, almofadado, quad, quadro)
from kit import *  # noqa: F403

LOUCA, VERDE = '#f6f5ef', '#5f8c4b'


def pes(p, w, d, h, r, cor, mat='madeira', abre=0):
    for i in (-1, 1):
        for j in (-1, 1):
            p.add(mat, cor, cil(r * .62, r, h, 10, .002), i * (w / 2 - r * 1.7), 0, j * (d / 2 - r * 1.7), rx=j * abre, rz=-i * abre)


def puxador(p, x, y, z, h, cor=LATAO, deitado=False):
    a, b = -h / 2, h / 2
    pts = [(0, a, 0), (0, a, .020), (0, a + .012, .028), (0, b - .012, .028), (0, b, .020), (0, b, 0)]
    if deitado:
        pts = [(q, 0, w) for _, q, w in pts]
    p.add('metal', cor, tubo(pts, .0052, 7, 2), x, y, z)


def botao(p, x, y, z, cor=LATAO, r=.015):
    p.add('metal', cor, torno([(0, 0), (r * .5, 0), (r * .42, r * .8), (r, r * 1.4), (r, r * 1.9), (r * .6, r * 2.4), (0, r * 2.5)], 12), x, y, z, rx=PI / 2)


def livro(p, x, y, z, cor, giro=0, w=.15, h=.028, d=.21):
    with p.em(x, y, z, ry=giro):
        p.cx('fosco', '#efe6d2', .003, .003, 0, w - .008, h - .006, d - .010, r=.001)
        for yy in (0, h - .003):
            p.cx('fosco', cor, 0, yy, 0, w, .003, d, r=.001)
        p.cx('fosco', cor, -w / 2 + .002, 0, 0, .005, h, d, r=.002)


def lombadas(p, x, y, z, n, larg):
    """Fileira de livros em pé, com altura, cor e inclinação variadas."""
    cores = ('#8f3f34', '#2f5b6b', '#d39d4a', '#4d7447', '#6b4a6e', '#e2d3b5', '#33414f', '#b9674a')
    u = 0
    for i in range(n):
        w = rr(.018, .038)
        h, d = rr(.17, .25), rr(.12, .16)
        if u + w > larg:
            break
        t = .16 if i == n - 1 else 0
        p.cx('fosco', cores[int(rng.integers(8))], x + u + w / 2 + t * .1, y, z - (.16 - d) / 2, w, h, d, r=.003, rz=t)
        p.cx('metal', LATAO, x + u + w / 2 + t * .1, y + h * .75, z - (.16 - d) / 2 + d / 2, w * .8, .004, .0015, r=0, rz=t)
        u += w + .0015


def planta(p, leve, x, y, z, h, cor, n, vaso, r=.15, tipo='larga', nome=None):
    """Vaso de barro ou louça com terra e folhas vergadas."""
    p.add(vaso[0], vaso[1], torno([(0, 0), (r * .68, 0), (r * .72, .012), (r * .95, r * 1.42), (r * 1.08, r * 1.46), (r * 1.10, r * 1.66), (r * .98, r * 1.68), (r * .93, r * 1.45), (0, r * 1.44)], 24, ang=32), x, y, z)
    p.add('fosco', '#3b2a1e', torno([(0, r * 1.50), (r * .5, r * 1.49), (r * .92, r * 1.45)], 14), x, y, z, varia=0)
    M, T = leve.M, leve.T
    leve.M, leve.T = p.M, p.T  # as folhas acompanham o móvel onde o vaso está
    for i in range(n):
        a = i * 2.39996
        q = (i + .5) / n
        comp = h * (1.05 - .45 * q) * rr(.85, 1.1)
        fina = tipo == 'espada'
        g = folha_planta(comp, comp * (.12 if fina else .34), (.25 if fina else 1.15 + .7 * q), 7 if not fina else 5, .22 if fina else .30)
        haste = 0 if fina else comp * .42
        dirx, dirz = math.sin(a), math.cos(a)
        ex, ez = dirx * haste * .42, dirz * haste * .42
        if haste:
            leve.add('folha', cor, tubo([(x + dirx * .01, y + r * 1.4, z + dirz * .01), (x + ex * .4, y + r * 1.4 + haste * .6, z + ez * .4), (x + ex, y + r * 1.4 + haste, z + ez)], [.006, .004], 4, 2, ponta=False), varia=.15)
        leve.add('folha', cor, g, x + ex + dirx * r * .3 * fina, y + r * 1.4 + haste, z + ez + dirz * r * .3 * fina, ry=a, rx=-.55 * fina + .15 * (1 - fina), varia=.22)
    leve.M, leve.T = M, T
    if nome:
        p.solido(nome, x, y, z, r * 2, r * 1.66, r * 2)


def abajur(p, x, y, z, cor, luzes=None, nome=None):
    p.add('laca', cor, torno([(0, 0), (.062, 0), (.066, .010), (.030, .030), (.052, .085), (.058, .115), (.040, .165), (.014, .200), (.011, .235), (0, .235)], 20, liso=2, ang=60), x, y, z)
    p.add('luz', '#ffd9a6', torno([(.128, .215), (.082, .385)], 26), x, y, z, varia=0)
    p.add('tecido', '#f4e3c4', torno([(.130, .213), (.134, .217), (.084, .390), (.080, .386)], 26), x, y, z)
    if luzes is not None:
        luzes.append((nome, x, y + .30, z))


def cadeira(p, nome, x, z, r, y=0, cor=MADEIRA, estofo='#b9674a'):
    with p.em(x, y, z, r):
        for s in (-1, 1):
            p.add('madeira', cor, tubo([(s * .195, 0, .195), (s * .188, .22, .186), (s * .180, .43, .180)], [.013, .017, .019], 7, 2))
            # pé de trás e montante numa curva só, com o encosto inclinado
            p.add('madeira', cor, tubo([(s * .195, 0, -.225), (s * .188, .22, -.196), (s * .185, .44, -.186), (s * .184, .66, -.215), (s * .182, .90, -.275)], [.013, .017, .020, .017, .013], 7, 2))
            p.cx('madeira', cor, s * .188, .365, 0, .020, .050, .36, r=.004)
            p.add('madeira', cor, tubo([(s * .192, .17, .188), (s * .192, .16, -.205)], .009, 6, 1))
        for zz in (.182, -.186):
            p.cx('madeira', cor, 0, .365, zz, .36, .050, .020, r=.004)
        p.add('madeira', cor, tubo([(-.192, .165, 0), (.192, .165, 0)], .009, 6, 1))
        p.add('madeira', cor, tampo(.430, .022, .420, .05, .007, 6), 0, .412, 0)
        p.add('tecido', estofo, move(almofada(.400, .062, .390, 11, .05, .003, .0045), 0, .425, .008))
        for yy, hh in ((.585, .045), (.695, .045), (.815, .085)):  # travessas curvas do encosto
            zc = -.200 - max(yy - .58, 0) * .22
            t = np.linspace(-.178, .178, 7)
            arco = zc - .020 * (1 - (t / .178) ** 2)
            k = np.array([(-.009, 0), (.009, 0), (.011, .3), (.011, .7), (.009, 1), (-.009, 1), (-.011, .7), (-.011, .3)])
            p.add('madeira', cor, casca([np.stack([np.full(8, a), yy + k[:, 1] * hh, b + k[:, 0] - (k[:, 1] - .5) * hh * .25], -1) for a, b in zip(t, arco)], ang=50))
        p.solido(nome, 0, 0, 0, .43, .475, .42)
        p.solido(nome, 0, .475, -.235, .40, .43, .08)


def roupeiro(p, nome, x, z, r, w, h, d, y, cor, portas, luva=ESCURA):
    with p.em(x, y, z, r):
        p.cx('madeira', luva, 0, 0, -.015, w - .05, .07, d - .06, r=.003)
        for s in (-1, 1):
            p.cx('madeira', cor, s * (w / 2 - .012), .05, 0, .024, h - .09, d, r=.003, fio=1)
        p.cx('madeira', cor, 0, .05, -d / 2 + .006, w - .04, h - .09, .010, r=0, fio=1)
        p.cx('madeira', luva, 0, .06, d / 2 - .035, w - .05, h - .12, .010, r=0)  # escuro atrás das frestas
        p.cx('madeira', cor, 0, h - .052, .008, w + .030, .022, d + .030, r=.007, s=2)
        p.cx('madeira', cor, 0, h - .030, .012, w + .056, .030, d + .056, r=.009, s=2)
        pw = (w - .052) / portas
        for i in range(portas):
            px = -w / 2 + .026 + pw * (i + .5)
            p.cx('madeira', cor, px, .078, d / 2 - .012, pw - .004, h - .140, .021, r=.003, fio=1)
            for y0, hh in ((.13, h * .34), (h * .34 + .19, h - .14 - h * .34 - .19 - .06 + .01)):
                almofadado(p, 'madeira', cor, px, y0, d / 2 - .0015, pw - .11, hh)
            puxador(p, px + (1 if i % 2 == 0 else -1) * (pw / 2 - .028), h * .47, d / 2 - .002, .17)
        p.solido(nome, 0, 0, .01, w + .03, h, d + .03)


def comoda(p, nome, x, z, r, w, h, d, y, cor, lin, col):
    with p.em(x, y, z, r):
        for i in (-1, 1):
            for j in (-1, 1):
                p.add('madeira', ESCURA, torno([(0, 0), (.014, 0), (.020, .020), (.016, .040), (.026, .070), (.026, .086), (0, .086)], 12, ang=50), i * (w / 2 - .045), 0, j * (d / 2 - .045))
        p.cx('madeira', cor, 0, .080, 0, w, h - .108, d - .02, r=.005)
        p.cx('madeira', ESCURA, 0, .10, d / 2 - .014, w - .030, h - .15, .012, r=0)
        p.add('madeira', cor, tampo(w + .040, .028, d + .030, .012, .009, 3, 3), 0, h - .028, .006)
        p.cx('madeira', cor, 0, h - .040, .004, w + .012, .013, d + .006, r=.004)
        gh, gw = (h - .150) / lin, (w - .036) / col
        for i in range(lin):
            for j in range(col):
                px, py = -w / 2 + .018 + gw * (j + .5), .100 + gh * i
                p.cx('madeira', cor, px, py + .002, d / 2 - .002, gw - .006, gh - .006, .020, r=.005, s=2)
                if gh > .1:
                    almofadado(p, 'madeira', cor, px, py + .022, d / 2 + .0075, gw - .05, gh - .046)
                for s in ((-1, 1) if gw > .5 else (0,)):
                    botao(p, px + s * gw * .27, py + gh / 2, d / 2 + .018)
        p.solido(nome, 0, 0, .006, w + .03, h, d + .03)


def quente(p, x, y, z, w, h, cor):  # manta dobrada, com camadas
    n = 4
    for i in range(n):
        p.cx('trico' if i % 2 else 'tecido', cor[i % len(cor)], x + rr(-.006, .006), y + h * i / n, z + rr(-.006, .006), w, h / n + .004, w * .92, r=h / n * .46, s=3, div=3, amassa=.003)


def sala(leve, luzes):
    # ---- sofá ----
    AZ, AZ2 = '#54789a', '#6189ab'
    s = Peca('sofa')
    with s.em(.68, 0, 4.1, 1):
        for i in (-1, 1):
            for j in (-1, 1):
                s.add('madeira', ESCURA, torno([(0, 0), (.020, 0), (.032, .055), (.034, .10), (0, .10)], 12), i * 1.03, 0, j * .36 + .01)
        s.cx('tecido', AZ, 0, .095, .010, 2.20, .215, .86, r=.035, s=1, div=1, fofo=.006)
        # encosto: tampo plano, macio e largo o bastante para a Zilu deitar de pãozinho
        s.cx('tecido', AZ, 0, .20, -.365, 2.24, .698, .25, r=.075, s=3, div=3, amassa=.0025)
        for i in (-1, 1):
            s.cx('tecido', AZ, i * 1.045, .10, .015, .23, .535, .93, r=.105, s=3, div=1, amassa=.003)
        for i in (-1, 0, 1):
            s.cx('tecido', AZ2, i * .620, .305, .145, .612, .178, .71, r=.052, s=2, div=4, fofo=(.004, .010, .010), amassa=.0045)
            s.add('tecido', AZ, tubo(np.array([(q[0], .462, q[1]) for q in contorno(.600, .698, .05, 4)])[np.r_[0:16, 0]], .0055, 5, 1, ponta=False), i * .620, 0, .145)
            s.cx('tecido', AZ2, i * .620, .470, -.150, .606, .385, .195, r=.080, s=2, div=4, fofo=(.004, .006, .030), amassa=.006, rx=-.16)
            for q in (-.13, .13):
                s.add('tecido', AZ, esfera(.013, 8, 5, .6), i * .620 + q, .665, -.030, rx=PI / 2 - .16)
        s.solido('sofa_assento', 0, 0, .13, 1.88, .485, .74)
        s.solido('sofa_encosto', 0, 0, -.365, 2.24, .898, .25)
        for i, n in ((-1, 'sofa_braco_l'), (1, 'sofa_braco_r')):
            s.solido(n, i * 1.045, 0, .015, .23, .635, .93)
        # manta de tricô jogada no braço
        with s.em(1.045, 0, .17):
            cam = [(-.285, .492), (-.20, .500), (-.128, .560), (-.095, .632), (0, .652), (.095, .634), (.128, .56), (.137, .42), (.142, .20)]
            s.add('trico', '#e0a35d', pano(cam, .50, 22, .009, 4, .010, 3), varia=0)
            for k in range(22):
                zf = (k / 21 - .5) * .48
                s.add('tecido', '#e8b679', tubo([(.150, .206, zf), (.156, .17, zf + rr(-.006, .006)), (.153, .135, zf + rr(-.012, .012))], [.0045, .0025], 3, 1, ponta=False))
    # ---- poltrona de couro ----
    pol, C = Peca('poltrona_couro'), '#a4683c'
    with pol.em(2.55, 0, 6.05, 2):
        for i in (-1, 1):
            for j in (-1, 1):
                pol.add('madeira', ESCURA, cil(.016, .027, .11, 12), i * .34, 0, j * .32)
        pol.cx('couro', C, 0, .10, .01, .80, .215, .78, r=.04, s=1, div=1, fofo=.006)
        pol.cx('couro', C, 0, .20, -.325, .82, .730, .20, r=.085, s=3, div=2, amassa=.003)
        for i in (-1, 1):
            pol.cx('couro', C, i * .355, .11, .02, .165, .50, .80, r=.078, s=4, div=1, amassa=.003)
        pol.cx('couro', C, 0, .305, .095, .555, .180, .63, r=.060, s=2, div=4, fofo=(.004, .014, .012), amassa=.005)
        pol.cx('couro', C, 0, .455, -.180, .560, .420, .170, r=.075, s=2, div=6, fofo=(.004, .006, .032), amassa=.006, rx=-.13)
        for a, b in ((-.14, .58), (.14, .58), (0, .69), (-.14, .79), (.14, .79)):
            pol.add('couro', '#8a532d', esfera(.012, 8, 6, .55), a, b, -.055 - (b - .58) * .16, rx=PI / 2 - .13)
        pol.solido('poltrona', 0, 0, -.325, .82, .93, .20)
        pol.solido('poltrona_assento', 0, 0, .10, .56, .485, .64)
        for i, n in ((-1, 'poltrona_braco_l'), (1, 'poltrona_braco_r')):
            pol.solido(n, i * .355, 0, .02, .165, .61, .80)
    # ---- tapete e mesa de centro ----
    t = Peca('tapete_sala')
    g = tampo(2.60, .011, 1.90, .02, .004, 3, 2)
    uv = np.stack([(g[0][:, 0] / 2.60 + .5) * .985 + .0075, (.5 - g[0][:, 2] / 1.90) * .985 + .0075], -1)
    t.add('tapete', '#ffffff', (g[0], g[1], uv[g[1]], g[3]), 2.75, .001, 4.1, varia=0)
    for lado in (-1, 1):
        for k in range(76):  # franja
            z = 4.1 + (k / 75 - .5) * 1.86
            t.add('tecido', '#efe3c9', tubo([(2.75 + lado * 1.295, .007, z), (2.75 + lado * 1.33, .006, z + rr(-.004, .004)), (2.75 + lado * 1.365, .004, z + rr(-.012, .012))], [.0042, .0022], 4, 1, ponta=False), varia=.1)
    t.solido('tapete_sala', 2.75, 0, 4.1, 2.6, .012, 1.9)
    m = Peca('mesa_de_centro')
    with m.em(2.45, 0, 4.1, 1):
        for i in (-1, 1):
            for j in (-1, 1):
                m.add('madeira', MEDIA, cil(.014, .024, .405, 12), i * .485, .010, j * .235, rx=j * -.07, rz=i * .07)
            m.cx('madeira', MEDIA, i * .455, .355, 0, .022, .048, .44, r=.005)
        for j in (-1, 1):
            m.cx('madeira', MEDIA, 0, .355, j * .225, .90, .048, .022, r=.005)
        m.add('madeira', MADEIRA, tampo(1.10, .034, .60, .075, .012, 8, 3), 0, .401, 0)
        m.add('madeira', MADEIRA, tampo(.93, .018, .43, .05, .006, 6), 0, .150, 0)
        livro(m, -.30, .435, .05, '#9c3d33', .2, .16, .026, .22); livro(m, -.305, .461, .05, '#2f5b6b', -.12, .15, .022, .20)
        m.add('tecido', '#d8b98a', almofada(.26, .05, .20, 9, .1, .004), .28, .168, .02)
        livro(m, -.22, .168, 0, '#d39d4a', .5, .20, .012, .27); livro(m, -.20, .180, .01, '#4d7447', .3, .20, .010, .27)
        m.solido('mesa_centro', 0, .0, 0, 1.10, .435, .60)
    # ---- rack com TV ----
    k = Peca('rack_e_tv')
    with k.em(6.28, 0, 4.55, 3):
        for i in (-1, 1):
            for j in (-1, 1):
                k.add('madeira', ESCURA, cil(.013, .022, .125, 10), i * .92, 0, j * .13, rx=-j * .10, rz=i * .10)
        for i in (-1, 1):
            k.cx('madeira', MADEIRA, i * 1.036, .120, 0, .026, .360, .40, r=.004, fio=1)
            k.cx('madeira', MADEIRA, i * .345, .140, -.01, .020, .330, .37, r=.002, fio=1)
        k.cx('madeira', MADEIRA, 0, .120, 0, 2.05, .024, .40, r=.004)
        k.cx('madeira', ESCURA, 0, .140, -.188, 2.05, .33, .010, r=0)
        k.cx('madeira', MADEIRA, 0, .310, -.01, .67, .016, .35, r=.003)
        k.add('madeira', MADEIRA, tampo(2.12, .027, .43, .012, .008, 3, 3), 0, .478, 0)
        for i in (-1, 1):  # portas ripadas
            k.cx('madeira', MADEIRA, i * .690, .150, .176, .660, .322, .014, r=.003, fio=1)
            for q in range(18):
                k.cx('madeira', CLARA, i * .690 + (q - 8.5) * .0362, .154, .189, .022, .314, .016, r=.004, fio=1)
        k.cx('laca', '#26272b', -.10, .144, .02, .30, .052, .20, r=.006); k.cx('luz', '#9fd8c0', .02, .166, .121, .010, .003, .002, r=0)
        k.cx('fosco', '#2c2d31', .22, .144, .03, .10, .030, .15, r=.008)
        lombadas(k, -.30, .326, .06, 9, .34)
        k.add('laca', '#c9b390', torno([(0, 0), (.035, 0), (.052, .035), (.045, .075), (.024, .092), (.028, .104), (0, .100)], 16, liso=2, ang=60), .20, .326, .05)
        for i, c in ((-1, '#7ba499'), (1, '#d0a567')):
            planta(k, leve, i * .84, .505, 0, .30, '#7fb46a' if i < 0 else '#a8c07a', 13, ('laca', c), .062)
        # TV fina com base, moldura e tela
        k.cx('laca', '#17181b', 0, .505, 0, .46, .012, .20, r=.006); k.cx('laca', '#17181b', 0, .512, -.03, .07, .10, .030, r=.010)
        k.cx('laca', '#101114', 0, .585, -.030, 1.285, .744, .026, r=.007, s=2); k.cx('fosco', '#1b1c20', 0, .66, -.055, .72, .42, .034, r=.012)
        k.add('tela', '#050608', quad((-.632, .600, -.0165), (1.264, 0, 0), (0, .716, 0)), varia=0)
        k.cx('luz', '#ff9a80', .60, .589, -.0165, .006, .003, .002, r=0)
        for y0, w in ((.72, .30), (.86, .22)):
            k.add('fosco', '#141416', tubo([(-.1, .62, -.06), (-.16, .54, -.12), (-w, .51, -.17)], .004, 5, 3))
        k.solido('rack_tv', 0, 0, 0, 2.12, .505, .43)
        k.solido('tv_topo', 0, .505, -.032, 1.285, .825, .06)
    # ---- cantos ----
    c = Peca('sala_cantos')
    planta(c, leve, .38, 0, 6.52, .95, '#8fbd72', 17, ('fosco', '#b5623c'), .165, nome='planta_sala_1')
    planta(c, leve, 6.20, 0, .45, .85, '#7fa86a', 20, ('laca', '#e6ddc8'), .15, 'espada', nome='planta_sala_2')
    with c.em(.40, 0, 2.52):  # luminária de piso
        c.add('metal', LATAO, torno([(0, 0), (.135, 0), (.138, .006), (.120, .018), (.020, .028), (.011, .040), (.010, 1.42), (0, 1.42)], 24))
        c.add('luz', '#ffdcae', torno([(.200, 1.36), (.125, 1.62)], 30), varia=0)
        c.add('tecido', '#f1e0c0', torno([(.203, 1.358), (.207, 1.362), (.128, 1.625), (.123, 1.62)], 30))
        c.add('metal', LATAO, tubo([(.05, 1.36, 0), (.05, 1.24, 0)], .0015, 4, 1)); c.add('metal', LATAO, esfera(.006, 8, 6), .05, 1.235, 0)
        c.solido('luminaria_piso', 0, 0, 0, .26, .03, .26); c.solido('luminaria_piso_haste', 0, 0, 0, .05, 1.6, .05)
    luzes.append(('luz_abajur_sala', .40, 1.50, 2.52))
    # capacho rente ao chão: a passagem da porta da rua fica livre
    c.add('trico', '#8c6a45', tampo(.74, .012, .44, .03, .004, 4), 5.775, 0, 6.62)
    c.add('fosco', '#4a3423', tampo(.66, .002, .36, .02, .001, 3, 1), 5.775, .011, 6.62)
    c.add('trico', '#a07c53', tampo(.62, .003, .32, .02, .001, 3, 1), 5.775, .0115, 6.62)
    # relógio de parede sobre o vão da cozinha
    with c.em(6.53, 2.47, 2.35, 3):
        c.add('madeira', MEDIA, torno([(0, 0), (.120, 0), (.128, .010), (.122, .026), (.108, .030), (.106, .016), (0, .016)], 32, ang=30), rx=PI / 2)
        c.add('fosco', '#f7f1e2', cil(.105, .105, .002, 32, 0), 0, 0, .0155, rx=PI / 2, varia=0)
        for h in range(12):
            a = h * TAU / 12
            c.cx('fosco', '#2a2522', math.sin(a) * .090, math.cos(a) * .090 - .006, .0185, .004, .012 if h % 3 else .018, .001, r=0)
        for a, l, w in ((-1.05, .055, .006), (.35, .080, .004)):
            c.add('fosco', '#201c1a', tubo([(0, 0, .021), (math.sin(a) * l, math.cos(a) * l, .021)], w / 2, 4, 1))
    return dict(sofa=s, poltrona_couro=pol, tapete_sala=t, mesa_de_centro=m, rack_e_tv=k, sala_cantos=c)


CREME, CREME2 = '#ede6d4', '#e6dec9'


def frente(p, x, y, z, w, h, cor, pux=None):
    """Porta de armário estilo shaker: quadro, painel recuado e fresta real em volta."""
    b = .052
    p.cx('laca', cor, x, y + b * .5, z - .003, w - b * 1.2, h - b, .010, r=.001, fio=1, varia=0)
    for s in (-1, 1):
        p.cx('laca', cor, x + s * (w / 2 - b / 2), y, z, b, h, .020, r=.0025, varia=0)
    for yy in (y, y + h - b):
        p.cx('laca', cor, x, yy, z, w - 2 * b, b, .020, r=.0025, varia=0)
    if pux:
        puxador(p, x + pux[0], pux[1], z + .009, pux[2], LATAO, pux[3])


def modulo(p, x, w, dobra=1, topo=.857):
    """Balcão de 0,86 m: rodapé recuado, corpo, gaveta e porta com 3 mm de fresta."""
    p.cx('fosco', '#2e2a26', x, 0, -.03, w, .095, .47, r=0)
    p.cx('laca', '#3a352f', x, .095, -.012, w, topo - .095, .55, r=0)
    p.cx('laca', CREME2, x, .714, .276, w - .004, .140, .020, r=.003, varia=0)
    puxador(p, x, .784, .285, .13, LATAO, True)
    frente(p, x, .100, .276, w - .004, .608, CREME, (dobra * (w / 2 - .028), .60, .13, False))


def aereo(p, x, w, dobra):
    p.cx('laca', CREME, x, 1.50, .160, w, .70, .320, r=.002, varia=0)
    p.cx('fosco', '#3a352f', x, 1.504, .322, w - .008, .690, .004, r=0)
    frente(p, x, 1.503, .336, w - .004, .694, CREME, (dobra * (w / 2 - .028), 1.62, .13, False))


def cozinha(leve, luzes):
    b = Peca('cozinha_bancada')
    with b.em(0, 0, .3):
        for i, x in enumerate((7.75, 8.25, 8.75, 9.90, 10.40, 10.90)):
            modulo(b, x, .5, 1 if i % 2 == 0 else -1)
        b.cx('laca', CREME, 11.29, .095, .268, .28, .765, .018, r=.002, varia=0)  # fecha o canto do L
        b.cx('fosco', '#2e2a26', 11.29, 0, .19, .28, .095, .02, r=0)
        b.add('granito', '#ffffff', tampo(1.50, .036, .615, .004, .004, 2, 2), 8.245, .864, .006, varia=0)
        b.add('granito', '#ffffff', tampo(2.35, .036, .615, .004, .004, 2, 2), 10.825, .864, .006, varia=0)
        b.solido('bancada', 8.24, 0, 0, 1.51, .90, .60); b.solido('bancada', 10.825, 0, 0, 2.35, .90, .60)
    with b.em(11.7, 0, 0, 3):  # bancada da pia, na parede leste (x local = z do mundo)
        for i, z in enumerate((.87, 1.35, 1.85, 2.35, 2.85)):
            modulo(b, z, .5, 1 if i % 2 else -1, .690 if z in (1.85, 2.35) else .857)  # sob a cuba o corpo é mais baixo
        b.cx('laca', CREME, 3.108, .0, -.01, .018, .862, .57, r=.002)
        b.add('granito', '#ffffff', tampo(.985, .036, .615, .004, .004, 2, 2), 1.107, .864, .006, varia=0)
        b.add('granito', '#ffffff', tampo(.525, .036, .615, .004, .004, 2, 2), 2.862, .864, .006, varia=0)
        # tampo com o recorte da cuba: anéis de fora para dentro, por cima e por baixo
        n = 8
        fora, dentro = contorno(1.0, .615, .003, n), contorno(.56, .37, .06, n)
        A = lambda c, y, z=0: np.stack([c[:, 0], np.full(len(c), y), c[:, 1] + z], -1)
        b.add('granito', '#ffffff', casca([A(fora, .864, .006), A(fora, .900, .006), A(dentro, .900), A(dentro, .864)], ang=30, tampa0=False, tampa1=False), 2.10, 0, 0, varia=0)
        # cuba de inox funda, com aba, fundo caído e válvula
        cuba = [anel(.60, .41, .9005, .075, n), anel(.60, .41, .9035, .075, n), anel(.555, .365, .9035, .060, n), anel(.545, .355, .895, .058, n), anel(.530, .340, .745, .065, n), anel(.480, .290, .722, .060, n), anel(.09, .09, .714, .044, n), anel(.075, .075, .706, .037, n)]
        b.add('metal', '#c9cccb', casca(cuba, ang=50, tampa0=False, inverte=True), 2.10, 0, 0, varia=0)
        b.add('metal', FERRO, cil(.030, .030, .003, 16), 2.10, .7065, 0)
        # torneira de bica alta
        b.add('metal', ACO, torno([(0, 0), (.030, 0), (.030, .008), (.022, .014), (.018, .060), (.014, .068), (0, .068)], 18), 2.10, .900, -.235)
        b.add('metal', ACO, tubo([(2.10, .96, -.235), (2.10, 1.13, -.235), (2.10, 1.215, -.20), (2.10, 1.235, -.13), (2.10, 1.20, -.065), (2.10, 1.13, -.050)], [.013, .012, .012, .012, .012, .012], 12, 6))
        b.add('metal', ACO, cil(.015, .016, .022, 14), 2.10, 1.112, -.050)
        b.add('metal', ACO, tubo([(2.118, .935, -.235), (2.150, .940, -.235), (2.205, .985, -.230)], [.008, .006, .007], 8, 4))
        for x, w in ((1.107, .985), (2.862, .525)):
            b.solido('bancada_pia', x, 0, 0, w, .90, .60)
        for x, z, w, d in ((1.71, 0, .22, .60), (2.49, 0, .22, .60), (2.10, -.245, .56, .11), (2.10, .245, .56, .11)):
            b.solido('bancada_pia', x, 0, z, w, .90, d)
        b.solido('cuba', 2.10, 0, 0, .56, .72, .38)
        # escorredor com pratos
        b.cx('metal', ACO, 1.30, .902, .02, .40, .008, .30, r=.003)
        for q in (-1, 1):
            b.add('metal', ACO, tubo([(1.12, .905, .02 + q * .13), (1.12, .985, .02 + q * .13), (1.48, .985, .02 + q * .13), (1.48, .905, .02 + q * .13)], .003, 5, 1))
        for i in range(5):
            b.add('laca', LOUCA if i % 2 else '#9fc0bb', torno([(0, 0), (.060, 0), (.105, .014), (.105, .018), (.060, .005), (0, .005)], 20, ang=50), 1.17 + i * .042, 1.005, .02, rz=PI / 2 - .10)
        b.add('laca', '#d9b25f', torno([(0, 0), (.026, 0), (.028, .010), (.028, .105), (.012, .125), (.012, .15), (0, .15)], 14), 2.44, .90, -.19)
        b.cx('tecido', '#e8c24e', 2.46, .90, -.08, .075, .028, .105, r=.010, s=2)
    # frontão de ladrilho hidráulico entre a bancada e os armários
    for x0, x1, y1 in ((7.50, 9.0, 1.50), (9.0, 9.64, 1.55), (9.64, 12.0, 1.50)):
        b.add('ladrilho', '#ffffff', quad((x0, .90, .008), (x1 - x0, 0, 0), (0, y1 - .90, 0), (x0, .90)), varia=0)
    b.add('ladrilho', '#ffffff', move(quad((0, .90, 0), (2.82, 0, 0), (0, .20, 0), (0, .90)), 11.992, 0, .30, ry=-PI / 2), varia=0)
    b.add('granito', '#ffffff', caixa(2.82, .012, .012, .003), 11.990, 1.10, 1.71, ry=PI / 2)

    # ---- fogão ----
    f, x = Peca('fogao'), 9.32
    with f.em(x, 0, .3):
        for i in (-1, 1):
            for j in (-1, 1):
                f.add('fosco', FERRO, cil(.018, .020, .03, 10), i * .26, 0, j * .24)
        f.cx('laca', '#e6e6e2', 0, .028, -.010, .600, .850, .560, r=.014, s=2, varia=0)
        f.cx('laca', '#dcdcd7', 0, .040, .282, .588, .088, .022, r=.006, s=2)  # gaveta
        f.cx('laca', '#e6e6e2', 0, .135, .286, .588, .530, .034, r=.012, s=3)  # porta do forno
        f.add('laca', '#0f1114', tampo(.500, .006, .350, .030, .002, 6), 0, .385, .302, rx=PI / 2, varia=0)
        f.add('tela', '#0a0d10', tampo(.430, .003, .275, .022, .001, 6), 0, .380, .3075, rx=PI / 2, varia=0)
        f.add('metal', ACO, tubo([(-.235, .610, .300), (-.235, .612, .340), (-.215, .612, .350), (.215, .612, .350), (.235, .612, .340), (.235, .610, .300)], .0095, 10, 3))
        f.cx('metal', ACO, 0, .690, .276, .592, .150, .026, r=.006, s=2)  # painel
        for i in range(5):
            f.add('laca', '#1d1e20', torno([(0, 0), (.024, 0), (.024, .006), (.019, .010), (.017, .028), (0, .029)], 18), -.215 + i * .1075, .765, .289, rx=PI / 2)
            f.cx('laca', '#f3f3ee', -.215 + i * .1075, .768, .3185, .003, .013, .001, r=0)
        f.add('laca', '#17191b', tampo(.600, .016, .565, .018, .005, 5), 0, .876, -.008, varia=0)
        for i in (-1, 1):
            for j in (-1, 1):
                cx, cz = i * .145, j * .128 - .01
                f.add('metal', '#8d8f8f', torno([(0, 0), (.050, 0), (.052, .004), (.036, .008), (.036, .014), (0, .014)], 20), cx, .892, cz)
                f.add('fosco', FERRO, torno([(0, 0), (.032, 0), (.034, .004), (.030, .009), (0, .010)], 18), cx, .905, cz)
        for i in (-1, 1):  # duas grades de ferro fundido
            cx = i * .145
            f.add('fosco', FERRO, tubo(np.array([(q[0], .926, q[1] - .01) for q in contorno(.262, .500, .03, 3)])[np.r_[0:12, 0]], .0058, 6, 1, ponta=False), cx, 0, 0)
            f.cx('fosco', FERRO, cx, .920, -.01, .250, .011, .011, r=.003)
            for j in (-1, 1):
                cz = j * .128 - .01
                for a in range(4):
                    f.cx('fosco', FERRO, cx + math.cos(a * PI / 2) * .082, .920, cz + math.sin(a * PI / 2) * .072, .074, .013, .009, r=.003, ry=a * PI / 2)
                for q in (-1, 1):
                    f.add('fosco', FERRO, cil(.006, .006, .034, 6), cx + q * .122, .892, cz + j * .105)
        # pano de prato no puxador
        f.add('tecido', '#d8685a', pano([(.336, .42), (.338, .55), (.342, .618), (.352, .626), (.362, .618), (.366, .52), (.368, .36)], .20, 9, .004, 4, 0, 5), -.05, 0, 0, ry=-PI / 2, varia=0)
        # panela e chaleira
        f.add('metal', '#b9bcbb', torno([(0, 0), (.085, 0), (.092, .008), (.092, .085), (.096, .088), (.094, .092), (.060, .104), (.012, .110), (.010, .118), (.016, .128), (0, .130)], 26), .145, .934, -.138)
        for s_ in (-1, 1):
            f.add('fosco', FERRO, tubo([(.145 + s_ * .090, 1.000, -.138 - .022), (.145 + s_ * .118, 1.002, -.138), (.145 + s_ * .090, 1.000, -.138 + .022)], .006, 6, 4))
        f.add('laca', '#a8402f', torno([(0, 0), (.080, 0), (.088, .020), (.080, .070), (.050, .100), (.024, .108), (.010, .112), (.014, .126), (0, .130)], 24, liso=2, ang=60), -.145, .934, .118)
        f.add('laca', '#a8402f', tubo([(-.075, .975, .118), (-.045, 1.005, .118), (-.020, 1.030, .118)], [.014, .011, .008], 8, 3))
        f.add('fosco', FERRO, tubo([(-.200, 1.020, .118), (-.195, 1.085, .118), (-.145, 1.110, .118), (-.095, 1.085, .118), (-.090, 1.020, .118)], .0065, 7, 4))
        f.solido('fogao', 0, 0, 0, .61, .926, .60)
        # coifa
        f.add('metal', ACO, casca([anel(.60, .48, 1.520, .012, 3, z=-.055), anel(.60, .48, 1.565, .012, 3, z=-.055), anel(.24, .22, 1.800, .010, 3, z=-.170), anel(.22, .20, 1.815, .010, 3, z=-.180), anel(.22, .20, 2.700, .010, 3, z=-.180)], ang=25), varia=0)
        f.cx('fosco', '#3a3c3d', 0, 1.517, -.055, .52, .006, .40, r=0)
        f.solido('coifa', 0, 1.52, -.06, .60, .28, .48)

    # ---- geladeira ----
    g = Peca('geladeira_branca')
    with g.em(7.08, 0, .3):
        g.cx('laca', '#c9cfd0', 0, .030, -.020, .690, 1.72, .560, r=.018, s=3, varia=0)
        g.cx('fosco', '#2f3234', 0, .040, .262, .660, 1.69, .020, r=0)
        g.cx('laca', '#e9eef0', 0, .065, .312, .692, 1.105, .078, r=.026, s=5, div=1, varia=0)
        g.cx('laca', '#e9eef0', 0, 1.180, .312, .692, .566, .078, r=.026, s=5, div=1, varia=0)
        g.cx('fosco', '#54585a', 0, .012, .255, .64, .045, .03, r=.004)
        for y, h in ((.78, .34), (1.25, .28)):
            g.add('metal', ACO, tubo([(-.290, y, .348), (-.290, y + .004, .385), (-.290, y + .035, .398), (-.290, y + h - .035, .398), (-.290, y + h - .004, .385), (-.290, y + h, .348)], .0085, 10, 4))
        g.cx('metal', '#aab4b5', .20, 1.655, .3515, .11, .016, .003, r=.001)
        for a, bb, c in ((.17, 1.42, '#a43c32'), (.08, 1.36, '#457f81'), (.235, 1.33, '#d49b39')):
            g.add('laca', c, cil(.016, .015, .007, 14), a, bb, .351, rx=PI / 2)
        g.cx('fosco', '#fff0c4', .14, .86, .3525, .115, .145, .0012, r=0, rz=-.10)
        g.cx('fosco', '#f7f4ec', .02, .92, .3522, .10, .13, .0012, r=0, rz=.06)
        g.solido('geladeira', 0, 0, .03, .70, 1.75, .66)
        g.add('trico', '#c9b48c', torno([(0, 0), (.13, 0), (.155, .10), (.16, .11), (.150, .115), (.125, .012), (0, .010)], 18), .14, 1.746, -.10)

    # ---- armários aéreos ----
    a = Peca('armarios_aereos')
    for i, (x, w) in enumerate(((8.05, .55), (8.62, .55), (10.0, .6), (10.62, .6), (11.24, .6))):
        aereo(a, x, w, 1 if i in (0, 2) else -1)
        a.solido('armario_aereo', x, 1.5, .17, w + .02, .70, .34)
    for x0, x1 in ((7.775, 8.895), (9.70, 11.54)):
        a.cx('laca', CREME, (x0 + x1) / 2, 1.478, .170, x1 - x0, .024, .330, r=.003, varia=0)
        a.cx('luz', '#ffe1b4', (x0 + x1) / 2, 1.4745, .250, x1 - x0 - .2, .004, .022, r=0)
    luzes += [('luz_abajur_bancada_1', 8.33, 1.42, .34), ('luz_abajur_bancada_2', 10.6, 1.42, .34)]
    # prateleira de canto com potes
    for y in (1.52, 1.84):
        a.add('madeira', MADEIRA, tampo(.44, .024, .26, .02, .005, 4), 11.77, y, .14)
    for i, (x, y, c) in enumerate(((11.66, 1.544, '#cfe0d8'), (11.77, 1.544, '#e8d7ac'), (11.88, 1.544, '#d99e86'), (11.70, 1.864, '#8fb0a6'), (11.85, 1.864, '#e8d7ac'))):
        a.add('laca', c, torno([(0, 0), (.042, 0), (.044, .006), (.044, .115), (.038, .122), (.038, .128), (.046, .130), (.046, .146), (.012, .150), (.014, .162), (0, .164)], 18), x, y, .15)

    # ---- sobre a bancada ----
    c = Peca('cozinha_objetos')
    with c.em(11.60, .90, .36):  # filtro de barro
        c.add('fosco', '#b5623c', torno([(0, 0), (.112, 0), (.120, .008), (.124, .200), (.132, .212), (.132, .236), (.124, .244), (.126, .440), (.134, .452), (.130, .470), (.060, .500), (.022, .508), (.018, .522), (.028, .540), (0, .548)], 32, ang=30))
        c.add('metal', LATAO, tubo([(-.080, .060, .092), (-.100, .060, .118), (-.106, .045, .124)], [.009, .008, .007], 8, 3)); c.cx('fosco', '#f5efe0', -.098, .070, .114, .010, .024, .010, r=.003, ry=-.7)
        c.solido('filtro_de_barro', 0, 0, 0, .26, .52, .26)
    c.add('laca', '#b8403a', torno([(0, 0), (.050, 0), (.054, .010), (.054, .190), (.036, .222), (.034, .250), (.040, .256), (.040, .282), (0, .288)], 22), 8.05, .90, .20)  # garrafa térmica
    c.add('fosco', '#26221f', tubo([(8.10, .95, .20), (8.135, .97, .20), (8.140, 1.06, .20), (8.095, 1.09, .20)], .007, 7, 4))
    c.solido('garrafa_termica', 8.05, .90, .20, .11, .28, .11)
    c.add('madeira', MEDIA, tampo(.36, .020, .25, .035, .006, 5), 8.42, .985, .055, rx=PI / 2 - .13)
    c.add('madeira', CLARA, caixa(.10, .20, .13, .012, 2), 10.05, .90, .15, rx=-.18)
    for i in range(5):
        c.cx('fosco', '#201d1b', 10.022 + (i % 3) * .028, 1.082 + (i // 3) * .008, .098 + (i // 3) * .045, .016, .085, .020, r=.005, rx=-.18)
    c.add('laca', '#d8c7a0', torno([(0, 0), (.055, 0), (.078, .060), (.060, .140), (.066, .155), (.060, .157), (.052, .140), (0, .02)], 20, ang=50), 8.68, .90, .17)
    for i in range(6):  # colheres de pau
        aa = i * 1.05
        c.add('madeira', CLARA, tubo([(8.68 + math.cos(aa) * .015, .93, .17 + math.sin(aa) * .015), (8.68 + math.cos(aa) * .060, 1.17 + (i % 3) * .02, .17 + math.sin(aa) * .040)], .0055, 6, 1))
        c.add('madeira', CLARA, esfera(.022, 8, 6, 1.4), 8.68 + math.cos(aa) * .064, 1.19 + (i % 3) * .02, .17 + math.sin(aa) * .042, s=(1, 1, .45))
    # ---- mesa de jantar ----
    m = Peca('mesa_de_jantar')
    with m.em(9.1, 0, 4.55):
        for i in (-1, 1):
            for j in (-1, 1):
                m.add('madeira', MEDIA, torno([(0, 0), (.022, 0), (.026, .02), (.030, .30), (.036, .52), (.028, .55), (.038, .58), (.038, .60), (.040, .70), (0, .70)], 14, ang=50), i * .76, 0, j * .39)
            m.cx('madeira', MEDIA, i * .76, .640, 0, .024, .090, .74, r=.005)
        for j in (-1, 1):
            m.cx('madeira', MEDIA, 0, .640, j * .39, 1.46, .090, .024, r=.005)
        m.add('madeira', '#c08a58', tampo(1.75, .036, 1.0, .07, .012, 8, 3), 0, .729, 0)
        # caminho de crochê caindo dos dois lados
        m.add('trico', '#f4ead6', pano([(-.506, .56), (-.512, .70), (-.505, .758), (-.480, .7675), (-.2, .7675), (.2, .7675), (.480, .7675), (.505, .758), (.512, .70), (.506, .56)], .40, 9, .0022, 3, 0, 2), -.05, 0, 0, ry=PI / 2, varia=0)
        # queijo canastra na tábua, com uma fatia tirada
        m.add('madeira', MEDIA, tampo(.36, .016, .25, .05, .005, 6), .47, .765, -.06)
        m.add('fosco', '#e8c06c', torno([(0, 0), (.088, 0), (.097, .010), (.099, .034), (.095, .058), (.082, .068), (0, .069)], 34, ang=60), .45, .781, -.06)
        m.add('fosco', '#f6e6b8', caixa(.060, .055, .032, .004), .585, .781, .000, ry=.5)
        # fruteira
        m.add('laca', '#7fa79f', torno([(0, 0), (.060, 0), (.062, .012), (.040, .022), (.090, .040), (.150, .088), (.156, .092), (.146, .092), (.088, .050), (0, .034)], 30, ang=50), -.05, .770, .10)
        for i, (fx, fz, fy, fc) in enumerate(((-.05, .035, .062, '#e2892f'), (.045, .055, .060, '#d9b23a'), (.050, -.045, .062, '#b7402f'), (-.045, -.050, .060, '#e2892f'), (0, 0, .120, '#c24b34'))):
            m.add('laca', fc, esfera(.042, 14, 9, .92), -.05 + fx, .772 + fy, .10 + fz)
            m.add('madeira', ESCURA, cil(.0015, .002, .012, 5, 0), -.05 + fx, .772 + fy + .036, .10 + fz)
        m.solido('mesa_jantar', 0, .69, 0, 1.75, .075, 1.0)
        for i in (-1, 1):
            for j in (-1, 1):
                m.solido('mesa_jantar_pe', i * .76, 0, j * .39, .08, .69, .08)
        m.solido('fruteira', -.05, .765, .10, .24, .10, .24)
    cad = Peca('cadeiras_cozinha')
    for i, (x, z, r) in enumerate(((8.65, 3.86, 0), (9.55, 3.83, 0), (8.6, 5.26, 2), (9.5, 5.29, 2), (10.24, 4.55, 3))):
        cadeira(cad, f'cadeira_cozinha_{i + 1}', x, z, r)
    # ---- cantos ----
    c.add('trico', '#c9707c', tampo(.74, .008, .46, .05, .003, 6), 11.45, 0, 5.10)
    for x in (11.62, 11.25):
        c.solido('tigelas_cozinha', x, 0, 5.1, .20, .07, .20)
    planta(c, leve, 11.55, 0, 6.48, .85, '#9cc27a', 15, ('fosco', '#b5623c'), .16, nome='planta_cozinha')
    with c.em(6.97, 0, 6.62):  # lixeira de inox com pedal
        c.add('metal', '#c3c7c7', torno([(0, 0), (.148, 0), (.150, .010), (.150, .400), (.146, .404), (0, .404)], 28)); c.add('fosco', '#2a2b2d', torno([(0, .404), (.154, .404), (.156, .418), (.140, .440), (.080, .462), (0, .468)], 28))
        c.cx('metal', ACO, 0, .008, .165, .07, .012, .05, r=.004); c.solido('lixeira', 0, 0, 0, .31, .46, .31)
    with c.em(11.985, 1.42, 3.62, 3):  # escorredor de panos e avental
        c.cx('madeira', MADEIRA, 0, 0, .006, .34, .05, .018, r=.005)
        for q in (-.12, 0, .12):
            c.add('metal', LATAO, tubo([(q, .022, .012), (q, .018, .045), (q, .040, .052)], .004, 6, 3))
        t = np.linspace(-.5, .5, 13); v = np.linspace(0, 1, 9)
        X = t[None] * (.05 + .30 * v[:, None] ** .8); Y = np.repeat(-.60 * v[:, None], 13, 1); Z = .045 + .018 * np.sin(t[None] * 15 + 1) * v[:, None]
        c.add('tecido', '#5d8487', malha(np.stack([X, Y, Z], -1), np.stack([X, Y], -1), ang=80, vira=True), -.12, .02, 0)
    return dict(cozinha_bancada=b, fogao=f, geladeira_branca=g, armarios_aereos=a, cozinha_objetos=c, mesa_de_jantar=m, cadeiras_cozinha=cad)


def cama(p, nome, x, z, r, w, l, topo, cor_mad, estilo, colcha_cor, manta_cor, travesseiros, pe):
    """Cama com estrado, colchão arredondado, lençol virado, edredom caído e travesseiros. Cabeceira em -Z."""
    with p.em(x, F2, z, r):
        zc = -l / 2 - .035
        if estilo == 'estofada':
            for i in (-1, 1):
                p.cx('madeira', cor_mad, i * (w / 2 + .010), 0, zc, .055, 1.12, .060, r=.008, s=2, fio=1)
            p.cx('madeira', cor_mad, 0, 1.075, zc, w + .10, .055, .080, r=.014, s=3)
            p.cx('madeira', cor_mad, 0, .30, zc - .010, w, .78, .030, r=.003)
            for i in range(6):  # gomos verticais
                p.cx('tecido', '#d8b99a', (i - 2.5) * w / 6, .46, zc + .025, w / 6 - .004, .60, .065, r=.030, s=1, div=1, fofo=(0, 0, .010))
        else:
            for i in (-1, 1):
                p.add('madeira', cor_mad, torno([(0, 0), (.022, 0), (.028, .03), (.028, .86), (.020, .88), (.032, .91), (.024, .945), (0, .955)], 14, ang=50), i * (w / 2 + .005), 0, zc)
            for yy, hh in ((.80, .085), (.58, .045), (.30, .14)):
                p.cx('madeira', cor_mad, 0, yy, zc, w, hh, .026, r=.008, s=2)
            for i in range(7):
                p.cx('madeira', cor_mad, (i - 3) * w / 7.6, .60, zc, .034, .21, .014, r=.004, fio=1)
        zp = l / 2 + .030
        hp = .50 if pe else .30
        for i in (-1, 1):
            p.cx('madeira', cor_mad, i * (w / 2 - .005), 0, zp, .055, hp, .050, r=.008, s=2, fio=1)
            p.cx('madeira', cor_mad, i * (w / 2 + .004), .140, 0, .030, .150, l + .02, r=.006)
        p.cx('madeira', cor_mad, 0, .140, zp, w, .150, .030, r=.006)
        if pe:
            p.cx('madeira', cor_mad, 0, .440, zp, w, .055, .032, r=.012, s=2)
        p.cx('tecido', '#efe8da', 0, .270, 0, w - .04, topo - .290, l - .02, r=.065, s=5, div=3, fofo=(.004, .006, .004), varia=0)
        p.add('tecido', '#efe8da', tubo(np.array([(q[0], topo - .055, q[1]) for q in contorno(w - .035, l - .015, .06, 5)])[np.r_[0:20, 0]], .006, 5, 1, ponta=False))
        cab = l * .27
        p.add('colcha', colcha_cor, coberta(w - .03, l - (.0 if not pe else .03), topo - .014, .235, not pe, 26, 24, .020, 3, cab), varia=0)
        # virada do lençol sobre o edredom
        zl = -l / 2 + cab
        p.add('tecido', '#fbf6ec', pano([(-w / 2 - .035, topo - .20), (-w / 2 - .030, topo - .05), (-w / 2 + .02, topo + .008), (-w / 4, topo + .018), (0, topo + .021), (w / 4, topo + .018), (w / 2 - .02, topo + .008), (w / 2 + .030, topo - .05), (w / 2 + .035, topo - .20)], .24, 9, .0035, 5, .006, 7), 0, 0, zl + .10, varia=0)
        if manta_cor:
            zm = l / 2 - .42
            cam = [(-w / 2 - .055, topo - .215), (-w / 2 - .048, topo - .06), (-w / 2 + .01, topo + .010), (-w / 4, topo + .024), (0, topo + .027), (w / 4, topo + .024), (w / 2 - .01, topo + .010), (w / 2 + .048, topo - .06), (w / 2 + .055, topo - .215)]
            p.add('trico', manta_cor, pano(cam, .46, 12, .005, 5, .004, 9), 0, 0, zm, varia=0)
        for tx, tz, tw, th, td, incl, cor in travesseiros:
            p.add('tecido', cor, almofada(tw, th, td, 11, .07, .007, .0035), tx, topo - .012, tz, rx=incl, varia=.02)
        p.solido(nome, 0, 0, 0, w, topo, l)
        p.solido(f'{nome}_cabeceira', 0, 0, zc, w + .08, 1.12 if estilo == 'estofada' else .93, .07)
        if pe:
            p.solido(f'{nome}_pe', 0, 0, zp, w + .04, .495, .05)


def quarto_casal(leve, luzes):
    c = Peca('cama_de_casal')
    cama(c, 'cama_casal', 3.5, 4.85, 3, 1.60, 1.96, .555, MEDIA, 'estofada', '#c4705c', '#e9dcc0',
         [(-.38, -.73, .62, .19, .42, -.42, '#fbf6ec'), (.38, -.73, .62, .19, .42, -.42, '#fbf6ec'), (-.33, -.55, .46, .17, .40, -.62, '#86aca2'), (.33, -.55, .46, .17, .40, -.62, '#86aca2')], False)
    m = Peca('quarto_casal_moveis')
    for i, z in enumerate((3.72, 5.98)):
        comoda(m, f'criado_mudo_{i + 1}', 4.30, z, 3, .45, .50, .40, F2, MADEIRA, 2, 1)
    abajur(m, 4.33, F2 + .5, 3.72, '#7fa9a0', luzes, 'luz_abajur_casal'); abajur(m, 4.33, F2 + .5, 6.05, '#7fa9a0', luzes, 'luz_abajur_casal_2')
    livro(m, 4.25, F2 + .5, 5.88, '#4d7f8c', 1.2); m.add('metal', LATAO, tubo([(4.18, F2 + .531, 5.86), (4.22, F2 + .533, 5.90), (4.27, F2 + .531, 5.86)], .0015, 4, 3))
    roupeiro(m, 'guarda_roupa', 1.05, 2.80, 0, 1.90, 2.10, .55, F2, CLARA, 4)
    # sobre o guarda-roupa: caixa e mala no fundo, com a frente livre para o petisco dourado
    m.cx('fosco', '#cda678', .42, F2 + 2.1, 2.68, .42, .20, .28, r=.004); m.cx('fosco', '#b98f61', .42, F2 + 2.255, 2.68, .43, .050, .29, r=.004)
    comoda(m, 'comoda_quarto', 2.0, 6.74, 2, 1.30, .82, .44, F2, CLARA, 3, 2)
    with m.em(2.38, F2 + .82, 6.72, 2):  # bandeja com perfumes
        m.add('metal', LATAO, torno([(0, 0), (.115, 0), (.125, .012), (.121, .012), (.112, .004), (0, .004)], 26, ang=50))
        for a, b, h, cc in ((-.045, .01, .085, '#d99e86'), (.035, .035, .11, '#8fb0a6'), (.03, -.04, .07, '#e8d7ac')):
            m.add('laca', cc, torno([(0, 0), (.022, 0), (.024, .005), (.024, h * .7), (.010, h * .8), (.010, h * .86), (.014, h * .87), (.014, h), (0, h)], 14), a, .004, b)
    # cadeira com cobertores dobrados: degrau da Zilu até o guarda-roupa
    with m.em(0, 0, 0):
        cadeira(m, 'cadeira_quarto_base', .345, 3.46, 1, F2, MEDIA, '#d8b99a')
        quente(m, .345, F2 + .474, 3.46, .385, .272, ('#cf8f76', '#efe3cb', '#7fa39b', '#efe3cb'))
        COLISORES.pop('cadeira_quarto_base')
        m.solido('cadeira_quarto', .345, F2, 3.46, .42, .75, .43)
        m.solido('cadeira_quarto_encosto', .11, F2 + .75, 3.46, .07, .16, .40)
    m.add('trico', '#e3d3b4', tampo(1.10, .012, 1.70, .04, .004, 5), 1.75, F2, 4.85, varia=0)
    for q in (-.62, -.50, .50, .62):
        m.cx('trico', '#c98a6e', 1.75, F2 + .0118, 4.85 + q, 1.08, .0016, .045, r=0)
    m.solido('tapete_casal', 1.75, F2, 4.85, 1.10, .013, 1.70)
    planta(m, leve, .36, F2, 6.60, .80, '#86b56c', 14, ('laca', '#d8c7a8'), .15, nome='planta_casal')
    return dict(cama_de_casal=c, quarto_casal_moveis=m)


def corredor(leve, luzes):
    m = Peca('corredor_moveis')
    comoda(m, 'comoda_corredor', 9.6, .235, 0, 1.10, .78, .36, F2, MADEIRA, 2, 2)
    m.add('laca', '#4d7f8c', torno([(0, 0), (.048, 0), (.054, .008), (.092, .080), (.088, .130), (.046, .205), (.034, .245), (.048, .275), (.044, .277), (.028, .245), (0, .20)], 26, liso=2, ang=70), 9.92, F2 + .78, .22)
    for i in range(9):  # galhos secos no vaso
        a = i * 2.4
        m.add('madeira', CLARA, tubo([(9.92, F2 + 1.0, .22), (9.92 + math.cos(a) * .05, F2 + 1.20, .22 + math.sin(a) * .03), (9.92 + math.cos(a) * (.11 + .02 * (i % 3)), F2 + 1.34 + .03 * (i % 4), .23 + math.sin(a) * .06)], [.003, .0015], 4, 3))
        m.add('fosco', '#e6c98c', esfera(.013, 8, 6, 2.2), 9.92 + math.cos(a) * (.11 + .02 * (i % 3)), F2 + 1.35 + .03 * (i % 4), .23 + math.sin(a) * .06)
    m.solido('vaso_corredor', 9.92, F2 + .78, .22, .16, .26, .16)
    quadro(m, 9.6, F2 + 1.62, 0, 0, .44, .44, 5)
    # passadeira: aproveita a barra do desenho do tapete da sala
    g = tampo(3.40, .010, .62, .02, .003, 3, 2)
    uv = np.stack([(.5 + g[0][:, 0] / 3.40 * .97), (.5 - g[0][:, 2] / .62 * .36)], -1)
    m.add('tapete', '#f3e4d2', (g[0], g[1], uv[g[1]], g[3]), 8.6, F2 + .001, 1.72, varia=0)
    m.solido('passadeira', 8.6, F2, 1.72, 3.40, .012, .62)
    planta(m, leve, 11.60, F2, 2.0, .70, '#7fa86a', 18, ('laca', '#c9d3c4'), .14, 'espada', nome='planta_corredor')
    return dict(corredor_moveis=m)


def banheiro(leve, luzes):
    m, vi = Peca('banheiro_loucas'), Peca('box_de_vidro')
    # ---- vaso sanitário: bacia oval em curva contínua, assento, tampa e caixa acoplada ----
    with m.em(4.98, F2, 4.35, 1):
        def oval(w, d, y, z, n=9):  # frente mais longa que as costas
            c = contorno(w, d, n=n, e=.92)
            c[:, 1] = np.where(c[:, 1] > 0, c[:, 1] * 1.16, c[:, 1] * .88)
            return np.stack([c[:, 0], np.full(len(c), y), c[:, 1] + z], -1)
        m.add('laca', LOUCA, casca([oval(*q) for q in ((.235, .420, 0, .060), (.240, .425, .012, .060), (.215, .390, .040, .055), (.190, .340, .120, .040), (.205, .350, .200, .045), (.275, .400, .285, .075),
                                                      (.345, .450, .350, .100), (.366, .470, .382, .110), (.368, .472, .396, .110), (.356, .460, .402, .110))], ang=70), varia=0)
        m.add('laca', '#fbfaf5', casca([oval(*q) for q in ((.360, .452, .402, .112), (.372, .466, .406, .112), (.374, .468, .418, .112), (.366, .460, .424, .112))], ang=50), varia=0)
        m.add('laca', '#fbfaf5', casca([oval(*q) for q in ((.362, .450, .425, .108), (.372, .462, .428, .108), (.372, .462, .438, .108), (.340, .430, .446, .108), (.200, .260, .4495, .108))], ang=60), varia=0)
        m.cx('laca', LOUCA, 0, .355, -.215, .375, .372, .170, r=.040, s=5, div=1, fofo=(.003, 0, .006), varia=0)
        m.add('laca', LOUCA, tampo(.392, .040, .188, .040, .012, 7, 4), 0, .725, -.213, varia=0)
        m.cx('laca', LOUCA, 0, .200, -.170, .200, .180, .200, r=.05, s=4, varia=0)
        m.add('metal', ACO, cil(.021, .021, .006, 20), 0, .7645, -.213)
        for i in (-1, 1):
            m.add('metal', ACO, cil(.010, .010, .018, 10), i * .075, .425, -.090)
        m.solido('vaso_caixa', 0, 0, -.215, .392, .765, .188)
        m.solido('vaso_assento', 0, 0, .10, .37, .448, .46)
    # ---- pia com espelho ----
    with m.em(7.0, F2, 3.35, 3):
        m.cx('madeira', ESCURA, 0, 0, -.02, .84, .10, .36, r=0)
        m.cx('madeira', CLARA, 0, .10, -.004, .90, .658, .415, r=.004)
        m.cx('madeira', ESCURA, 0, .115, .200, .87, .630, .008, r=0)
        for i in (-1, 1):
            m.cx('madeira', CLARA, i * .2215, .120, .211, .438, .622, .018, r=.003, fio=1)
            almofadado(m, 'madeira', CLARA, i * .2215, .165, .2195, .340, .532)
            puxador(m, i * .035, .50, .220, .12, ACO)
        m.add('granito', '#ffffff', tampo(.96, .034, .470, .008, .005, 3), 0, .761, .004, varia=0)
        m.cx('granito', '#ffffff', 0, .795, -.224, .96, .075, .014, r=.003, varia=0)
        cuba = [anel(.215, .215, .796, n=9, e=1), anel(.300, .260, .812, n=9, e=.95), anel(.400, .325, .868, n=9, e=.9), anel(.422, .345, .902, n=9, e=.88), anel(.412, .335, .908, n=9, e=.88), anel(.385, .308, .896, n=9, e=.9), anel(.280, .220, .828, n=9, e=.95), anel(.050, .050, .812, n=9, e=1)]
        m.add('laca', LOUCA, casca(cuba, ang=70), 0, 0, .030, varia=0)
        m.add('metal', ACO, cil(.021, .021, .004, 16), 0, .812, .030)
        m.add('metal', ACO, torno([(0, 0), (.026, 0), (.026, .006), (.017, .012), (.016, .150), (0, .150)], 16), 0, .795, -.180)
        m.add('metal', ACO, tubo([(0, .93, -.180), (0, .985, -.175), (0, 1.005, -.135), (0, .990, -.090), (0, .968, -.080)], .0105, 10, 5))
        m.add('metal', ACO, tubo([(0, .948, -.180), (0, .985, -.205), (0, 1.010, -.215)], [.007, .005], 8, 3))
        m.solido('pia_banheiro', 0, 0, 0, .96, .795, .46)
        m.solido('cuba_banheiro', 0, .795, .03, .38, .110, .32)
        # copo com escovas e saboneteira
        m.add('laca', '#e7b9b4', torno([(0, 0), (.026, 0), (.030, .085), (.026, .085), (.023, .006), (0, .006)], 16), -.36, .795, -.10)
        m.add('laca', '#cfe0d8', torno([(0, 0), (.040, 0), (.050, .016), (.046, .016), (.036, .006), (0, .006)], 16), -.36, .795, .07)
        for i, c in enumerate(('#4d7f8c', '#c9707c')):
            m.add('laca', c, tubo([(-.36 + (i - .5) * .02, .81, -.10), (-.36 + (i - .5) * .05, .965, -.10 + i * .01)], .0035, 6, 1))
        m.add('laca', '#f3e6d2', caixa(.055, .020, .035, .009, 3), -.36, .802, .07)
        # moldura do espelho, espelho e luz
        z = -.222
        for s in (-1, 1):
            m.cx('madeira', CLARA, s * .400, 1.150, z, .044, .860, .030, r=.008, s=2, fio=1)
        for y in (1.150, 1.966):
            m.cx('madeira', CLARA, 0, y, z, .760, .044, .030, r=.008, s=2)
        m.add('espelho', '#eef2f2', quad((-.380, 1.190, z + .004), (.760, 0, 0), (0, .780, 0)), varia=0)
        m.cx('metal', LATAO, 0, 2.060, z + .015, .46, .030, .050, r=.006); m.add('luz', '#ffe9cc', tubo([(-.215, 2.050, z + .055), (.215, 2.050, z + .055)], .020, 12, 1), varia=0)
    luzes.append(('luz_abajur_espelho', 6.95, F2 + 2.05, 3.35))
    # ---- toalha na barra ----
    with m.em(7.23, F2, 4.28, 3):
        for s in (-1, 1):
            m.add('metal', ACO, cil(.018, .014, .010, 14), s * .29, 1.30, 0, rx=PI / 2); m.add('metal', ACO, tubo([(s * .29, 1.30, .006), (s * .29, 1.30, .070)], .007, 8, 1))
        m.add('metal', ACO, tubo([(-.31, 1.30, .070), (.31, 1.30, .070)], .008, 10, 1))
        m.add('trico', '#71b3ad', pano([(.052, .84), (.050, 1.10), (.055, 1.285), (.070, 1.314), (.086, 1.285), (.094, 1.05), (.104, .68)], .42, 16, .007, 5, 0, 4), ry=-PI / 2, varia=0)
        m.add('tecido', '#f3ead8', pano([(.1005, .80), (.1055, .735)], .42, 16, .007, 4, .006, 4), ry=-PI / 2, varia=0)
    # ---- box ----
    with m.em(5.35, F2, 6.25), vi.em(5.35, F2, 6.25):
        m.add('laca', '#f1f1ed', casca([anel(1.36, 1.40, 0, .01, 3), anel(1.36, 1.40, .054, .01, 3), anel(1.35, 1.39, .060, .01, 3), anel(1.26, 1.30, .060, .03, 3), anel(1.24, 1.28, .034, .03, 3), anel(.10, .10, .028, .02, 3, x=-.30, z=.35)], ang=35), varia=0)
        m.add('metal', ACO, tampo(.12, .004, .12, .01, .001, 3), -.30, .028, .35)
        for q in range(4):
            m.cx('fosco', '#3a3c3d', -.30, .032, .35 + (q - 1.5) * .022, .085, .001, .006, r=0)
        m.solido('box_base', 0, 0, 0, 1.36, .06, 1.40)
        for x, z, w, r in ((-.335, -.690, .67, 0), (.670, .005, 1.39, 1)):
            vi.add('vidro_box', '#ffffff', caixa(w, 1.88, .008, .001), x, .065, z, ry=r * PI / 2, varia=0)
            m.cx('metal', ACO, x, .058, z, w, .018, .024, r=.003, ry=r * PI / 2); m.cx('metal', ACO, x, 1.940, z, w, .026, .028, r=.004, ry=r * PI / 2)
            m.solido('box_vidro', x, .06, z, w if r == 0 else .03, 1.90, .03 if r == 0 else w)
        m.cx('metal', ACO, .335, 1.940, -.690, .67, .026, .028, r=.004)
        for x, z in ((.670, -.690), (-.668, -.690), (.670, .688)):
            m.cx('metal', ACO, x, .055, z, .026, 1.905, .026, r=.004, fio=1)
        # porta do box, entreaberta para dentro
        with m.em(.655, 0, -.690, ry=-1.95), vi.em(.655, 0, -.690, ry=-1.95):
            vi.add('vidro_box', '#ffffff', caixa(.60, 1.85, .007, .001), .315, .075, 0, varia=0)
            for z in (-.012, .012):
                m.add('metal', ACO, tubo([(.56, .92, z * .4), (.56, .92, z * 3.4), (.56, 1.12, z * 3.4), (.56, 1.12, z * .4)], .007, 8, 2))
            for y in (.30, 1.68):
                m.cx('metal', ACO, .025, y, 0, .05, .07, .020, r=.003)
        # chuveiro de haste, ducha redonda, registros e prateleira
        m.add('metal', ACO, tubo([(-.680, 1.98, .15), (-.60, 2.02, .15), (-.44, 2.02, .15), (-.38, 1.985, .15), (-.38, 1.945, .15)], .0095, 10, 5))
        m.add('metal', ACO, torno([(0, 0), (.095, 0), (.100, .006), (.092, .014), (.022, .026), (.016, .045), (0, .045)], 30), -.38, 1.905, .15)
        m.add('fosco', '#54585a', cil(.082, .082, .001, 24, 0), -.38, 1.9035, .15)
        for y, r in ((1.12, .030), (1.32, .024)):
            m.add('metal', ACO, torno([(0, 0), (r * 1.4, 0), (r * 1.4, .006), (r * .7, .012), (r * .7, .030), (r, .034), (r, .052), (0, .054)], 20), -.680, y, .15, rz=-PI / 2)
            m.cx('metal', ACO, -.622, y - .006, .15, .010, .012, r * 2.6, r=.003)
        m.add('vidro_box', '#ffffff', tampo(.13, .008, .40, .02, .002, 4), -.612, 1.02, .52, varia=0)
        for z, h, r, c in ((.40, .19, .028, '#d99e86'), (.49, .16, .030, '#7fa79f'), (.60, .21, .026, '#e8d7ac')):
            m.add('laca', c, torno([(0, 0), (r, 0), (r * 1.06, .006), (r * 1.06, h * .72), (r * .42, h * .82), (r * .42, h * .86), (r * .6, h * .87), (r * .6, h), (0, h)], 16), -.615, 1.028, z)
    # ---- tapete, cesto de papel e canto da caixa de areia ----
    m.cx('trico', '#7fa9a0', 6.10, F2, 3.42, .78, .017, .50, r=.008, s=2, varia=0)
    m.solido('tapete_banheiro', 6.10, F2, 3.42, .78, .018, .50)
    m.add('metal', ACO, tubo([(4.672, F2 + .70, 4.78), (4.735, F2 + .70, 4.78), (4.735, F2 + .70, 4.92)], .006, 8, 1)); m.add('fosco', '#faf7ef', cil(.052, .052, .10, 20), 4.735, F2 + .70, 4.80, rx=PI / 2)
    m.add('trico', '#e7a7a5', tampo(.62, .009, .76, .05, .003, 6), 6.62, F2, 5.05, varia=0)  # tapetinho sob a caixa rosa
    for z in (-.33, .33):
        m.cx('trico', '#f6e3d6', 6.62, F2 + .0088, 5.05 + z, .58, .0012, .018, r=0)
    m.solido('caixa_de_areia', 6.62, F2, 5.05, .45, .10, .56)
    with m.em(7.23, F2, 5.05, 3):  # prateleira com gancho da pazinha, placa e potes
        m.add('madeira', CLARA, tampo(.52, .022, .15, .015, .005, 4), 0, .92, .075)
        for s in (-1, 1):
            m.add('metal', LATAO, tubo([(s * .20, .80, .004), (s * .20, .905, .012), (s * .20, .917, .11)], .005, 6, 3))
        m.add('laca', '#e58fa0', torno([(0, 0), (.055, 0), (.062, .010), (.062, .130), (.056, .136), (.058, .142), (.058, .158), (.012, .164), (.014, .176), (0, .178)], 20), -.15, .942, .075)
        m.add('trico', '#d9c199', torno([(0, 0), (.070, 0), (.080, .010), (.086, .085), (.080, .088), (.072, .014), (0, .012)], 18), .06, .942, .078)
        for k in range(3):
            m.add('tecido', ('#f3ead8', '#e7a7a5', '#cfe0d8')[k], torno([(0, 0), (.022, 0), (.026, .02), (.026, .09), (.020, .10), (0, .10)], 12), .035 + k * .026, .952, .070 + (k % 2) * .025)
        quadro(m, .0, 1.42, 0, 0, .24, .24, 3, CLARA, .025)
    return dict(banheiro_loucas=m), dict(box_de_vidro=vi)


def quarto_solteiro(leve, luzes):
    c = Peca('cama_de_solteiro')
    cama(c, 'cama_solteiro', 11.44, 5.80, 2, 1.0, 1.96, .570, CLARA, 'ripada', '#5c9488', '#e3b35f', [(0, -.74, .62, .19, .40, -.42, '#fbf6ec'), (.02, -.55, .40, .16, .36, -.60, '#d99e86')], True)
    m = Peca('quarto_solteiro_moveis')
    with m.em(7.70, F2, 4.70, 1):  # escrivaninha
        for i in (-1, 1):
            if i < 0:
                for j in (-1, 1):
                    m.add('madeira', ESCURA, cil(.015, .023, .715, 12), i * .61, 0, j * .24)
        m.cx('madeira', MADEIRA, -.10, .635, -.24, 1.04, .075, .020, r=.004)
        m.add('madeira', MADEIRA, tampo(1.35, .030, .62, .022, .008, 5, 3), 0, .717, 0)
        m.cx('madeira', MADEIRA, .45, .055, 0, .40, .664, .53, r=.005, fio=1); m.cx('madeira', ESCURA, .45, 0, -.01, .36, .06, .46, r=0)
        m.cx('madeira', ESCURA, .45, .075, .262, .375, .625, .010, r=0)
        for y, h in ((.080, .275), (.361, .165), (.532, .165)):
            m.cx('madeira', MADEIRA, .45, y, .274, .372, h, .018, r=.004, s=2); botao(m, .45, y + h / 2, .283)
        m.solido('escrivaninha', 0, .69, 0, 1.35, .057, .62)
        m.solido('escrivaninha_gavetas', .45, 0, 0, .40, .69, .53)
        for j in (-1, 1):
            m.solido('escrivaninha_pe', -.61, 0, j * .24, .05, .69, .05)
        # monitor, teclado, mouse e luminária
        m.add('laca', '#1b1c1f', tampo(.22, .010, .17, .03, .003, 6), 0, .747, -.13); m.add('laca', '#1b1c1f', tubo([(0, .755, -.16), (0, .86, -.175), (0, .97, -.165)], [.016, .013, .013], 10, 3))
        m.cx('laca', '#141518', 0, .865, -.150, .620, .365, .024, r=.007, s=2); m.add('tela', '#0b1418', quad((-.302, .880, -.1375), (.604, 0, 0), (0, .338, 0)), varia=0)
        m.solido('monitor', 0, .747, -.15, .62, .485, .06)
        m.cx('laca', '#2a2b2f', 0, .747, .100, .400, .016, .135, r=.005, s=2)
        for a in range(4):
            for b in range(12):
                m.cx('fosco', '#3b3d42', -.176 + b * .032, .7615, .056 + a * .029, .027, .005, .024, r=0)
        m.add('laca', '#2a2b2f', esfera(.032, 12, 8, .55), .28, .752, .10, s=(.85, 1, 1.35))
        livro(m, .48, .747, -.10, '#9c3d33', .15); livro(m, .47, .775, -.10, '#4d7447', -.1); livro(m, .48, .803, -.10, '#d39d4a', .3)
    with m.em(7.37, F2, 4.70, 1):  # prateleiras com livros
        for y, x, l in ((1.42, 0, 1.0), (1.76, .12, .76)):
            m.add('madeira', MADEIRA, tampo(l, .024, .20, .008, .005, 3), x, y, .10)
            for s in (-1, 1):
                m.add('metal', FERRO, tubo([(x + s * l * .38, y - .10, .004), (x + s * l * .38, y - .006, .010), (x + s * l * .38, y - .004, .15)], .005, 6, 3))
        lombadas(m, -.46, 1.444, .10, 14, .46); lombadas(m, .20, 1.444, .10, 7, .24); lombadas(m, -.18, 1.784, .10, 8, .30)
        planta(m, leve, .36, 1.784, .10, .24, '#9cc27a', 13, ('laca', '#e6ddc8'), .050)
        m.add('laca', '#d0a567', esfera(.05, 16, 10), .08, 1.50, .10)
    cadeira(m, 'cadeira_escrivaninha', 8.35, 4.70, 3, F2, CLARA, '#5c9488')
    roupeiro(m, 'guarda_roupa_solteiro', 11.10, 2.80, 0, 1.66, 2.10, .55, F2, '#c9a574', 3)
    comoda(m, 'comoda_solteiro', 9.35, 6.74, 2, 1.20, .78, .44, F2, '#c9a574', 3, 2)
    abajur(m, 9.78, F2 + .78, 6.74, '#d0a567', luzes, 'luz_abajur_solteiro')
    # tapete redondo de tricô
    for r_, c_ in ((.75, '#35566b'), (.62, '#e2a94f'), (.52, '#35566b'), (.20, '#e9dcc0')):
        m.add('trico', c_, torno([(0, .0115 + (.75 - r_) * .004), (r_ - .004, .0115 + (.75 - r_) * .004), (r_, .006), (r_, 0)], 44, ang=50), 9.90, F2, 4.90, varia=0)
    m.solido('tapete_solteiro', 9.90, F2, 4.90, 1.30, .013, 1.30)
    # ---- arranhador ----
    a, S = Peca('arranhador'), '#d3bd9a'
    with a.em(7.75, F2, 6.50):
        a.cx('trico', S, 0, 0, 0, .56, .055, .50, r=.022, s=3, varia=0)
        for x, z, h in ((-.17, .10, .50), (.15, -.10, 1.00)):
            a.add('fosco', '#b98a54', cil(.040, .040, h, 14, 0), x, .05, z)
            n = int(h / .013)
            t = np.linspace(0, TAU * n, n * 7)  # corda de sisal enrolada de verdade
            hel = np.stack([.0425 * np.cos(t), .058 + (h - .012) * t / t[-1], .0425 * np.sin(t)], -1)
            a.add('tecido', '#cfa56c', tubo(hel, .0068, 3, 1, ponta=False), x, 0, z, varia=0)
        a.cx('trico', S, -.13, .548, .08, .31, .052, .35, r=.024, s=4, div=2, varia=0); a.cx('trico', S, .12, 1.048, -.05, .35, .052, .39, r=.024, s=4, div=2, varia=0)
        a.add('tecido', '#efe4cc', tubo([(.24, 1.05, .10), (.243, .95, .105), (.24, .86, .10)], .002, 4, 2)); a.add('trico', '#e58fa0', esfera(.032, 14, 9), .24, .83, .10)
        a.solido('arranhador_base', 0, 0, 0, .56, .055, .50)
        a.solido('arranhador_baixo', -.13, .548, .08, .31, .052, .35); a.solido('arranhador_alto', .12, 1.048, -.05, .35, .052, .39)
        a.solido('arranhador_haste_1', -.17, .055, .10, .09, .493, .09); a.solido('arranhador_haste_2', .15, .055, -.10, .09, .993, .09)
    # cesto de brinquedos, tigela e cabide
    with m.em(8.35, F2, 6.62):
        m.add('trico', '#c9a06a', torno([(0, 0), (.150, 0), (.170, .020), (.185, .200), (.192, .215), (.180, .220), (.165, .040), (0, .030)], 24)); m.solido('cesto_brinquedos', 0, 0, 0, .36, .21, .36)
        for q, (bx, bz, by, bc, br) in enumerate(((-.05, .03, .15, '#c9707c', .062), (.07, -.02, .16, '#4d7f8c', .058), (.0, -.08, .17, '#e2a94f', .052), (.02, .08, .19, '#efe4cc', .048))):
            m.add('trico', bc, esfera(br, 14, 9), bx, by, bz)
    m.add('trico', '#e7a7a5', tampo(.34, .006, .34, .16, .002, 8), 8.0, F2, 3.2)
    m.solido('tigela_solteiro', 8.0, F2, 3.2, .20, .07, .20)
    return dict(cama_de_solteiro=c, quarto_solteiro_moveis=m, arranhador=a)


def constroi():
    folhas, luzes = Peca('folhagens'), []
    fixos = {}
    for f in (sala, cozinha, corredor, quarto_casal, quarto_solteiro):
        fixos |= f(folhas, luzes)
    a, b = banheiro(folhas, luzes)
    return fixos | a, b | dict(folhagens=folhas), luzes
