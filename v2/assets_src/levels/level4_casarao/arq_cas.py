"""Fase 4: a casca do Casarão Antigo. Porão alto de pedra, térreo com lambri e papel de parede, sótão de telhado aparente e o jardim à noite.

Planta 14 x 6 m (x para leste, z para o norte). Pisos em -2,80 (porão), 0 (térreo) e 3,40 (sótão):
  porão 0..8 e adega 8..14 | hall 0..7 e biblioteca 7..14 | sótão 1..13, com cumeeira em z = 3.
Cada cômodo tem a sua Peca de arquitetura: a lâmpada de um interruptor só ilumina a camada do próprio cômodo.
A casca (faces de fora e telha) é um objeto à parte, que só projeta sombra.
"""
from arquitetura import BRANCO, ESCURA, FERRO, FRENTE, GUARN, LATAO, MEDIA, RODAPE, almofadado, folha_porta, quad  # noqa: E402,F401
from kit import *  # noqa: F403

TH = .14
PY, SY, TETO = -2.8, 3.4, 3.2          # piso do porão, piso do sótão e forro do térreo
FORRO_P, BARROTE = -.06, -.30          # tábuas e pé dos barrotes, no teto do porão
JACARANDA, LAMBRI, IMBUIA, CARCOMIDA, CINZENTA = '#6a4631', '#9a6d50', '#80563b', '#8a7258', '#9a8d7c'
VERDE, VINHO, ANIL, CAL = '#8fa088', '#a8706a', '#8f9db0', '#e6ddcb'
ZINABRE, FERRUGEM = '#6f7a6c', '#6b4a38'
# ---- vãos, usados também pela cena e pela validação ----
VAO_ESCADA = (2.90, 4.95, 5.60, 6.0)   # x0, z0, x1, z1 no piso do hall
ESC = dict(xt=5.60, passo=.26, sobe=.20, n=14, z0=4.99, z1=5.95)  # desce de xt para -x
ALCAPAO = (2.11, 2.64, 3.25, 3.36)     # no piso do sótão
DOBRADICA = (2.35, 3.12, 3.0)          # eixo da escada do sótão
POCO = (12.07, 5.05, 12.93, 5.93)      # monta-cargas, nos três pisos
PORTA_BIB = (3.6, 4.6, 0, 2.25)        # z na parede x = 7
PORTA_ADEGA = (2.5, 3.5, PY, PY + 2.05)  # z na parede x = 8
GAIOLA = (7.05, .95, 1.95)             # face oeste em x, divisória e fim em z
DUTO = (.27, .53, PY + 2.2, PY + 2.42)  # z e y na face oeste da gaiola
VAO_ALAVANCA = (1.05, 1.85, PY, PY + .85)
ROOF = lambda z: SY + 1.3 + .5 * np.minimum(z, 6 - np.asarray(z, float))
CLARABOIAS = ((4.2, 5.1), (9.6, 10.5))  # em x, na água z < 3
CLB_Z = (1.0, 1.9)
PAINEL = [(0, 0), (.018, 0), (.020, .010), (.014, .026), (.014, .046), (0, .050)]
RODALTO = [(0, 0), (.022, 0), (.022, .150), (.016, .162), (.016, .176), (.008, .196), (0, .200)]
CORNIJA = [(0, 0), (0, -.15), (.014, -.15), (.020, -.120), (.050, -.075), (.092, -.045), (.100, -.022), (.124, -.018), (.124, 0)]
CORRIMAO = [(-.030, 0), (.030, 0), (.034, .012), (.024, .020), (.034, .034), (.030, .050), (.014, .060), (-.014, .060), (-.030, .050), (-.034, .034), (-.024, .020), (-.034, .012)]


# ---------- peças planas ----------

def chapa(p, mat, cor, x0, z0, x1, z1, y, furos=(), cima=True):
    """Piso (cima) ou forro, com furos retangulares (x0, z0, x1, z1)."""
    xs = sorted({x0, x1, *(q for f in furos for q in (f[0], f[2]) if x0 < q < x1)})
    zs = sorted({z0, z1, *(q for f in furos for q in (f[1], f[3]) if z0 < q < z1)})
    for a, b in zip(xs, xs[1:]):
        for c, d in zip(zs, zs[1:]):
            if any(f[0] <= a and b <= f[2] and f[1] <= c and d <= f[3] for f in furos):
                continue
            g = quad((a, y, d), (b - a, 0, 0), (0, 0, c - d), (a, -d)) if cima else quad((a, y, c), (b - a, 0, 0), (0, 0, d - c), (a, c))
            p.add(mat, cor, g, varia=0)


def laje(p, nome, x0, z0, x1, z1, y0, y1, furos=()):
    """Colisor da laje em caixas, desviando dos furos."""
    xs = sorted({x0, x1, *(q for f in furos for q in (f[0], f[2]))})
    for a, b in zip(xs, xs[1:]):
        corte = [z0]
        for f in sorted((f for f in furos if f[0] <= a and b <= f[2]), key=lambda f: f[1]):
            corte += [f[1], f[3]]
        corte.append(z1)
        for c, d in zip(corte[::2], corte[1::2]):
            if d - c > .01:
                p.solido(nome, (a + b) / 2, y0, (c + d) / 2, b - a, y1 - y0, d - c)


def _pt(eixo, q, u, y):
    return (u, y, q) if eixo == 'x' else (q, y, u)


def face(p, eixo, q, s, a, b, y0, y1, vaos, faixas):
    """Um lado de parede no plano q, com a normal para s. faixas: [(altura do topo, material, cor)], de baixo para cima."""
    us = sorted({a, b, *(k for v in vaos for k in v[:2] if a < k < b)})
    ys = sorted({y0, y1, *(f[0] for f in faixas if y0 < f[0] < y1), *(k for v in vaos for k in v[2:4] if y0 < k < y1)})
    for u0, u1 in zip(us, us[1:]):
        for h0, h1 in zip(ys, ys[1:]):
            if any(v[0] <= u0 + 1e-6 and u1 <= v[1] + 1e-6 and v[2] <= h0 + 1e-6 and h1 <= v[3] + 1e-6 for v in vaos):
                continue
            _, mat, cor = next(f for f in faixas if h1 <= f[0] + 1e-6)
            A, B, sg = (u0, u1, 1) if (s > 0) == (eixo == 'x') else (u1, u0, -1)
            p.add(mat, cor, quad(_pt(eixo, q, A, h0), np.subtract(_pt(eixo, q, B, h0), _pt(eixo, q, A, h0)), (0, h1 - h0, 0), (sg * A, h0 - y0)), varia=0)


def requadro(p, eixo, pos, vao, mat='reboco_velho', cor=CAL, chao=False):
    """As quatro faces internas de um vão."""
    u0, u1, h0, h1 = vao
    centro = np.array(_pt(eixo, pos, (u0 + u1) / 2, (h0 + h1) / 2))
    d = np.subtract(_pt(eixo, pos + TH, 0, 0), _pt(eixo, pos, 0, 0))
    for (ua, ya), (ub, yb) in (((u0, h0), (u0, h1)), ((u1, h0), (u1, h1)), ((u0, h1), (u1, h1)), ((u0, h0), (u1, h0))):
        if ya == yb == h0 and not chao:
            continue
        A = np.array(_pt(eixo, pos - TH / 2, ua, ya))
        lado = np.subtract(_pt(eixo, pos - TH / 2, ub, yb), A)
        g = quad(A, lado, d)
        if ((centro - g[0].mean(0)) * g[3][0, 0]).sum() < 0:
            g = quad(A + d, lado, -d)
        p.add(mat, cor, g, varia=0)


