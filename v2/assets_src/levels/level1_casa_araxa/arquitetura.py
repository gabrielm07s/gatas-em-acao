"""Fase 1: paredes, pisos, janelas, portas, escada, luminárias e quadros. Planta da v1, sem o bloco entre a porta e a sala."""
from kit import *  # noqa: F403

W, D, F2, TOPO, TH = 12, 7, 2.9, 5.6, .14
H1 = 2.7
VAO = dict(x0=1.2, x1=5.65, z1=1.15)  # abertura da escada na laje
ESC = dict(x0=1.6, passo=.27, sobe=F2 / 16, n=15, z1=1.15)
BRANCO, ESCURA, MEDIA, MADEIRA, CLARA = '#f3efe6', '#3d2416', '#6b3f22', '#8a5a34', '#b98452'
LATAO, ACO, FERRO = '#c9a35c', '#dbd5ca', '#2c2b2d'
PAREDE = dict(sala='#f0e7d8', cozinha='#e8e6d6', corredor='#f1ebe0', quarto_casal='#e8d2c4', banheiro='#eef1ec', quarto_solteiro='#c9dad6', fora='#ead9b4')
RODAPE = [(0, 0), (.016, 0), (.016, .070), (.012, .078), (.010, .088), (.004, .096), (0, .096)]
SANCA = [(0, 0), (0, -.085), (.010, -.085), (.014, -.066), (.030, -.040), (.052, -.024), (.056, -.012), (.066, -.010), (.066, 0)]
GUARN = [(0, 0), (.012, 0), (.016, .006), (.016, .045), (.021, .052), (.021, .066), (.014, .072), (0, .072)]
FRENTE = {(0, 1): 0, (1, 0): 1, (0, -1): 2, (-1, 0): 3}


def quad(o, u, v, uv0=(0, 0)):
    """Retângulo com canto em o e lados u e v. A normal é u x v e a UV segue o mundo."""
    o, u, v = (np.array(q, float) for q in (o, u, v))
    lu, lv = np.linalg.norm(u), np.linalg.norm(v)
    uv = np.array([[0, 0], [lu, 0], [lu, lv], [0, lv]]) + uv0
    f = np.array([[0, 1, 2], [0, 2, 3]])
    return geo([o, o + u, o + u + v, o + v], f, uv[f])


def parede(p, eixo, pos, a, b, y0, y1, vaos, lados, bloco):
    """Parede de TH m no plano pos. vaos: (a, b, y0, y1). lados: {-1 ou 1: [(a, b, cor, faixa)]}, faixa = (altura, material, cor)."""
    def pt(u, y, s):
        q = pos + s * TH / 2
        return (u, y, q) if eixo == 'x' else (q, y, u)
    for s, trechos in lados.items():
        for t0, t1, cor, faixa in trechos:
            us = sorted({t0, t1, *(q for v in vaos for q in v[:2] if t0 < q < t1)})
            ys = sorted({y0, y1, *([y0 + faixa[0]] if faixa else []), *(y0 + q for v in vaos for q in v[2:] if y0 < y0 + q < y1)})
            for u0, u1 in zip(us, us[1:]):
                for h0, h1 in zip(ys, ys[1:]):
                    if any(v[0] <= u0 and u1 <= v[1] and y0 + v[2] <= h0 + 1e-6 and h1 <= y0 + v[3] + 1e-6 for v in vaos):
                        continue
                    mat, c = (faixa[1], faixa[2]) if faixa and h1 <= y0 + faixa[0] + 1e-6 else ('reboco', cor)
                    # a face precisa olhar para o lado s: troca o sentido de u conforme o eixo
                    if (s > 0) == (eixo == 'x'):
                        p.add(mat, c, quad(pt(u0, h0, s), np.subtract(pt(u1, h0, s), pt(u0, h0, s)), (0, h1 - h0, 0), (u0, h0 - y0)), varia=0)
                    else:
                        p.add(mat, c, quad(pt(u1, h0, s), np.subtract(pt(u0, h0, s), pt(u1, h0, s)), (0, h1 - h0, 0), (-u1, h0 - y0)), varia=0)
    for u0, u1, h0, h1 in vaos:  # requadro
        for (ua, ub, ya, yb) in ((u0, u0, h0, h1), (u1, u1, h1, h0), (u0, u1, h1, h1), (u1, u0, h0, h0)):
            A, B, C = pt(ua, y0 + ya, -1), pt(ub, y0 + yb, -1), pt(ua, y0 + ya, 1)
            if (ua, ya) == (ub, yb) or (h0 == 0 and ya == yb == 0):
                continue
            g = quad(A, np.subtract(B, A), np.subtract(C, A))
            centro = np.array(pt((u0 + u1) / 2, y0 + (h0 + h1) / 2, 0))
            if ((centro - g[0].mean(0)) * g[3][0, 0]).sum() < 0:
                g = quad(C, np.subtract(B, A), np.subtract(A, C))
            p.add('reboco', BRANCO, g, varia=0)
    us = sorted({a, b, *(q for v in vaos for q in v[:2])})
    for u0, u1 in zip(us, us[1:]):
        v = next((v for v in vaos if v[0] <= u0 and u1 <= v[1]), None)
        for h0, h1 in ([(0, y1 - y0)] if v is None else [(0, v[2]), (v[3], y1 - y0)]):
            if h1 - h0 > .005:
                q = ((u0 + u1) / 2, y0 + h0, pos, u1 - u0, h1 - h0, TH) if eixo == 'x' else (pos, y0 + h0, (u0 + u1) / 2, TH, h1 - h0, u1 - u0)
                p.solido(bloco, *q)


def corre(p, eixo, pos, s, trechos, y, perfil, mat, cor):
    """Moldura corrida (rodapé ou sanca) na face s da parede em pos."""
    nx, nz = (0, s) if eixo == 'x' else (s, 0)
    for a, b in trechos:
        c, q = (a + b) / 2, pos + s * TH / 2
        with p.em(*((c, y, q) if eixo == 'x' else (q, y, c)), r=FRENTE[nx, nz]):
            p.add(mat, cor, perfilado(perfil, b - a), varia=.02)


