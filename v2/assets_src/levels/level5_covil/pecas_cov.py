"""Fase 5: peças que se repetem pelo covil: latas com rótulo, tampinhas, talheres, pilhas de prato, canos, válvulas, engradados e fita."""
from arq_cas import CARCOMIDA, CINZENTA, FERRUGEM, IMBUIA, JACARANDA  # noqa: F401
from arquitetura import FERRO, LATAO, quad
from kit import *  # noqa: F403
from pecas_cas import AMBAR, VERDE_GARRAFA, caixa_papelao, caixote_velho, garrafa, ripa  # noqa: F401
from texturas_cov import CELULAS

LOUCA, INOX, PRATA, OURO = '#f1ece0', '#c9cccb', '#dcdcd6', '#d9ab4c'
TAMPAS = ('#c8402f', '#2f6db0', '#e0a92c', '#3f8f58', '#d8d4c8', '#b8488a', '#e07a34')
SABAO, FRAGIL, INTERDITADO, DEDETIZACAO = 8, 9, 10, 11


_torno = torno


def torno(perfil, n=20, ang=38, liso=0):
    """O torno do kit decide o lado de fora pelo volume, que falha em anel aberto. Aqui o anel segue o sentido do perfil fechado."""
    g = _torno(perfil, n, ang, liso)
    q = np.array(perfil, float)
    if q[0, 0] < 1e-6 or q[-1, 0] < 1e-6 or len(q) < 3:
        return g
    a, b = q, np.roll(q, -1, 0)
    sinal = np.sign((a[:, 0] * b[:, 1] - b[:, 0] * a[:, 1]).sum())
    d = np.diff(q, axis=0)
    k = np.argmax(np.linalg.norm(d, axis=1))  # o trecho mais comprido serve de referência
    fora = np.array([d[k, 1], -d[k, 0]]) * sinal
    p = g[0][g[1]].mean(1)
    r = np.hypot(p[:, 0], p[:, 2])
    fn = np.cross(g[0][g[1][:, 1]] - g[0][g[1][:, 0]], g[0][g[1][:, 2]] - g[0][g[1][:, 0]])
    m = (q[k] + q[k + 1]) / 2
    i = np.argsort(np.hypot(r - m[0], p[:, 1] - m[1]))[:n]
    lado = ((fn[i, 0] * p[i, 0] + fn[i, 2] * p[i, 2]) / r[i] * fora[0] + fn[i, 1] * fora[1]).sum()
    return g if lado > 0 else (g[0], g[1][:, ::-1], g[2][:, ::-1], -g[3][:, ::-1])


# ---------- impressos do atlas ----------