def bloco(p, nome, eixo, pos, a, b, y0, y1, vaos=()):
    """Colisores da parede, com os vãos em alturas de mundo."""
    us = sorted({a, b, *(k for v in vaos for k in v[:2] if a < k < b)})
    for u0, u1 in zip(us, us[1:]):
        v = next((v for v in vaos if v[0] <= u0 + 1e-6 and u1 <= v[1] + 1e-6), None)
        for h0, h1 in ([(y0, y1)] if v is None else [(y0, v[2]), (v[3], y1)]):
            if h1 - h0 > .005:
                q = ((u0 + u1) / 2, h0, pos, u1 - u0, h1 - h0, TH) if eixo == 'x' else (pos, h0, (u0 + u1) / 2, TH, h1 - h0, u1 - u0)
                p.solido(nome, *q)


def corrida(p, eixo, q, s, trechos, y, perfil, mat, cor):
    """Moldura corrida sobre a face q, com a frente para s."""
    nx, nz = (0, s) if eixo == 'x' else (s, 0)
    for a, b in trechos:
        c = (a + b) / 2
        with p.em(*_pt(eixo, q, c, y), r=FRENTE[nx, nz]):
            p.add(mat, cor, perfilado(perfil, b - a), varia=.03)


def lambri(p, eixo, q, s, trechos, y, h, cor):
    """Rodapé alto, painéis almofadados e barra. O fundo é a faixa de madeira da própria face."""
    corrida(p, eixo, q, s, trechos, y, RODALTO, 'madeira_velha', cor)
    corrida(p, eixo, q, s, trechos, y + h - .045, PAINEL, 'madeira_velha', cor)
    nx, nz = (0, s) if eixo == 'x' else (s, 0)
    for a, b in trechos:
        n = max(int((b - a) / .62), 1)
        w = (b - a) / n
        if w < .22:
            continue
        for i in range(n):
            with p.em(*_pt(eixo, q, a + w * (i + .5), y), r=FRENTE[nx, nz]):
                almofadado(p, 'madeira_velha', cor, 0, .245, .002, w - .12, h - .34)


# ---------- vão em arco ----------

def curva_arco(l, h, flecha, n=14, folga=0.0):
    """Contorno aberto do vão: sobe à esquerda, faz o arco abatido e desce à direita. Encolhe por `folga`."""
    m, hy, f = l / 2 - folga, h - flecha, flecha - folga
    t = np.linspace(PI, 0, n)
    arco = np.stack([m * np.cos(t), hy + f * np.sin(t)], -1)
    return np.vstack([[(-m, 0)], arco, [(m, 0)]])


def faixa_arco(p, mat, cor, l, h, flecha, dentro, fora, z0, z1, n=14):
    """Caixilho que acompanha o arco, da folga `dentro` à folga `fora` (negativa sai do vão)."""
    a, b = curva_arco(l, h, flecha, n, dentro), curva_arco(l, h, flecha, n, fora)
    q = lambda c, z: np.stack([c[:, 0], c[:, 1], np.full(len(c), z)], -1)
    P = np.stack([q(a, z0), q(a, z1), q(b, z1), q(b, z0), q(a, z0)])
    comp = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(a, axis=0), axis=1))])
    larg = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P[:, 0], axis=0), axis=1))])
    g = malha(P, np.stack(np.broadcast_arrays(larg[:, None], comp[None]), -1), ang=35)
    # na face da frente a normal precisa ter +Z
    i = np.argmax(np.abs(g[3][:, :, 2].mean(1)) * (g[0][g[1]][:, :, 2].mean(1) > max(z0, z1) - 1e-4))
    if g[3][i, :, 2].mean() < 0:
        g = (g[0], g[1][:, ::-1], g[2][:, ::-1], -g[3][:, ::-1])
    p.add(mat, cor, g, varia=.02)


def cantoneira(p, casca_, mat, cor, l, h, flecha, uv0, n=14):
    """Fecha os cantos entre o arco e o vão retangular: face de dentro, face de fora e o intradorso."""
    c = curva_arco(l, h, flecha, n)[1:-1]
    topo = np.stack([c[:, 0], np.full(len(c), h)], -1)
    for z, alvo, m, k in ((TH / 2, p, mat, cor), (-TH / 2, casca_, 'fosco', '#6f6a62')):
        P = np.stack([np.stack([q[:, 0], q[:, 1], np.full(len(q), z)], -1) for q in (c, topo)])
        alvo.add(m, k, malha(P, P[..., :2] + uv0, ang=80, vira=z < 0), varia=0)
    P = np.stack([np.stack([c[:, 0], c[:, 1], np.full(len(c), z)], -1) for z in (-TH / 2, TH / 2)])
    p.add('reboco_velho', CAL, malha(P, np.stack([P[..., 0], P[..., 2]], -1), ang=80, vira=False), varia=0)


def janela_arco(p, leve, casca_, eixo, pos, c, l, y0, y1, dentro, parede_, base, flecha=.42, folhas=True, pano_=None, cor=JACARANDA, porta=False):
    """Janela de guilhotina antiga com bandeira em arco, folhas de madeira abertas para dentro e cortina gasta.

    parede_: (material, cor) da parede. base: y do pé da parede, para a UV do papel seguir."""
    h = y1 - y0
    r = (0 if dentro > 0 else 2) if eixo == 'x' else (1 if dentro > 0 else 3)
    onde = _pt(eixo, pos, c, y0)
    sg = 1 if (dentro > 0) == (eixo == 'x') else -1
    with p.em(*onde, r=r), leve.em(*onde, r=r), casca_.em(*onde, r=r):
        cantoneira(p, casca_, *parede_, l, h, flecha, (sg * c, y0 - base))
        faixa_arco(p, 'madeira_velha', cor, l, h, flecha, .045, 0, -.05, .05)                      # aduela
        faixa_arco(p, 'madeira_velha', cor, l, h, flecha, -.006, -.095, TH / 2, TH / 2 + .022)     # guarnição
        faixa_arco(p, 'madeira_velha', cor, l, h, flecha, -.070, -.112, TH / 2, TH / 2 + .036)
        hb = h - flecha  # travessa que separa a bandeira
        ini = 2.1 if porta else .045
        p.cx('madeira_velha', cor, 0, hb - .03, 0, l - .08, .06, .09, r=.008)
        for k in range(1, 6):  # raios da bandeira
            t = PI * k / 6
            a, b = np.array([.13 * math.cos(t), hb + .03 + .10 * math.sin(t)]), np.array([(l / 2 - .05) * math.cos(t), hb + (flecha - .05) * math.sin(t)])
            p.add('madeira_velha', cor, tubo([(*a, 0), (*b, 0)], .009, 5, 1))
        t = np.linspace(0, PI, 9)
        p.add('madeira_velha', cor, tubo(np.stack([.13 * np.cos(t), hb + .03 + .10 * np.sin(t), 0 * t], -1), .010, 5, 1))
        contorno_ = curva_arco(l, h, flecha, 14, .03)
        P = np.stack([np.stack([contorno_[:, 0], np.full(len(contorno_), max(ini, .03)), 0 * contorno_[:, 0]], -1),
                      np.stack([contorno_[:, 0], np.maximum(contorno_[:, 1], max(ini, .03)), 0 * contorno_[:, 0]], -1)])
        leve.add('vidro_velho', '#ffffff', malha(P, P[..., :2], ang=80), varia=0)
        p.solido('vidros', 0, 0, 0, l, h, TH)
        if porta:
            return
        for x in (-l / 2 + .065, 0, l / 2 - .065):  # caixilhos em quadrados
            p.cx('madeira_velha', cor, x, .045, 0, .046 if x else .030, hb - .07, .036, r=.006, fio=1)
        for k, e in ((0, .06), (1, .022), (2, .050), (3, .022)):
            p.cx('madeira_velha', cor, 0, .045 + k * (hb - .07) / 4, .004 if k < 2 else -.004, l - .11, e, .034, r=.005)
        for x in (-l / 4, l / 4):
            p.cx('madeira_velha', cor, x, .045, 0, .018, hb - .07, .022, r=.004, fio=1)
        p.add('madeira_velha', cor, tampo(l + .26, .040, .20, .012, .010, 3), 0, -.036, .075)
        p.cx('madeira_velha', cor, 0, -.10, TH / 2 + .012, l + .18, .064, .024, r=.006)
        if folhas:
            for s in (-1, 1):  # folha escura aberta, meio torta
                with p.em(s * (l / 2 + .02), .0, TH / 2 + .040, ry=-s * (.16 + .05 * (s > 0))):
                    w = l / 2 - .02
                    p.cx('madeira_velha', cor, s * w / 2, .01, 0, w, hb - .02, .026, r=.005, fio=1)
                    for yy, hh in ((.10, hb * .40), (hb * .40 + .20, hb * .46)):
                        almofadado(p, 'madeira_velha', cor, s * w / 2, yy, .013, w - .14, hh)
                    for yy in (.18, hb - .25):
                        p.cx('metal', FERRO, s * .07, yy, .016, .14, .028, .006, r=.002)
        if pano_:
            from arquitetura import cortina
            yc = h + .14
            p.add('metal', LATAO, tubo([(-l / 2 - .34, yc, TH / 2 + .15), (l / 2 + .34, yc, TH / 2 + .15)], .016, 8, 1))
            for s in (-1, 1):
                p.add('metal', LATAO, esfera(.032, 10, 7), s * (l / 2 + .36), yc, TH / 2 + .15)
                p.add('metal', LATAO, tubo([(s * (l / 2 + .24), yc - .02, TH / 2), (s * (l / 2 + .24), yc - .02, TH / 2 + .15)], .008, 6, 1))
                cw = .40
                leve.add('cortina', pano_, cortina(cw, yc + y0 - base - .02, s, int(c * 31 + s + 9)), s * (l / 2 + .30 - cw / 2), yc, TH / 2 + .15, varia=0)