def cortina(larg, alto, lado, seed, amarra=True):
    """Pano franzido preso num varão, com o topo em y = 0. lado: -1 ou 1, para onde ele é puxado."""
    f = np.random.default_rng(seed).uniform(0, TAU, 5)
    nx, ny = 40, 12 if amarra else 5
    t, v = np.linspace(-.5, .5, nx), np.linspace(0, 1, ny)
    laco = np.exp(-((v - .60) / .17) ** 2) * .46 if amarra else 0 * v
    lw = larg * (1 - laco) * (1 + .10 * np.clip(v - .75, 0, 1) * 4 * amarra)
    puxa = lado * (larg - lw) / 2 * .70
    fase = t * TAU * 6.5 + f[0] + .7 * np.sin(t * 9 + f[1])
    amp = .020 + .016 * v
    X = puxa[:, None] + t[None] * lw[:, None] + .006 * np.sin(fase[None] * 2 + v[:, None] * 2)
    Z = amp[:, None] * np.sin(fase[None] + .8 * v[:, None] * np.sin(t[None] * 5 + f[2])) * (1 - .35 * laco[:, None])
    Y = np.repeat(-v[:, None] * alto, nx, 1) + .012 * np.sin(fase[None] + f[3]) * (v[:, None] ** 4)
    return malha(np.stack([X, Y, Z], -1), np.stack(np.broadcast_arrays(t[None] * larg * 2.1, -v[:, None] * alto), -1), ang=80, vira=True)


def janela(p, leve, x, y, z, r, l, h, cor=None, barra=.3, guarnicao=True):
    """Janela de madeira pintada com duas folhas, vidro, peitoril de granito e cortina. Origem no meio do peitoril, no eixo da parede."""
    B = '#f6f3ea'
    with p.em(x, y, z, r), leve.em(x, y, z, r):
        for s in (-1, 1):
            p.cx('laca', B, s * (l / 2 - .02), 0, 0, .04, h, .11, r=.005)
        p.cx('laca', B, 0, h - .04, 0, l, .04, .11, r=.005)
        p.cx('laca', B, 0, 0, 0, l, .035, .11, r=.005)
        lf = l / 2 - .03
        for s in (-1, 1):  # folhas, uma um pouco à frente da outra
            zf, xf = s * .016, s * (l / 4 - .008)
            for q in (-1, 1):
                p.cx('laca', B, xf + q * (lf / 2 - .024), .035, zf, .048, h - .075, .030, r=.006)
            for yy, hh in ((.035, .062), (h - .095, .055), (h * .60, .026)):
                p.cx('laca', B, xf, yy, zf, lf - .08, hh, .028, r=.006)
            leve.add('vidro', '#ffffff', quad((xf - lf / 2 + .04, .09, zf), (lf - .08, 0, 0), (0, h - .18, 0)), varia=0)
            p.cx('metal', LATAO, s * .030, h * .42, zf + .020, .016, .085, .010, r=.004)
        p.add('metal', LATAO, tubo([(.030, h * .455, .036), (.034, h * .455, .050), (.010, h * .455, .056)], .005, 6, 2))
        p.add('granito', '#ffffff', tampo(l + .12, .028, .17, .012, .008, 3), 0, -.026, .062, varia=0)
        p.cx('laca', B, 0, -.026, -.09, l + .06, .022, .08, r=.006)
        if guarnicao:
            zp = TH / 2
            for s in (-1, 1):
                p.add('laca', B, perfilado(GUARN, h + .075), s * (l / 2 - .004), h / 2 + .035, zp, rz=-s * PI / 2, varia=0)
            p.add('laca', B, perfilado(GUARN, l + .135), 0, h - .004, zp, varia=0)
        p.solido('vidros', 0, 0, 0, l, h, TH)
        if cor:
            zc, yc = TH / 2 + .125, h + .14
            meia = l / 2 + .19
            p.add('madeira', ESCURA, tubo([(-meia, yc, zc), (meia, yc, zc)], .013, 8, 1))
            for s in (-1, 1):
                p.add('madeira', ESCURA, torno([(0, -.03), (.018, -.022), (.026, 0), (.018, .022), (.008, .03), (.012, .042), (0, .042)], 10), s * (meia + .02), yc, zc, rz=s * PI / 2)
                p.add('madeira', ESCURA, tubo([(s * (meia - .05), yc - .012, TH / 2), (s * (meia - .05), yc - .012, zc), (s * (meia - .05), yc, zc)], .007, 6, 1))
            cw = l * .30
            for s in (-1, 1):
                leve.add('cortina', cor, cortina(cw, yc + barra, s, int(x * 100 + z * 10 + s + 5)), s * (l / 2 + .15 - cw / 2), yc, zc, varia=0)
                for k in range(6):
                    p.add('metal', LATAO, toro(.018, .0025, 10, 4), s * (l / 2 + .15 - cw / 2) + (k / 5 - .5) * cw * .92, yc, zc, rz=PI / 2)
                yl = yc - (yc + barra) * .60
                leve.add('cortina', cor, tubo([(s * (l / 2 + .15 - cw * .12 * 0 - cw * .02), yl + .02, zc - .06), (s * (l / 2 + .15 - cw * .28), yl, zc + .050),
                                               (s * (l / 2 + .15 - cw * .56), yl - .005, zc + .012), (s * (l / 2 + .15 - cw * .28), yl, zc - .045)], .012, 6, 4), varia=.1)


def batente(p, eixo, pos, a, b, h, y, cor=MEDIA):
    c, l = (a + b) / 2, b - a
    with p.em(*((c, y, pos) if eixo == 'x' else (pos, y, c)), r=0 if eixo == 'x' else 1):
        for s in (-1, 1):
            p.cx('madeira', cor, s * (l / 2 - .014), 0, 0, .030, h, TH + .012, r=.004)
        p.cx('madeira', cor, 0, h - .030, 0, l - .056, .030, TH + .012, r=.004)
        for lado in (0, 2):
            with p.em(r=lado):
                for s in (-1, 1):
                    p.add('madeira', cor, perfilado(GUARN, h - .10), s * (l / 2 - .006), h / 2 + .05, TH / 2, rz=-s * PI / 2, varia=.02)
                    p.cx('madeira', cor, s * (l / 2 + .031), 0, TH / 2 + .010, .084, .115, .030, r=.005)
                p.add('madeira', cor, perfilado(GUARN, l + .150), 0, h - .006, TH / 2, varia=.02)


def almofadado(p, mat, cor, x, y, z, w, h):
    """Painel entalhado, com moldura em rebaixo e campo saltado, para fora em +Z."""
    an = [np.stack([c[:, 0], c[:, 1], np.full(len(c), q)], -1) for c, q in
          ((contorno(w - 2 * i, h - 2 * i, .004, 2), q) for i, q in ((0, -.002), (.004, .009), (.013, .011), (.020, .001), (.026, .001), (.052, .011), (.058, .012)))]
    p.add(mat, cor, casca(an, ang=22, tampa0=False, deita=True), x, y + h / 2, z, varia=.02)


