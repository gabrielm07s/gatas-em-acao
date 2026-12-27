"""Fase 5: a casca do covil. Túnel do ralo abobadado e o salão, uma despensa interditada em volta do ralo gigante.

Planta 17 x 12 m (x para leste, z para o sul): túnel 0..5 x 4..8 e salão 5..17 x 0..12, com 5 m de pé-direito.
Tudo gira em torno de C = (11, 6): o ralo no piso e a claraboia de grade no teto, um em cima do outro.
"""
from arq_cas import PAINEL, chapa, corrida, face
from pecas_cov import *  # noqa: F403

CX, CZ, TETO = 11.0, 6.0, 5.0
R_RALO, R_ARO, R_GOLA = 1.32, 1.52, 1.78      # grade, aro de ferro e gola de pedra
R_CLB, Y_TAMPA = 1.30, 5.95                   # claraboia: raio e face de cima da laje
ARCO = dict(z0=4.8, z1=7.2, mola=1.90, topo=2.58, x0=4.70, x1=5.0)  # passagem do túnel para o salão
NICHO = dict(x0=2.2, x1=3.4, y0=2.1, y1=2.74, fundo=3.74, pilar=(1.7, 3.9), face=4.55)
PORTAO = dict(l=2.56, h=2.32, x=5.115, aberta=2.63)
MOLA_T, TOPO_T = 2.95, 3.95                   # abóbada do túnel
LAJE, REBOCO, BARRA = '#cfc8b8', '#e6e9df', '#2f5a52'
POCAS = ((8.0, 8.35, .66), (14.25, 3.35, .74), (7.85, 3.75, .60))
CRIAS = ((7.1, 1.95), (15.75, 4.55), (8.35, 10.35), (15.6, 10.95))  # ralinhos por onde as crias saem


def disco_furado(r, L, n=64):
    """Anel do círculo de raio r até o quadrado de meio lado L. Devolve os pontos 2D em duas linhas."""
    t = np.linspace(0, TAU, n + 1)
    c, s = np.cos(t), np.sin(t)
    k = L / np.maximum(np.abs(c), np.abs(s))
    return np.stack([np.stack([r * c, r * s], -1), np.stack([k * c, k * s], -1)])


def plano(P2, monta, normal):
    """Leva uma grade 2D ao mundo por `monta(a, b)`, com a face virada para `normal`. A UV é a própria coordenada 2D."""
    P = np.stack(np.broadcast_arrays(*monta(P2[..., 0], P2[..., 1])), -1).astype(float)
    g = malha(P, P2)
    return g if (g[3][:, 0] @ np.array(normal, float)).sum() > 0 else malha(P, P2, vira=True)


def anel_plano(p, mat, cor, r0, r1, y, cima=True, n=64, cx=CX, cz=CZ, faixas=8):
    """Coroa circular em pedaços de tom variado, para parecer assentada peça a peça."""
    q = n // faixas
    for i in range(faixas):
        t = np.linspace(TAU * i / faixas, TAU * (i + 1) / faixas, q + 1)
        P2 = np.stack([np.stack([cx + r * np.cos(t), cz + r * np.sin(t)], -1) for r in (r0, r1)])
        p.add(mat, cor, plano(P2, lambda a, b: (a, y, b), (0, 1 if cima else -1, 0)), varia=.10)


def tubo_dentro(p, mat, cor, r, y0, y1, n=40, cx=CX, cz=CZ):
    """Parede interna de um poço redondo, virada para o eixo."""
    t = np.linspace(0, TAU, n + 1)
    P = np.stack([np.stack([cx + r * np.cos(t), np.full(n + 1, y), cz + r * np.sin(t)], -1) for y in np.linspace(y0, y1, 3)])
    UV = np.stack(np.broadcast_arrays(t[None] * r, np.linspace(y0, y1, 3)[:, None]), -1)
    g = malha(P, UV)
    fora = (g[3][:, 0] * (g[0][g[1][:, 0]] - (cx, 0, cz)) * (1, 0, 1)).sum()
    p.add(mat, cor, g if fora < 0 else malha(P, UV, vira=True), varia=0)


