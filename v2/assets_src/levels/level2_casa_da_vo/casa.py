"""Fase 2: a casca da Casa da Vó. Paredes, pisos, telhado, varanda, muros do quintal, porta emperrada e vizinhança.

Planta (x para leste, z para o quintal): cozinha 0..5,5 x 0..4,5; despensa 5,5..8 x 0..2,6; varanda 0..8 x 4,5..6,5;
quintalzinho 0..12 x 6,5..11, 30 cm abaixo. Paredes, janelas e portas reaproveitam as peças da Fase 1.
"""
from arquitetura import (BRANCO, CLARA, ESCURA, GUARN, LATAO, MADEIRA, MEDIA, SEIS, almofadado, batente, folha_porta, janela,  # noqa: E402
                         parede, quad, tomada)
from kit import *  # noqa: F403

TH, TETO, QY = .14, 2.9, -.30
CAL, AMARELO, VERDE_AGUA, ANIL = '#f1ecdf', '#e9c98a', '#bfd8cc', '#4a6f96'
PAREDE = dict(cozinha='#efe3c6', despensa='#e3ddc8', fora='#efdcae', varanda='#efdcae')
TELHA = '#a9573a'
# portas e vãos, usados também pela cena e pela validação
PORTA_DESPENSA = (.75, 1.65, 0, 2.05)  # z0, z1, y0, y1 na parede x = 5,5
FRESTA = (1.95, 2.22, 0, .23)
PORTA_VARANDA = (3.9, 4.85, 0, 2.1)  # x na parede z = 4,5


def piso(p, mat, cor, x0, z0, x1, z1, y):
    p.add(mat, cor, quad((x0, y, z1), (x1 - x0, 0, 0), (0, 0, z0 - z1), (x0, -z1)), varia=0)


def forro(p, mat, cor, x0, z0, x1, z1, y):
    p.add(mat, cor, quad((x0, y, z0), (x1 - x0, 0, 0), (0, 0, z1 - z0), (x0, z0)), varia=0)


def y_telhado(z):
    """Perfil do telhado colonial: cumeeira em z = 2, água sul que continua suave sobre a varanda."""
    pts = ((-.55, 3.17), (2.0, 4.20), (4.5, 3.35), (6.95, 3.04))
    return float(np.interp(z, [q[0] for q in pts], [q[1] for q in pts]))


def telhas(p, x0, x1, z0, z1, cor=TELHA):
    """Uma água de telhas capa e canal, com o degrau de sobreposição a cada 35 cm."""
    n = int((x1 - x0) / .055)
    x = np.linspace(x0, x1, n + 1)
    onda = .034 * np.abs(np.sin((x - x0) * PI / .22)) ** .6
    fiadas = int(math.ceil((z1 - z0) / .35))
    for k in range(fiadas):
        a, b = z0 + (z1 - z0) * k / fiadas, z0 + (z1 - z0) * (k + 1) / fiadas
        sobe = y_telhado((a + b) / 2) > y_telhado((a + b) / 2 + .1)  # desce para +z
        ya, yb = y_telhado(a) + (.035 if not sobe else .060), y_telhado(b) + (.060 if not sobe else .035)
        P = np.stack([np.stack([x, yy + onda, np.full(n + 1, zz)], -1) for zz, yy in ((a, ya), (b, yb))])
        p.add('fosco', cor, malha(P, P[..., [0, 2]], ang=50, vira=True), varia=.16)