def gateira(p, eixo, pos, c, y0, dentro, l=.70, h=.40):
    """Respiro do porão alto: vão baixo com moldura de tijolo e grade de ferro."""
    r = (0 if dentro > 0 else 2) if eixo == 'x' else (1 if dentro > 0 else 3)
    onde = _pt(eixo, pos, c, y0)
    with p.em(*onde, r=r):
        n = 8
        for i in range(n):  # tijolos em pé, como verga
            p.cx('tijolo', '#ffffff', -l / 2 - .05 + (l + .10) * (i + .5) / n, h + .002, TH / 2 - .02, (l + .10) / n - .012, .16 + rr(-.008, .008), .075, r=.008, varia=.12)
        for i in range(4):
            p.cx('tijolo', '#ffffff', -l / 2 + l * (i + .5) / 4, -.058, TH / 2 - .02, l / 4 - .012, .056, .09, r=.007, varia=.12)
        for s in (-1, 1):
            for i in range(5):
                p.cx('tijolo', '#ffffff', s * (l / 2 + .055 + .012 * (i % 2)), i * h / 5, TH / 2 - .02, .10 + .024 * (i % 2), h / 5 - .010, .07, r=.007, varia=.12)
        for i in range(5):
            p.add('metal', FERRUGEM, tubo([(-l / 2 + l * (i + .5) / 5, 0, .01), (-l / 2 + l * (i + .5) / 5, h, .01)], .010, 6, 1))
        p.add('metal', FERRUGEM, tubo([(-l / 2, h * .5, .01), (l / 2, h * .5, .01)], .009, 6, 1))
        p.solido('vidros', 0, 0, 0, l, h, TH)


# ---------- os três pisos ----------

def porao(p, a):
    """p: porão. a: adega."""
    X0, X1, Z0, Z1 = 0, 14, 0, 6
    PED, H = '#e4ddd0', -PY
    chapa(p, 'lajeado', '#f2ede4', 0, 0, 8, 6, PY)
    chapa(a, 'lajeado', '#ded8ce', 8, 0, 14, 6, PY)
    p.solido('pisos', 7, PY - .3, 3, 14.6, .3, 6.6)
    chapa(p, 'tabua_velha', '#b59e84', 0, 0, 8, 6, FORRO_P, [VAO_ESCADA], cima=False)
    chapa(a, 'tabua_velha', '#b59e84', 8, 0, 14, 6, FORRO_P, [POCO], cima=False)
    pedra = lambda cor=PED, topo=9: [(topo, 'pedra', cor)]
    gat = lambda c: (c - .35, c + .35, -.86, -.46)
    vz = [gat(1.95), gat(4.95), gat(12.7)]
    vx = [gat(3.0)]
    f = TH / 2
    face(p, 'x', Z0, 1, 0, 8 - f, PY, FORRO_P, vz, pedra())
    face(a, 'x', Z0, 1, 8 + f, 14, PY, FORRO_P, vz, pedra('#d6cfc2'))
    face(p, 'x', Z1, -1, 0, 8 - f, PY, FORRO_P, [], pedra())
    face(a, 'x', Z1, -1, 8 + f, 14, PY, FORRO_P, [], pedra('#d6cfc2'))
    face(p, 'z', X0, 1, 0, 6, PY, FORRO_P, vx, pedra())
    face(a, 'z', X1, -1, 0, 6, PY, FORRO_P, [], pedra('#d6cfc2'))
    misto = [(PY + 1.15, 'pedra', PED), (9, 'reboco_velho', '#cfc4ad')]
    face(p, 'z', 8 - f, -1, 0, 6, PY, FORRO_P, [PORTA_ADEGA], misto)
    face(a, 'z', 8 + f, 1, 0, 6, PY, FORRO_P, [PORTA_ADEGA], misto)
    requadro(p, 'z', 8.0, PORTA_ADEGA, 'pedra', PED)
    for q, pos, eixo in [(v, Z0 - f, 'x') for v in vz] + [(v, X0 - f, 'z') for v in vx]:
        requadro(a if eixo == 'x' and q[0] > 8 else p, eixo, pos, q, 'pedra', PED, chao=True)
    bloco(p, 'paredes', 'x', Z0 - f, -TH, 14 + TH, PY, FORRO_P, vz)
    bloco(p, 'paredes', 'x', Z1 + f, -TH, 14 + TH, PY, FORRO_P)
    bloco(p, 'paredes', 'z', X0 - f, 0, 6, PY, FORRO_P, vx)
    bloco(p, 'paredes', 'z', X1 + f, 0, 6, PY, FORRO_P)
    bloco(p, 'paredes', 'z', 8.0, 0, 6, PY, FORRO_P, [PORTA_ADEGA])
    for c in (1.95, 4.95):
        gateira(p, 'x', Z0 - f, c, -.86, 1)
    gateira(a, 'x', Z0 - f, 12.7, -.86, 1)
    gateira(p, 'z', X0 - f, 3.0, -.86, 1)
    # barrotes ao longo de X, com o vão do cano livre junto da parede
    for z in (1.15, 1.85, 2.55, 3.25, 3.95, 4.65):
        for alvo, x0, x1 in ((p, 0, 7.93), (a, 8.07, 14)):
            alvo.cx('madeira_velha', CARCOMIDA, (x0 + x1) / 2, BARROTE, z, x1 - x0, FORRO_P - BARROTE, .13, r=.018, s=2, fio=0, varia=.10)
    for alvo, x0, x1 in ((p, 0, VAO_ESCADA[0] - .07), (p, 5.67, 7.93), (a, 8.07, 12.0)):
        alvo.cx('madeira_velha', CARCOMIDA, (x0 + x1) / 2, BARROTE, 5.36, x1 - x0, FORRO_P - BARROTE, .13, r=.018, s=2, fio=0, varia=.10)
    p.solido('forro_porao', 4.0, BARROTE, 2.90, 8.0, .24, 3.64)
    a.solido('forro_porao', 11.0, BARROTE, 2.90, 6.0, .24, 3.64)
    # moldura do vão da escada, por baixo
    x0, z0, x1, z1 = VAO_ESCADA
    p.cx('madeira_velha', IMBUIA, (x0 + x1) / 2, BARROTE, z0 - .035, x1 - x0 + .14, .30, .07, r=.008)
    for x in (x0 - .035, x1 + .035):
        p.cx('madeira_velha', IMBUIA, x, BARROTE, (z0 + z1) / 2, .07, .30, z1 - z0, r=.008)
    # viga mestra sobre dois esteios com cepo de pedra
    p.cx('madeira_velha', IMBUIA, 4.0, BARROTE - .22, 3.02, .22, .22, 3.72, r=.022, s=2, varia=.03)
    p.solido('viga_mestra', 4.0, BARROTE - .22, 3.02, .22, .22, 3.72)
    for i, z in enumerate((1.34, 4.70)):
        p.cx('madeira_velha', IMBUIA, 4.0, PY + .22, z, .19, BARROTE - .22 - PY - .22, .19, r=.026, s=2, fio=1)
        p.cx('pedra', PED, 4.0, PY, z, .36, .23, .36, r=.05, s=3, div=2, amassa=.010)
        for s in (-1, 1):
            if 1.3 < z + s * .4 < 4.8:
                p.add('madeira_velha', IMBUIA, tubo([(4.0, BARROTE - .70, z), (4.0, BARROTE - .22, z + s * .46)], .045, 6, 1))
        p.solido(f'esteio_porao_{i + 1}', 4.0, PY, z, .22, BARROTE - .22 - PY, .22)
    # verga de madeira e cantaria na porta da adega
    za, zb, _, yt = PORTA_ADEGA
    for alvo, x, s in ((p, 8 - f, -1), (a, 8 + f, 1)):
        alvo.cx('madeira_velha', IMBUIA, x + s * .018, yt, (za + zb) / 2, .07, .22, zb - za + .50, r=.014, s=2)
        for lado, zz in ((-1, za), (1, zb)):
            for k in range(7):
                w = .26 if k % 2 else .17
                alvo.cx('pedra', '#efe8da', x + s * .012, PY + k * .293, zz + lado * w / 2, .055, .285, w, r=.018, s=2, varia=.10)