def macaneta(p, x, y, z):
    """Maçaneta de alavanca com espelho, dos dois lados da folha de espessura 2z."""
    for r in (0, 2):
        with p.em(x, y, 0, r):
            s = 1 if r == 0 else -1
            p.add('metal', LATAO, tampo(.040, .006, .20, .018, .002, 5), 0, -.03, z, rx=PI / 2)
            p.add('metal', LATAO, tubo([(0, 0, z), (0, 0, z + .045), (-.014 * s * np.sign(x), 0, z + .054), (-.10 * s * np.sign(x), -.004, z + .050), (-.115 * s * np.sign(x), -.012, z + .046)], [.009, .009, .010, .008, .006], 8, 3))
            p.add('metal', FERRO, cil(.006, .006, .002, 8), 0, -.085, z + .006, rx=PI / 2)


def folha_porta(p, w, h, cor, paineis, esp=.036, mac=1):
    """Folha com origem na dobradiça, para +X se mac = 1 ou -X se mac = -1."""
    with p.em(mac * w / 2, 0, 0):
        p.cx('madeira', cor, 0, 0, 0, w, h, esp, r=.003, fio=1)
        for r in (0, 2):
            with p.em(r=r):
                for x, y, pw, ph in paineis:
                    almofadado(p, 'madeira', cor, x if r == 0 else -x, y, esp / 2, pw, ph)
        macaneta(p, mac * (w / 2 - .06), 1.02, esp / 2)
        for y in (.22, h / 2, h - .25):
            p.add('metal', LATAO, cil(.007, .007, .09, 8), -mac * (w / 2 + .004), y, esp / 2 + .002)


SEIS = lambda w: [(s * w * .225, y, w * .34, h) for s in (-1, 1) for y, h in ((.16, .62), (.90, .74), (1.74, .24))]


def escada(p):
    x0, dx, dy, n, z1 = ESC['x0'], ESC['passo'], ESC['sobe'], ESC['n'], ESC['z1']
    lado = z1 - .02  # face da lateral fechada
    CER, ESP = '#ffffff', '#f0e2cf'
    for i in range(n + 1):
        x, y = x0 + i * dx, (i + 1) * dy
        ultimo = i == n  # o último degrau é o próprio piso de cima
        if not ultimo:
            # pisada com 2 cm de balanço, espelho recuado
            p.add('degrau', CER, tampo(z1 + .012, .034, dx + .030, .004, .006, 2, 1), x + dx / 2 - .008, y - .034, z1 / 2 + .006, ry=PI / 2, varia=.04)
            with p.em(x + dx / 2, y, .009):  # rodapé acompanhando: um trecho deitado e um em pé
                p.cx('degrau', CER, 0, 0, 0, dx + .014, .085, .014, r=.003)
            p.cx('degrau', CER, x + .007, y - dy, .009, .014, dy + .085, .014, r=.003)
            for j in range(i + 1):  # colunas com as mesmas linhas: uma ilha só no lightmap, sem emenda entre degraus
                y0 = max(j * dy - .03, 0)
                p.add('reboco', PAREDE['sala'], quad((x, y0, lado), (dx, 0, 0), (0, (j + 1) * dy - .03 - y0, 0), (x, y0)), varia=0)
        else:
            p.add('degrau', CER, tampo(z1 + .012, .034, .10, .004, .006, 2, 1), x + .042, y - .031, z1 / 2 + .006, ry=PI / 2, varia=0)
        p.add('degrau', ESP, quad((x, y - dy, 0), (0, 0, lado), (0, dy - .03, 0), (0, .06)), varia=.05)
        # friso metálico escuro com duas ranhuras, abraçando a quina
        with p.em(x - .023, y, z1 / 2 + .006):
            p.cx('metal', '#3b3836', .021, -.0005, 0, .046, .0035, z1 + .010, r=.0012)
            p.cx('metal', '#3b3836', -.0012, -.026, 0, .0035, .029, z1 + .010, r=.0012)
            for k in (.012, .021, .030):
                p.cx('fosco', '#141312', k, .0026, 0, .0035, .0010, z1 - .01, r=0)
    # fim da escada: parede alta voltada para +X e o fundo da lateral
    xf = x0 + n * dx
    p.add('reboco', PAREDE['sala'], quad((xf, 0, lado), (0, 0, -lado), (0, H1, 0)), varia=0)
    p.add('reboco', PAREDE['sala'], quad((xf - .001, 0, lado), (.001, 0, 0), (0, H1, 0)), varia=0)
    with p.em(xf, 0, lado / 2, 1):
        p.add('madeira', MADEIRA, perfilado(RODAPE, lado + .016))
    for a, b in ((x0 + .002, 3.72), (4.64, xf)):
        with p.em((a + b) / 2, 0, lado):
            p.add('madeira', MADEIRA, perfilado(RODAPE, b - a + .016 * (b == xf)))
    # armário no vão de baixo, com portinha
    with p.em(4.18, 0, lado):
        for s in (-1, 1):
            p.add('madeira', MEDIA, perfilado(GUARN, 1.30), s * .39, .65, 0, rz=-s * PI / 2)
        p.add('madeira', MEDIA, perfilado(GUARN, .924), 0, 1.29, 0)
        p.cx('madeira', MADEIRA, 0, .012, .004, .768, 1.274, .022, r=.004, fio=1)
        for y, h in ((.10, .52), (.70, .50)):
            almofadado(p, 'madeira', MADEIRA, 0, y, .015, .60, h)
        p.add('metal', LATAO, torno([(0, 0), (.008, 0), (.007, .014), (.016, .022), (.016, .030), (.009, .037), (0, .038)], 12), .32, .68, .015, rx=PI / 2)
    # corrimão: rampa paralela aos degraus, balaústres torneados, postes
    ang = math.atan2(dy, dx)
    CORR = [(-.030, 0), (.030, 0), (.034, .012), (.024, .020), (.034, .034), (.030, .050), (.014, .060), (-.014, .060), (-.030, .050), (-.034, .034), (-.024, .020), (-.034, .012)]
    zc = z1 - .045
    xa, xb = x0 + .02, xf + .03
    alto = lambda x: dy * ((x - x0) / dx + 1) + .80
    p.add('madeira', ESCURA, perfilado(CORR, (xb - xa) / math.cos(ang), ang=50), (xa + xb) / 2, alto((xa + xb) / 2), zc, rz=ang, varia=0)
    BAL = [(0, 0), (.017, 0), (.017, .09), (.011, .105), (.016, .125), (.012, .15), (.018, .30), (.013, .47), (.009, .56), (.015, .585), (.010, .61), (.013, .66), (.013, .84)]
    for i in range(n):
        x = x0 + (i + .5) * dx + .02
        h = alto(x) - (i + 1) * dy + .01
        p.add('madeira', ESCURA, torno([(r, y * h / .84) for r, y in BAL], 8, ang=50), x, (i + 1) * dy, zc)
    # corrimão de parede, com suportes de ferro
    p.add('madeira', ESCURA, perfilado(CORR, (xb - xa) / math.cos(ang) - .1, ang=50), (xa + xb) / 2 + .1, alto((xa + xb) / 2 + .1), .105, rz=ang, varia=0)
    for k in range(5):
        x = x0 + .35 + k * .87
        y = alto(x)
        p.add('metal', LATAO, cil(.026, .022, .010, 12), x, y - .10, 0, rx=PI / 2)
        p.add('metal', LATAO, tubo([(x, y - .10, .006), (x, y - .10, .075), (x, y - .07, .105), (x, y + .004, .105)], .007, 6, 3))
    poste(p, x0 - .035, 0, zc, 1.10)
    # rampa auxiliar: liga as quinas dos degraus, então a pata nunca entra na cerâmica
    a, b = x0 - dx, xf
    # colisor em rampa, da primeira à última quina
    p.rampa = [(a, 0, 0), (b, 0, 0), (a, .001, 0), (b, F2, 0), (a, 0, z1), (b, 0, z1), (a, .001, z1), (b, F2, z1)]
    lim = lambda z: [(a + dx, dy, z), (b, F2, z), (a + dx, dy + .85, z), (b, F2 + .85, z)]
    p.guarda = lim(zc - .02) + lim(zc + .02)