def arquitetura(p, leve):
    """Paredes, pisos, forros, janelas, portas fixas, tomadas e colisores da casa."""
    X0, X1, Z0 = -TH / 2, 8 + TH / 2, -TH / 2
    # ---- pisos e forros ----
    piso(p, 'ladrilho_vo', '#ffffff', 0, 0, 5.5, 4.5, 0)
    piso(p, 'cimento', '#ffffff', 5.5, 0, 8, 2.6, 0)
    piso(p, 'cimento', '#ffffff', 0, 4.5, 8, 6.5, 0)
    for x0, z0, x1, z1 in ((0, 0, 5.5, 4.5), (5.5, 0, 8, 2.6)):
        forro(p, 'madeira', '#c9a57a', x0, z0, x1, z1, TETO)  # forro de tábuas
    for i in range(1, 5):  # barrotes aparentes
        p.cx('madeira', MEDIA, 2.75, TETO - .09, i * .9, 5.5, .09, .08, r=.008)
    for i in range(1, 3):
        p.cx('madeira', MEDIA, 6.75, TETO - .09, i * .87, 2.5, .09, .08, r=.008)
    # o forro é uma face só, virada para baixo: esta tampa é que segura o sol que entra pelo vão das telhas
    p.cx('fosco', '#3a2a1e', 3.98, TETO + .012, 2.145, 8.26, .05, 4.56, r=0, varia=0)
    p.solido('pisos', 3.98, -.3, 3.18, 8.32, .3, 6.65)
    p.solido('pisos', 3.93, TETO, 2.18, 8.3, .1, 4.65)

    # ---- paredes ----
    AZ = (1.50, 'azulejo_vo', '#ffffff')
    pv = PAREDE['varanda']
    fora = [(X0 - TH / 2, X1 + TH / 2, PAREDE['fora'], None)]
    # norte: fundo da cozinha e da despensa
    parede(p, 'x', Z0, -TH, 8 + TH, 0, TETO, [(6.4, 7.2, 1.75, 2.25)],
           {1: [(0, 5.43, PAREDE['cozinha'], AZ), (5.57, 8, PAREDE['despensa'], None)], -1: fora}, 'paredes')
    # oeste: cozinha até z = 4,5 e depois o paredão da varanda
    parede(p, 'z', X0, -TH, 6.5, 0, TETO, [(1.2, 2.4, 1.05, 2.15)],
           {1: [(0, 4.43, PAREDE['cozinha'], AZ), (4.57, 6.5, pv, (.9, 'reboco', ANIL))], -1: [(-TH, 6.5, PAREDE['fora'], None)]}, 'paredes')
    # leste
    parede(p, 'z', 8 + TH / 2, -TH, 4.5 + TH / 2, 0, TETO, [],
           {-1: [(0, 2.53, PAREDE['despensa'], None)], 1: [(-TH, 4.57, PAREDE['fora'], (.9, 'reboco', ANIL))]}, 'paredes')
    # sul: fachada da varanda
    parede(p, 'x', 4.5, 0, 8 + TH, 0, TETO, [(.8, 2.2, .95, 2.15), PORTA_VARANDA],
           {-1: [(0, 5.43, PAREDE['cozinha'], None)], 1: [(0, 8 + TH, pv, (.9, 'reboco', ANIL))]}, 'paredes')
    # entre cozinha e despensa (e o quartinho fechado ao lado, que não se visita)
    parede(p, 'z', 5.5, 0, 4.43, 0, TETO, [PORTA_DESPENSA, FRESTA],
           {-1: [(0, 4.43, PAREDE['cozinha'], None)], 1: [(0, 2.53, PAREDE['despensa'], None)]}, 'paredes')
    parede(p, 'x', 2.6, 5.57, 8, 0, TETO, [], {-1: [(5.57, 8, PAREDE['despensa'], None)]}, 'paredes')
    # a fachada sobe até encostar no telhado
    p.cx('reboco', PAREDE['fora'], 3.99, TETO, 4.5, 8.3, y_telhado(4.5) - TETO, TH, r=0)
    for x in (X0, 8 + TH / 2):  # oitões
        z = [-TH, -TH, 2.0, 4.57, 4.57]
        y = [TETO, y_telhado(-TH), y_telhado(2.0), y_telhado(4.57), TETO]
        v = [(x + s * TH / 2, yy, zz) for s in (-1, 1) for zz, yy in zip(z, y)]
        f = [(0, 2, 1), (0, 3, 2), (0, 4, 3), (5, 6, 7), (5, 7, 8), (5, 8, 9)]  # face de dentro e de fora
        v = np.array(v, float)
        p.add('reboco', PAREDE['fora'], geo(v, f, v[np.array(f)][..., [2, 1]]), varia=0)

    # ---- rodapés ----
    for x0, z0, x1, z1 in ((0, 0, 5.43, .02), (0, 4.41, .8, 4.43), (2.2, 4.41, 3.9, 4.43), (4.85, 4.41, 5.43, 4.43),
                           (5.41, 2.22, 5.43, 4.43), (5.41, 0, 5.43, .75), (5.57, 0, 8, .02), (5.57, 2.51, 8, 2.53), (7.98, 0, 8, 2.53)):
        p.cx('madeira', MEDIA, (x0 + x1) / 2, 0, (z0 + z1) / 2, x1 - x0, .09, z1 - z0, r=.004)
    # barrado de madeira no alto do azulejo
    for x0, z0, x1, z1 in ((0, 0, 5.43, .018), (0, 0, .018, 1.2), (0, 2.4, .018, 4.43)):
        p.cx('madeira', MADEIRA, (x0 + x1) / 2, 1.50, (z0 + z1) / 2, x1 - x0, .032, z1 - z0, r=.005)

    # ---- janelas ----
    janela(p, leve, X0, 1.05, 1.8, 1, 1.2, 1.10, '#f3d9a0', .12)
    janela(p, leve, 1.5, .95, 4.5, 2, 1.4, 1.20, '#f6efe0', .22)
    janela(p, leve, 6.8, 1.75, Z0, 0, .80, .50, None, 0)

    # ---- porta da cozinha para a varanda, aberta para fora ----
    batente(p, 'x', 4.5, PORTA_VARANDA[0], PORTA_VARANDA[1], PORTA_VARANDA[3], 0, ESCURA)
    with p.em(3.90, .008, 4.5 + TH / 2 + .034):
        folha_porta(p, .90, 2.06, '#3f7268', SEIS(.90), mac=-1)
        p.solido('porta_da_varanda', -.45, 0, 0, .90, 2.07, .06)
    p.add('granito', '#ffffff', tampo(1.0, .008, .17, .002, .002, 2, 1), 4.375, -.001, 4.5, varia=0)
    # ---- batente da despensa e a fresta, com moldura de madeira dos dois lados ----
    batente(p, 'z', 5.5, PORTA_DESPENSA[0], PORTA_DESPENSA[1], PORTA_DESPENSA[3], 0, ESCURA)
    z0, z1, _, h = FRESTA
    with p.em(5.5, 0, (z0 + z1) / 2, 1):
        for r in (0, 2):
            with p.em(r=r):
                for s in (-1, 1):
                    p.cx('madeira', ESCURA, s * ((z1 - z0) / 2 + .022), 0, TH / 2 + .006, .044, h + .045, .016, r=.004)
                p.cx('madeira', ESCURA, 0, h, TH / 2 + .006, z1 - z0 + .088, .045, .018, r=.005)
    # veneziana fechada do quartinho, na fachada da varanda
    with p.em(6.7, .95, 4.57):
        for s in (-1, 1):
            p.cx('madeira', '#3f7268', s * .26, 0, .022, .50, 1.10, .035, r=.006)
            for k in range(11):
                p.cx('madeira', '#4d8578', s * .26, .07 + k * .09, .045, .40, .055, .012, r=.003, rx=-.45)
        for x, y, w, hh in ((0, -.06, 1.16, .06), (0, 1.10, 1.16, .07), (-.55, 0, .06, 1.10), (.55, 0, .06, 1.10)):
            p.cx('laca', BRANCO, x, y, .012, w, hh, .03, r=.006)
        p.solido('veneziana', 0, 0, .03, 1.1, 1.10, .06)
    for x, y, z, r, luz in ((0, 1.25, .65, 1, 0), (5.43, 1.15, 2.55, 3, 1), (3.55, 1.15, 4.43, 2, 1), (5.57, 1.15, 1.85, 1, 1), (5.2, 1.12, 4.57, 0, 1)):
        tomada(p, x, y, z, r, luz)