def escada_porao(p):
    """Escada de madeira aberta: duas pernas, 13 pisadas gastas e corrimão. O vão embaixo dela é esconderijo."""
    xt, dx, dy, n, z0, z1 = (ESC[k] for k in ('xt', 'passo', 'sobe', 'n', 'z0', 'z1'))
    ang = math.atan2(dy, dx)
    for i in range(1, n):
        x, y = xt - i * dx, -i * dy
        p.add('madeira_velha', IMBUIA, tampo(z1 - z0 - .04, .042, dx + .035, .012, .010, 3), x + dx / 2, y - .042, (z0 + z1) / 2, ry=PI / 2, varia=.12)
    comp = n * math.hypot(dx, dy)
    xm, ym = xt - n * dx / 2, -n * dy / 2
    for z in (z0 + .015, z1 - .015):
        p.cx('madeira_velha', JACARANDA, xm + .02, ym - .19, z, comp + .06, .24, .045, r=.008, rz=ang, fio=0)
    # corrimão do lado aberto: do térreo ao porão
    zc = z0 + .02
    alto = lambda x: -(xt - x) / dx * dy + .84
    xa, xb = xt - n * dx + .06, xt - .02
    p.add('madeira_velha', JACARANDA, perfilado(CORRIMAO, (xb - xa) / math.cos(ang), ang=50), (xa + xb) / 2, alto((xa + xb) / 2), zc, rz=ang, varia=0)
    for i in range(1, n):
        x = xt - i * dx + dx / 2
        base = -i * dy
        h = alto(x) - base + .01
        p.add('madeira_velha', JACARANDA, torno([(0, 0), (.017, 0), (.017, h * .10), (.011, h * .13), (.019, h * .20), (.022, h * .34), (.011, h * .60), (.016, h * .68), (.013, h), (0, h)], 7, ang=50), x, base, zc)
    pilarete(p, xa - .04, PY, zc, 1.02)
    # rampa: das quinas dos degraus, com 10 cm de espessura
    a, b = xt - n * dx, xt
    rampa = [(x, y + e, z) for z in (z0 - .02, z1 + .04) for e in (0, -.10) for x, y in ((a, PY), (b, 0))]
    guarda = [(x, y + e, z) for z in (zc - .02, zc + .02) for e in (.02, .86) for x, y in ((a, PY), (b, 0))]
    return dict(escada_porao=[rampa], guarda_da_escada=[guarda])


def pilarete(p, x, y, z, h, cor=JACARANDA):
    p.cx('madeira_velha', cor, x, y, z, .105, .17, .105, r=.008)
    p.cx('madeira_velha', cor, x, y + .17, z, .080, h - .17, .080, r=.014, s=2, fio=1)
    p.cx('madeira_velha', cor, x, y + h - .03, z, .108, .028, .108, r=.008)
    p.add('madeira_velha', cor, torno([(0, 0), (.032, 0), (.024, .012), (.048, .044), (.043, .074), (.019, .096), (0, .100)], 12, ang=60), x, y + h - .004, z)


def guarda_corpo(p, xa, za, xb, zb, y, h=.88, cor=JACARANDA):
    l, eixo_x = math.hypot(xb - xa, zb - za), abs(xb - xa) > .01
    with p.em((xa + xb) / 2, y, (za + zb) / 2, 0 if eixo_x else 1):
        p.add('madeira_velha', cor, perfilado(CORRIMAO, l, ang=50), 0, h - .06, 0)
        p.cx('madeira_velha', cor, 0, .05, 0, l, .04, .05, r=.008)
        n = max(round(l / .14), 2)
        for i in range(1, n):
            q = h - .14
            p.add('madeira_velha', cor, torno([(0, 0), (.017, 0), (.017, q * .10), (.011, q * .13), (.019, q * .20), (.022, q * .34), (.011, q * .60), (.016, q * .68), (.013, q), (0, q)], 7, ang=50), -l / 2 + l * i / n, .085, 0)
        p.solido('guarda_corpo_hall', 0, 0, 0, l, h, .07)


