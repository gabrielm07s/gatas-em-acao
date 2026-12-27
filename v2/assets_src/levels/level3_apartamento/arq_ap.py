"""Fase 3: a casca do apartamento. Paredes, pisos, forro, esquadrias, portas, sacada e a cidade lá fora.

Planta 10 x 9 m, pé-direito 2,60 (x para leste, z para o norte):
  sala 0..5,5 x 0..4,5 | cozinha 5,5..10 x 0..3 | lavanderia 5,5..10 x 3..4,5 | corredor 0..10 x 4,5..5,6
  escritório 0..4,5 x 5,6..9 | quarto 4,5..10 x 5,6..9, com o banheiro da suíte em 4,57..6,25 x 7,12..9.
Sacada a oeste da sala. As paredes reaproveitam parede() e cortina() da Fase 1.
"""
from arquitetura import cortina, parede, quad  # noqa: E402
from kit import *  # noqa: F403

TH, TETO = .14, 2.6
BRANCO, GREIGE, AREIA, SALVIA, AZUL, ROSA = '#f4f2ee', '#e6e0d6', '#ded3c2', '#cfd8cc', '#c7d3da', '#e6dddb'
PRETO, GRAFITE, ALUMINIO = '#1d1e21', '#3a3c41', '#2b2d31'
# vãos, usados também pela cena e pela validação
VAO_CORREDOR = (3.6, 4.9, 0, 2.35)   # x na parede z = 4,5
FRESTA = (7.0, 7.27, 0, .23)         # x na parede z = 4,5
PORTA_ESCRITORIO = (2.2, 3.1, 0, 2.1)  # x na parede z = 5,6
PORTA_QUARTO = (7.55, 8.45, 0, 2.1)
PORTA_LAVANDERIA = (8.75, 9.6, 0, 2.1)  # x na parede z = 3


def piso(p, mat, cor, x0, z0, x1, z1, y=0.0):
    p.add(mat, cor, quad((x0, y, z1), (x1 - x0, 0, 0), (0, 0, z0 - z1), (x0, -z1)), varia=0)


def batente_reto(p, eixo, pos, a, b, h, cor=BRANCO):
    """Batente contemporâneo: perfil chato de 5 cm, sem almofada."""
    c, l = (a + b) / 2, b - a
    with p.em(*((c, 0, pos) if eixo == 'x' else (pos, 0, c)), r=0 if eixo == 'x' else 1):
        for s in (-1, 1):
            p.cx('laca', cor, s * (l / 2 - .012), 0, 0, .026, h, TH + .014, r=.003, varia=0)
            for f in (-1, 1):
                p.cx('laca', cor, s * (l / 2 + .022), 0, f * (TH / 2 + .006), .046, h + .046, .012, r=.002, varia=0)
        p.cx('laca', cor, 0, h - .026, 0, l - .05, .026, TH + .014, r=.003, varia=0)
        for f in (-1, 1):
            p.cx('laca', cor, 0, h, f * (TH / 2 + .006), l + .09, .046, .012, r=.002, varia=0)


def folha_lisa(p, w, h, cor, mac=1):
    """Folha de porta lisa, com frisos e maçaneta preta. Origem na dobradiça, para +X se mac = 1."""
    with p.em(mac * w / 2, 0, 0):
        p.cx('laca', cor, 0, 0, 0, w, h, .042, r=.003, varia=0)
        for f in (-1, 1):
            for y in (.52, 1.04, 1.56):
                p.cx('fosco', '#c9c5bd', 0, y, f * .0214, w - .06, .006, .001, r=0, varia=0)
            x = mac * (w / 2 - .07)
            p.add('metal', PRETO, cil(.026, .026, .012, 16), x, 1.02, f * .019, rx=f * PI / 2)
            p.add('metal', PRETO, tubo([(x, 1.02, f * .025), (x, 1.02, f * .062), (x - mac * .03, 1.02, f * .066), (x - mac * .13, 1.02, f * .066)], .009, 8, 3))