# ---------- piso e ralo ----------

def piso():
    p = Peca('piso_ralo')
    L = 1.9
    for i in range(8):
        for j in range(8):
            x, z = 5 + i * 1.5, j * 1.5
            g = Peca('')
            chapa(g, 'piso_covil', '#ffffff', x, z, x + 1.5, z + 1.5, 0, [(CX - L, CZ - L, CX + L, CZ + L)])
            tom = float(rng.uniform(.88, 1.06))
            for v, f, uv, n, c in g.p.get('piso_covil', []):
                p.p.setdefault('piso_covil', []).append((v, f, uv, n, np.clip(c * tom, 0, 1)))
    D = disco_furado(R_GOLA, L)
    g = plano(D, lambda a, b: (CX + a, 0, CZ + b), (0, 1, 0))
    p.add('piso_covil', '#ffffff', (g[0], g[1], np.stack([g[0][g[1]][..., 0], -g[0][g[1]][..., 2]], -1), g[3]), varia=0)
    anel_plano(p, 'lajeado', LAJE, R_ARO - .01, R_GOLA, .001, faixas=16)
    p.add('fosco', '#24211c', torno([(R_GOLA - .012, .0005), (R_GOLA - .006, .0024), (R_GOLA + .010, .0024), (R_GOLA + .016, .0005)], 64), CX, 0, CZ, varia=0)
    p.solido('pisos', 11, -.25, 6, 12, .25, 12)
    p.solido('pisos', 2.5, -.25, 6, 5, .25, 4)
    ralo(p)
    # ralinhos do perímetro: é deles que as crias saem
    for x, z in CRIAS:
        p.add('fosco', '#0c0b0a', cil(.20, .20, .003, 18, 0), x, 0, z, varia=0)
        p.add('ferro_velho', '#8f8b84', torno([(.185, .001), (.190, .010), (.235, .010), (.250, .001)], 20, ang=35), x, 0, z)
        for k in range(-3, 4):
            c = math.sqrt(.19 ** 2 - (k * .052) ** 2) * 2
            p.cx('ferro_velho', '#8f8b84', x + k * .052, .002, z, .018, .007, c, r=0)
    return p


def _barra_radial(r0, r1, a, l, y, h):
    """Barra chanfrada da grade: seção em trapézio, sem as pontas."""
    m = (r0 + r1) / 2
    g = perfilado([(-l / 2, -h), (l / 2, -h), (l / 2, -.007), (l / 2 - .007, 0), (-l / 2 + .007, 0), (-l / 2, -.007)], r1 - r0, tampa=False)
    return move(g, m * math.cos(a), y, m * math.sin(a), ry=-a)