def terreo(h, b, leve, casca_):
    """h: hall da escadaria. b: biblioteca."""
    f, LA = TH / 2, 1.10
    papel = lambda cor, lam=LAMBRI: [(LA, 'madeira_velha', lam), (9, 'papel_parede', cor)]
    hall, bib = papel(VERDE), papel(VINHO)
    chapa(h, 'tabua_velha', '#f1e3d2', 0, 0, 7, 6, 0, [VAO_ESCADA])
    chapa(b, 'tabua_velha', '#e2cdb8', 7, 0, 14, 6, 0, [POCO])
    laje(h, 'pisos', -TH, -TH, 14 + TH, 6 + TH, FORRO_P, 0, [VAO_ESCADA, POCO])
    # janelas em arco na fachada (z = 0) e a porta da rua, com bandeira, em x = 0
    JH, JB = (1.15, 3.55), (8.35, 10.95)
    L, Y0, Y1 = 1.10, .72, 2.72
    vz = [(x, x + L, Y0, Y1) for x in JH + JB]
    RUA = (2.35, 3.65, 0, 2.86)
    face(h, 'x', 0, 1, 0, 7 - f, 0, TETO, vz, hall)
    face(b, 'x', 0, 1, 7 + f, 14, 0, TETO, vz, bib)
    face(h, 'x', 6, -1, 0, 7 - f, 0, TETO, [], hall)
    face(b, 'x', 6, -1, 7 + f, 14, 0, TETO, [], bib)
    face(h, 'z', 0, 1, 0, 6, 0, TETO, [RUA], hall)
    face(b, 'z', 14, -1, 0, 6, 0, TETO, [], bib)
    face(h, 'z', 7 - f, -1, 0, 6, 0, TETO, [PORTA_BIB], hall)
    face(b, 'z', 7 + f, 1, 0, 6, 0, TETO, [PORTA_BIB], bib)
    for v in vz:
        requadro(h if v[0] < 7 else b, 'x', -f, v, chao=True)
    requadro(h, 'z', -f, RUA)
    requadro(h, 'z', 7.0, PORTA_BIB, 'madeira_velha', JACARANDA)
    bloco(h, 'paredes', 'x', -f, -TH, 14 + TH, 0, TETO, vz)
    bloco(h, 'paredes', 'x', 6 + f, -TH, 14 + TH, 0, TETO)
    bloco(h, 'paredes', 'z', -f, 0, 6, 0, TETO, [RUA])
    bloco(h, 'paredes', 'z', 14 + f, 0, 6, 0, TETO)
    bloco(h, 'paredes', 'z', 7.0, 0, 6, 0, TETO, [PORTA_BIB])
    lam = lambda alvo, *t: lambri(alvo, *t, 0, LA, LAMBRI)
    G = .12  # guarnição
    lam(h, 'x', 0, 1, [(0, JH[0] - G), (JH[0] + L + G, JH[1] - G), (JH[1] + L + G, 7 - f)])
    lam(b, 'x', 0, 1, [(7 + f, JB[0] - G), (JB[0] + L + G, JB[1] - G), (JB[1] + L + G, 14)])
    lam(h, 'x', 6, -1, [(0, 2.9), (5.6, 7 - f)])
    lam(h, 'z', 0, 1, [(0, RUA[0] - G), (RUA[1] + G, 6)])
    lam(h, 'z', 7 - f, -1, [(0, PORTA_BIB[0] - G), (PORTA_BIB[1] + G, 6)])
    lam(b, 'z', 7 + f, 1, [(0, PORTA_BIB[0] - G), (PORTA_BIB[1] + G, 6)])
    lam(b, 'z', 14, -1, [(0, 1.30), (3.10, 6)])
    corrida(h, 'x', 6, -1, [(2.9, 5.6)], LA - .045, PAINEL, 'madeira_velha', LAMBRI)
    for x0 in JH:
        janela_arco(h, leve, casca_, 'x', -f, x0 + L / 2, L, Y0, Y1, 1, ('papel_parede', VERDE), 0, pano_='#8c5a55')
    for x0 in JB:
        janela_arco(b, leve, casca_, 'x', -f, x0 + L / 2, L, Y0, Y1, 1, ('papel_parede', VINHO), 0, pano_='#5f7468')
    janela_arco(h, leve, casca_, 'z', -f, 3.0, 1.30, 0, 2.86, 1, ('papel_parede', VERDE), 0, .62, False, None, porta=True)
    with h.em(-f, .010, 3.0, 1):  # porta da rua de duas folhas, fechada
        for s in (-1, 1):
            with h.em(-s * .606, 0, 0):
                folha_porta(h, .600, 2.17, JACARANDA, [(0, .14, .40, .62), (0, .90, .40, .52), (0, 1.56, .40, .50)], .05, mac=s)
        h.cx('madeira_velha', ESCURA, 0, 0, .030, .035, 2.17, .018, r=.004)
        h.add('metal', LATAO, toro(.055, .008, 20, 8), .30, 1.42, .038, rx=PI / 2)  # aldrava
        h.add('metal', LATAO, esfera(.022, 10, 7), .30, 1.478, .036)
        h.solido('porta_da_rua', 0, 0, 0, 1.30, 2.24, .12)
    # vão da biblioteca: guarnição larga, folhas abertas encostadas dos dois lados
    za, zb, _, hp = PORTA_BIB
    with h.em(7 - f, 0, (za + zb) / 2, 3), b.em(7 + f, 0, (za + zb) / 2, 1):
        for p in (h, b):
            for s in (-1, 1):
                p.add('madeira_velha', JACARANDA, perfilado(GUARN, hp - .12), s * ((zb - za) / 2 - .004), hp / 2 + .06, 0, rz=-s * PI / 2, varia=.02)
                p.cx('madeira_velha', JACARANDA, s * ((zb - za) / 2 + .034), 0, .012, .090, .13, .034, r=.006)
            p.add('madeira_velha', JACARANDA, perfilado(GUARN, zb - za + .15), 0, hp - .006, 0, varia=.02)
            p.cx('madeira_velha', JACARANDA, 0, hp + .07, .03, zb - za + .24, .035, .07, r=.010, s=2)
    with b.em(7 + f + .032, .008, zb + .02, 1, ry=-.05):
        folha_porta(b, .96, 2.20, JACARANDA, [(s * .216, y, .32, q) for s in (-1, 1) for y, q in ((.14, .70), (.94, .72), (1.76, .30))], .036, mac=-1)
        b.solido('porta_da_biblioteca', -.48, 0, 0, .96, 2.22, .07)
    # forros: tábuas e vigas no hall, estuque com cornija na biblioteca
    chapa(h, 'tabua_velha', '#cdb499', 0, 0, 7 - f, 6, TETO, [ALCAPAO], cima=False)
    chapa(b, 'reboco', '#b3a893', 7 + f, 0, 14, 6, TETO, cima=False)
    for z in (.62, 1.82, 4.20, 5.40):
        h.cx('madeira_velha', IMBUIA, 3.46, TETO - .15, z, 6.92, .15, .14, r=.016, s=2, fio=0, varia=.06)
    h.cx('madeira_velha', IMBUIA, 3.70 + .03, TETO - .15, 2.44, 6.40, .15, .12, r=.016, s=2, fio=0)
    h.cx('madeira_velha', IMBUIA, 3.70 + .03, TETO - .15, 3.56, 6.40, .15, .12, r=.016, s=2, fio=0)
    for eixo, q, s, t in (('x', 0, 1, (7 + f, 14)), ('x', 6, -1, (7 + f, 14)), ('z', 7 + f, 1, (0, 6)), ('z', 14, -1, (0, 6))):
        corrida(b, eixo, q, s, [t], TETO, CORNIJA, 'reboco_velho', '#efe6d4')
    laje(h, 'pisos_sotao', -TH, -TH, 14 + TH, 6 + TH, TETO, SY, [ALCAPAO, POCO])
    # caixilho do alçapão e o degrau fixo entre a escada e o piso do sótão
    x0, z0, x1, z1 = ALCAPAO
    for z, s in ((z0, 1), (z1, -1)):
        h.cx('madeira_velha', IMBUIA, (x0 + x1) / 2, TETO - .02, z + s * .010, x1 - x0, SY - TETO + .018, .020, r=.003)
    h.cx('madeira_velha', IMBUIA, x1 - .010, TETO - .02, (z0 + z1) / 2, .020, SY - TETO + .018, z1 - z0 - .04, r=.003)
    h.cx('madeira_velha', IMBUIA, x0 + .13, TETO - .02, (z0 + z1) / 2, .24, .13, z1 - z0 - .04, r=.010)
    # guarda-corpo em volta do vão da escada
    x0, z0, x1, z1 = VAO_ESCADA
    guarda_corpo(h, x0 - .04, z0 - .04, x1 - .06, z0 - .04, 0)
    guarda_corpo(h, x0 - .04, z0 - .04, x0 - .04, z1, 0)
    pilarete(h, x0 - .04, 0, z0 - .04, .96)
    pilarete(h, x1 - .02, 0, z0 - .04, 1.02)
    # caixa do monta-cargas atravessando a biblioteca
    X0, Z0, X1, Z1 = POCO
    b.cx('madeira_velha', LAMBRI, (X0 + X1) / 2, 0, (Z0 + 6) / 2 - .03, X1 - X0 + .12, TETO, 6 - Z0 + .06, r=.010, fio=1)
    with b.em((X0 + X1) / 2, 0, Z0 - .062, 2):
        for y, q in ((.24, .78), (1.14, .86), (2.12, .80)):
            almofadado(b, 'madeira_velha', LAMBRI, 0, y, .002, .74, q)
        b.cx('metal', LATAO, 0, 1.055, .008, .30, .055, .006, r=.003)  # plaquinha "carga"
    with b.em(X0 - .062, 0, 5.50, 3):
        for y, q in ((.24, .78), (1.14, .86), (2.12, .80)):
            almofadado(b, 'madeira_velha', LAMBRI, 0, y, .002, .62, q)
    b.solido('poco_do_monta_cargas', (X0 + X1) / 2, 0, (Z0 + 6) / 2 - .03, X1 - X0 + .12, TETO, 6 - Z0 + .06)