def porta_despensa():
    """Folha solta da porta emperrada, ao longo de +Z a partir da dobradiça (a origem)."""
    p = Peca('porta_da_despensa')
    with p.em(r=3):
        folha_porta(p, .86, 2.02, '#8a5a34', SEIS(.86), mac=1)
        p.add('metal', '#3a3733', tampo(.05, .008, .09, .012, .003, 3), .76, .90, .020, rx=PI / 2)  # fechadura antiga
        p.add('fosco', '#141210', cil(.008, .008, .002, 8), .76, .91, .028, rx=PI / 2)
    return p, [(-.02, 0, 0, .02, 2.03, .86)]


def guarda(p, xa, za, xb, zb, h=.95):
    """Guarda-corpo de madeira com o topo exatamente em h, largo para as gatas andarem."""
    l = math.hypot(xb - xa, zb - za)
    eixo_x = abs(xb - xa) > .01
    with p.em((xa + xb) / 2, 0, (za + zb) / 2, 0 if eixo_x else 1):
        p.add('madeira', MADEIRA, perfilado([(-.070, 0), (.070, 0), (.076, .012), (.076, .040), (.068, .050), (-.068, .050), (-.076, .040), (-.076, .012)], l, ang=50), 0, h - .050, 0)
        p.cx('madeira', MEDIA, 0, .075, 0, l, .045, .055, r=.008)
        n = max(round(l / .135), 2)
        for i in range(1, n):
            p.add('madeira', MADEIRA, torno([(0, 0), (.018, 0), (.018, .09), (.010, .11), (.019, .15), (.024, .34), (.011, .55), (.017, .60), (.016, h - .17), (0, h - .17)], 8, ang=50),
                  -l / 2 + l * i / n, .12, 0)
        p.solido('guarda_corpo', 0, 0, 0, l, h, .14)