def poste(p, x, y, z, h):
    p.cx('madeira', ESCURA, x, y, z, .092, .16, .092, r=.006)
    p.cx('madeira', ESCURA, x, y + .16, z, .076, h - .16, .076, r=.012, s=2, fio=1)
    p.cx('madeira', ESCURA, x, y + h - .03, z, .096, .024, .096, r=.007)
    p.add('madeira', ESCURA, torno([(0, 0), (.030, 0), (.022, .012), (.044, .040), (.040, .068), (.018, .088), (0, .092)], 14, ang=60), x, y + h - .006, z)


def guarda_corpo(p, xa, za, xb, zb, y):
    l = math.hypot(xb - xa, zb - za)
    eixo_x = abs(xb - xa) > .01
    with p.em((xa + xb) / 2, y, (za + zb) / 2, 0 if eixo_x else 1):
        p.add('madeira', ESCURA, perfilado([(-.034, 0), (.034, 0), (.038, .014), (.030, .044), (.012, .056), (-.012, .056), (-.030, .044), (-.038, .014)], l, ang=50), 0, .80, 0)
        p.cx('madeira', ESCURA, 0, .06, 0, l, .035, .045, r=.006)
        n = round(l / .125)
        for i in range(1, n):
            p.add('madeira', ESCURA, torno([(0, 0), (.016, 0), (.016, .08), (.010, .10), (.016, .13), (.011, .16), (.017, .30), (.010, .50), (.015, .53), (.012, .60), (.012, .72)], 7, ang=50), -l / 2 + l * i / n, .09, 0)
        p.solido('guarda_corpo', 0, 0, 0, l, .86, .06)


def tomada(p, x, y, z, r, luz):
    with p.em(x, y, z, r):
        p.add('laca', '#f4efe3', tampo(.076, .010, .114, .010, .003, 4), 0, 0, 0, rx=PI / 2, varia=0)
        if luz:
            p.cx('laca', '#fbf8ef', 0, -.030, .012, .034, .060, .010, r=.003, rx=.12, varia=0)
        else:
            p.add('laca', '#e4dfd2', tampo(.052, .003, .040, .012, .001, 4), 0, 0, .009, rx=PI / 2, varia=0)
            for i, dy in ((-1, 0), (0, .006), (1, 0)):
                p.add('fosco', '#2a2522', cil(.0028, .0028, .0015, 6, 0), i * .011, dy, .0118, rx=PI / 2)


def plafon(p, x, y, z, cai):
    """Pendente de vidro leitoso com aro de latão e canopla de madeira. Devolve a altura da lâmpada."""
    p.add('madeira', MEDIA, torno([(0, 0), (.085, 0), (.095, .012), (.095, .028), (0, .028)], 20), x, y - .028, z)
    p.add('metal', LATAO, cil(.007, .007, cai, 8), x, y - cai - .02, z)
    p.add('metal', LATAO, torno([(.178, 0), (.182, .008), (.176, .018), (.130, .050), (.045, .066), (.018, .082), (0, .084)], 28), x, y - cai - .09, z)
    p.add('luz', '#ffe3b8', torno([(0, 0), (.055, .006), (.115, .024), (.158, .056), (.174, .092)], 28, ang=80), x, y - cai - .18, z, varia=0)
    return y - cai - .22