def _agua(p, mat, cor, lado, x0, x1, dy, furos=(), fora=False):
    """Uma água do telhado. lado: 0 para z < 3 e 1 para z > 3. furos em x, na faixa CLB_Z."""
    xs = sorted({x0, x1, *(q for f in CLARABOIAS for q in f)})
    zs = [-.35 if fora else -.02, *CLB_Z, 3.012]  # as duas águas têm os mesmos cortes e se cruzam na cumeeira: sem fresta
    k = math.hypot(1, .5)
    for a, b in zip(xs, xs[1:]):
        for c, d in zip(zs, zs[1:]):
            if any(f[0] <= a and b <= f[1] for f in furos) and c == CLB_Z[0]:
                continue
            z = lambda q: q if lado == 0 else 6 - q
            y = lambda q: SY + 1.3 + .5 * q + dy
            A, B, C = np.array((a, y(c), z(c))), np.array((b, y(c), z(c))), np.array((a, y(d), z(d)))
            g = quad(A, B - A, C - A, (a, c * k))
            if (g[3][0, 0][1] > 0) != fora:
                g = quad(B, A - B, C - A, (-b, c * k))
            p.add(mat, cor, g, varia=0)


def sotao(s, leve, casca_):
    f, VELHA = TH / 2, '#b9a88f'
    chapa(s, 'tabua_velha', '#e6dccd', 1, 0, 13, 6, SY, [ALCAPAO, POCO])
    for lado in (0, 1):
        _agua(s, 'tabua_velha', '#d2bfa5', lado, 1, 13, 0, CLARABOIAS if lado == 0 else ())
        _agua(casca_, 'fosco', '#4a3a34', lado, .75, 13.25, .13, CLARABOIAS if lado == 0 else (), fora=True)
    ang = math.atan2(.5, 1)
    k = 1 / math.cos(ang)
    # caibros, com as claraboias livres
    for i in range(17):
        x = 1.18 + i * .7275
        for lado in (0, 1):
            corta = lado == 0 and any(a - .06 < x < b + .06 for a, b in CLARABOIAS)
            for c, d in (((0, CLB_Z[0] - .05), (CLB_Z[1] + .05, 3)) if corta else ((0, 3),)):
                m = (c + d) / 2
                s.cx('madeira_velha', CARCOMIDA, x, ROOF(m) - .055, m if lado == 0 else 6 - m, .075, .10, (d - c) * k - .02, r=.012, fio=2, rx=(-1 if lado == 0 else 1) * ang, varia=.12)
    # tesouras: linha, pernas, dois pendurais e escoras. A viga da Zilu passa livre por cima da linha
    for i, x in enumerate((1.75, 4.05, 6.35, 9.3, 11.4)):
        s.cx('madeira_velha', IMBUIA, x, SY + 1.61, 3, .15, .16, 4.86, r=.018, s=2, fio=2, varia=.05)
        for lado in (-1, 1):
            z = 3 + lado * .92
            topo = float(ROOF(z)) - .08
            s.cx('madeira_velha', IMBUIA, x, SY + 1.76, z, .11, topo - SY - 1.76, .11, r=.014, fio=1)
            s.cx('madeira_velha', IMBUIA, x, float(ROOF(1.5)) - .118, 3 + lado * 1.5, .12, .13, 3 * k - .30, r=.016, fio=2, rx=(1 if lado > 0 else -1) * ang, varia=.05)
            for q in (-1, 1):  # chapa de ferro com cravos
                s.cx('metal', FERRUGEM, x + q * .078, SY + 1.66, z, .006, .26, .06, r=.001)
        s.solido('tesouras', x, SY + 1.61, 1.72, .15, .16, 2.20)
        s.solido('tesouras', x, SY + 1.61, 4.28, .15, .16, 2.20)
        for lado in (-1, 1):
            s.solido('tesouras', x, SY + 1.76, 3 + lado * .92, .11, .60, .11)
    # a viga do sótão, com o topo exatamente em 1,95
    s.cx('madeira_velha', JACARANDA, 7, SY + 1.77, 3, 11.86, .18, .24, r=.016, s=2, fio=0, varia=0)
    for x in (2.9, 5.2, 7.8, 10.3, 12.4):
        s.cx('metal', FERRUGEM, x, SY + 1.765, 3, .05, .1853, .246, r=.002)
    s.solido('viga_sotao', 7, SY + 1.77, 3, 11.86, .18, .24)
    s.cx('madeira_velha', IMBUIA, 7, SY + 2.62, 3, 11.9, .16, .06, r=.010, fio=0)  # cumeeira
    # paredes baixas e oitões
    for z, d in ((0, 1), (6, -1)):
        face(s, 'x', z, d, 1, 13, SY, SY + 1.33, [], [(99, 'reboco_velho', VELHA)])
        corrida(s, 'x', z, d, [(1, 13)], SY, [(0, 0), (.022, 0), (.022, .13), (.014, .145), (0, .145)], 'madeira_velha', CARCOMIDA)
        s.cx('madeira_velha', IMBUIA, 7, SY + 1.14, z + d * .05, 11.96, .12, .10, r=.014, fio=0)
        bloco(s, 'paredes', 'x', z - d * f, 1 - TH, 13 + TH, SY, SY + 1.42)
    # janela em arco no oitão oeste e óculo no leste
    JO, OC = (2.35, 3.65, SY + .55, SY + 2.0), (2.55, 3.45, SY + .95, SY + 1.85)
    for x, d, v in ((1, 1, JO), (13, -1, OC)):
        zs = sorted({0, 1, 2, 3, 4, 5, 6, v[0], v[1]})
        for a, b in zip(zs, zs[1:]):
            trechos = [(SY, None)]
            if v[0] <= a and b <= v[1]:
                trechos = [(SY, v[2]), (v[3], None)]
            for y0, y1 in trechos:
                ya, yb = (y1, y1) if y1 else (float(ROOF(a)) + .02, float(ROOF(b)) + .02)
                q = np.array([(x, y0, a), (x, y0, b), (x, yb, b), (x, ya, a)])
                uv = np.stack([q[:, 2] * -d, q[:, 1] - SY], -1)
                t = np.array([[0, 1, 2], [0, 2, 3]])
                g = geo(q, t, uv[t])
                if g[3][0, 0][0] * d < 0:
                    t = t[:, ::-1]
                    g = geo(q, t, uv[t])
                s.add('reboco_velho', VELHA, g, varia=0)
                qf = q - (d * TH, 0, 0)
                casca_.add('fosco', '#8d8577', geo(qf, t[:, ::-1], uv[t[:, ::-1]]), varia=0)
        requadro(s, 'z', x - d * f, v, chao=True)
        bloco(s, 'paredes', 'z', x - d * f, 0, 6, SY, SY + 2.9, [v])
    janela_arco(s, leve, casca_, 'z', 1 - f, 3.0, 1.30, JO[2], JO[3], 1, ('reboco_velho', VELHA), SY, .60, False, None, IMBUIA)
    with s.em(13 + f, SY + 1.40, 3.0, 3), leve.em(13 + f, SY + 1.40, 3.0, 3):  # óculo
        t = np.linspace(0, TAU, 25)
        anel_ = lambda r, z: np.stack([r * np.cos(t), r * np.sin(t), 0 * t + z], -1)
        quina = np.maximum(np.abs(np.cos(t)), np.abs(np.sin(t)))
        P = np.stack([anel_(.36, f), np.stack([.46 * np.cos(t) / quina, .46 * np.sin(t) / quina, 0 * t + f], -1)])
        s.add('reboco_velho', VELHA, malha(P, P[..., :2], ang=80, vira=True), varia=0)
        P = np.stack([anel_(.36, -f), anel_(.36, f)])
        s.add('reboco_velho', CAL, malha(P, np.stack([np.broadcast_to(t * .36, (2, 25)), P[..., 2]], -1), ang=80), varia=0)
        s.add('madeira_velha', IMBUIA, toro(.37, .034, 30, 8), 0, 0, f + .006, rx=PI / 2)
        for a in (0, PI / 2):
            s.add('madeira_velha', IMBUIA, tubo([(-.36 * math.cos(a), -.36 * math.sin(a), 0), (.36 * math.cos(a), .36 * math.sin(a), 0)], .014, 6, 1))
        leve.add('vidro_velho', '#ffffff', cil(.355, .355, .002, 24, 0), 0, 0, 0, rx=PI / 2, varia=0)
        s.solido('vidros', 0, -.45, 0, .9, .9, TH)
    # claraboias: caixilho de ferro, vidro e a fuga da telha
    for a, b in CLARABOIAS:
        c, m = (a + b) / 2, sum(CLB_Z) / 2
        with s.em(c, float(ROOF(m)), m, rx=-ang), leve.em(c, float(ROOF(m)), m, rx=-ang):
            w, l = b - a, (CLB_Z[1] - CLB_Z[0]) * k
            for q in (-1, 1):
                s.cx('madeira_velha', IMBUIA, q * (w / 2 - .012), -.035, 0, .034, .17, l + .02, r=.005, fio=2)
                s.cx('madeira_velha', IMBUIA, 0, -.035, q * (l / 2 - .012), w, .17, .034, r=.005, fio=0)
            for q in (-1, 1):
                s.cx('metal', FERRO, q * w / 6, .06, 0, .020, .024, l - .04, r=.003)
            s.cx('metal', FERRO, 0, .06, 0, w - .04, .024, .020, r=.003)
            leve.add('vidro_velho', '#ffffff', quad((-w / 2 + .02, .075, l / 2 - .02), (w - .04, 0, 0), (0, 0, -l + .04)), varia=0)
    # poço do monta-cargas: caixa de tábuas com a boca para o sul e a roldana em cima
    X0, Z0, X1, Z1 = POCO
    for x in (X0 - .03, X1 + .03):
        s.cx('madeira_velha', CARCOMIDA, x, SY, (Z0 + Z1) / 2, .045, 1.0, Z1 - Z0 + .06, r=.006, fio=1)
        s.solido('caixa_do_monta_cargas', x, SY, (Z0 + Z1) / 2, .045, 1.0, Z1 - Z0 + .06)
    s.cx('madeira_velha', CARCOMIDA, (X0 + X1) / 2, SY, Z1 + .02, X1 - X0 + .10, 1.0, .035, r=.004, fio=1)
    s.solido('caixa_do_monta_cargas', (X0 + X1) / 2, SY, Z1 + .02, X1 - X0 + .10, 1.0, .035)
    s.cx('madeira_velha', IMBUIA, (X0 + X1) / 2, SY + .98, (Z0 + Z1) / 2 - .05, X1 - X0 + .14, .045, .80, r=.010, fio=0)
    s.solido('caixa_do_monta_cargas', (X0 + X1) / 2, SY + .98, (Z0 + Z1) / 2 - .05, X1 - X0 + .14, .045, .80)
    s.add('metal', FERRUGEM, toro(.135, .020, 26, 8), (X0 + X1) / 2, SY + 1.17, 5.28, rz=PI / 2)
    for i in range(5):
        a = i * TAU / 5
        s.add('metal', FERRUGEM, tubo([((X0 + X1) / 2, SY + 1.17, 5.28), ((X0 + X1) / 2, SY + 1.17 + .13 * math.sin(a), 5.28 + .13 * math.cos(a))], .008, 5, 1))
    for q in (-1, 1):
        s.cx('madeira_velha', IMBUIA, (X0 + X1) / 2 + q * .07, SY + 1.02, 5.28, .035, .20, .07, r=.006)
    # fundo escuro logo abaixo do piso: sem ele o poço mostrava a biblioteca por dentro
    chapa(s, 'fosco', '#0d0a08', X0, Z0, X1, Z1, SY - .16)
    # telhado como colisor
    telha = [[(x, float(ROOF(z)) + e, z) for x in (.9, 13.1) for e in (0, .2) for z in par] for par in ((-.1, 3.0), (3.0, 6.1))]
    return dict(telhado=telha)


