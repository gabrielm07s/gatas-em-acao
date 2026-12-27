"""Fase 3: os móveis de cada cômodo. Um objeto por cômodo, para o Godot cortar o que está fora de vista.

Medidas nos eixos do jogo. Os colisores dos apoios usam o id de levels.json e o tampo fica na altura de lá.
Vidro, folhagem e cortina vão para `leve`, que não entra no lightmap.
"""
from arquitetura import quad, quadro  # noqa: E402
from arq_ap import ALUMINIO, BRANCO, GRAFITE, PRETO, TETO, ripado, spot  # noqa: E402
from kit import *  # noqa: F403
from moveis import lombadas, planta  # noqa: E402

CARVALHO, NOGUEIRA, INOX = '#c69a6c', '#7a5238', '#c9ccd0'
CINZA, LINHO, MOSTARDA, ROSA, PETROLEO = '#8f9196', '#d8cfc0', '#d8a24a', '#e88fa0', '#3f6b73'


def barra(p, cor, a, b, r=.011, mat='metal'):
    p.add(mat, cor, tubo([a, b], r, 8, 1))


def disco(p, mat, cor, x, y, z, r, h, n=28):
    p.add(mat, cor, cil(r, r, h, n, min(.006, h * .3)), x, y, z)


def tapete(p, x0, z0, x1, z1, cor, risca, y=.001):
    p.add('tecido', cor, tampo(x1 - x0, .007, z1 - z0, .06, .003), (x0 + x1) / 2, y, (z0 + z1) / 2, varia=0)
    for d in (.09, .14):
        for x, z, w, l in (((x0 + x1) / 2, z0 + d, x1 - x0 - 2 * d, .018), ((x0 + x1) / 2, z1 - d, x1 - x0 - 2 * d, .018),
                           (x0 + d, (z0 + z1) / 2, .018, z1 - z0 - 2 * d), (x1 - d, (z0 + z1) / 2, .018, z1 - z0 - 2 * d)):
            p.cx('tecido', risca, x, y + .0068, z, w, .0012, l, r=0, varia=0)


def vasinho(p, x, y, z, cor, h=.14, r=.045):
    p.add('laca', cor, torno([(0, 0), (r * .7, 0), (r, h * .3), (r * .55, h * .82), (r * .62, h), (r * .48, h), (r * .42, h * .84), (0, h * .8)], 18, liso=2, ang=60), x, y, z)


def neon(p, pts, mat='neon', cor='#ff6fae', r=.008):
    p.add(mat, cor, tubo(pts, r, 6, 4), varia=0)


def gato_neon(p, cx, cy, z, s, mat='neon', cor='#ff6fae'):
    """Contorno de gato num plano de Z constante."""
    pts = [(-.30, -.28), (-.34, .05), (-.30, .36), (-.13, .20), (.13, .20), (.30, .36), (.34, .05), (.30, -.28), (0, -.36), (-.30, -.28)]
    neon(p, [(cx + a * s, cy + b * s, z) for a, b in pts], mat, cor)
    for lado in (-1, 1):
        neon(p, [(cx + lado * q * s, cy + h * s, z) for q, h in ((.10, -.10), (.24, -.08), (.38, -.11))], mat, cor, .005)
        neon(p, [(cx + lado * q * s, cy + h * s, z) for q, h in ((.08, .03), (.13, .07), (.18, .03))], mat, cor, .005)


def prateleira(p, nome, x0, x1, top, z0=.03, z1=.37):
    """Prateleira suspensa: tábua de carvalho, fita de LED por baixo e duas mãos francesas finas."""
    w, d, cx, cz = x1 - x0, z1 - z0, (x0 + x1) / 2, (z0 + z1) / 2
    p.add('madeira', CARVALHO, tampo(w, .045, d, .012, .007, 4), cx, top - .045, cz)
    p.cx('led', '#ffe4bd', cx, top - .0475, z1 - .045, w - .08, .004, .014, r=0, varia=0)
    for s in (-1, 1):
        x = cx + s * (w / 2 - .09)
        p.add('metal', PRETO, tubo([(x, top - .048, z1 - .09), (x, top - .048, z0), (x, top - .17, z0), (x, top - .048, z1 - .09)], .006, 6, 1))
    p.solido(nome, cx, top - .045, cz, w, .045, d)


def sofa(p):
    cor, escuro = CINZA, '#76787e'
    for x in (.83, 2.87):
        for z in (.10, .92):
            p.add('madeira', NOGUEIRA, cil(.018, .027, .08, 12), x, 0, z)
    p.cx('tecido', cor, 1.85, .08, .19, 2.20, .62, .30, r=.045, s=3, varia=0)              # encosto largo, topo em 0,70
    p.cx('tecido', escuro, 1.85, .08, .665, 2.20, .20, .65, r=.03, s=2, varia=0)
    for i in range(3):
        x = .93 + .307 + i * .615
        p.cx('tecido', cor, x, .27, .67, .600, .150, .635, r=.04, s=3, div=4, fofo=(.004, .006, .004), varia=.03)
        p.add('tecido', cor, almofada(.585, .15, .27, 13, .05, .007), x, .485, .415, rx=PI / 2 - .10, varia=.03)
    for x in (.84, 2.86):
        p.cx('tecido', cor, x, .08, .665, .18, .50, .65, r=.06, s=3, varia=0)
    for x, c, g in ((1.10, MOSTARDA, .25), (2.58, ROSA, -.3)):
        p.add('tecido', c, almofada(.36, .12, .34, 13, .10, .008), x, .56, .62, rx=PI / 2 - .35, ry=g, varia=0)
    p.solido('sofa_modular', 1.85, 0, .19, 2.20, .70, .30)
    p.solido('sofa_modular', 1.85, 0, .665, 2.20, .42, .65)
    for x in (.84, 2.86):
        p.solido('braco_do_sofa', x, 0, .665, .18, .58, .65)