def ralo(p):
    """O ralo gigante: aro parafusado de borda chanfrada, grade fundida em quatro coroas, o cubo com a coroa da Rainha e o poço embaixo."""
    aco, claro = '#8d8c88', '#a9a7a0'
    with p.em(CX, 0, CZ):
        p.add('ferro_velho', aco, torno([(R_RALO - .035, -.090), (R_RALO - .035, -.022), (R_RALO, -.018), (R_RALO + .004, .004), (R_RALO + .020, .014), (R_ARO - .045, .014), (R_ARO, .001), (R_ARO, -.02)], 64, ang=30), varia=0)
        for i in range(16):
            a = TAU * (i + .5) / 16
            x, z = (R_RALO + .085) * math.cos(a), (R_RALO + .085) * math.sin(a)
            p.add('ferro_velho', '#6f6b65', cil(.030, .026, .008, 6, .002), x, .013, z, ry=a)
        aneis = (.30, .56, .82, 1.08, R_RALO - .008)
        for i, r in enumerate(aneis):
            l = .040 if i < 4 else .030
            p.add('ferro_velho', claro, torno([(r - l / 2, -.055), (r - l / 2, -.007), (r - l / 2 + .007, 0), (r + l / 2 - .007, 0), (r + l / 2, -.007), (r + l / 2, -.055)], 36, ang=25), 0, .006, 0, varia=.04)
        for k, (a, b) in enumerate(zip(aneis, aneis[1:])):
            n = (12, 18, 24, 30)[k]
            for i in range(n):
                p.add('ferro_velho', claro, _barra_radial(a, b, TAU * (i + .5 * (k % 2)) / n, .034, .006, .050), varia=.10)
        # cubo com a coroa em relevo
        p.add('ferro_velho', claro, torno([(.30, -.05), (.30, -.004), (.285, .006), (.235, .006), (.225, .001), (0, .001)], 32, ang=25))
        base = [(-.13, -.075), (.13, -.075), (.13, -.035), (-.13, -.035)]
        for xs in (base, [(-.13, -.030), (-.05, -.030), (-.135, .085)], [(-.055, -.030), (.055, -.030), (0, .125)], [(.05, -.030), (.13, -.030), (.135, .085)]):
            q = perfilado([(-b, a) for a, b in xs], .008)  # deita o contorno: a espessura fica em X, depois vira para +Y
            p.add('ferro_velho', OURO, q, 0, .003, 0, rz=PI / 2, ry=0)
        for x, z in ((-.135, -.095), (0, -.140), (.135, -.095)):
            p.add('ferro_velho', OURO, esfera(.020, 8, 5, .5), x, .006, z)
    tubo_dentro(p, 'tijolo_umido', '#8f9a90', R_RALO - .03, -1.05, -.02)
    p.add('agua_do_poco', '#ffffff', plano(disco_furado(.001, .95, 32) * 1.0, lambda a, b: (CX + a * 1.36, -.80, CZ + b * 1.36), (0, 1, 0)), varia=0)


def tesouros(p):
    """Tampinhas, moedas e talheres roubados em volta do ralo. Tudo com menos de 2 cm: ninguém tropeça."""
    s = np.random.default_rng(5150)
    posto = []
    n = 0
    while n < 70:
        a, r = s.uniform(0, TAU), 1.62 + 1.35 * s.random() ** 1.7
        x, z = CX + r * math.cos(a), CZ + r * math.sin(a)
        if any((x - q) ** 2 + (z - w) ** 2 < .10 ** 2 for q, w in posto):
            continue
        posto.append((x, z))
        y = .014 if r < R_ARO + .02 else .002
        k = n % 13
        if k in (0, 5):
            f = (garfo, colher, faca, colher)[n % 4](s.uniform(.19, .24))
            p.add('metal', (PRATA, OURO)[n % 2], f, x, y + .006, z, rx=PI / 2, ry=s.uniform(0, TAU))
        elif k in (2, 7, 9, 11):
            for j in range(int(s.integers(1, 4))):
                p.add('metal', OURO, cil(.026, .026, .004, 10, .001), x + s.uniform(-.03, .03), y + j * .004, z + s.uniform(-.03, .03))
        else:
            tampinha(p, x, y, z, r=s.uniform(.034, .048), ry=0) if k % 2 else tampinha(p, x, y, z, r=s.uniform(.038, .050))
        n += 1


# ---------- paredes, teto e claraboia ----------

def _painel(p, eixo, q, s, a, b, y0, y1, vaos, faixas, passo=1.5):
    """Parede em painéis de tom variado: esconde a repetição da textura."""
    us = np.linspace(a, b, max(round((b - a) / passo), 1) + 1)
    for u0, u1 in zip(us, us[1:]):
        t = float(rng.uniform(.95, 1.03))
        g = Peca('')
        face(g, eixo, q, s, u0, u1, y0, y1, vaos, faixas)
        for m, l in g.p.items():
            p.p.setdefault(m, []).extend((v, f, uv, n, np.clip(c * t, 0, 1)) for v, f, uv, n, c in l)