def varanda(p):
    """Guarda-corpo, esteios, vigas, forro de ripas, degraus e a borda do piso sobre o quintal."""
    Z = 6.42
    for a, b in ((0, 3.35), (4.75, 8.0)):
        guarda(p, a, Z, b, Z)
    guarda(p, 7.93, 4.57, 7.93, 6.35)
    for x in (.07, 2.4, 3.30, 4.80, 5.90, 7.93):
        topo = y_telhado(Z) - .17
        p.cx('madeira', MEDIA, x, 0, Z, .12, topo, .12, r=.016, s=2, fio=1)
        p.cx('madeira', ESCURA, x, 0, Z, .16, .13, .16, r=.012)
        p.cx('madeira', ESCURA, x, topo - .05, Z, .17, .05, .17, r=.008)
        p.solido(f'esteio_{int(x * 10)}', x, 0, Z, .12, topo, .12)
        for s in (-1, 1):  # mãos francesas
            if 0 < x + s * .3 < 8:
                p.add('madeira', MEDIA, tubo([(x, topo - .42, Z), (x + s * .12, topo - .24, Z), (x + s * .36, topo - .02, Z)], .028, 6, 3))
    p.cx('madeira', ESCURA, 4.0, y_telhado(Z) - .17, Z, 8.14, .14, .13, r=.012)  # frechal
    # viga-tirante: o caminho alto da Zilu
    p.cx('madeira', ESCURA, 3.965, 2.19, 5.86, 8.07, .16, .20, r=.010, varia=.02)
    p.solido('viga_varanda', 3.965, 2.19, 5.86, 8.07, .16, .20)
    for x in (.10, 7.93):  # pendurais nas pontas
        p.cx('madeira', MEDIA, x, 2.35, 5.86, .09, y_telhado(5.86) - 2.39, .09, r=.010, fio=1)
    # forro de ripas e caibros acompanhando a água do telhado
    ang = math.atan2(y_telhado(4.5) - y_telhado(6.95), 2.45)
    g = quad((-.14, y_telhado(4.5) - .005, 4.5), (8.28, 0, 0), (0, y_telhado(6.95) - y_telhado(4.5), 2.45))
    p.add('madeira', '#b07a4e', g, varia=0)
    for i in range(15):
        x = .05 + i * .565
        p.cx('madeira', MEDIA, x, (y_telhado(4.57) + y_telhado(6.85)) / 2 - .075, 5.71, .07, .07, 2.30 / math.cos(ang), r=.006, rx=ang, fio=2)
    for k in range(9):  # ripas
        z = 4.66 + k * .27
        p.cx('madeira', '#8a5a34', 4.0, y_telhado(z) - .022, z, 8.26, .014, .032, r=.003, rx=ang)
    # telhado como colisor: a gata bate a cabeça, não atravessa
    a, b = 4.5, 6.95
    p.telhado = [(x, y_telhado(z) + dy, z) for z in (a, b) for dy in (0, .05) for x in (-.14, 8.14)]
    # borda do piso e degraus para o quintal
    for x0, x1 in ((-.14, 3.35), (4.75, 8.14)):
        p.cx('reboco', '#cdb38a', (x0 + x1) / 2, QY, 6.49, x1 - x0, -QY - .03, .06, r=.004)
        p.cx('cimento', '#ffffff', (x0 + x1) / 2, -.035, 6.495, x1 - x0, .035, .09, r=.006)
    p.cx('cimento', '#ffffff', 4.05, QY, 6.65, 1.40, .15, .30, r=.012, s=2)
    p.cx('cimento', '#ffffff', 4.05, QY, 6.50, 1.40, .30, .04, r=.006)
    p.cx('cimento', '#ffffff', 4.05, QY, 6.96, 1.40, .012, .32, r=.004)
    # rampa invisível sob os degraus
    p.rampa = [(x, y, z) for z, topo in ((6.5, 0), (7.12, QY + .002)) for y in (QY, topo) for x in (3.35, 4.75)]