def sala(leve, luzes):
    p = Peca('sala_integrada')
    ripado(p, .6, 5.56, 0, 0, TETO)
    sofa(p)
    for nome, x0, x1, top in (('estante_suspensa_1', 3.15, 3.85, 1.10), ('estante_suspensa_2', 4.00, 4.80, 1.60), ('estante_suspensa_3', 4.90, 5.50, 2.05)):
        prateleira(p, nome, x0, x1, top)
    for x, i in ((1.42, 2), (2.30, 3)):                                                    # retratos das donas da casa
        quadro(p, x, 1.38, .032, 0, .46, .46, i, PRETO, .05)
    # tapete e mesa de centro de concreto
    tapete(p, .80, 1.05, 3.25, 2.75, '#d9d0c0', PETROLEO)
    p.add('concreto', '#ffffff', tampo(1.10, .045, .60, .10, .008, 6), 1.90, .255, 1.75, varia=0)
    for x in (1.45, 2.35):
        p.add('metal', PRETO, tubo([(x, .258, 1.55), (x, .008, 1.55), (x, .008, 1.95), (x, .258, 1.95)], .012, 8, 1))
    for k, (c, g) in enumerate(((PETROLEO, .2), ('#b9674a', -.15))):
        with p.em(1.68, .30 + k * .026, 1.72, ry=g):
            p.cx('fosco', c, 0, 0, 0, .24, .024, .17, r=.003)
    vasinho(p, 2.18, .30, 1.80, '#efe9dd', .12, .05)
    p.solido('mesa_de_centro', 1.90, .255, 1.75, 1.10, .045, .60)
    # rack suspenso e TV na parede de concreto (face em z = 4,43)
    p.cx('madeira', NOGUEIRA, 1.65, .22, 4.25, 2.40, .24, .36, r=.008, s=2)
    for i in range(4):
        x = .75 + i * .60
        p.cx('madeira', NOGUEIRA, x, .235, 4.064, .585, .21, .014, r=.003)
        p.cx('metal', PRETO, x, .425, 4.053, .20, .008, .012, r=.002)
    p.cx('led', '#ffe4bd', 1.65, .215, 4.12, 2.2, .004, .02, r=0, varia=0)
    p.solido('rack_da_tv', 1.65, .22, 4.25, 2.40, .24, .36)
    p.cx('laca', '#141519', 1.65, .72, 4.405, 1.46, .84, .045, r=.008, s=2, varia=0)
    p.add('tela', '#0b0d12', quad((2.355, .735, 4.380), (-1.41, 0, 0), (0, .81, 0)), varia=0)
    p.cx('fosco', '#26272c', 1.65, .46, 4.20, .85, .065, .09, r=.028, s=3, varia=0)           # barra de som
    vasinho(p, .68, .46, 4.22, '#d8775a', .20, .06)
    for i, c in enumerate(('#2f5b6b', '#e2d3b5', '#8f3f34')):
        p.cx('fosco', c, 2.62, .46 + i * .03, 4.23, .20 - i * .02, .028, .15, r=.003)
    p.cx('fosco', '#e9e7e2', 2.30, .46, 4.30, .12, .03, .09, r=.008, s=2)                     # roteador
    for i in range(3):
        p.cx('neon_ciano', '#6fe8ff', 2.27 + i * .025, .474, 4.254, .006, .004, .002, r=0, varia=0)
    gato_neon(p, 1.65, 2.05, 4.40, .62)
    # luminária de arco e plantas
    disco(p, 'metal', PRETO, .34, 0, 4.08, .16, .025)
    p.add('metal', PRETO, tubo([(.34, .02, 4.08), (.34, 1.20, 4.08), (.42, 1.70, 3.95), (.68, 1.83, 3.62), (.88, 1.66, 3.40)], .012, 8, 6))
    p.add('metal', '#d8c49a', torno([(.135, 0), (.128, .02), (.075, .10), (.02, .125), (0, .127)], 24, ang=60), .88, 1.53, 3.40)
    p.add('luz', '#ffe3b8', torno([(0, .02), (.11, .018)], 20), .88, 1.53, 3.40, varia=0)
    p.solido('luminaria_de_piso', .34, 0, 4.08, .30, 1.2, .30)
    planta(p, leve, .34, 0, .42, .78, '#4f8a52', 13, ('laca', '#e9e5dc'), .17, nome='planta_grande')
    planta(p, leve, 5.20, 0, 4.14, .55, '#5f8c4b', 14, ('fosco', '#b4603f'), .13, 'espada', nome='planta_espada')
    for x in (1.4, 3.9):
        for z in (1.3, 3.2):
            spot(p, x, z)
    return p


def banqueta(p, nome, x, z):
    for i in range(4):
        a = i * PI / 2 + PI / 4
        barra(p, PRETO, (x + .15 * math.cos(a), .005, z + .15 * math.sin(a)), (x + .09 * math.cos(a), .60, z + .09 * math.sin(a)), .012)
    p.add('metal', PRETO, toro(.127, .009, 24, 6), x, .24, z)
    disco(p, 'madeira', CARVALHO, x, .60, z, .155, .03)
    p.add('couro', '#3f4a52', torno([(0, 0), (.150, 0), (.155, .012), (.135, .022), (0, .024)], 28, ang=60), x, .626, z, varia=0)
    p.solido(nome, x, 0, z, .28, .65, .28)


def pendente(p, x, z, base, luzes, nome, cor=PRETO):
    p.add('metal', PRETO, cil(.004, .004, TETO - base - .17, 6), x, base + .17, z)
    disco(p, 'laca', BRANCO, x, TETO - .018, z, .05, .018, 20)
    p.add('metal', cor, torno([(.140, 0), (.142, .008), (.128, .07), (.085, .13), (.030, .17), (0, .175), (0, .163), (.028, .158), (.078, .12), (.120, .065), (.134, .006)], 28, ang=50), x, base, z, varia=0)
    p.add('luz', '#ffe3b8', esfera(.035, 12, 8), x, base + .055, z, varia=0)
    luzes.append([nome, x, base - .02, z])