def poco_adega(a):
    """Boca do monta-cargas na adega: montantes, verga e guias, com fundo de tábuas."""
    X0, Z0, X1, Z1 = POCO
    for x in (X0 - .05, X1 + .05):
        a.cx('madeira_velha', IMBUIA, x, PY, Z0 - .02, .10, -PY + FORRO_P, .10, r=.014, fio=1)
        a.cx('madeira_velha', CARCOMIDA, x, PY, (Z0 + 6) / 2 + .02, .045, -PY + FORRO_P, 6 - Z0 - .06, r=.004, fio=1)
        a.solido('caixa_do_monta_cargas_adega', x, PY, (Z0 + 6) / 2 - .03, .10, -PY + FORRO_P, 6 - Z0 + .08)
    a.cx('madeira_velha', IMBUIA, (X0 + X1) / 2, PY + 1.15, Z0 - .02, X1 - X0, .16, .10, r=.012, fio=0)
    a.cx('madeira_velha', CARCOMIDA, (X0 + X1) / 2, PY + 1.31, Z0 - .01, X1 - X0, -PY + FORRO_P - 1.31, .03, r=.004, fio=1)
    a.solido('caixa_do_monta_cargas_adega', (X0 + X1) / 2, PY + 1.15, Z0 - .02, X1 - X0, -PY + FORRO_P - 1.15, .10)
    chapa(a, 'fosco', '#0d0a08', X0, Z0, X1, Z1, FORRO_P + .02, cima=False)
    for x in (X0 + .015, X1 - .015):
        a.cx('metal', FERRUGEM, x, PY, Z1 - .30, .012, -PY + FORRO_P, .03, r=.002)