def janela_ap(p, leve, eixo, pos, a, b, y0, y1, dentro, folhas=2, cortina_cor=None):
    """Esquadria de alumínio preto de correr. dentro: +1 ou -1, o lado da parede voltado para o cômodo."""
    c, l, h = (a + b) / 2, b - a, y1 - y0
    r = (0 if dentro > 0 else 2) if eixo == 'x' else (1 if dentro > 0 else 3)
    centro = (c, y0, pos) if eixo == 'x' else (pos, y0, c)
    with p.em(*centro, r=r), leve.em(*centro, r=r):
        for s in (-1, 1):
            p.cx('metal', ALUMINIO, s * (l / 2 - .016), 0, 0, .032, h, .09, r=.003, varia=0)
        p.cx('metal', ALUMINIO, 0, h - .032, 0, l, .032, .09, r=.003, varia=0)
        p.cx('metal', ALUMINIO, 0, 0, 0, l, .032, .09, r=.003, varia=0)
        lf = l / folhas
        for i in range(folhas):
            x, z = -l / 2 + lf * (i + .5), (-.014 if i % 2 else .014)
            for s in (-1, 1):
                p.cx('metal', ALUMINIO, x + s * (lf / 2 - .018), .032, z, .030, h - .064, .022, r=.003, varia=0)
            for yy in (.032, h - .066):
                p.cx('metal', ALUMINIO, x, yy, z, lf - .06, .034, .022, r=.003, varia=0)
            leve.add('vidro', '#ffffff', quad((x - lf / 2 + .03, .06, z), (lf - .06, 0, 0), (0, h - .12, 0)), varia=0)
        if y0 > .05:  # peitoril de quartzo
            p.add('quartzo', '#ffffff', tampo(l + .08, .025, .20, .006, .004, 3), 0, -.024, .045, varia=0)
        p.solido('vidros', 0, 0, 0, l, h, TH)
        if cortina_cor:
            yc = h + .10
            p.cx('fosco', BRANCO, 0, yc, TH / 2 + .09, l + .5, .05, .14, r=.004, varia=0)  # sanca da cortina
            cw = min(l * .22, .5)
            for s in (-1, 1):
                leve.add('cortina', cortina_cor, cortina(cw, yc + y0 - .02, s, int(a * 100 + s + 7), False), s * (l / 2 + .16 - cw / 2), yc, TH / 2 + .09, varia=0)


def ripado(p, x0, x1, z, y0, y1, frente=1, cor='#b88a5c', passo=.072):
    """Painel ripado de madeira numa parede que corre em X, com as ripas saltando para frente (+1 = +Z)."""
    p.cx('fosco', '#4a3526', (x0 + x1) / 2, y0, z + frente * .004, x1 - x0, y1 - y0, .008, r=0, varia=0)
    n = int((x1 - x0) / passo)
    w = (x1 - x0) / n
    for i in range(n):
        p.cx('madeira', cor, x0 + w * (i + .5), y0, z + frente * .018, w * .58, y1 - y0, .022, r=.006, fio=1, varia=.09)


def rodapes(p):
    """Rodapé branco reto de 7 cm, por face de parede: (x0, z0, x1, z1)."""
    for x0, z0, x1, z1 in (
            (0, .0, .012, .5), (0, 3.8, .012, 4.43), (5.55, 0, 10, .012),                      # sala e cozinha
            (0, 4.418, 3.6, 4.43), (4.9, 4.418, 5.43, 4.43), (5.418, 2.93, 5.43, 4.43), (5.55, 2.918, 8.75, 2.93), (9.6, 2.918, 10, 2.93), (9.988, 0, 10, 2.93),
            (5.57, 3.07, 8.75, 3.082), (9.6, 3.07, 10, 3.082), (5.57, 3.07, 5.582, 4.43), (5.57, 4.418, 7.0, 4.43), (7.27, 4.418, 10, 4.43), (9.988, 3.07, 10, 4.43),
            (0, 4.57, 3.6, 4.582), (4.9, 4.57, 7.0, 4.582), (7.27, 4.57, 10, 4.582), (0, 4.57, .012, 5.53), (9.988, 4.57, 10, 5.53),
            (0, 5.518, 2.2, 5.53), (3.1, 5.518, 7.55, 5.53), (8.45, 5.518, 10, 5.53),
            (0, 5.67, 2.2, 5.682), (3.1, 5.67, 4.43, 5.682), (0, 5.67, .012, 9), (4.418, 5.67, 4.43, 9), (0, 8.988, 4.43, 9),
            (4.57, 5.67, 7.55, 5.682), (8.45, 5.67, 10, 5.682), (4.57, 5.67, 4.582, 6.98), (4.57, 6.968, 6.39, 6.98), (6.39, 7.12, 6.402, 7.75), (6.39, 8.55, 6.402, 9),
            (6.39, 8.988, 10, 9), (9.988, 5.67, 10, 9)):
        p.cx('laca', BRANCO, (x0 + x1) / 2, 0, (z0 + z1) / 2, x1 - x0, .07, z1 - z0, r=.002, varia=0)