def frente_armario(p, x0, x1, y0, y1, z, cor, n, puxa=True):
    """Portas lisas voltadas para +Z, com 3 mm de folga e puxador preto em barra."""
    w = (x1 - x0) / n
    for i in range(n):
        x = x0 + w * (i + .5)
        p.cx('laca', cor, x, y0, z, w - .006, y1 - y0, .018, r=.003, varia=.015)
        if puxa:
            p.cx('metal', PRETO, x, y1 - .06, z + .016, min(.16, w * .4), .009, .014, r=.002)


def bancada_com_cuba(p, nome, x0, x1, z0, z1, top, cx_, cz_, lc, pc, fundo, mat_cuba, cor_cuba, esp=.03):
    """Tampo de quartzo em quatro placas em volta de uma cuba funda de verdade, com as paredes por dentro e o fundo."""
    y = top - esp
    for a, b, c, d in ((x0, cx_ - lc / 2, z0, z1), (cx_ + lc / 2, x1, z0, z1), (cx_ - lc / 2, cx_ + lc / 2, z0, cz_ - pc / 2), (cx_ - lc / 2, cx_ + lc / 2, cz_ + pc / 2, z1)):
        p.cx('quartzo', '#ffffff', (a + b) / 2, y, (c + d) / 2, b - a, esp, d - c, r=.003, varia=0)
        p.solido(nome, (a + b) / 2, y, (c + d) / 2, b - a, esp, d - c)
    n = 8
    an = [anel(lc + .012, pc + .012, top - .002, .05, n), anel(lc - .006, pc - .006, top - .006, .048, n), anel(lc - .02, pc - .02, fundo + .03, .06, n),
          anel(lc - .08, pc - .08, fundo + .006, .05, n), anel(.06, .06, fundo, .029, n)]
    p.add(mat_cuba, cor_cuba, casca(an, ang=50, tampa0=False, inverte=True), cx_, 0, cz_, varia=0)
    disco(p, 'metal', INOX, cx_, fundo, cz_, .03, .004, 18)
    p.solido(nome, cx_, fundo - .02, cz_, lc, .02, pc)