def _curva(z0, z1, mola, topo, n=16, folga=0.):
    """Arco abatido de z0 a z1, em (z, y)."""
    t = np.linspace(-1, 1, n + 1)
    c, m = (z0 + z1) / 2, (z1 - z0) / 2
    return np.stack([c + t * (m + folga), mola + (topo + folga - mola) * np.sqrt(np.clip(1 - np.abs(t) ** 2.3, 0, 1))], -1)


def _enche_arco(p, mat, cor, x, s, teto):
    """O triângulo de parede entre o arco e o retângulo do vão."""
    A = _curva(ARCO['z0'], ARCO['z1'], ARCO['mola'], ARCO['topo'])
    P2 = np.stack([A, np.stack([A[:, 0], np.full(len(A), teto)], -1)])
    P = np.stack([np.full(P2.shape[:2], float(x)), P2[..., 1], P2[..., 0]], -1)
    UV = np.stack([P2[..., 0] * -s, P2[..., 1]], -1)
    g = malha(P, UV)
    p.add(mat, cor, g if g[3][0, 0, 0] * s > 0 else malha(P, UV, vira=True), varia=0)


def paredes():
    p = Peca('paredes')
    T = 2.60
    fx = [(1.65, 'azulejo_velho', '#ffffff'), (TETO, 'reboco_umido', REBOCO)]
    vao = (ARCO['z0'], ARCO['z1'], 0, T)
    _painel(p, 'x', 0, 1, 5, 17, 0, TETO, [], fx)
    _painel(p, 'x', 12, -1, 5, 17, 0, TETO, [], fx)
    _painel(p, 'z', 17, -1, 0, 12, 0, TETO, [], fx)
    _painel(p, 'z', 5, 1, 0, 12, 0, TETO, [vao], fx)
    _enche_arco(p, 'reboco_umido', REBOCO, 5, 1, T)
    trechos = {('x', 0, 1): [(5, 17)], ('x', 12, -1): [(5, 17)], ('z', 17, -1): [(0, 5.0), (7.0, 12)], ('z', 5, 1): [(0, 4.55), (7.45, 12)]}
    for (e, q, s), tr in trechos.items():
        corrida(p, e, q, s, tr, 1.62, PAINEL, 'laca', BARRA)
        corrida(p, e, q, s, tr, 0, [(0, 0), (.030, 0), (.030, .10), (.012, .135), (0, .14)], 'lajeado', '#a9a496')
    # arcada de tijolo em volta da passagem, com pedra de fecho
    a0, a1 = (np.vstack([[z0, 0], _curva(ARCO['z0'], ARCO['z1'], ARCO['mola'], ARCO['topo'], folga=k), [z1, 0]]) for k, z0, z1 in ((0, 4.8, 7.2), (.24, 4.56, 7.44)))
    s_ = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(a0, axis=0), axis=1))])
    X = 5.045
    for (ia, ib), (xa, xb) in (((a0, a1), (X, X)), ((a1, a1), (X, 4.99)), ((a0, a0), (4.70, X))):
        P = np.stack([np.stack([np.full(len(q), x), q[:, 1], q[:, 0]], -1) for q, x in ((ia, xa), (ib, xb))])
        larg = np.linalg.norm(P[1] - P[0], axis=1).mean()
        g = malha(P, np.stack([np.broadcast_to(np.array([[0.], [larg]]), (2, len(s_))), np.broadcast_to(s_, (2, len(s_)))], -1), ang=30)
        ref = g[0][g[1][:, 0]] - (4.85, 1.2, 6.0)
        n = g[3][:, 0]
        fora = n[:, 0].sum() if xa == xb else (n * ref * (0, 1, 1)).sum() * (1 if xb == 4.99 else -1)
        p.add('tijolo_umido', '#d9c6b6', g if fora > 0 else malha(P, np.stack([np.broadcast_to(np.array([[0.], [larg]]), (2, len(s_))), np.broadcast_to(s_, (2, len(s_)))], -1), ang=30, vira=True), varia=0)
    p.cx('lajeado', '#b9b2a2', 5.03, 2.54, 6, .10, .34, .26, r=.012)
    # guias do portão de grade
    for z in (6 - PORTAO['l'] / 2 - .05, 6 + PORTAO['l'] / 2 + .05):
        for d in (-.045, .045):
            p.cx('ferro_velho', '#7d7a75', PORTAO['x'] + d, 0, z, .018, 4.98, .07, r=0)
    # pilastras e vigas
    for x in (7.4, 14.6):
        for z, s in ((.06, 1), (11.94, -1)):
            p.cx('tijolo_umido', '#cdbdae', x, 0, z, .36, 4.66, .13, r=.006, fio=1)
        p.cx('reboco_umido', '#bfc2b6', x, TETO - .36, 6, .32, .37, 12, r=.012, fio=1)
    for z in (2.3, 9.7):
        for x in (5.06, 16.94):
            p.cx('tijolo_umido', '#cdbdae', x, 0, z, .13, 5, .36, r=.006, fio=1)
    teto(p)
    for n in ((11, 0, -.15, 12.6, TETO, .3), (11, 0, 12.15, 12.6, TETO, .3), (17.15, 0, 6, .3, TETO, 12),  # paredes do salão e o arco
              (4.85, 0, 2.4, .3, TETO, 4.8), (4.85, 0, 9.6, .3, TETO, 4.8), (4.85, 2.58, 6, .3, TETO - 2.58, 2.4), (4.85, 2.32, 4.95, .3, .26, .3), (4.85, 2.32, 7.05, .3, .26, .3)):
        p.solido('paredes', *n)
    p.solido('teto', 11, TETO, 6, 12.6, .3, 12.6)
    return p