def spot(p, x, z, y=TETO):
    p.add('laca', BRANCO, torno([(0, 0), (.040, 0), (.062, .003), (.064, .012), (0, .012)], 18), x, y - .012, z, varia=0)
    p.add('led', '#fff0d8', torno([(0, 0), (.040, .0005)], 16), x, y - .0125, z, varia=0)


def casco(p, leve):
    """Pisos, forro, paredes, rodapés, esquadrias, portas fixas e colisores da casca."""
    X0, X1, Z0, Z1 = -TH / 2, 10 + TH / 2, -TH / 2, 9 + TH / 2
    # ---- pisos ----
    piso(p, 'vinilico', '#ffffff', 0, 0, 5.5, 4.5)
    piso(p, 'porcelanato', '#ffffff', 5.5, 0, 10, 4.5)
    piso(p, 'vinilico', '#ffffff', 0, 4.5, 10, 5.6)
    piso(p, 'vinilico', '#ffffff', 0, 5.6, 4.5, 9)
    piso(p, 'vinilico', '#ffffff', 4.5, 5.6, 10, 7.05)
    piso(p, 'vinilico', '#ffffff', 6.32, 7.05, 10, 9)
    piso(p, 'porcelanato', '#ffffff', 4.5, 7.05, 6.32, 9, .001)
    piso(p, 'porcelanato', '#e8e4dc', -1.3, .3, -.14, 4.0)  # sacada
    p.solido('pisos', 4.35, -.3, 4.5, 11.6, .3, 9.3)
    # ---- forro de gesso ----
    p.add('fosco', '#f7f5f1', quad((0, TETO, 0), (10, 0, 0), (0, 0, 9), (0, 0)), varia=0)
    p.cx('fosco', '#5c5955', 5, TETO + .012, 4.5, 10.3, .06, 9.3, r=0, varia=0)  # laje: segura o sol
    p.solido('forro', 5, TETO, 4.5, 10.3, .1, 9.3)

    # ---- paredes ----
    BR = lambda a, b, c=BRANCO: (a, b, c, None)
    CC = lambda a, b: (a, b, '#ffffff', (TETO, 'concreto', '#e2e8ee'))       # concreto aparente
    PC = lambda a, b: (a, b, BRANCO, (2.2, 'porcelanato', '#f4f2ee'))        # banheiro revestido
    fora = lambda a, b: (a, b, '#e4ded2', None)
    parede(p, 'x', Z0, -TH, 10 + TH, 0, TETO, [(7.0, 8.4, 1.05, 2.05)],
           {1: [BR(0, 5.5, GREIGE), BR(5.5, 10)], -1: [fora(-TH, 10 + TH)]}, 'paredes')
    parede(p, 'z', X0, -TH, 9 + TH, 0, TETO, [(.5, 3.8, 0, 2.35)],
           {1: [BR(0, 4.43, GREIGE), BR(4.57, 5.53), BR(5.67, 9, AZUL)], -1: [fora(-TH, 9 + TH)]}, 'paredes')
    parede(p, 'z', X1, -TH, 9 + TH, 0, TETO, [],
           {-1: [BR(0, 2.93), BR(3.07, 4.43, SALVIA), BR(4.57, 5.53), CC(5.67, 9)], 1: [fora(-TH, 9 + TH)]}, 'paredes')
    parede(p, 'x', Z1, -TH, 10 + TH, 0, TETO, [(1.6, 3.4, .9, 2.2), (4.95, 5.75, 1.6, 2.1), (6.7, 8.7, .9, 2.2)],
           {-1: [BR(0, 4.43, AZUL), PC(4.57, 6.25), BR(6.39, 10, ROSA)], 1: [fora(-TH, 10 + TH)]}, 'paredes')
    parede(p, 'x', 3.0, 5.43, 10, 0, TETO, [PORTA_LAVANDERIA], {-1: [BR(5.43, 10)], 1: [BR(5.57, 10, SALVIA)]}, 'paredes')
    parede(p, 'z', 5.5, 2.93, 4.43, 0, TETO, [], {-1: [BR(2.93, 4.43, GREIGE)], 1: [BR(3.07, 4.43, SALVIA)]}, 'paredes')
    parede(p, 'x', 4.5, 0, 10, 0, TETO, [VAO_CORREDOR, FRESTA],
           {-1: [CC(0, 5.43), BR(5.57, 10, SALVIA)], 1: [BR(0, 10)]}, 'paredes')
    parede(p, 'x', 5.6, 0, 10, 0, TETO, [PORTA_ESCRITORIO, PORTA_QUARTO],
           {-1: [BR(0, 10)], 1: [BR(0, 4.43, AZUL), BR(4.57, 10, ROSA)]}, 'paredes')
    parede(p, 'z', 4.5, 5.67, 9, 0, TETO, [], {-1: [BR(5.67, 9, AZUL)], 1: [BR(5.67, 6.98, ROSA), PC(7.12, 9)]}, 'paredes')
    parede(p, 'x', 7.05, 4.57, 6.39, 0, TETO, [], {-1: [BR(4.57, 6.39, ROSA)], 1: [PC(4.57, 6.25)]}, 'paredes')
    parede(p, 'z', 6.32, 7.12, 9, 0, TETO, [(7.75, 8.55, 0, 2.1)], {-1: [PC(7.12, 9)], 1: [BR(7.12, 9, ROSA)]}, 'paredes')
    rodapes(p)

    # ---- esquadrias ----
    janela_ap(p, leve, 'x', Z0, 7.0, 8.4, 1.05, 2.05, 1)
    janela_ap(p, leve, 'z', X0, .5, 3.8, 0, 2.35, 1, 3, '#efe9dd')                     # porta da sacada
    janela_ap(p, leve, 'x', Z1, 1.6, 3.4, .9, 2.2, -1, 2, '#e9e4da')
    janela_ap(p, leve, 'x', Z1, 4.95, 5.75, 1.6, 2.1, -1, 1)
    janela_ap(p, leve, 'x', Z1, 6.7, 8.7, .9, 2.2, -1, 2, '#f0d9d6')
    # ---- portas fixas ----
    batente_reto(p, 'x', 5.6, PORTA_ESCRITORIO[0], PORTA_ESCRITORIO[1], 2.1)
    batente_reto(p, 'x', 5.6, PORTA_QUARTO[0], PORTA_QUARTO[1], 2.1)
    batente_reto(p, 'x', 3.0, PORTA_LAVANDERIA[0], PORTA_LAVANDERIA[1], 2.1)
    batente_reto(p, 'z', 6.32, 7.75, 8.55, 2.1)
    with p.em(2.22, .006, 5.6 + TH / 2 + .03, ry=-2.99):  # porta do escritório, aberta rente à parede
        folha_lisa(p, .85, 2.06, BRANCO)
    p.solido('porta_do_escritorio', 1.80, 0, 5.78, .84, 2.06, .16)
    p.cx('laca', BRANCO, 8.71, .006, 3.0, .10, 2.07, .034, r=.003, varia=0)  # ponta da porta de correr embutida
    p.add('metal', PRETO, cil(.008, .008, .30, 8), 8.73, .90, 2.965)
    # ---- moldura da fresta, dos dois lados ----
    a, b, _, h = FRESTA
    for z in (4.424, 4.576):
        for x in (a - .018, b + .018):
            p.cx('metal', GRAFITE, x, 0, z, .036, h + .036, .012, r=.002, varia=0)
        p.cx('metal', GRAFITE, (a + b) / 2, h, z, b - a, .036, .012, r=.002, varia=0)
    # ---- tomadas e interruptores ----
    for x, y, z, r in ((3.45, 1.1, 4.43, 2), (.012, .3, 4.1, 1), (9.3, 1.12, .012, 0), (6.55, 1.12, .012, 0), (5.2, 1.1, 4.57, 0), (.012, .3, 6.4, 1), (6.55, 1.1, 5.67, 0), (9.988, .35, 6.0, 3)):
        with p.em(x, y, z, r):
            p.add('laca', '#fbfaf7', tampo(.075, .009, .12, .008, .002, 3), 0, 0, 0, rx=PI / 2, varia=0)
            p.cx('laca', '#e9e7e2', 0, -.024, .010, .038, .048, .004, r=.0015, varia=0)