def cozinha(leve, luzes):
    p = Peca('cozinha_americana')
    SAGE = '#9fae9a'
    # bancada da parede sul
    for x0, x1, h in ((6.0, 7.35, .87), (7.35, 8.05, .68), (8.05, 9.98, .87)):
        p.cx('laca', SAGE, (x0 + x1) / 2, .10, .27, x1 - x0, h - .10, .52, r=.004, varia=0)
        p.solido('bancada_cozinha', (x0 + x1) / 2, 0, .27, x1 - x0, h, .52)
    p.cx('fosco', '#2a2b2e', 7.99, 0, .24, 3.98, .10, .46, r=0, varia=0)
    frente_armario(p, 6.0, 9.40, .11, .86, .545, SAGE, 6)
    bancada_com_cuba(p, 'bancada_cozinha', 6.0, 9.98, 0, .59, .90, 7.70, .31, .52, .38, .70, 'inox', INOX)
    p.add('metal', PRETO, torno([(0, 0), (.028, 0), (.028, .008), (.017, .016), (.015, .05), (0, .052)], 18), 7.70, .90, .06)
    p.add('metal', PRETO, tubo([(7.70, .94, .06), (7.70, 1.14, .06), (7.70, 1.20, .11), (7.70, 1.18, .20), (7.70, 1.12, .22)], .011, 10, 6))
    barra(p, PRETO, (7.73, .925, .06), (7.80, .945, .07), .006)
    # revestimento atrás da bancada
    for x0, x1, y1 in ((6.0, 7.0, 1.50), (7.0, 8.4, 1.02), (8.4, 9.98, 1.50)):
        p.add('porcelanato', '#dfe6e2', quad((x0, .90, .003), (x1 - x0, 0, 0), (0, y1 - .90, 0), (x0, 0)), varia=0)
    # cooktop de vidro e coifa de inox
    p.cx('tela', '#0c0d10', 8.90, .90, .30, .58, .007, .46, r=.003, varia=0)
    for x, z, r in ((8.76, .20, .075), (9.04, .20, .055), (8.76, .41, .055), (9.04, .41, .075)):
        p.add('metal', '#55585e', toro(r, .0022, 28, 4), x, .908, z)
    p.add('inox', INOX, casca([anel(.60, .46, 1.56, .01, 3, x=8.90, z=.235), anel(.60, .46, 1.62, .01, 3, x=8.90, z=.235), anel(.24, .22, 1.84, .01, 3, x=8.90, z=.12)], ang=30), varia=0)
    p.cx('inox', INOX, 8.90, 1.84, .12, .24, TETO - 1.84, .22, r=.006, varia=0)
    p.solido('coifa', 8.90, 1.56, .235, .60, .28, .46)
    # armários aéreos
    for x0, x1 in ((6.0, 6.78), (9.34, 9.98)):
        p.cx('laca', BRANCO, (x0 + x1) / 2, 1.50, .165, x1 - x0, .80, .33, r=.004, varia=0)
        frente_armario(p, x0, x1, 1.505, 2.295, .338, BRANCO, 2, False)
        p.cx('led', '#ffe4bd', (x0 + x1) / 2, 1.496, .27, x1 - x0 - .08, .004, .016, r=0, varia=0)
        p.solido('armario_aereo', (x0 + x1) / 2, 1.50, .165, x1 - x0, .80, .33)
    # sobre a bancada
    p.cx('madeira', CARVALHO, 6.40, .90, .20, .36, .022, .24, r=.008, s=2)
    for x, h, c in ((6.82, .17, '#d9a066'), (6.95, .13, '#8fb0a6'), (8.30, .20, '#e8d7ac')):
        disco(p, 'laca', c, x, .90, .12, .045, h, 20)
        disco(p, 'madeira', NOGUEIRA, x, .90 + h, .12, .047, .02, 20)
    p.add('laca', '#e9e5dc', torno([(0, .004), (.05, .004), (.06, 0), (.11, .055), (.102, .058), (.055, .014), (0, .012)], 26, ang=50), 9.62, .90, .26)
    for x, z, c in ((9.59, .24, '#e2a13f'), (9.66, .28, '#d8702f'), (9.63, .21, '#a8c04a')):
        p.add('laca', c, esfera(.033, 12, 8), x, .945, z)
    # torre do forno e do micro-ondas
    with p.em(9.70, 0, .95, 3):
        p.cx('laca', SAGE, 0, 0, 0, .70, 2.30, .56, r=.006, varia=0)
        for y, h in ((.80, .46), (1.34, .34)):
            p.cx('laca', '#17181c', 0, y, .284, .62, h, .012, r=.006, varia=0)
            p.add('tela', '#0d0f14', quad((-.27, y + .04, .2915), (.54, 0, 0), (0, h - .12, 0)), varia=0)
            barra(p, INOX, (-.24, y + h - .045, .308), (.24, y + h - .045, .308), .009)
        frente_armario(p, -.35, .35, .10, .78, .285, SAGE, 1)
        frente_armario(p, -.35, .35, 1.71, 2.29, .285, SAGE, 1, False)
        p.solido('torre_do_forno', 0, 0, 0, .70, 2.30, .56)
    # geladeira de inox, encostada na parede da lavanderia, de frente para -Z
    with p.em(8.20, 0, 2.615, 2):
        p.cx('inox', INOX, 0, .03, -.02, .70, 1.77, .59, r=.022, s=3, varia=0)
        for y, h in ((.05, 1.13), (1.19, .59)):
            p.cx('inox', '#e2e4e6', 0, y, .283, .694, h, .05, r=.018, s=3, varia=0)
        for y0, y1 in ((.62, 1.12), (1.26, 1.62)):
            p.add('metal', PRETO, tubo([(-.27, y0, .305), (-.27, y0, .345), (-.27, y1, .345), (-.27, y1, .305)], .010, 8, 1))
        for x, y, c in ((.10, 1.50, '#e88fa0'), (.21, 1.42, '#d8a24a'), (.02, 1.36, '#3f9aa0')):
            disco(p, 'laca', c, x, y, .309, .001, .001, 8)
            p.add('laca', c, cil(.028, .028, .008, 16), x, y, .308, rx=PI / 2)
        p.add('fosco', '#f6f2e6', quad((.02, .92, .3095), (.17, 0, 0), (0, .23, 0)), varia=0)
        p.solido('geladeira_inox', 0, 0, 0, .70, 1.80, .63)
    # ilha com cascata de quartzo e frente ripada para a sala
    p.cx('madeira', NOGUEIRA, 6.725, .08, 1.65, 1.37, .80, .40, r=.004)
    p.cx('fosco', '#2a2b2e', 6.725, 0, 1.64, 1.33, .08, .34, r=0, varia=0)
    with p.em(6.725, 0, 1.45, 2):
        frente_armario(p, -.68, .68, .10, .87, .006, '#e8e4dc', 3)
    ripado(p, 6.05, 7.40, 1.85, .08, .87, 1, '#b88a5c', .06)
    p.cx('quartzo', '#ffffff', 6.725, .88, 1.725, 1.45, .04, .65, r=.004, varia=0)
    for x in (6.02, 7.43):
        p.cx('quartzo', '#ffffff', x, 0, 1.725, .04, .88, .65, r=.004, varia=0)
        p.solido('ilha_cozinha', x, 0, 1.725, .04, .88, .65)
    p.solido('ilha_cozinha', 6.725, .88, 1.725, 1.45, .04, .65)
    p.solido('ilha_cozinha', 6.725, 0, 1.66, 1.37, .88, .43)
    for k, x in enumerate((6.40, 7.05)):
        banqueta(p, f'banqueta_{k + 1}', x, 2.38)
    for k, x in enumerate((6.35, 7.00)):
        pendente(p, x, 1.72, 1.93, luzes, f'luz_pendente_{k + 1}', '#2f4a4f')
    for x, z in ((6.6, .95), (8.8, 1.7)):
        spot(p, x, z)
    return p