def teto(p):
    L = 1.6
    for i in range(8):
        for j in range(8):
            x, z = 5 + i * 1.5, j * 1.5
            g = Peca('')
            chapa(g, 'reboco_umido', '#aeb3a8', x, z, x + 1.5, z + 1.5, TETO, [(CX - L, CZ - L, CX + L, CZ + L)], cima=False)
            t = float(rng.uniform(.97, 1.02))
            p.p.setdefault('reboco_umido', []).extend((v, f, uv, n, c * t) for v, f, uv, n, c in g.p.get('reboco_umido', []))
    p.add('reboco_umido', '#aeb3a8', plano(disco_furado(R_CLB, L), lambda a, b: (CX + a, TETO, CZ + b), (0, -1, 0)), varia=0)
    tubo_dentro(p, 'tijolo_umido', '#cfc4b6', R_CLB, TETO, Y_TAMPA)
    # face de cima da laje: sem ela a luz da claraboia vaza pelo teto, que é de uma face só
    chapa(p, 'fosco', '#2a2723', 4.4, -.6, 17.6, 12.6, Y_TAMPA, [(CX - L, CZ - L, CX + L, CZ + L)])
    p.add('fosco', '#2a2723', plano(disco_furado(R_CLB, L), lambda a, b: (CX + a, Y_TAMPA, CZ + b), (0, 1, 0)), varia=0)
    # grade da claraboia, irmã da grade do piso
    with p.em(CX, TETO + .02, CZ):
        f = '#6d6862'
        p.add('ferro_velho', f, torno([(R_CLB - .06, 0), (R_CLB + .13, -.028), (R_CLB + .13, -.020), (R_CLB + .13, .0), (R_CLB - .03, .06), (R_CLB - .06, .05)], 40, ang=30))
        for r in (.46, .88):
            p.add('ferro_velho', f, toro(r, .021, 32, 6), 0, .03, 0)
        for i in range(8):
            a = TAU * i / 8 + .2
            r0 = .46 if i % 2 else 0
            p.add('ferro_velho', f, tubo([(r0 * math.cos(a), .03, r0 * math.sin(a)), (R_CLB * math.cos(a), .03, R_CLB * math.sin(a))], .021, 6, 1))
    # canos correndo pelo teto e as correntes do lustre
    cano(p, [(5.0, 4.62, 3.05), (17.0, 4.62, 3.05)], .075, '#7f9088')
    cano(p, [(6.2, 5.0, 9.2), (6.2, 4.50, 9.2), (6.2, 4.50, 11.6), (6.2, 3.7, 11.6), (5.0, 3.7, 11.6)], .055, '#a06b4a')
    for x in (6.6, 9.4, 13.0, 16.0):
        bracadeira(p, (x, 4.62, 3.05), 'x', .075, (x, 5.0, 3.05))
    flange(p, (11.0, 4.62, 3.05), 'x', .075)