def _cel(uv, k):
    """UV de 0 a 1 para a célula k do atlas de rótulos, com 3 px de folga."""
    c, l = CELULAS
    f = .003
    return np.stack([(k % c + f * c + uv[..., 0] * (1 - 2 * f * c)) / c, (l - 1 - k // c + f * l + uv[..., 1] * (1 - 2 * f * l)) / l], -1)


def adesivo(p, k, x, y, z, w, h, cor='#ffffff', **g):
    """Placa ou rótulo plano virado para +Z, centrado em (x, y)."""
    q = quad((-w / 2, -h / 2, 0), (w, 0, 0), (0, h, 0))
    p.add('rotulos', cor, (q[0], q[1], _cel(q[2] / (w, h), k), q[3]), x, y, z, varia=.03, **g)


def rotulo(r, y0, y1, k, n=12):
    """Rótulo enrolado na lata. Lido de fora, da esquerda para a direita."""
    t = np.linspace(0, TAU, n + 1)
    P = np.stack([np.stack([r * np.cos(t), np.full(n + 1, y), r * np.sin(t)], -1) for y in (y0, y1)])
    UV = np.stack([np.stack([1 - t / TAU, np.full(n + 1, v)], -1) for v in (0., 1.)])
    g = malha(P, UV, vira=True)
    if (g[3][:, 0] * g[0][g[1][:, 0]] * (1, 0, 1)).sum() < 0:
        g = malha(P, UV)
    return g[0], g[1], _cel(g[2], k), g[3]


def lata_conserva(p, x, y, z, r, h, k=None, n=12, aberta=False, **g):
    """Lata de folha com friso nas bordas. k: rótulo do atlas; sem ele, fica a folha nua e enferrujada."""
    k = int(rng.integers(8)) if k is None else k
    fundo = [(r * .92, h - .006), (0, h - .006)] if not aberta else [(r * .95, h - .002), (r * .93, h * .3), (0, h * .3)]
    p.add('ferro_velho', INOX, torno([(r * 1.02, 0), (r, .008), (r, h - .009), (r * 1.02, h - .006), (r * 1.02, h), *fundo], n, ang=45), x, y, z, **g)
    if k >= 0:
        p.add('rotulos', '#ffffff', rotulo(r * 1.008, h * .10, h * .90, k, n), x, y, z, varia=.06, **{q: v for q, v in g.items() if q != 'varia'})


def tampinha(p, x, y, z, cor=None, r=.045, dentes=11, **g):
    """Tampinha de garrafa com a saia ondulada e um selo no meio."""
    cor = cor or TAMPAS[int(rng.integers(len(TAMPAS)))]
    t = np.linspace(0, TAU, dentes * 2 + 1)
    d = 1 + .06 * np.cos(t * dentes)
    linhas = [(r * d, 0), (r * .90 * (1 + (d - 1) * .4), r * .34), (r * .80 + 0 * t, r * .42), (0 * t, r * .44)]
    P = np.stack([np.stack([a * np.cos(t), np.full(len(t), b), a * np.sin(t)], -1) for a, b in linhas])
    m = malha(P, np.stack(np.broadcast_arrays(t[None] * r, np.arange(4)[:, None] * r * .3), -1), ang=50, vira=True)
    if m[3][:, 0, 1].sum() < 0:
        m = malha(P, np.stack(np.broadcast_arrays(t[None] * r, np.arange(4)[:, None] * r * .3), -1), ang=50)
    p.add('laca', cor, m, x, y, z, varia=.08, **g)
    if r > .035 and not g:  # selo no meio, só nas que estão de cara para cima
        p.add('laca', OURO if cor != '#e0a92c' else '#8c2b22', torno([(r * .52, 0), (r * .52, .0015), (0, .0025)], 10, ang=60), x, y + r * .435, z)


# ---------- talheres e louça ----------

def lamina(ys, ws, zs, e, ang=45):
    """Peça chata ao longo de Y: meia largura ws, desvio zs e meia espessura e (número ou lista)."""
    es = np.broadcast_to(np.asarray(e, float), len(ys))
    return casca([np.array([(w, y, z), (w * .5, y, z + q), (-w * .5, y, z + q), (-w, y, z), (-w * .5, y, z - q), (w * .5, y, z - q)]) for y, w, z, q in zip(ys, ws, zs, es)], ang=ang)


def garfo(c):
    """Garfo de comprimento c, com os dentes para +Y."""
    s = c / .20
    g = [lamina(np.array([0, .01, .05, .10, .135, .150]) * s, np.array([.004, .010, .008, .0035, .0045, .0125]) * s, np.array([0, 0, .002, .004, .001, -.002]) * s, .0018 * s)]
    for x in (-.0100, -.0033, .0033, .0100):
        g.append(move(lamina(np.array([.148, .175, .200]) * s, np.array([.0026, .0022, .0008]) * s, np.array([-.002, -.004, .002]) * s, .0012 * s), x * s))
    return junta(*g)


def colher(c):
    s = c / .20
    return junta(lamina(np.array([0, .01, .05, .10, .140]) * s, np.array([.004, .010, .008, .0035, .005]) * s, np.array([0, 0, .002, .004, .001]) * s, .0018 * s),
                 move((esfera(1, 10, 6)[0] * (.0205 * s, .033 * s, .007 * s), *esfera(1, 10, 6)[1:]), 0, .168 * s, 0))


def faca(c):
    s = c / .20
    return lamina(np.array([0, .008, .075, .085, .09, .17, .195, .205]) * s, np.array([.004, .0085, .0075, .006, .010, .0105, .007, .001]) * s, np.zeros(8), np.array([.003, .004, .004, .003, .0012, .001, .0008, .0004]) * s)


def concha(c):
    s = c / .30
    return junta(tubo([(0, 0, 0), (0, .12 * s, .004 * s), (0, .235 * s, 0)], np.array([.006, .0045, .006]) * s, 6, 2),
                 move(torno(np.array([(0, -.030), (.026, -.022), (.040, 0), (.0425, .002), (.038, .001), (.024, -.018), (0, -.025)]) * s, 14, ang=60), 0, .268 * s, .012 * s, rx=PI / 2))


def pilha_pratos(p, x, z, y0, y1, r, passo=.055, n=11):
    """Pratos empilhados: abas e vãos num torno só, em blocos que saem um pouco do prumo."""
    y, dx, dz = y0, 0., 0.
    while y < y1 - .02:
        q = max(min(int(rng.integers(4, 9)), round((y1 - y) / passo)), 1)
        fim = y + q * passo if y1 - y - q * passo > passo else y1
        q = max(round((fim - y) / passo), 1)
        h = (fim - y) / q
        perf = [(0, 0), (r * .60, 0)]
        for i in range(q):
            perf += [(r * .985, i * h + h * .62), (r, i * h + h * .80), (r * .84, i * h + h * .98)]
        perf += [(0, q * h - h * .10)]
        cor = (LOUCA, '#dfe6e2', '#9fb9c4', LOUCA, '#e2c9b0', '#a9bfa0', LOUCA, '#c98a86')[int(rng.integers(8))]
        p.add('laca', cor, torno(perf, n, ang=38), x + dx, y, z + dz, ry=rr(0, 1), varia=.05)
        y = fim
        dx, dz = rr(-.014, .014), rr(-.014, .014)


# ---------- canos ----------

def quina(pts, R):
    """Polilinha com os cantos trocados por arcos."""
    pts = [np.array(q, float) for q in pts]
    out = [pts[0]]
    for a, b, c in zip(pts, pts[1:], pts[2:]):
        u, w = (a - b) / np.linalg.norm(a - b), (c - b) / np.linalg.norm(c - b)
        for t in np.linspace(0, 1, 6):
            out.append(b + u * R * (1 - t) ** 2 + w * R * t ** 2)
    return np.array(out + [pts[-1]])


def cano(p, pts, r, cor, mat='ferro_velho', n=12, R=None):
    p.add(mat, cor, tubo(quina(pts, R or r * 2.2), r, n, 1), varia=.05)


def flange(p, pos, eixo, r, cor=FERRUGEM, parafusos=8, e=.030):
    """Par de flanges parafusados num cano que corre no eixo dado ('x', 'y' ou 'z')."""
    with p.em(*pos, **dict(x=dict(rz=PI / 2), y={}, z=dict(rx=PI / 2))[eixo]):
        p.add('ferro_velho', cor, torno([(r * .9, -e), (r * 1.42, -e), (r * 1.45, -e + .004), (r * 1.45, -.003), (r * 1.36, 0), (r * 1.45, .003), (r * 1.45, e - .004), (r * 1.42, e), (r * .9, e)], 16, ang=35))
        for i in range(parafusos):
            a = TAU * i / parafusos
            for s in (-1, 1):
                p.add('ferro_velho', '#8d8780', cil(r * .085, r * .085, .012, 5, 0), r * 1.22 * math.cos(a), s * e - (.012 if s < 0 else 0), r * 1.22 * math.sin(a))


def bracadeira(p, pos, eixo, r, ate, cor=FERRUGEM):
    """Abraçadeira com haste até o ponto de fixação."""
    with p.em(*pos, **dict(x=dict(rz=PI / 2), y={}, z=dict(rx=PI / 2))[eixo]):
        p.add('ferro_velho', cor, torno([(r * 1.00, -.022), (r * 1.10, -.020), (r * 1.10, .020), (r * 1.00, .022)], 14, ang=35))
    p.add('ferro_velho', cor, tubo([pos, ate], .013, 6, 1))


def volante(p, x, y, z, r, cor='#b23a2c', **g):
    """Registro de roda, com a haste saindo em +Y."""
    with p.em(x, y, z, **g):
        p.add('ferro_velho', '#a9a49a', cil(.022, .018, r * .9, 8), 0, 0, 0)
        p.add('ferro_velho', cor, toro(r, r * .11, 18, 6), 0, r * .9, 0)
        p.add('ferro_velho', cor, cil(r * .22, r * .22, .026, 8), 0, r * .9 - .013, 0)
        for i in range(4):
            a = i * PI / 2 + .3
            p.add('ferro_velho', cor, tubo([(0, r * .9, 0), (r * math.cos(a), r * .9, r * math.sin(a))], r * .075, 5, 1))


def valvula(p, x, y, z, eixo, r, cor='#b23a2c', alto=.13, **g):
    """Corpo de válvula no cano, com os dois flanges e o volante para cima (ou para onde g girar)."""
    d = dict(x=(1, 0, 0), y=(0, 1, 0), z=(0, 0, 1))[eixo]
    p.add('ferro_velho', '#8f8a7f', esfera(r * 1.45, 12, 8), x, y, z)
    for s in (-1, 1):
        flange(p, tuple(np.array((x, y, z)) + np.array(d) * s * r * 1.5), eixo, r, e=.016, parafusos=6)
    with p.em(x, y, z, **g):
        p.add('ferro_velho', '#8f8a7f', cil(r * .62, r * .50, r * 1.9, 10), 0, 0, 0)
        volante(p, 0, r * 1.8, 0, alto, cor)


# ---------- caixas ----------

def engradado(p, x, y, z, w, h, d, cor, giro=0, garrafas=True):
    """Engradado plástico de bebida, vazado, com as garrafas dentro. Topo exato em h."""
    with p.em(x, y, z, ry=giro):
        p.cx('fosco', '#17130f', 0, .010, 0, w - .05, h * (.55 if garrafas else .90), d - .05, r=0, varia=0)
        for sx in (-1, 1):
            for sz in (-1, 1):
                p.cx('laca', cor, sx * (w / 2 - .022), 0, sz * (d / 2 - .022), .044, h, .044, r=.006)
        for a, b in ((0, .30), (.42, .16), (.80, .20)):
            for s in (-1, 1):
                p.cx('laca', cor, 0, h * a + .001, s * (d / 2 - .010), w - .07, h * b - .002, .016, r=0, varia=.03)
                p.cx('laca', cor, s * (w / 2 - .010), h * a + .001, 0, .016, h * b - .002, d - .07, r=0, varia=.03)
        if garrafas:
            for i in range(4):
                for j in range(3):
                    if rng.random() < .82:
                        c = AMBAR if rng.random() < .7 else VERDE_GARRAFA
                        gx, gz = (i - 1.5) * (w - .09) / 4, (j - 1) * (d - .08) / 3
                        p.add('laca', c, torno([(.030, h * .5), (.030, h * .62), (.013, h * .84), (.013, h * .97), (0, h * .97)], 7, ang=60), gx, 0, gz, varia=.2)
                        p.add('laca', TAMPAS[int(rng.integers(7))], cil(.016, .014, .010, 7, 0), gx, h * .955, gz)


def caixote_sabao(p, x, y, z, l, giro=0, h=None):
    """Caixote de sabão carimbado nas quatro faces, com o tampo de tábuas exato em h."""
    h = h or l
    caixote_velho(p, x, y, z, l, h, l, giro=giro, cor='#b3946c')
    with p.em(x, y, z, ry=giro):
        for r in range(4):
            with p.em(r=r):
                adesivo(p, SABAO if r % 2 == 0 else FRAGIL, 0, h * .60, l / 2 + .0145, l * .62, l * .205)


def fita_zebrada(leve, pts, cai=.0, larg=.075, torce=.5, seed=0, n=7):
    """Fita de interdição: passa pelos pontos, faz barriga entre eles e torce no caminho."""
    f = np.random.default_rng(seed).uniform(0, TAU, 5)
    pts = np.array(pts, float)
    P = []
    for i, (a, b) in enumerate(zip(pts, pts[1:])):
        t = np.linspace(0, 1, n + 1)[(i > 0):, None]
        q = a + (b - a) * t
        q[:, 1] -= cai * 4 * t[:, 0] * (1 - t[:, 0])
        P.append(q)
    P = np.vstack(P)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    d = np.gradient(P, axis=0)
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    lado = np.cross(d, (0, 1, 0))
    lado /= np.maximum(np.linalg.norm(lado, axis=1, keepdims=True), 1e-6)
    a = torce * np.sin(s * 2.1 + f[0]) + torce * .5 * np.sin(s * 5.3 + f[1])
    cima = np.cross(lado, d)
    w = cima * np.cos(a)[:, None] + lado * np.sin(a)[:, None]
    G = np.stack([P + w * larg * q + lado * .006 * math.cos(q * 6) for q in (-.5, 0, .5)], 1)
    UV = np.stack(np.broadcast_arrays(s[:, None] / (larg * 8), np.array([0, .5, 1.])[None]), -1)
    leve.add('fita', '#ffffff', malha(G, UV, ang=80), varia=.03)


# ---------- mantimentos ----------

def pote(p, x, y, z, r, h, cor, tampa='#b8402f'):
    """Vidro de conserva cheio, com tampa de rosca."""
    p.add('laca', cor, torno([(r * .94, 0), (r, .008), (r, h * .74), (r * .74, h * .86)], 9, ang=50), x, y, z, varia=.14)
    p.add('laca', tampa, torno([(r * .72, h * .84), (r * .80, h * .85), (r * .78, h), (0, h)], 9, ang=40), x, y, z)


def caixinha(p, x, y, z, w, h, d, k, giro=0):
    with p.em(x, y, z, ry=giro):
        p.cx('fosco', ('#c9b48a', '#a9443a', '#3f6d83', '#d8c9a4', '#6d8a58')[k % 5], 0, 0, 0, w, h, d, r=0, varia=.1)
        adesivo(p, k, 0, h * .55, d / 2 + .001, w * .96, min(w * .34, h * .6))


def saco_de_pano(p, x, y, z, r, h, cor='#cdb286', giro=0):
    with p.em(x, y, z, ry=giro):
        p.add('tecido', cor, torno([(0, 0), (r * .84, 0), (r * 1.02, h * .12), (r * 1.04, h * .42), (r * .84, h * .68), (r * .40, h * .83), (r * .28, h * .88), (r * .50, h * .98), (0, h * .93)], 14, liso=2, ang=55), s=(1, 1, .86), varia=.06)
        p.add('tecido', '#7f3f35', toro(r * .30, .008, 12, 5), 0, h * .87, 0, s=(1, 1, .86))


def mantimentos(p, x0, x1, y, z, prof, hmax, cheio=.88):
    """Enche uma prateleira de frente para +Z com latas, potes, garrafas e caixas, sem repetir a sequência."""
    x = x0 + .04
    while x < x1 - .07:
        if rng.random() > cheio:
            x += rr(.05, .16)
            continue
        q, dz = rng.random(), rr(-.03, .03)
        if q < .46:
            r, h = rr(.042, .066), rr(.10, .15)
            k = int(rng.integers(8))
            for j in range(2 if h * 2 < hmax - .02 and rng.random() < .55 else 1):
                lata_conserva(p, x + r + rr(-.004, .004) * j, y + j * h, z + dz, r, h, k, n=8, ry=rr(-.7, .7))
            x += 2 * r + rr(.004, .02)
        elif q < .74:
            r, h = rr(.042, .062), min(rr(.13, .21), hmax - .03)
            pote(p, x + r, y, z + dz, r, h, ('#8f2f22', '#c9862f', '#6d7a35', '#a3522c', '#d8c08a', '#5a2740', '#e0c49a')[int(rng.integers(7))], ('#b8402f', '#d9d4c4', '#8c8f88', '#3b5f4a')[int(rng.integers(4))])
            x += 2 * r + rr(.006, .025)
        elif q < .86 and hmax > .32:
            garrafa(p, x + .04, y, z + dz, (VERDE_GARRAFA, AMBAR, '#6d8f86', '#b08a3a')[int(rng.integers(4))], '#d9cba8', n=6)
            x += .09
        else:
            w = rr(.12, .19)
            caixinha(p, x + w / 2, y, z + dz, w, min(rr(.17, .27), hmax - .02), .085, int(rng.integers(8)), rr(-.12, .12))
            x += w + .012


def estante(p, nome, x, z, r, w, d, topo, tabuas, cor='#9b7a56', fundo=True, cheio=.88, sobra=0):
    """Estante de despensa de tábuas brutas, de frente para +Z do próprio eixo. Só o tampo é pisável: um colisor cheio até ele."""
    with p.em(x, 0, z, r):
        for sx in (-1, 0, 1) if w > 1.9 else (-1, 1):
            for sz in (-1, 1):
                p.cx('madeira_velha', cor, sx * (w / 2 - .035), 0, sz * (d / 2 - .035), .065, topo - .040, .065, r=.006, fio=1, varia=.10)
        if fundo:
            m = max(round(w / .24), 2)
            for i in range(m):
                ripa(p, '#6d5640', -w / 2 + w * (i + .5) / m, .06, -d / 2 + .008, w / m - .008, topo - .12, .014, fio=1)
        for i, y in enumerate((*tabuas, topo)):
            for j in range(2):
                p.cx('madeira_velha', cor, rr(-.004, .004), y - .040, (j - .5) * d / 2, w + (.03 if i == len(tabuas) else -.01), .040, d / 2 - .006, r=.005, fio=0, varia=.12)
            if i < len(tabuas):
                teto = (*tabuas, topo)[i + 1] - .045 - y
                mantimentos(p, -w / 2 + .06, w / 2 - .06, y, .02, d - .12, teto, cheio)
        for s in (-1, 1):  # travessa em X nas laterais
            p.add('madeira_velha', cor, tubo([(s * (w / 2 + .006), .12, -d / 2 + .05), (s * (w / 2 + .006), topo - .12, d / 2 - .05)], .016, 4, 1), varia=.1)
        p.solido(nome, 0, 0, 0, w, topo, d)