def telhado(p):
    """As águas de telha, a cumeeira e o beiral."""
    telhas(p, -.35, 8.35, -.55, 2.0)
    telhas(p, -.35, 8.35, 2.0, 4.5)
    telhas(p, -.28, 8.28, 4.5, 6.95)
    for i in range(30):  # cumeeira
        p.add('fosco', '#98492f', casca([anel(.17, .17, 0, e=1, n=4), anel(.14, .14, .32, e=1, n=4)], ang=60), -.35 + i * .29, y_telhado(2.0) + .085, 2.0, rz=-PI / 2, varia=.14)
    for z in (-.55, 6.95):  # testeira
        p.cx('madeira', ESCURA, 4.0, y_telhado(z) - .09, z, 8.55, .12, .025, r=.004)
    for x in (-.33, 8.33):  # tabeira nas laterais
        for a, b in ((-.55, 2.0), (2.0, 4.5), (4.5, 6.95)):
            ang = math.atan2(y_telhado(a) - y_telhado(b), b - a)
            p.cx('madeira', ESCURA, x, (y_telhado(a) + y_telhado(b)) / 2 - .06, (a + b) / 2, .03, .12, (b - a) / math.cos(ang), r=.004, rx=ang, fio=2)
    for i in range(16):  # cachorros do beiral dos fundos
        p.cx('madeira', ESCURA, .1 + i * .52, y_telhado(-.4) - .10, -.30, .07, .08, .42, r=.008)