def corrente(p, x, z, y0, y1, passo=.074):
    n = round((y1 - y0) / passo)
    for i in range(n):
        g = toro(.024, .0072, 7, 3)
        p.add('ferro_velho', '#a8a49c', g, x, y0 + (y1 - y0) * (i + .5) / n, z, rx=PI / 2, ry=PI / 2 * (i % 2) + .4, s=(1, 1, 1.9))


# ---------- túnel ----------

def tunel(luzes):
    p = Peca('tunel')
    N = NICHO
    for i in range(4):
        x = i * 1.175
        chapa(p, 'lajeado', LAJE, x, 4, x + 1.175, 8, 0)
    chapa(p, 'lajeado', LAJE, 4.70, 4.8, 5.0, 7.2, 0)
    tj = [(9, 'tijolo_umido', '#e0d0c2')]
    X1 = ARCO['x0']
    _painel(p, 'x', 4, 1, 0, X1, 0, MOLA_T, [(N['x0'], N['x1'], N['y0'], N['y1'])], tj, 1.2)
    _painel(p, 'x', 8, -1, 0, X1, 0, MOLA_T, [], tj, 1.2)
    # abóbada de tijolo
    A = _curva(4, 8, MOLA_T, TOPO_T, 18)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(A, axis=0), axis=1))])
    xs = np.linspace(0, X1, 5)
    for a, b in zip(xs, xs[1:]):
        P = np.stack([np.stack([np.full(len(A), x), A[:, 1], A[:, 0]], -1) for x in (a, b)])
        UV = np.stack(np.broadcast_arrays(s[None], np.array([[a], [b]])), -1)
        g = malha(P, UV, ang=60)
        p.add('tijolo_umido', '#d2c3b6', g if g[3][:, 0, 1].sum() < 0 else malha(P, UV, ang=60, vira=True), varia=.06)
    for x in (.9, 4.45):  # nervuras
        G = np.vstack([[4.0, 0], A, [8.0, 0]])
        for q0, q1, ea, eb in ((G, G, -.11, .11),):
            I = np.stack([np.clip(G[:, 0], 4.09, 7.91), G[:, 1] - .09 * (G[:, 1] > 1)], -1)
            P = np.stack([np.stack([np.full(len(I), x + e), q[:, 1], q[:, 0]], -1) for q, e in ((G, -.11), (I, -.11), (I, .11), (G, .11))])
            d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(I, axis=0), axis=1))])
            UV = np.stack(np.broadcast_arrays(np.array([0, .09, .31, .40])[:, None], d[None]), -1)
            g = malha(P, UV, ang=30)
            dentro = (g[3][:, 0] * (np.array([x, 1.6, 6.0]) - g[0][g[1][:, 0]])).sum()
            p.add('tijolo_umido', '#c4b4a6', g if dentro > 0 else malha(P, UV, ang=30, vira=True))
    # pilar do nicho
    x0, x1 = N['pilar']
    face(p, 'x', N['face'], 1, x0, x1, 0, MOLA_T, [(N['x0'], N['x1'], N['y0'], N['y1'])], [(9, 'tijolo_umido', '#d8c6b6')])
    face(p, 'z', x0, -1, 4.0, N['face'], 0, MOLA_T, [], [(9, 'tijolo_umido', '#c9b8a9')])
    face(p, 'z', x1, 1, 4.0, N['face'], 0, MOLA_T, [], [(9, 'tijolo_umido', '#c9b8a9')])
    p.cx('lajeado', '#b5ae9f', (x0 + x1) / 2, MOLA_T, (4.0 + N['face']) / 2, x1 - x0 + .06, .07, N['face'] - 4 + .06, r=.01)
    # dentro do nicho: chão de laje, fundo e lados de tijolo
    xa, xb, ya, yb, zb, zf = N['x0'], N['x1'], N['y0'], N['y1'], N['fundo'], N['face']
    chapa(p, 'lajeado', LAJE, xa, zb, xb, zf, ya)
    chapa(p, 'tijolo_umido', '#cbbcae', xa, zb, xb, zf, yb, cima=False)
    face(p, 'x', zb, 1, xa, xb, ya, yb, [], [(9, 'tijolo_umido', '#e0d0c2')])
    face(p, 'z', xa, 1, zb, zf, ya, yb, [], [(9, 'tijolo_umido', '#e0d0c2')])
    face(p, 'z', xb, -1, zb, zf, ya, yb, [], [(9, 'tijolo_umido', '#e0d0c2')])
    p.cx('lajeado', '#b5ae9f', (xa + xb) / 2, ya - .07, zf + .015, xb - xa + .14, .07 - .001, .09, r=.01)
    # parede do arco, do lado do túnel
    A2 = _curva(4, 8, MOLA_T, TOPO_T, 18)
    face(p, 'z', X1, -1, 4, 8, 0, 2.60, [(4.8, 7.2, 0, 2.60)], tj)
    _enche_arco(p, 'tijolo_umido', '#e0d0c2', X1, -1, 2.60)
    for xw, sg, yb_ in ((X1, -1, 2.60), (0, 1, 2.40)):
        P2 = np.stack([np.stack([A2[:, 0], np.full(len(A2), yb_)], -1), A2])
        P = np.stack([np.full(P2.shape[:2], float(xw)), P2[..., 1], P2[..., 0]], -1)
        g = malha(P, P2 * (-sg, 1))
        p.add('tijolo_umido', '#e0d0c2', g if g[3][0, 0, 0] * sg > 0 else malha(P, P2 * (-sg, 1), vira=True), varia=0)
    # fundo oeste: a boca do cano de onde as gatas vieram, atrás de uma grade torta
    face(p, 'z', 0, 1, 4, 8, 0, 2.40, [(4.8, 7.2, 0, 2.40)], tj)
    D = disco_furado(1.08, 1.2, 40)
    g = plano(D, lambda a, b: (0, 1.2 + b, 6 + a), (1, 0, 0))
    p.add('tijolo_umido', '#e0d0c2', g, varia=0)
    with p.em(0, 1.2, 6, rz=PI / 2):  # eixo +Y local aponta para -X
        p.add('lajeado', '#a8a294', torno([(1.02, -.06), (1.20, -.05), (1.22, 0), (1.22, .02), (1.02, .02)], 32, ang=35))
        t = np.linspace(0, TAU, 33)
        P = np.stack([np.stack([1.03 * np.cos(t), np.full(33, y), 1.03 * np.sin(t)], -1) for y in (0, 1.6)])
        g = malha(P, np.stack(np.broadcast_arrays(t[None], np.array([[0], [1.6]])), -1), ang=60)
        fora = (g[3][:, 0] * g[0][g[1][:, 0]] * (1, 0, 1)).sum()
        p.add('lajeado', '#8f897c', g if fora < 0 else malha(P, np.stack(np.broadcast_arrays(t[None], np.array([[0], [1.6]])), -1), ang=60, vira=True), varia=0)
        p.add('luar_do_cano', '#ffffff', cil(1.05, 1.05, .02, 24, 0), 0, 1.6, 0, varia=0)
        for k in range(-3, 4):
            c = math.sqrt(1.03 ** 2 - (k * .27) ** 2)
            p.add('ferro_velho', '#7d7670', tubo([(k * .27, .30, -c), (k * .27 + .02 * (k % 2), .30 - .03 * (k == 1), 0), (k * .27, .30, c)], .021, 7, 2))
        for q in (-.45, .45):
            c = math.sqrt(1.03 ** 2 - q * q)
            p.add('ferro_velho', '#7d7670', tubo([(-c, .32, q), (c, .32, q)], .018, 6, 1))
    # cano do túnel: apoio de 0,70 m
    r = .16
    cano(p, [(0, .70 - r, 4.80), (4.28, .70 - r, 4.80), (4.28, 0, 4.80)], r, '#7f9c92', n=16, R=.20)
    for x in (.55, 2.05, 3.55):
        flange(p, (x, .70 - r, 4.80), 'x', r * .80, e=.022)
        p.cx('lajeado', '#a39d90', x, 0, 4.80, .17, .40, .30, r=.012)
    valvula(p, 1.32, .70 - r, 4.80, 'x', r * .62, alto=.10, rx=PI / 2)
    p.solido('cano_tunel', 2.10, .30, 4.80, 3.96, .40, .25)
    p.solido('nicho_tunel', (x0 + x1) / 2, 0, (3.70 + zf) / 2, x1 - x0, ya, zf - 3.70)
    for q in ((x0 + xa) / 2, ), ((xb + x1) / 2, ):
        p.solido('pilar_do_nicho', q[0], ya, (3.70 + zf) / 2, xa - x0, MOLA_T + .07 - ya, zf - 3.70)
    p.solido('pilar_do_nicho', (xa + xb) / 2, yb, (3.70 + zf) / 2, xb - xa, MOLA_T + .07 - yb, zf - 3.70)
    p.solido('pilar_do_nicho', (xa + xb) / 2, ya, 3.66, xb - xa, yb - ya, .16)
    p.solido('paredes_tunel', 2.4, 0, 3.55, 4.6, MOLA_T, .30)
    p.solido('paredes_tunel', .85, 0, 3.85, 1.70, MOLA_T, .30)
    p.solido('paredes_tunel', 4.30, 0, 3.85, .80, MOLA_T, .30)
    p.solido('paredes_tunel', 2.4, 0, 8.15, 4.9, MOLA_T, .30)
    p.solido('paredes_tunel', -.15, 0, 6, .30, MOLA_T, 4.6)
    p.solido('teto_tunel', 2.4, MOLA_T, 6, 5.0, 1.2, 4.6)
    # miudezas: canos altos, luminária
    cano(p, [(0, 2.62, 7.86), (4.70, 2.62, 7.86)], .065, '#a06b4a')
    cano(p, [(0, 2.42, 7.90), (3.1, 2.42, 7.90), (3.1, 0, 7.90)], .040, '#7f9088')
    for x in (.8, 2.4, 4.0):
        bracadeira(p, (x, 2.62, 7.86), 'x', .065, (x, 2.62, 8.0))
    tartaruga(p, 1.75, 2.05, 7.99, 2, luzes, 'tunel_oeste', 1.0)
    tartaruga(p, 4.0, 2.05, 7.99, 2, luzes, 'tunel_leste', 1.1)
    return p


def tartaruga(p, x, y, z, r, luzes, nome, forca=1.0, s=1.25):
    """Luminária de parede com grade, acesa. A luz vai para o lightmap."""
    with p.em(x, y, z, r):
        p.add('ferro_velho', '#5e6a63', torno([(0, 0), (.088 * s, 0), (.090 * s, .010), (.082 * s, .030), (0, .030)], 16, ang=40), rx=PI / 2, s=(1, 1, 1.35))
        p.add('luz', '#ffd79a', torno([(.068 * s, .028), (.062 * s, .060), (.040 * s, .085), (0, .094)], 14, ang=80), rx=PI / 2, s=(1, 1, 1.35), varia=0)
        for a in (0, PI / 2):
            t = np.linspace(-1, 1, 7)
            w = (.092 if a else .070) * s
            pts = [(w * q * math.cos(a), w * 1.28 * q * math.sin(a), .026 + .082 * math.sqrt(max(1 - q * q, 0))) for q in t]
            p.add('ferro_velho', '#5e6a63', tubo(pts, .0048, 5, 1))
        m = p.M @ np.array([0, 0, .42]) + p.T
    luzes.append(dict(nome=nome, pos=[float(q) for q in m], forca=forca))