def quadro(p, x, y, z, r, w, h, i, cor=ESCURA, passe=.045):
    """Quadro com moldura em perfil, passe-partout e uma das 8 imagens do atlas."""
    with p.em(x, y, z, r):
        M = [(0, 0), (.006, -.002), (.020, .002), (.027, .009), (.022, .019), (.012, .027), (0, .029), (0, 0)]  # (saliência, para fora)
        W2, H2 = w + 2 * passe, h + 2 * passe
        aneis = [np.stack([c[:, 0], c[:, 1], np.full(len(c), a)], -1) for a, c in ((a, contorno(W2 + 2 * o, H2 + 2 * o, 0, 1)) for a, o in M[1:-1])]
        p.add('madeira', cor, casca(aneis, ang=20, tampa0=False, tampa1=False, deita=True), varia=.02)  # cantos em meia-esquadria
        p.add('fosco', '#f5efe2', quad((-W2 / 2, -H2 / 2, .008), (W2, 0, 0), (0, H2, 0)), varia=0)
        g = quad((-w / 2, -h / 2, .0095), (w, 0, 0), (0, h, 0))
        a = np.array([[0, 0], [1, 0], [1, 1], [0, 1]]) * .984 + .008
        uv = np.stack([(a[:, 0] + i % 4) / 4, (a[:, 1] + 1 - i // 4) / 2], -1)
        p.add('quadros', '#ffffff', (g[0], g[1], uv[g[1]], g[3]), varia=0)


def constroi():
    """Devolve {objeto: Peca} com a casa, as luminárias e a porta do banheiro, mais as luzes."""
    ter, sup, leve, ext = Peca('arq_terreo'), Peca('arq_superior'), Peca('vidros_cortinas'), Peca('exterior')
    esc, ban = Peca('escada_ceramica'), Peca('arq_banheiro')
    LISA = lambda c: (1.0, 'azulejo', c)
    # ---- pisos e forros ----
    piso = lambda p, m, c, x0, z0, x1, z1, y: p.add(m, c, quad((x0, y, z1), (x1 - x0, 0, 0), (0, 0, z0 - z1), (x0, -z1)), varia=0)
    piso(ter, 'piso_ceramica', '#fbf2e6', 0, 0, 6.6, D, 0)
    piso(ter, 'piso_ceramica', '#ffffff', 6.6, 0, W, D, 0)
    for q in ((0, VAO['z1'], W, 2.4), (0, 0, VAO['x0'], VAO['z1']), (VAO['x1'], 0, W, VAO['z1']), (0, 2.4, 4.6, D), (7.3, 2.4, W, D)):
        piso(sup, 'assoalho', '#ffffff', *q, F2)
    piso(ban, 'ladrilho', '#ffffff', 4.6, 2.4, 7.3, D, F2)
    forro = lambda p, x0, z0, x1, z1, y: p.add('reboco', '#fbf8f1', quad((x0, y, z0), (x1 - x0, 0, 0), (0, 0, z1 - z0), (x0, z0)), varia=0)
    for q in ((0, VAO['z1'], W, D), (0, 0, VAO['x0'], VAO['z1']), (VAO['x1'], 0, W, VAO['z1'])):
        forro(ter, *q, H1)
    forro(sup, 0, 0, W, 2.4, TOPO); forro(sup, 0, 2.4, 4.6, D, TOPO); forro(sup, 7.3, 2.4, W, D, TOPO); forro(ban, 4.6, 2.4, 7.3, D, TOPO)
    # beirada da laje no vão da escada, com testeira de madeira
    x0, x1, z1 = VAO['x0'], VAO['x1'], VAO['z1']
    sup.cx('madeira', ESCURA, (x0 + x1) / 2, H1 - .012, z1 + .008, x1 - x0, F2 - H1 + .020, .018, r=.004)
    sup.cx('madeira', ESCURA, x0 - .006, H1 - .012, z1 / 2, .018, F2 - H1 + .020, z1, r=.004)
    ter.solido('pisos', W / 2, -.3, D / 2, W + .6, .3, D + .6)
    for a, b, c, d in ((-.07, z1, W + .07, D + .07), (-.07, -.07, x0, z1), (x1, -.07, W + .07, z1)):
        ter.solido('pisos', (a + c) / 2, H1, (b + d) / 2, c - a, F2 - H1, d - b)
    ter.solido('pisos', W / 2, TOPO, D / 2, W + .4, .15, D + .4)
    sup.cx('fosco', '#a4573a', W / 2, TOPO + .01, D / 2, W + 1.1, .16, D + 1.1, r=0)  # tapa o sol: precisa ficar na malha que projeta sombra

    # ---- paredes externas ----
    X0, X1, Z0, Z1 = -TH / 2, W + TH / 2, -TH / 2, D + TH / 2
    P, fora = PAREDE, [(-TH, W + TH, PAREDE['fora'], None)]
    foraz = [(0, D, PAREDE['fora'], None)]
    JAN = [  # eixo, pos, a, b, y do piso, y0, y1, r, cor da cortina, barra abaixo do peitoril
        ('x', Z1, 1, 2.7, 0, .85, 2.15, 2, '#f0e6d2', .72), ('x', Z1, 3.2, 4.55, 0, .85, 2.15, 2, '#f0e6d2', .72), ('x', Z1, 8.1, 10.1, 0, .95, 2.1, 2, '#e3b98c', .25),
        ('x', Z1, 1.2, 2.8, F2, .95, 2.15, 2, '#cf9d86', .10), ('x', Z1, 5.7, 6.6, F2, 1.5, 2.15, 2, None, 0), ('x', Z1, 8.5, 10.2, F2, .95, 2.15, 2, '#8fb3a9', .14),
        ('z', X0, 3.1, 5.1, 0, .95, 2.15, 1, '#f0e6d2', .10), ('z', X0, .45, 1.6, F2, .95, 2.1, 1, None, 0), ('z', X0, 4.1, 5.8, F2, .95, 2.15, 1, '#cf9d86', .60),
        ('z', X1, 1.3, 2.9, 0, 1.15, 2.1, 3, None, 0), ('z', X1, .6, 1.7, F2, .95, 2.1, 3, None, 0)]
    vj = lambda e, q, y: [(j[2], j[3], j[5], j[6]) for j in JAN if j[0] == e and j[1] == q and j[4] == y]
    RUA = (5.35, 6.2, 0, 2.12)
    parede(ter, 'x', Z0, -TH, W + TH, 0, F2, [], {1: [(0, 6.6, P['sala'], None), (6.6, W, P['cozinha'], None)], -1: fora}, 'paredes_terreo')
    parede(sup, 'x', Z0, -TH, W + TH, F2, TOPO, [], {1: [(0, W, P['corredor'], None)], -1: fora}, 'paredes_superior')
    parede(ter, 'x', Z1, -TH, W + TH, 0, F2, vj('x', Z1, 0) + [RUA], {-1: [(0, 6.6, P['sala'], None), (6.6, W, P['cozinha'], None)], 1: fora}, 'paredes_terreo')
    v = vj('x', Z1, F2)
    parede(sup, 'x', Z1, -TH, W + TH, F2, TOPO, v, {-1: [(0, 4.6, P['quarto_casal'], None), (7.3, W, P['quarto_solteiro'], None)], 1: fora}, 'paredes_superior')
    parede(ban, 'x', Z1, 4.6, 7.3, F2, TOPO, v, {-1: [(4.6, 7.3, P['banheiro'], (2.0, 'azulejo', '#dfeeea'))]}, 'nada')
    parede(ter, 'z', X0, 0, D, 0, F2, vj('z', X0, 0), {1: [(0, D, P['sala'], None)], -1: foraz}, 'paredes_terreo')
    parede(sup, 'z', X0, 0, D, F2, TOPO, vj('z', X0, F2), {1: [(0, 2.4, P['corredor'], None), (2.4, D, P['quarto_casal'], None)], -1: foraz}, 'paredes_superior')
    parede(ter, 'z', X1, 0, D, 0, F2, vj('z', X1, 0), {-1: [(0, D, P['cozinha'], None)], 1: foraz}, 'paredes_terreo')
    parede(sup, 'z', X1, 0, D, F2, TOPO, vj('z', X1, F2), {-1: [(0, 2.4, P['corredor'], None), (2.4, D, P['quarto_solteiro'], None)], 1: foraz}, 'paredes_superior')
    # ---- paredes internas ----
    COZ = (1.4, 3.3, 0, 2.3)
    parede(ter, 'z', 6.6, 0, D, 0, F2 - .2, [COZ], {-1: [(0, D, P['sala'], None)], 1: [(0, D, P['cozinha'], None)]}, 'paredes_terreo')
    PORTAS = [(2.9, 3.85, 0, 2.1), (5.5, 6.4, 0, 2.1), (8.5, 9.45, 0, 2.1)]
    parede(sup, 'x', 2.4, 0, W, F2, TOPO, PORTAS, {-1: [(0, W, P['corredor'], None)], 1: [(0, 4.6, P['quarto_casal'], None), (7.3, W, P['quarto_solteiro'], None)]}, 'paredes_superior')
    AZ = (2.0, 'azulejo', '#dfeeea')
    parede(ban, 'x', 2.4, 4.6, 7.3, F2, TOPO, PORTAS[1:2], {1: [(4.6, 7.3, P['banheiro'], AZ)]}, 'nada')
    parede(sup, 'z', 4.6, 2.4, D, F2, TOPO, [], {-1: [(2.4, D, P['quarto_casal'], None)]}, 'paredes_superior')
    parede(sup, 'z', 7.3, 2.4, D, F2, TOPO, [], {1: [(2.4, D, P['quarto_solteiro'], None)]}, 'paredes_superior')
    parede(ban, 'z', 4.6, 2.4, D, F2, TOPO, [], {1: [(2.4, D, P['banheiro'], AZ)]}, 'nada')
    parede(ban, 'z', 7.3, 2.4, D, F2, TOPO, [], {-1: [(2.4, D, P['banheiro'], AZ)]}, 'nada')
    COLISORES.pop('nada', None)

    # ---- rodapés e sancas ----
    m = TH / 2
    rod = lambda p, e, q, s, tr, y: corre(p, e, q, s, tr, y, RODAPE, 'madeira', MADEIRA)
    san = lambda p, e, q, s, tr, y: corre(p, e, q, s, tr, y, SANCA, 'laca', '#fbf8f1')
    rod(ter, 'x', Z0, 1, [(0, 1.6), (5.65, 6.53), (6.67, W)], 0); san(ter, 'x', Z0, 1, [(5.65, 6.53), (6.67, W)], H1)
    rod(ter, 'x', Z1, -1, [(0, 5.27), (6.28, 6.53), (6.67, W)], 0); san(ter, 'x', Z1, -1, [(0, 6.53), (6.67, W)], H1)
    rod(ter, 'z', X0, 1, [(0, D)], 0); san(ter, 'z', X0, 1, [(z1, D)], H1)
    rod(ter, 'z', X1, -1, [(0, D)], 0); san(ter, 'z', X1, -1, [(0, D)], H1)
    for s in (-1, 1):
        rod(ter, 'z', 6.6, s, [(0, 1.32), (3.38, D)], 0); san(ter, 'z', 6.6, s, [(0, D)], H1)
    rod(sup, 'x', Z0, 1, [(0, x0), (x1, W)], F2); san(sup, 'x', Z0, 1, [(0, W)], TOPO)
    rod(sup, 'x', 2.4, -1, [(0, 2.82), (3.93, 5.42), (6.48, 8.42), (9.53, W)], F2); san(sup, 'x', 2.4, -1, [(0, W)], TOPO)
    for q, s, a, b in ((X0, 1, 0, 2.33), (X1, -1, 0, 2.33), (X0, 1, 2.47, D), (4.6, -1, 2.47, D), (7.3, 1, 2.47, D), (X1, -1, 2.47, D)):
        rod(sup, 'z', q, s, [(a, b)], F2); san(sup, 'z', q, s, [(a, b)], TOPO)
    rod(sup, 'x', 2.4, 1, [(0, 2.82), (3.93, 4.53), (7.37, 8.42), (9.53, W)], F2); san(sup, 'x', 2.4, 1, [(0, 4.53), (7.37, W)], TOPO)
    rod(sup, 'x', Z1, -1, [(0, 4.53), (7.37, W)], F2); san(sup, 'x', Z1, -1, [(0, 4.53), (7.37, W)], TOPO)
    # banheiro: listelo de granito no alto do azulejo e rodapé de granito
    LIST, PE = [(0, 0), (.014, 0), (.016, .010), (.010, .022), (0, .024)], [(0, 0), (.012, 0), (.012, .078), (.008, .084), (0, .084)]
    for e, q, s, tr in (('x', 2.4, 1, [(4.67, 5.42), (6.48, 7.23)]), ('z', 4.6, 1, [(2.47, D)]), ('z', 7.3, -1, [(2.47, D)]), ('x', Z1, -1, [(4.67, 7.23)])):
        corre(ban, e, q, s, tr, F2, PE, 'granito', '#ffffff')
        corre(ban, e, q, s, [(4.67, 5.62), (6.68, 7.23)] if q == Z1 else tr, F2 + 2.0, LIST, 'laca', '#2f6470')

    # ---- janelas ----
    for e, q, a, b, y, h0, h1, r, cor, barra in JAN:
        alvo = ban if (e, a) == ('x', 5.7) else ter if y == 0 else sup
        c = (a + b) / 2
        janela(alvo, leve, *((c, y + h0, q) if e == 'x' else (q, y + h0, c)), r, b - a, h1 - h0, cor, barra)

    # ---- portas ----
    batente(ter, 'x', Z1, RUA[0], RUA[1], RUA[3], 0, ESCURA)
    with ter.em(RUA[1] - .032, .008, Z1 - .02, 2):  # porta da rua, fechada
        folha_porta(ter, .786, 2.075, '#6e3d22', SEIS(.786), .045)
        ter.add('metal', LATAO, torno([(0, 0), (.016, 0), (.016, .004), (.008, .007), (0, .005)], 12), .393, 1.52, .022, rx=PI / 2)
        ter.solido('porta_da_rua', .393, 0, 0, .84, 2.1, .10)
    ter.add('granito', '#ffffff', tampo(.90, .016, .24, .003, .003, 2, 1), 5.775, -.002, Z1 - .01, varia=0)
    batente(ter, 'z', 6.6, COZ[0], COZ[1], COZ[3], 0)
    ter.add('granito', '#ffffff', tampo(.17, .010, 1.84, .002, .002, 2, 1), 6.6, 0, 2.35, varia=0)
    for a, b, _, h in PORTAS:
        batente(sup, 'x', 2.4, a, b, h, F2)
    ban.add('granito', '#ffffff', tampo(.84, .010, .17, .002, .002, 2, 1), 5.95, F2, 2.4, varia=0)
    # quartos: folhas abertas, quase encostadas na parede
    for x, mac, giro in ((2.93, -1, .10), (9.42, 1, -.10)):
        with sup.em(x, F2 + .012, 2.4 + TH / 2 + .030, ry=giro):
            folha_porta(sup, .80, 2.045, MADEIRA, SEIS(.80), mac=mac)
        with sup.em(x, F2, 2.4 + TH / 2 + .030):
            sup.solido('portas_quartos', mac * .40, 0, .04, .80, 2.06, .07)

    # ---- escada e guarda-corpo ----
    escada(esc)
    guarda_corpo(esc, x0 + .02, z1 + .05, x1 - .05, z1 + .05, F2)
    guarda_corpo(esc, x0 - .05, .03, x0 - .05, z1, F2)
    poste(esc, x0 - .05, F2, z1 + .05, .92)
    poste(esc, x1 + .01, F2, z1 + .02, .95)

    # ---- tomadas, quadros e luminárias (posições da v1) ----
    for x, y, z, r, luz in ((1.2, .33, 0, 0, 0), (0, .3, 2.85, 1, 0), (6.53, 1.11, 1.20, 3, 1), (6.53, .32, 3.43, 3, 0), (5.16, 1.13, D, 2, 1), (8.77, 1.1, .008, 0, 0),
                            (10.06, 1.11, .008, 0, 0), (W, 1.12, 3.28, 3, 0), (7.85, .32, D, 2, 0)):
        tomada(ter, x, y, z, r, luz)
    for x, y, z, r, luz in ((2.66, 1.08, 2.33, 2, 1), (5.30, 1.1, 2.33, 2, 1), (8.30, 1.09, 2.33, 2, 1), (4.53, .84, 3.88, 3, 0), (7.37, .91, 5.45, 1, 0), (10.1, .33, 0, 0, 0)):
        tomada(sup, x, F2 + y, z, r, luz)
    for x, y, k in ((2.04, 1.66, 2), (2.58, 2.02, 0), (3.12, 2.38, 3), (3.66, 2.74, 4), (4.2, 3.10, 5)):  # parede da escada
        quadro(ter, x, y, 0, 0, .27, .27, k, MEDIA)
    quadro(ter, 6.53, 1.72, 3.72, 3, .34, .34, 7); quadro(ter, 0, 1.70, 1.9, 1, .36, .36, 1); quadro(ter, 0, 1.66, 5.85, 1, .32, .32, 6)
    quadro(ter, 6.67, 1.65, 5.0, 1, .42, .42, 5, MEDIA)
    for x, y, z, r, w, k in ((8.0, 1.5, 0, 0, .34, 0), (7.35, 1.5, 0, 0, .34, 4), (1.4, 1.45, 2.33, 2, .34, 6), (1.98, 1.52, 2.33, 2, .30, 1), (4.53, 1.68, 4.85, 3, .56, 0),
                             (10.56, 1.55, 2.33, 2, .40, 3), (10.72, 1.62, D, 2, .30, 2)):
        quadro(sup, x, F2 + y, z, r, w, w, k)
    luzes = []
    for alvo, comodo, x, y, z, cai in ((ter, 'sala', 2.76, H1, 4.06, .10), (ter, 'cozinha', 9.1, H1, 4.55, .42), (sup, 'corredor', 7.0, TOPO, 1.75, .09),
                                       (sup, 'quarto_casal', 2.24, TOPO, 4.7, .12), (ban, 'banheiro', 6.0, TOPO, 4.4, .07), (sup, 'quarto_solteiro', 9.6, TOPO, 4.7, .13)):
        luzes.append((f'luz_{comodo}', x, plafon(alvo, x, y, z, cai), z))
    exterior(ext)
    return dict(arq_terreo=ter, arq_superior=sup, arq_banheiro=ban, escada_ceramica=esc), dict(vidros_cortinas=leve, exterior=ext), luzes


def porta_banheiro():
    """Folha solta da porta emperrada, com a passagem de gato: 0,26 x 0,22 m. A origem é a dobradiça."""
    p = Peca('porta_do_banheiro')
    w, h, e, vw, vh = .836, 2.055, .036, .264, .225
    cor = MADEIRA
    p.cx('madeira', cor, w / 2, .36, 0, w, h - .36, e, r=.003, fio=1)
    lat = (w - vw) / 2
    for x in (lat / 2, w - lat / 2):
        p.cx('madeira', cor, x, 0, 0, lat, .36, e, r=.003, fio=1)
    # verga da passagem, com os cantos arredondados
    t = np.linspace(-1, 1, 17)
    y = vh - .055 * (1 - np.sqrt(np.clip(1 - np.clip((np.abs(t) - .62) / .38, 0, 1) ** 2, 0, 1)))
    P = np.stack([np.stack([w / 2 + t * vw / 2, q, np.full(17, z)], -1) for q, z in ((np.full(17, .362), e / 2), (y, e / 2), (y, -e / 2), (np.full(17, .362), -e / 2))])
    p.add('madeira', cor, malha(P, np.stack([P[..., 0], P[..., 1]], -1), ang=40, vira=True), varia=0)
    borda = np.concatenate([[(w / 2 - vw / 2, 0)], np.stack([w / 2 + t * vw / 2, y], -1), [(w / 2 + vw / 2, 0)]])
    for z in (-1, 1):
        p.add('madeira', ESCURA, tubo([(a, b, z * (e / 2 + .002)) for a, b in borda], .009, 6, 1))
    with p.em(w / 2, 0, 0):
        for r in (0, 2):
            with p.em(r=r):
                for s in (-1, 1):
                    for y0, ph in ((.42, .44), (.98, .66), (1.74, .22)):
                        almofadado(p, 'madeira', cor, s * w * .225, y0, e / 2, w * .34, ph)
        macaneta(p, w / 2 - .06, 1.02, e / 2)
    return p, [(0, 0, -e / 2, lat, .36, e / 2), (w - lat, 0, -e / 2, w, .36, e / 2), (0, .225, -e / 2, w, h, e / 2)]


def exterior(p):
    """O que as janelas mostram: calçada, rua, muros, casas da vizinhança com telha e folha de janela colorida, árvores e a serra."""
    p.add('fosco', '#7f8f58', quad((-40, -.12, 50), (92, 0, 0), (0, 0, -90)), varia=0)
    p.cx('fosco', '#b9ac98', 6, -.12, 8.6, 60, .09, 2.6, r=0)
    p.cx('fosco', '#6b6761', 6, -.13, 13.2, 60, .06, 6.4, r=0)
    for k in range(9):
        p.cx('fosco', '#d8d2c2', -20 + k * 6, -.075, 13.2, 1.8, .006, .12, r=0)

    def telhado(w, h, fundo):
        n = int(w / .20)
        x = np.linspace(-w / 2, w / 2, n * 2 + 1)
        onda = .045 * np.cos(np.arange(len(x)) * PI)
        for s in (-1, 1):
            t = np.linspace(0, 1, 3)
            P = np.stack([np.repeat(x[None], 3, 0), h + 1.25 * (1 - t[:, None]) + onda[None] - .03 * (np.arange(3)[:, None] % 2), -fundo / 2 + s * t[:, None] * (fundo / 2 + .45) + 0 * x[None]], -1)
            p.add('fosco', '#a8583c', malha(P, P[..., :2], ang=20, vira=s > 0), varia=.08)
        for s in (-1, 1):  # oitão
            tri = np.array([[s * (w / 2 - .3), h, 0], [s * (w / 2 - .3), h, -fundo], [s * (w / 2 - .3), h + 1.2, -fundo / 2]])
            p.add('reboco', '#efe4cd', geo(tri, [[0, 1, 2] if s < 0 else [0, 2, 1]], np.zeros((1, 3, 2))), varia=0)

    def casa(w, h, cor, folha):
        p.cx('reboco', cor, 0, 0, -2.5, w - .6, h, 5, r=0, varia=0)
        telhado(w, h, 5)
        p.cx('fosco', '#efe6d4', 0, 0, .02, w - .56, .45, .06, r=0)
        p.cx('fosco', '#efe6d4', 0, h - .22, .03, w - .5, .22, .12, r=0)
        for x in (-w * .28, w * .28):
            for y in ([1.0, 3.7] if h > 5 else [1.0]):
                p.cx('fosco', '#f6efe0', x, y - .1, .04, 1.30, 1.62, .10, r=0)
                p.cx('laca', '#46585e', x, y + .02, .07, 1.02, 1.36, .06, r=0)
                p.cx('fosco', '#f6efe0', x, y + .02, .10, .05, 1.36, .03, r=0); p.cx('fosco', '#f6efe0', x, y + .72, .10, 1.02, .05, .03, r=0)
                for s in (-1, 1):
                    p.cx('madeira', folha, x + s * .92, y - .02, .09, .52, 1.44, .05, r=.01)
        p.cx('fosco', '#f6efe0', 0, 0, .03, 1.24, 2.42, .10, r=0); p.cx('madeira', folha, 0, .02, .07, 1.0, 2.24, .08, r=.01)
    ruas = [(-9, 21, 7, 4.2, '#e0ae62', '#3f6670'), (-1, 21.5, 7.5, 5.8, '#f0e6d0', '#7a3f33'), (7.5, 21, 7, 4.4, '#9dbcb9', '#f0e6d0'), (15.5, 21.5, 7.5, 5.6, '#d99274', '#47695a'), (24, 21, 7, 4.2, '#ecd896', '#3f6670')]
    for x, z, w, h, c, f in ruas:
        with p.em(x, -.1, z - 2.5, 2):
            casa(w, h, c, f)
    for x, r in ((-11.0, 1), (23.0, 3)):
        for z, w, h, c, f in ((-4.2, 6.5, 4.6, '#ead7b4', '#47695a'), (4.4, 7, 5.6, '#d9a083', '#3f6670')):
            with p.em(x, -.1, z, r):
                casa(w, h, c, f)
    for x in (-4.4, 16.4):  # muros de divisa, com pingadeira de telha
        p.cx('reboco', '#efe2c6', x, -.12, 1, .18, 1.9, 17, r=0)
        p.cx('fosco', '#a8583c', x, 1.78, 1, .32, .08, 17, r=0)
    # serra ao fundo, em duas camadas
    for raio, alto, c, f in ((44, 7.5, '#8d8a96', 1.0), (38, 4.6, '#75806a', 2.3)):
        a = np.linspace(0, TAU, 73)
        cume = alto * (.62 + .22 * np.sin(a * 3 + f) + .13 * np.sin(a * 7 + f * 2) + .05 * np.sin(a * 17))
        P = np.stack([np.stack([6 + raio * np.cos(a), q, 3 + raio * np.sin(a)], -1) for q in (cume, 0 * a - .5)])
        P[:, -1] = P[:, 0]
        p.add('fosco', c, malha(P, P[..., :2], ang=80), varia=0)
    for k, (x, z, h, c) in enumerate(((-2.7, 9.2, 3.5, '#8aa653'), (3.9, 11.0, 4.0, '#e8bd3f'), (11.6, 9.8, 3.3, '#7f9f58'), (-2.6, .6, 3.4, '#93ad5c'), (15.0, 3.4, 3.3, '#8aa653'), (-7.0, 11.5, 4.6, '#73935a'))):
        p.add('madeira', MEDIA, tubo([(x, -.1, z), (x + .08, h * .35, z), (x - .05, h * .66, z + .05)], [.13, .09, .05], 7, 3))
        for j in range(5):  # galhos
            a = j * 1.257 + k
            p.add('madeira', MEDIA, tubo([(x, h * .52, z), (x + math.cos(a) * .35, h * .72, z + math.sin(a) * .35), (x + math.cos(a) * .75, h * .88, z + math.sin(a) * .75)], [.05, .02], 5, 2))
        alvo = np.random.default_rng(k)
        for j in range(120):  # copa de folhas de verdade, recortadas na silhueta
            d = alvo.normal(size=3); d /= np.linalg.norm(d)
            q = d * (1.25, .85, 1.25) * alvo.uniform(.55, 1.05)
            g = folha_planta(alvo.uniform(.40, .62), alvo.uniform(.26, .38), .9, 3)
            p.add('folha', c, g, x + q[0], h * .92 + q[1], z + q[2], rx=alvo.uniform(-.9, .9), ry=alvo.uniform(0, TAU), varia=.35)