def casca(p):
    """As faces de fora do porão e do térreo e as coberturas baixas: seguram a lua e aparecem nas janelas de quina."""
    gat = lambda c: (c - .35, c + .35, -.86, -.46)
    vz = [gat(1.95), gat(4.95), gat(12.7)] + [(x, x + 1.10, .72, 2.72) for x in (1.15, 3.55, 8.35, 10.95)]
    FA = [(-.05, 'fosco', '#6f6a62'), (99, 'fosco', '#a79f90')]
    face(p, 'x', -TH, -1, -TH, 14 + TH, -1.2, SY + .1, vz, FA)
    face(p, 'x', 6 + TH, 1, -TH, 14 + TH, -1.2, SY + .1, [], FA)
    face(p, 'z', -TH, -1, -TH, 6 + TH, -1.2, SY + .1, [gat(3.0), (2.35, 3.65, 0, 2.86)], FA)
    face(p, 'z', 14 + TH, 1, -TH, 6 + TH, -1.2, SY + .1, [], FA)
    for z, d in ((-TH, -1), (6 + TH, 1)):
        face(p, 'x', z, d, 1 - TH, 13 + TH, SY, SY + 1.35, [], FA)
    for x0, x1 in ((-.5, .87), (13.13, 14.5)):
        chapa(p, 'fosco', '#4a3a34', x0, -.5, x1, 6.5, SY + .12)
    # lajes no miolo dos pisos: seguram o luar mesmo quando visibilidade.gd esconde o andar de cima
    chapa(p, 'fosco', '#4a3a34', -TH, -TH, 14 + TH, 6 + TH, -.03, [VAO_ESCADA])
    chapa(p, 'fosco', '#4a3a34', -TH, -TH, 14 + TH, 6 + TH, SY - .10, [ALCAPAO])


# ---------- lá fora, à noite ----------

def jardim(p):
    """Jardim abandonado sob a lua: grama alta, muro com portão, árvores peladas, casas com janela acesa e a serra."""
    sorte = np.random.default_rng(17)
    CH = -1.1
    chapa(p, 'fosco', '#3f4a3c', -45, -45, 59, 50, CH, [(-.10, -.10, 14.10, 6.10)])  # com o buraco da casa: o porão fica abaixo do jardim
    p.cx('fosco', '#6d6a63', -4.5, CH, 3.0, 7.6, .04, 1.5, r=0)
    for i in range(100):  # touceiras
        x, z = (sorte.uniform(-9, 22), sorte.uniform(-7.2, -.9)) if i % 3 else (sorte.uniform(-8, -.9), sorte.uniform(-3, 9))
        if -8.5 < x < -.5 and 2.0 < z < 4.0:
            continue
        for k in range(3):
            p.add('folha', '#5d7250', folha_planta(sorte.uniform(.22, .60), .035, sorte.uniform(.3, 1.3), 3), x + sorte.uniform(-.1, .1), CH, z + sorte.uniform(-.1, .1), ry=sorte.uniform(0, TAU), varia=.3)
    # muro com pingadeira e portão de ferro
    p.cx('fosco', '#8b867a', 6, CH, -8.2, 34, 1.7, .3, r=0)
    p.cx('fosco', '#5a4038', 6, CH + 1.7, -8.2, 34, .10, .46, r=0)
    for a, b in ((-9, 2.0), (4.0, 15)):
        p.cx('fosco', '#8b867a', -8.6, CH, (a + b) / 2, .3, 1.7, b - a, r=0)
        p.cx('fosco', '#5a4038', -8.6, CH + 1.7, (a + b) / 2, .46, .10, b - a, r=0)
    for z in (1.85, 4.15):
        p.cx('fosco', '#9a9588', -8.6, CH, z, .5, 2.3, .5, r=0)
        p.add('fosco', '#9a9588', esfera(.24, 10, 7), -8.6, CH + 2.5, z)
    for i in range(13):
        z = 2.2 + i * .1333
        p.add('metal', FERRO, tubo([(-8.6, CH, z), (-8.6, CH + 1.8 + .35 * math.sin(i / 12 * PI), z)], .015, 5, 1))

    def arvore(x, z, h, k, folhas):
        def galho(q, d, comp, r, nivel):
            fim = q + d * comp
            meio = q + d * comp * .5 + sorte.normal(0, comp * .07, 3)
            p.add('fosco', '#3b322c', tubo([q, meio, fim], [r, r * .8, r * .55], 6 if nivel < 2 else 3, 2 if nivel < 2 else 1, ponta=False), varia=.1)
            if nivel < 3:
                for _ in range(3 if nivel else 4):
                    e = d + sorte.normal(0, .55, 3) + (0, .12, 0)
                    galho(q + d * comp * sorte.uniform(.55, 1), e / np.linalg.norm(e), comp * sorte.uniform(.50, .72), r * .5, nivel + 1)
            elif folhas:
                for _ in range(3):
                    p.add('folha', '#4f6349', folha_planta(.42, .26, 1.0, 3), *(fim + sorte.normal(0, .16, 3)), ry=sorte.uniform(0, TAU), rx=sorte.uniform(-.6, .6), varia=.3)
        galho(np.array([x, CH, z], float), np.array([sorte.uniform(-.1, .1), 1, sorte.uniform(-.1, .1)]), h * .42, .17, 0)

    for k, (x, z, h, fo) in enumerate(((-4.4, -4.4, 6.8, False), (6.6, -5.6, 7.6, True), (13.6, -4.6, 6.2, False), (-5.8, 7.6, 7.0, True), (17.6, 1.0, 7.4, True), (20.0, 6.6, 6.6, False))):
        arvore(x, z, h, k, fo)

    def casa(x, z, w, h, r, luz):
        with p.em(x, CH, z, r):
            p.cx('fosco', '#6f6b66', 0, 0, 0, w, h, 5, r=0)
            for s in (-1, 1):
                A, B, C = (-w / 2 - .3, h + 1.5, 0), (w / 2 + .3, h + 1.5, 0), (-w / 2 - .3, h - .1, s * 2.9)
                g = quad(A, np.subtract(B, A), np.subtract(C, A))
                p.add('fosco', '#4b3833', g if g[3][0, 0][1] > 0 else quad(B, np.subtract(A, B), np.subtract(C, A)))
            for i, xx in enumerate((-w * .28, w * .28)):
                acesa = (luz >> i) & 1
                p.cx('luz' if acesa else 'fosco', '#ffcf8a' if acesa else '#23272e', xx, .95, 2.51, .85, 1.15, .03, r=0, varia=0)
                p.cx('fosco', '#8d887e', xx, .95, 2.535, .05, 1.15, .02, r=0)
    for x, z, w, h, r, luz in ((-19, -5, 8, 3.2, 1, 1), (-20, 5, 7, 4.4, 1, 2), (-19, 15, 8, 3.4, 1, 0), (-4, -21, 8, 3.4, 0, 2), (6, -22, 7, 4.6, 0, 1), (16, -21, 8, 3.2, 0, 3), (27, -4, 7, 4.0, 3, 1), (27, 7, 8, 3.2, 3, 0)):
        casa(x, z, w, h, r, luz)
    for raio, alto, c, fz in ((46, 10.5, '#39455c', 1.0), (39, 6.5, '#2c3648', 2.3)):
        a = np.linspace(0, TAU, 73)
        cume = alto * (.62 + .22 * np.sin(a * 3 + fz) + .13 * np.sin(a * 7 + fz * 2) + .05 * np.sin(a * 17))
        P = np.stack([np.stack([7 + raio * np.cos(a), q, 3 + raio * np.sin(a)], -1) for q in (cume, 0 * a - 1.5)])
        P[:, -1] = P[:, 0]
        p.add('noturno', c, malha(P, P[..., :2], ang=80, vira=True), varia=0)