def quintal(p):
    """Chão, canteiros e muros caiados com o topo exatamente em 1,90 m acima do quintal."""
    piso(p, 'caquinho', '#ffffff', 0, 6.5, 12, 9.75, QY)
    piso(p, 'caquinho', '#ffffff', 5.0, 9.75, 6.9, 11, QY)
    for x0, x1 in ((0, 5.0), (6.9, 12)):
        piso(p, 'terra', '#8b8156', x0, 9.75, x1, 11, QY - .004)
        for z in (9.75,):  # guia de tijolo do canteiro
            n = int((x1 - x0) / .23)
            for i in range(n):
                p.cx('fosco', '#b0593c', x0 + (i + .5) * (x1 - x0) / n, QY - .02, z, (x1 - x0) / n - .012, .065, .075, r=.014, varia=.14)
    p.solido('pisos_quintal', 6.0, QY - .3, 8.87, 12.4, .3, 4.75)
    H = 1.9
    muros = [(.09, 8.75, .18, 4.50), (6.0, 10.91, 12.0, .18), (11.91, 8.66, .18, 4.32), (10.0, 6.59, 4.0, .18)]
    for i, (x, z, w, d) in enumerate(muros):
        p.cx('reboco', CAL, x, QY, z, w, H - .07, d, r=.012, varia=0)
        p.cx('cimento', '#e8cfc0', x, QY + H - .07, z, w + (.0 if w < d else .006), .07, d + (.0 if d < w else .006), r=.012, s=2, varia=0)
        p.cx('reboco', '#a9573a', x, QY, z, w + .012, .16, d + .012, r=.004, varia=0)  # barrado
        p.solido('muro_quintal', x, QY, z, w, H, d)
    # tijolos aparentes onde o reboco caiu
    for x0, y0, z0, gira_ in ((.184, .30, 7.6, 1), (9.3, .55, 10.816, 0), (11.816, .1, 9.0, 1)):
        for j in range(4):
            for i in range(4 - (j % 2) - (j == 3)):
                u = i * .17 + (j % 2) * .085 + rr(-.01, .01)
                p.cx('fosco', '#b5674a', x0 + (0 if gira_ else u), y0 + j * .075, z0 + (u if gira_ else 0), .012 if gira_ else .155, .062, .155 if gira_ else .012, r=.005, varia=.18)