def lavanderia(leve, luzes):
    p = Peca('lavanderia')
    # máquina de lavar de porta frontal, de frente para +X
    with p.em(5.925, 0, 3.44, 1):
        p.cx('laca', '#f1f2f3', 0, .025, -.008, .68, .855, .635, r=.02, s=3, varia=0)
        for x in (-.29, .29):
            disco(p, 'fosco', '#33353a', x, 0, .25, .025, .03, 10)
        p.add('metal', INOX, toro(.185, .022, 40, 10), 0, .44, .312, rx=PI / 2)
        p.add('tela', '#16202a', torno([(0, .028), (.09, .022), (.165, 0)], 36, ang=80), 0, .44, .310, rx=PI / 2, varia=0)
        p.cx('laca', '#d9dbde', 0, .74, .305, .66, .11, .012, r=.004, varia=0)
        p.add('metal', INOX, cil(.035, .032, .022, 24), .17, .795, .308, rx=PI / 2)
        p.add('tela', '#0d1418', quad((-.12, .775, .3125), (.17, 0, 0), (0, .042, 0)), varia=0)
        p.cx('neon_ciano', '#6fe8ff', -.035, .79, .3135, .05, .008, .001, r=0, varia=0)
        p.solido('maquina_lavar', 0, 0, 0, .68, .88, .65)
    # gabinete do tanque, sobre pés: o vão de baixo é esconderijo
    for x in (8.95, 9.85):
        for z in (4.0, 4.38):
            disco(p, 'metal', INOX, x, 0, z, .018, .21, 10)
    for x0, x1, h in ((8.90, 9.10, .85), (9.10, 9.70, .64), (9.70, 9.90, .85)):
        p.cx('laca', BRANCO, (x0 + x1) / 2, .20, 4.20, x1 - x0, h - .20, .44, r=.004, varia=0)
        p.solido('tanque_da_lavanderia', (x0 + x1) / 2, .20, 4.20, x1 - x0, h - .20, .44)
    with p.em(9.40, 0, 3.97, 2):
        frente_armario(p, -.50, .50, .21, .84, .004, BRANCO, 2)
    bancada_com_cuba(p, 'tanque_da_lavanderia', 8.88, 9.92, 3.94, 4.43, .88, 9.40, 4.18, .52, .34, .66, 'laca', '#f6f5ef')
    p.add('metal', INOX, tubo([(9.40, .88, 4.39), (9.40, 1.08, 4.39), (9.40, 1.10, 4.28), (9.40, 1.04, 4.25)], .011, 10, 5))
    # prateleira alta com produtos e toalhas, varal de teto
    p.add('madeira', CARVALHO, tampo(1.05, .035, .24, .006, .004), 9.40, 1.50, 4.30)
    for x in (8.95, 9.85):
        p.add('metal', PRETO, tubo([(x, 1.50, 4.20), (x, 1.50, 4.425), (x, 1.38, 4.425)], .006, 6, 1))
    for i, (x, c, h) in enumerate(((9.02, '#4d7fb0', .24), (9.16, '#e8a13f', .20), (9.30, '#7fb46a', .22))):
        p.add('laca', c, torno([(0, 0), (.05, 0), (.052, h * .7), (.022, h * .86), (.022, h), (0, h)], 18, ang=45), x, 1.535, 4.30)
        disco(p, 'laca', BRANCO, x, 1.535 + h, 4.30, .024, .025, 14)
    for i, c in enumerate(('#e9dcc2', '#8fb0a6', '#e88fa0')):
        p.cx('tecido', c, 9.68, 1.535 + i * .055, 4.30, .30, .055, .20, r=.022, s=2)
    for z in (3.45, 3.75, 4.05):
        barra(p, INOX, (6.6, 2.30, z), (8.2, 2.30, z), .008)
    for x in (6.6, 8.2):
        barra(p, INOX, (x, 2.30, 3.35), (x, 2.30, 4.15), .010)
        for z in (3.45, 4.05):
            barra(p, PRETO, (x, 2.30, z), (x, TETO, z), .003)
    for x, c, w in ((7.0, '#c9707c', .34), (7.55, '#e9e5dc', .42)):
        leve.add('cortina', c, pano([(0, 1.86), (.012, 2.31), (.035, 2.31), (.045, 1.98)], w, 9, .006, 5, seed=int(x * 7)), x, 0, 3.75, ry=PI / 2)
    # cesto de roupa, balde e esfregão, capacho da caixa de areia
    p.add('tecido', '#c99d63', torno([(0, 0), (.15, 0), (.185, .34), (.19, .36), (.172, .36), (.165, .33), (.14, .02), (0, .02)], 24, ang=45), 6.50, 0, 4.18, varia=.04)
    for x, z, y, c in ((6.46, 4.16, .29, '#5d8487'), (6.55, 4.21, .31, '#e8dcc6')):
        p.add('tecido', c, almofada(.22, .09, .20, 9, .05, .02), x, y, z, ry=x * 3)
    p.solido('cesto_de_roupa', 6.50, 0, 4.18, .34, .36, .34)
    p.add('laca', '#4d7fb0', torno([(0, 0), (.10, 0), (.13, .24), (.122, .245), (.095, .012), (0, .012)], 22, ang=45), 9.80, 0, 3.28)
    barra(p, INOX, (9.82, .05, 3.28), (9.945, 1.35, 3.20), .011)
    p.solido('balde', 9.80, 0, 3.28, .24, .25, .24)
    p.add('tecido', '#8f9aa0', tampo(.74, .006, .56, .08, .002), 7.90, .001, 4.08)
    spot(p, 6.9, 3.7)
    spot(p, 8.9, 3.6)
    return p


def corredor(leve, luzes):
    p = Peca('corredor_estreito')
    tapete(p, .7, 4.74, 6.9, 5.36, '#8d8a86', '#e2ded6')
    for x, i in ((1.0, 0), (1.75, 5), (5.9, 6), (6.65, 4)):
        quadro(p, x, 1.45, 4.58, 0, .40, .50, i, PRETO, .05)
    for x, i in ((.9, 7), (5.6, 1), (6.4, 2)):
        quadro(p, x, 1.45, 5.52, 2, .40, .50, i, PRETO, .05)
    for z in (4.585, 5.515):  # fita de LED no teto
        p.cx('led', '#ffe4bd', 5.0, TETO - .006, z, 9.9, .006, .022, r=0, varia=0)
    # painel ripado na frente da porta do quarto: o vão de 27 cm atrás dele só a Zilu atravessa
    p.cx('madeira', NOGUEIRA, 9.075, 0, 5.245, 1.05, 1.0, .03, r=.006)
    with p.em(0, 0, 0):
        ripado(p, 8.56, 9.59, 5.23, .0, .97, -1, '#b88a5c', .064)
    p.cx('madeira', CARVALHO, 9.075, 1.0, 5.245, 1.08, .025, .06, r=.008)
    p.solido('painel_do_robo', 9.075, 0, 5.245, 1.05, 1.0, .03)
    # o botão da base, no fundo do vão
    p.cx('laca', '#e9e7e2', 8.66, .08, 5.522, .10, .12, .016, r=.006, s=2, varia=0)
    p.add('neon', '#ff5a5a', cil(.026, .022, .016, 20), 8.66, .14, 5.514, rx=-PI / 2, varia=0)
    for x in (1.2, 3.4, 6.2, 8.4):
        spot(p, x, 5.05)
    return p