def sacada(p, leve):
    """Guarda-corpo de vidro temperado com montantes e corrimão de inox, atrás da porta de vidro."""
    x = -1.26
    for z in (.33, 1.23, 2.15, 3.07, 3.97):
        p.cx('metal', '#c9ccd0', x, 0, z, .045, 1.05, .045, r=.008, varia=0)
    p.add('metal', '#d5d8db', tubo([(x, 1.07, .30), (x, 1.07, 4.0)], .028, 12, 1))
    for z in (.33, 3.97):
        p.add('metal', '#d5d8db', tubo([(x, 1.07, z), (-.14, 1.07, z)], .022, 10, 1))
    for a, b in ((.36, 1.20), (1.26, 2.12), (2.18, 3.04), (3.10, 3.94)):
        leve.add('vidro_temperado', '#ffffff', quad((x, .09, a), (0, 0, b - a), (0, .92, 0)), varia=0)
    p.cx('porcelanato', '#c9c4ba', -.72, -.16, 2.15, 1.20, .157, 3.76, r=.004, varia=0)  # borda da laje
    p.cx('reboco', '#e4ded2', -.72, TETO, 2.15, 1.20, .14, 3.76, r=0, varia=0)          # laje de cima


def cidade(p):
    """Vizinhança vista de um andar alto: prédios, telhados, ruas e o horizonte. Sem lightmap."""
    sorte = np.random.default_rng(31)
    chao = -13.0
    p.add('fosco', '#8d918c', quad((-60, chao, 70), (130, 0, 0), (0, 0, -130)), varia=0)
    for z in (-13.5, 22.0):  # ruas
        p.add('fosco', '#53565a', quad((-60, chao + .02, z + 2.5), (130, 0, 0), (0, 0, -5)), varia=0)
    for x in (-14.0, 24.0):
        p.add('fosco', '#53565a', quad((x - 2.5, chao + .04, 70), (5, 0, 0), (0, 0, -130)), varia=0)

    def predio(x, z, w, d, topo, cor):
        h = topo - chao
        for (ox, oz), u in (((-w / 2, d / 2), (w, 0, 0)), ((w / 2, d / 2), (0, 0, -d)), ((w / 2, -d / 2), (-w, 0, 0)), ((-w / 2, -d / 2), (0, 0, d))):
            p.add('fachada', cor, quad((x + ox, chao, z + oz), u, (0, h, 0), (float(sorte.integers(4)) * 3, 0)), varia=0)
        p.add('fosco', '#b3aea4', quad((x - w / 2, topo, z + d / 2), (w, 0, 0), (0, 0, -d)), varia=.1)
        for a, b, lw, ld in ((0, d / 2 - .1, w, .2), (0, -d / 2 + .1, w, .2), (w / 2 - .1, 0, .2, d), (-w / 2 + .1, 0, .2, d)):  # platibanda
            p.cx('fosco', '#d9d4ca', x + a, topo, z + b, lw, .5, ld, r=0)
        p.cx('fosco', '#c5c0b6', x + sorte.uniform(-.2, .2) * w, topo, z + sorte.uniform(-.2, .2) * d, w * .3, 1.4, d * .3, r=0)

    cores = ('#f3e3c8', '#e9eef0', '#e7c3a4', '#cfdbe2', '#f0d9c0', '#d9dccf', '#e8e2d6', '#c9a996')
    # anel próximo (abaixo do andar) e anel distante (mais alto)
    k = 0
    for raio, alturas, passo, lado in ((19.0, (-7, 1.5), 20, 6.5), (34.0, (-2, 9), 16, 8.5), (48.0, (1, 14), 14, 10.0)):
        for i in range(int(360 / passo)):
            a = math.radians(i * passo + sorte.uniform(-4, 4))
            x, z = 5 + raio * math.cos(a), 4.5 + raio * math.sin(a)
            predio(x, z, lado * sorte.uniform(.7, 1.1), lado * sorte.uniform(.7, 1.1), float(sorte.uniform(*alturas)), cores[k % len(cores)])
            k += 1
    a = np.linspace(0, TAU, 73)
    cume = 4 + 2.2 * np.sin(a * 3 + 1) + 1.3 * np.sin(a * 7) + .6 * np.sin(a * 19)
    P = np.stack([np.stack([5 + 62 * np.cos(a), q, 4.5 + 62 * np.sin(a)], -1) for q in (cume, 0 * a + chao)])
    P[:, -1] = P[:, 0]
    p.add('fosco', '#98a9bd', malha(P, P[..., :2], ang=80, vira=True), varia=0)  # serra ao longe, face para dentro