def exterior(p):
    """O que se vê além dos muros: chão, casas da vizinhança, árvores e a serra."""
    p.add('terra', '#8f9c62', quad((-42, -.46, 52), (96, 0, 0), (0, 0, -94)), varia=0)
    p.cx('fosco', '#b4a48d', 6, -.46, 15.4, 46, .05, 3.0, r=0)

    def casa(w, h, cor, folha):
        p.cx('reboco', cor, 0, 0, -2.5, w - .6, h, 5, r=0, varia=0)
        n = int(w / .11)
        x = np.linspace(-w / 2, w / 2, n + 1)
        onda = .05 * np.abs(np.sin((x + w / 2) * PI / .44))
        for s in (-1, 1):
            t = np.linspace(0, 1, 2)
            P = np.stack([np.stack([x, h + 1.15 * (1 - q) + onda, np.full(n + 1, -2.5 + s * q * 2.95)], -1) for q in t])
            p.add('fosco', TELHA, malha(P, P[..., :2], ang=40, vira=s > 0), varia=.10)
        for s in (-1, 1):
            tri = np.array([[s * (w / 2 - .3), h, 0], [s * (w / 2 - .3), h, -5], [s * (w / 2 - .3), h + 1.1, -2.5]])
            p.add('reboco', cor, geo(tri, [[0, 1, 2] if s < 0 else [0, 2, 1]], np.zeros((1, 3, 2))), varia=0)
        p.cx('fosco', '#efe6d4', 0, h - .22, .03, w - .5, .22, .12, r=0)
        for x_ in (-w * .28, w * .28):
            p.cx('fosco', '#f6efe0', x_, .9, .04, 1.20, 1.45, .10, r=0)
            p.cx('laca', '#46585e', x_, 1.0, .07, .96, 1.22, .06, r=0)
            p.cx('fosco', '#f6efe0', x_, 1.0, .10, .05, 1.22, .03, r=0)
            for s in (-1, 1):
                p.cx('madeira', folha, x_ + s * .85, .98, .09, .48, 1.30, .05, r=.01)
        p.cx('madeira', folha, 0, .02, .07, .95, 2.10, .08, r=.01)

    casas = [(-4, 19.0, 2, 7.5, 3.6, '#e0ae62', '#3f6670'), (4.2, 19.6, 2, 7, 3.2, '#f0e6d0', '#7a3f33'), (12, 18.8, 2, 7.5, 4.2, '#9dbcb9', '#f0e6d0'), (20, 19.4, 2, 7, 3.4, '#d99274', '#47695a'),
             (-7.5, 1.5, 1, 7, 3.4, '#ecd896', '#3f6670'), (-7.8, 10.5, 1, 6.5, 4.4, '#ead7b4', '#47695a'), (19.0, 2.0, 3, 7, 4.6, '#d9a083', '#3f6670'), (19.4, 11.0, 3, 6.5, 3.2, '#c9d6b0', '#7a3f33'),
             (2.0, -8.0, 0, 8, 4.0, '#e8c9a0', '#3f6670'), (11.5, -8.5, 0, 7.5, 3.4, '#f0e6d0', '#47695a')]
    for x, z, r, w, h, c, f in casas:
        with p.em(x, -.44, z, r):
            casa(w, h, c, f)
    for x, z, w, d in ((-3.2, 2.0, .2, 12.0), (15.6, 4.0, .2, 14.0), (6.0, -3.4, 18.0, .2), (6.0, 14.0, 26.0, .2)):
        p.cx('reboco', '#e6d6b6', x, -.46, z, w, 1.75, d, r=0)
        p.cx('fosco', TELHA, x, 1.29, z, w + .14, .07, d + .14, r=0)
    for raio, alto, c, f in ((44, 9.5, '#8d93a0', 1.0), (38, 6.0, '#76876c', 2.3)):
        a = np.linspace(0, TAU, 73)
        cume = alto * (.62 + .22 * np.sin(a * 3 + f) + .13 * np.sin(a * 7 + f * 2) + .05 * np.sin(a * 17))
        P = np.stack([np.stack([6 + raio * np.cos(a), q, 5 + raio * np.sin(a)], -1) for q in (cume, 0 * a - .8)])
        P[:, -1] = P[:, 0]
        p.add('fosco', c, malha(P, P[..., :2], ang=80, vira=True), varia=0)  # face para dentro
    for k, (x, z, h, c) in enumerate(((-4.6, 7.4, 3.8, '#7f9f58'), (-2.4, 13.0, 3.2, '#8aa653'), (8.0, 15.6, 3.6, '#e8b93f'), (14.0, 12.4, 3.9, '#73935a'), (14.2, -1.0, 4.4, '#8aa653'),
                                        (4.0, -4.8, 5.2, '#93ad5c'), (10.0, -4.4, 4.6, '#7f9f58'), (17.5, 15.0, 4.0, '#9a6fb0'))):
        p.add('madeira', MEDIA, tubo([(x, -.46, z), (x + .08, h * .35, z), (x - .05, h * .66, z + .05)], [.14, .09, .05], 7, 3))
        for j in range(5):
            a = j * 1.257 + k
            p.add('madeira', MEDIA, tubo([(x, h * .52, z), (x + math.cos(a) * .35, h * .72, z + math.sin(a) * .35), (x + math.cos(a) * .75, h * .88, z + math.sin(a) * .75)], [.05, .02], 5, 2))
        sorte = np.random.default_rng(40 + k)
        for j in range(105):
            d = sorte.normal(size=3); d /= np.linalg.norm(d)
            q = d * (1.35, .90, 1.35) * sorte.uniform(.5, 1.05)
            p.add('folha', c, folha_planta(sorte.uniform(.45, .68), sorte.uniform(.28, .42), .9, 3), x + q[0], h * .92 + q[1], z + q[2], rx=sorte.uniform(-.9, .9), ry=sorte.uniform(0, TAU), varia=.35)