def poltrona(p, x, z, giro, cor):
    with p.em(x, 0, z, ry=giro):
        for i in (-1, 1):
            for j in (-1, 1):
                p.add('madeira', NOGUEIRA, cil(.014, .024, .16, 10), i * .26, 0, j * .24, rx=j * .12, rz=-i * .12)
        p.cx('tecido', cor, 0, .14, 0, .66, .13, .60, r=.04, s=3, varia=0)
        p.cx('tecido', cor, 0, .27, .04, .46, .13, .50, r=.05, s=3, div=3, fofo=(.003, .012, .003), varia=0)
        p.add('tecido', cor, almofada(.62, .16, .46, 13, .06, .006), 0, .44, -.24, rx=PI / 2 - .18, varia=0)
        for s in (-1, 1):
            p.cx('tecido', cor, s * .30, .25, .0, .11, .27, .58, r=.05, s=3, varia=0)


def escritorio(leve, luzes):
    p = Peca('escritorio')
    # mesa: tampo de carvalho, gaveteiro numa ponta (com vão por baixo) e cavalete de aço na outra
    p.add('madeira', CARVALHO, tampo(.65, .04, 1.45, .02, .006, 4), .345, .71, 7.475)
    p.solido('mesa_escritorio', .345, .71, 7.475, .65, .04, 1.45)
    with p.em(.34, 0, 6.98, 1):
        p.cx('laca', BRANCO, 0, .15, 0, .40, .56, .54, r=.006, varia=0)
        for y in (.165, .345, .525):
            p.cx('laca', BRANCO, 0, y, .276, .385, .17, .016, r=.003, varia=.02)
            p.cx('metal', PRETO, 0, y + .12, .290, .12, .009, .012, r=.002)
        for x in (-.17, .17):
            for z in (-.23, .23):
                disco(p, 'metal', PRETO, x, 0, z, .012, .15, 8)
        p.solido('mesa_escritorio', 0, .15, 0, .40, .56, .54)
    for x in (.07, .62):
        barra(p, PRETO, (x, 0, 8.15), (x, .71, 8.15), .016)
        p.solido('pe_da_mesa', x, 0, 8.15, .04, .71, .04)
    barra(p, PRETO, (.07, .05, 8.15), (.62, .05, 8.15), .012)
    # monitor, teclado e mouse
    p.cx('laca', '#1a1b1f', .15, .75, 7.55, .14, .012, .20, r=.004)
    p.add('metal', '#1a1b1f', tubo([(.12, .762, 7.55), (.10, .90, 7.55)], .014, 8, 1))
    p.cx('laca', '#15161a', .105, .86, 7.55, .025, .34, .58, r=.006, s=2, varia=0)
    p.add('tela', '#1d3a52', quad((.1185, .875, 7.825), (0, 0, -.55), (0, .31, 0)), varia=0)
    p.cx('fosco', '#d9dbde', .44, .75, 7.55, .14, .016, .38, r=.006, s=2, varia=0)
    for i in range(11):
        for j in range(4):
            p.cx('fosco', '#3a3c41', .40 + j * .027, .766, 7.40 + i * .030, .021, .004, .024, r=.001, varia=0)
    p.add('fosco', '#3a3c41', esfera(.028, 14, 8, .55), .46, .765, 7.82, s=(1.3, 1, .9))
    # cadeira de rodinhas, de frente para a mesa
    with p.em(1.12, 0, 7.45, 3):
        for i in range(5):
            a = i * TAU / 5
            barra(p, PRETO, (0, .07, 0), (.24 * math.cos(a), .055, .24 * math.sin(a)), .016)
            p.add('fosco', '#17181b', esfera(.028, 10, 7), .24 * math.cos(a), .028, .24 * math.sin(a))
        disco(p, 'metal', INOX, 0, .07, 0, .028, .34, 14)
        p.cx('tecido', PETROLEO, 0, .41, 0, .46, .08, .44, r=.035, s=3, varia=0)
        p.add('tecido', PETROLEO, almofada(.42, .07, .46, 13, .08, .004), 0, .73, -.24, rx=PI / 2 - .10, varia=0)
        barra(p, PRETO, (0, .44, -.20), (0, .72, -.27), .018)
        p.solido('cadeira_do_escritorio', 0, 0, 0, .44, .49, .44)
        p.solido('cadeira_do_escritorio', 0, .49, -.25, .42, .47, .07)
    # estante de livros: apoio alto, alcançado pela mesa
    with p.em(.19, 0, 8.60, 1):
        for s in (-1, 1):
            p.cx('madeira', NOGUEIRA, s * .337, 0, 0, .026, 1.765, .34, r=.004, fio=1)
        p.cx('madeira', NOGUEIRA, 0, 0, -.162, .65, 1.765, .016, r=0, fio=1)
        for k, y in enumerate((.04, .38, .73, 1.08, 1.43)):
            p.cx('madeira', NOGUEIRA, 0, y, 0, .65, .024, .325, r=.003)
            if k < 4:
                lombadas(p, -.31, y + .024, .06, 22, .44 if k % 2 else .60)
            if k % 2:
                vasinho(p, .23, y + .024, .02, ('#e9dcc2', '#3f6b73')[k // 2], .14, .05)
        p.cx('madeira', CARVALHO, 0, 1.765, 0, .70, .035, .34, r=.006, s=2)
        p.solido('estante_livros', 0, 0, 0, .70, 1.80, .34)
    # aparador sobre pés altos e poltrona: esconderijos das Entocadas
    with p.em(4.22, 0, 6.90, 3):
        for x in (-.64, .64):
            for z in (-.14, .14):
                disco(p, 'madeira', NOGUEIRA, x, 0, z, .018, .17, 10)
        p.cx('madeira', CARVALHO, 0, .16, 0, 1.40, .39, .38, r=.01, s=2)
        for i in range(3):
            x = -.466 + i * .466
            p.cx('madeira', CARVALHO, x, .175, .192, .455, .36, .014, r=.003)
            p.cx('metal', PRETO, x + .17, .40, .204, .01, .09, .012, r=.002)
        p.solido('aparador_do_escritorio', 0, .16, 0, 1.40, .39, .40)
    planta(p, leve, 4.22, .55, 6.45, .30, '#5f8c4b', 14, ('laca', '#e9e5dc'), .085)
    vasinho(p, 4.22, .55, 7.30, '#d8775a', .24, .07)
    poltrona(p, 3.90, 8.48, -2.45, MOSTARDA)
    p.solido('poltrona', 3.90, .14, 8.48, .58, .26, .58)
    p.solido('encosto_da_poltrona', 4.08, .40, 8.69, .28, .36, .28)
    tapete(p, 1.05, 6.55, 3.75, 8.45, '#4a6070', '#d9d0c0')
    planta(p, leve, .36, 0, 6.10, .66, '#4f8a52', 12, ('fosco', '#b4603f'), .15, nome='planta_do_escritorio')
    quadro(p, 4.415, 1.40, 6.90, 3, .80, .56, 0, PRETO, .06)
    p.cx('fosco', '#b98a5c', .012, 1.20, 7.55, .016, .55, .90, r=.004)                        # quadro de cortiça
    for z, y, c in ((7.25, 1.52, '#f6f2e6'), (7.50, 1.38, '#f2d46a'), (7.80, 1.55, '#e88fa0'), (7.72, 1.28, '#cfe3f0')):
        p.add('fosco', c, quad((.022, y, z + .07), (0, 0, -.14), (0, .12, 0)), varia=0)
    spot(p, 1.4, 7.3)
    spot(p, 3.2, 7.3)
    return p


def quarto(leve, luzes):
    p = Peca('quarto_moderno')
    # guarda-roupa até o teto, com uma porta de espelho
    p.cx('laca', BRANCO, 5.75, 0, 5.955, 2.30, TETO - .01, .555, r=.004, varia=0)
    w = 2.30 / 4
    for i in range(4):
        x = 4.60 + w * (i + .5)
        p.cx('madeira' if i in (0, 3) else 'laca', CARVALHO if i in (0, 3) else BRANCO, x, .06, 6.242, w - .006, TETO - .09, .018, r=.003, fio=1, varia=.02)
        p.cx('metal', PRETO, x + (w / 2 - .05) * (1 if i % 2 == 0 else -1), .85, 6.260, .012, .55, .014, r=.003)
    p.add('espelho', '#dfe6e8', quad((5.20, .14, 6.253), (.50, 0, 0), (0, 2.25, 0)), varia=0)
    p.solido('guarda_roupa', 5.75, 0, 5.97, 2.30, TETO, .60)
    # cama box com cabeceira estofada, encostada na parede de concreto
    p.cx('madeira', NOGUEIRA, 8.94, .08, 7.40, 1.98, .20, 1.50, r=.012, s=2)
    for x in (8.05, 9.83):
        for z in (6.75, 8.05):
            disco(p, 'fosco', '#2a2b2e', x, 0, z, .028, .09, 10)
    p.cx('tecido', '#f1eee8', 8.94, .28, 7.40, 1.95, .27, 1.47, r=.05, s=3, varia=0)
    with p.em(8.94, 0, 7.40, 3):
        p.add('colcha', '#d9c3c6', coberta(1.47, 1.95, .572, .17, True, 26, 26, .016, 9, .36), varia=0)
        p.add('tecido', PETROLEO, pano([(-.77, .36), (-.755, .565), (-.70, .604), (0, .609), (.70, .604), (.755, .565), (.77, .36)], .36, 9, .004, 5, seed=3), 0, 0, .52)
    for z in (7.04, 7.76):
        p.add('tecido', '#f6f4ef', almofada(.34, .15, .60, 13, .07, .006), 9.70, .545, z, rz=.28, varia=0)
    p.add('tecido', MOSTARDA, almofada(.14, .28, .34, 11, .08, .005), 9.56, .57, 7.40, rz=.25, varia=0)
    p.solido('cama_box', 8.94, .08, 7.40, 1.98, .52, 1.50)
    p.cx('tecido', '#59666d', 9.962, .10, 7.40, .07, .75, 1.66, r=.03, s=3, div=4, fofo=(.012, 0, 0), varia=0)
    p.solido('cabeceira', 9.962, 0, 7.40, .07, .85, 1.66)
    for z, nome in ((6.42, 'criado_mudo_1'), (8.40, 'criado_mudo_2')):
        p.cx('madeira', CARVALHO, 9.79, .14, z, .38, .31, .32, r=.01, s=2)
        for dz in (-.11, .11):
            disco(p, 'metal', PRETO, 9.79, 0, z + dz, .012, .15, 8)
        p.cx('metal', PRETO, 9.596, .37, z, .01, .01, .10, r=.002)
        disco(p, 'metal', PRETO, 9.82, .45, z, .05, .012, 18)
        p.add('luz', '#ffd9a6', torno([(0, .012), (.045, .03), (.062, .085), (.045, .14), (0, .158)], 20, ang=60), 9.82, .45, z, varia=0)
        p.solido(nome, 9.79, .14, z, .38, .31, .32)
    # prateleira neon, só da Zilu
    p.add('laca', BRANCO, tampo(.29, .05, 1.30, .012, .006, 4), 9.845, 2.0, 7.40, varia=0)
    neon(p, [(9.705, 1.992, 6.79), (9.705, 1.992, 8.01)])
    neon(p, [(9.975, 1.96, 6.77), (9.975, 1.96, 8.03)])
    p.solido('prateleira_neon', 9.845, 2.0, 7.40, .29, .05, 1.30)
    with p.em(9.985, 1.38, 7.40, 3):
        gato_neon(p, 0, 0, 0, .55)
    # banco sob a janela, tapete, teto
    p.cx('madeira', CARVALHO, 7.80, .34, 8.80, 1.20, .05, .34, r=.01, s=2)
    for x in (7.26, 8.34):
        barra(p, PRETO, (x, 0, 8.68), (x, .34, 8.68), .014)
        barra(p, PRETO, (x, 0, 8.92), (x, .34, 8.92), .014)
    p.cx('tecido', LINHO, 7.80, .39, 8.80, 1.14, .05, .30, r=.022, s=3)
    p.solido('banco_da_janela', 7.80, .34, 8.80, 1.20, .10, .34)
    tapete(p, 6.75, 6.55, 9.0, 8.45, '#e6ded0', '#b56f7a')
    planta(p, leve, 9.70, 0, 8.76, .60, '#5f8c4b', 14, ('laca', '#e9e5dc'), .13, 'espada', nome='planta_do_quarto')
    for x, z in ((7.2, 6.6), (7.2, 8.2), (9.0, 6.6), (9.0, 8.5)):
        spot(p, x, z)
    return p


def banheiro(leve, luzes):
    p = Peca('banheiro')
    # gabinete suspenso com cuba funda e espelho
    p.cx('madeira', NOGUEIRA, 5.07, .45, 7.34, .88, .255, .42, r=.008, s=2)
    for s in (-1, 1):
        p.cx('madeira', NOGUEIRA, 5.07 + s * .43, .70, 7.34, .02, .13, .42, r=.003)
    p.cx('madeira', NOGUEIRA, 5.07, .70, 7.545, .88, .13, .016, r=.003)
    p.cx('metal', PRETO, 5.07, .66, 7.556, .26, .009, .012, r=.002)
    bancada_com_cuba(p, 'gabinete_do_banheiro', 4.62, 5.52, 7.12, 7.57, .86, 5.07, 7.36, .46, .30, .72, 'laca', '#f8f7f3')
    p.solido('gabinete_do_banheiro', 5.07, .45, 7.34, .88, .26, .42)
    p.add('metal', PRETO, tubo([(5.07, .86, 7.17), (5.07, 1.02, 7.17), (5.07, 1.04, 7.26), (5.07, .99, 7.28)], .010, 10, 5))
    p.cx('metal', PRETO, 5.07, 1.10, 7.128, .76, .78, .016, r=.006, varia=0)
    p.add('espelho', '#e3eaec', quad((4.71, 1.12, 7.1375), (.72, 0, 0), (0, .74, 0)), varia=0)
    p.cx('led', '#ffe4bd', 5.07, 1.895, 7.14, .70, .016, .02, r=0, varia=0)
    vasinho(p, 4.72, .86, 7.24, '#8fb0a6', .12, .04)
    disco(p, 'laca', '#e88fa0', 5.43, .86, 7.24, .028, .13, 16)
    # vaso sanitário de louça, de frente para +X
    with p.em(4.60, 0, 8.55, 1):
        p.add('laca', '#f8f7f3', torno([(0, 0), (.12, 0), (.13, .02), (.105, .12), (.15, .28), (.185, .38), (.18, .40), (.15, .40), (.12, .32), (0, .28)], 30, ang=50), 0, 0, .28, s=(1, 1, 1.2), varia=0)
        p.add('laca', '#f8f7f3', torno([(.13, 0), (.19, .004), (.19, .022), (.135, .024)], 30), 0, .40, .28, s=(1, 1, 1.2), varia=0)
        p.cx('laca', '#f8f7f3', 0, .30, .07, .36, .44, .15, r=.03, s=3, varia=0)
        disco(p, 'metal', INOX, 0, .74, .07, .03, .01, 20)
        p.solido('vaso_sanitario', 0, 0, .27, .38, .42, .54)
    # box de vidro temperado com chuveiro de teto
    leve.add('vidro_temperado', '#ffffff', quad((5.45, .04, 8.98), (0, 0, -.76), (0, 1.90, 0)), varia=0)
    for y in (.02, 1.95):
        barra(p, ALUMINIO, (5.45, y, 8.20), (5.45, y, 9.0), .012)
    barra(p, ALUMINIO, (5.45, 0, 8.21), (5.45, 1.96, 8.21), .012)
    p.solido('box_do_banheiro', 5.45, 0, 8.60, .03, 1.96, .80)
    p.add('metal', INOX, tubo([(6.24, 2.10, 8.62), (5.92, 2.14, 8.62), (5.86, 2.10, 8.62)], .012, 8, 3))
    disco(p, 'metal', INOX, 5.86, 2.075, 8.62, .11, .02)
    disco(p, 'metal', GRAFITE, 5.86, .001, 8.62, .06, .005, 24)
    for z, c in ((8.40, '#3f6b73'), (8.52, '#e9dcc2')):
        disco(p, 'laca', c, 6.19, .0, z, .033, .20, 16)
    # toalha num porta-toalhas e tapete
    barra(p, PRETO, (6.215, 1.25, 7.20), (6.215, 1.25, 7.66), .010)
    leve.add('cortina', '#e88fa0', pano([(6.20, .82), (6.195, 1.255), (6.215, 1.275), (6.235, 1.255), (6.238, .98)], .34, 9, .004, 5, seed=8), 0, 0, 7.43)
    p.add('trico', '#8fb0a6', tampo(.55, .012, .40, .08, .004), 5.10, .002, 7.85)
    spot(p, 5.2, 7.9)
    spot(p, 5.85, 8.6)
    return p
