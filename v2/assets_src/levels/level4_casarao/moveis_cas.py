"""Fase 4: os móveis de cada cômodo. Um objeto por cômodo, para o Godot cortar o que está fora de vista.

Medidas nos eixos do jogo. Os colisores dos apoios usam o id de levels.json e o tampo fica na altura de lá.
`leve` recebe vidro e folhagem, `brilho` os bulbos acesos de cada interruptor e `luzes` a lista de lâmpadas e chamas.
"""
from arq_cas import (BARROTE, CARCOMIDA, CINZENTA, DUTO, FERRUGEM, GAIOLA, IMBUIA, JACARANDA, POCO, PY, ROOF, SY, TETO, VAO_ALAVANCA, ZINABRE)
from arquitetura import FERRO, LATAO, almofadado, quad
from kit import *  # noqa: F403
from lencol import lencol
from moveis import botao, cadeira, comoda, puxador
from pecas_cas import (AMBAR, CHUMBO, ESTANHO, LINHO, VERDE_GARRAFA, barril, bau, berco_de_barril, caixa_papelao, caixote_velho, corda, garrafa,
                       garrafa_deitada, interruptor, lampada, lampiao, livros, mala, retrato, ripa, roldana, teia, vela)

DOURADO = '#a8834a'


class Antigo:
    """Usa um móvel pronto das Fases 1 e 2 com madeira velha e cores apagadas."""

    def __init__(self, p, troca=None):
        self.p, self.troca = p, {'madeira': 'madeira_velha', 'laca': 'laca', **(troca or {})}

    def em(self, *a, **k): return self.p.em(*a, **k)
    def solido(self, *a): return self.p.solido(*a)
    def add(self, mat, *a, **k): return self.p.add(self.troca.get(mat, mat), *a, **k)

    def cx(self, mat, *a, **k): return self.p.cx(self.troca.get(mat, mat), *a, **k)


def pe_torneado(p, x, y, z, h, r=.030, cor=JACARANDA):
    p.add('madeira_velha', cor, torno([(0, 0), (r * .60, 0), (r * .85, h * .05), (r * .50, h * .10), (r * .95, h * .22), (r * .62, h * .50), (r * 1.0, h * .74), (r * .6, h * .80), (r * 1.05, h * .84), (r * 1.05, h), (0, h)], 12, ang=50), x, y, z)


def coberto(p, nome, x, z, giro, formas, w, d, y=0.0, seed=0, nx=46, nz=40, solidos=None, cor=LINHO):
    """Móvel coberto com lençol. solidos: caixas (x, y, z, w, h, d) locais; por padrão, os próprios apoios. Só gira em quartos de volta."""
    with p.em(x, y, z, giro):
        p.add('tecido', cor, lencol(formas, w, d, seed=seed, nx=nx, nz=nz, giro=.04 + .03 * seed % .1), varia=.03)
        for f in solidos or [q for q in formas if q[0] != 'e']:
            a, b, c, ww, h, dd = f
            p.solido(nome, a, b, c, ww + .03, h + .015, dd + .03)


# ---------- hall da escadaria ----------

def hall(leve, luzes, brilhos):
    p, bri = Peca('hall_escadaria'), brilhos('interruptor_hall')
    # aparador de tampo de mármore, encostado na parede da biblioteca
    with p.em(6.715, 0, 1.66, 3):
        w, d = 1.36, .40
        for i in (-1, 1):
            for j in (-1, 1):  # pés em cabriolé
                xx, zz = i * (w / 2 - .07), j * (d / 2 - .06)
                p.add('madeira_velha', JACARANDA, tubo([(xx + i * .015, .0, zz + j * .015), (xx - i * .012, .10, zz - j * .010), (xx - i * .006, .34, zz), (xx + i * .010, .56, zz + j * .006), (xx, .66, zz)], [.017, .015, .019, .032, .036], 8, 4))
        p.cx('madeira_velha', JACARANDA, 0, .64, 0, w - .06, .215, d - .05, r=.008, fio=0)
        t = np.linspace(-1, 1, 25)
        saia = np.stack([np.stack([t * (w / 2 - .09), .64 - .055 * np.abs(np.cos(t * PI * 1.5)) * (1 - .3 * np.abs(t)), 0 * t + d / 2 - .035], -1), np.stack([t * (w / 2 - .09), 0 * t + .66, 0 * t + d / 2 - .035], -1)])
        p.add('madeira_velha', JACARANDA, malha(saia, saia[..., :2], ang=80))
        for xx in (-.40, 0, .40):
            almofadado(p, 'madeira_velha', JACARANDA, xx, .672, d / 2 - .026, .36, .150)
            botao(p, xx, .747, d / 2 - .010, LATAO, .012)
        p.add('granito', '#e9e4da', tampo(w, .042, d + .02, .016, .012, 4, 3), 0, .858, 0, varia=0)
        p.solido('aparador_hall', 0, .60, 0, w, .30, d + .02)
        for i in (-1, 1):
            p.solido('aparador_hall', i * (w / 2 - .07), 0, 0, .10, .60, d)
    lampiao(p, 6.70, .90, 2.16, luzes, 'lampiao_do_aparador', 'hall_escadaria', forca=1.1)
    # espelho oval manchado
    with p.em(6.93, 1.62, 1.66, 3):
        t = np.linspace(0, TAU, 33)[:-1]
        p.add('espelho_velho', '#8d9a9c', cil(1, 1, .002, 32, 0), 0, 0, .012, rx=PI / 2, s=(.30, 1, .42), varia=0)
        p.add('metal', DOURADO, tubo(np.stack([.32 * np.cos(t), .44 * np.sin(t), 0 * t + .016], -1)[np.r_[0:32, 0]], .026, 7, 1, ponta=False))
        for k in range(16):
            a = k * TAU / 16
            p.add('metal', DOURADO, esfera(.018, 7, 5), .345 * math.cos(a), .465 * math.sin(a), .020)
        for s in (-1, 1):
            p.add('metal', DOURADO, tubo([(0, .50, .02), (s * .07, .55, .024), (s * .13, .51, .022), (s * .10, .47, .020)], [.018, .015, .010, .006], 6, 4))
    # relógio de pêndulo, com o alto em 1,95
    with p.em(6.735, 0, .52, 3):
        w, d = .44, .34
        J = JACARANDA
        p.cx('madeira_velha', J, 0, 0, 0, w + .03, .12, d + .02, r=.010)
        p.cx('madeira_velha', J, 0, .12, 0, w, .36, d, r=.008, fio=1)
        almofadado(p, 'madeira_velha', J, 0, .16, d / 2, w - .10, .28)
        p.cx('madeira_velha', J, 0, .48, 0, w + .02, .035, d + .015, r=.010, s=2)
        for s in (-1, 1):
            p.cx('madeira_velha', J, s * (w / 2 - .055), .515, 0, .07, .87, d - .04, r=.006, fio=1)
        p.cx('madeira_velha', '#33211a', 0, .515, -.06, w - .08, .87, d - .18, r=0, fio=1)
        p.add('metal', LATAO, tubo([(0, 1.36, .07), (0, .72, .07)], .005, 6, 1))
        p.add('metal', LATAO, cil(.072, .072, .010, 24), .004, .68, .066, rx=PI / 2)
        for s in (-1, 1):
            p.add('metal', LATAO, cil(.020, .020, .16, 12), s * .075, .92 + s * .06, .06)
            p.add('metal', LATAO, tubo([(s * .075, 1.08, .06), (s * .075, 1.36, .06)], .002, 4, 1))
        leve.M, leve.T = p.M, p.T
        leve.add('vidro_velho', '#ffffff', quad((-.13, .53, .132), (.26, 0, 0), (0, .83, 0)), varia=0)
        leve.M, leve.T = np.eye(3), np.zeros(3)
        p.cx('madeira_velha', J, 0, 1.385, 0, w + .02, .035, d + .015, r=.010, s=2)
        p.cx('madeira_velha', J, 0, 1.42, 0, w, .42, d, r=.008, fio=1)
        p.add('fosco', '#eadfc4', cil(.155, .155, .006, 32, 0), 0, 1.63, d / 2, rx=PI / 2, varia=0)
        p.add('metal', LATAO, toro(.160, .010, 32, 7), 0, 1.63, d / 2 + .005, rx=PI / 2)
        for k in range(12):
            a = k * TAU / 12
            p.cx('fosco', '#2a221c', .130 * math.sin(a), 1.63 + .130 * math.cos(a) - .012, d / 2 + .007, .007, .024, .001, r=0, varia=0)
        for a, c, e in ((-.62, .085, .010), (.18, .118, .007)):  # onze e cinco
            p.add('fosco', '#1c1714', tubo([(0, 1.63, d / 2 + .009), (c * math.sin(a), 1.63 + c * math.cos(a), d / 2 + .009)], [e * .6, e * .25], 5, 1))
        p.add('metal', LATAO, esfera(.012, 8, 5), 0, 1.63, d / 2 + .010)
        p.cx('madeira_velha', J, 0, 1.835, 0, w + .05, .050, d + .035, r=.014, s=3)
        p.cx('madeira_velha', J, 0, 1.885, 0, w + .02, .065, d + .010, r=.008, s=2, varia=0)
        p.solido('relogio_pendulo', 0, 0, 0, w + .04, 1.95, d + .03)
    interruptor(p, 6.93, 2.24, .52, 3)
    # canapé coberto por lençol, contra a parede oeste
    coberto(p, 'canape_coberto', .52, 1.28, 1, [(0, .0, .06, 1.46, .43, .60), (0, 0, -.30, 1.50, .90, .14), (-.74, 0, .02, .14, .62, .62), (.74, 0, .02, .14, .62, .62)], 2.9, 2.25, seed=1, nx=56, nz=42)
    # cabideiro com chapéu, casaco e guarda-chuva
    with p.em(.42, 0, 4.42):
        for i in range(3):
            a = i * TAU / 3 + .4
            p.add('madeira_velha', JACARANDA, tubo([(0, .16, 0), (.12 * math.cos(a), .10, .12 * math.sin(a)), (.24 * math.cos(a), .012, .24 * math.sin(a))], [.020, .017, .013], 7, 4))
        p.add('madeira_velha', JACARANDA, torno([(0, .12), (.026, .12), (.030, .20), (.018, .26), (.022, .80), (.016, 1.20), (.026, 1.26), (.018, 1.34), (.018, 1.74), (.032, 1.79), (.020, 1.84), (0, 1.87)], 10, ang=50))
        for i in range(6):
            a = i * TAU / 6
            p.add('madeira_velha', JACARANDA, tubo([(0, 1.62, 0), (.10 * math.cos(a), 1.60, .10 * math.sin(a)), (.17 * math.cos(a), 1.70, .17 * math.sin(a))], [.011, .010, .009], 6, 4))
        p.add('tecido', '#4b4038', torno([(.165, .0), (.175, .006), (.105, .022), (.096, .050), (.092, .115), (.060, .135), (0, .122)], 24, liso=2, ang=80), .13, 1.68, .08, rz=-.28, rx=.15)
        t = np.linspace(0, TAU, 23)
        alt = np.linspace(0, 1, 9)
        r = .075 + .085 * alt[:, None] ** .8 + .018 * np.sin(t[None] * 5 + 1) * alt[:, None]
        P = np.stack([r * np.cos(t)[None], 1.56 - .92 * alt[:, None] + .012 * np.sin(t[None] * 3), r * .62 * np.sin(t)[None]], -1)
        P[:, -1] = P[:, 0]
        p.add('tecido', '#5d5344', malha(P, np.stack(np.broadcast_arrays(t[None] * .14, -alt[:, None] * .92), -1), ang=80), -.13, 0, .03)
        p.solido('cabideiro', 0, 0, 0, .34, 1.8, .34)
    # passadeira puída da porta à escada
    with p.em(2.75, 0, 3.0):
        p.add('tecido', '#6f2f2c', tampo(4.7, .007, .92, .02, .003), varia=0)
        for zz, ww, c in ((-.40, .035, '#b08d52'), (.40, .035, '#b08d52'), (-.33, .014, '#2f3d3a'), (.33, .014, '#2f3d3a')):
            p.cx('tecido', c, 0, .0068, zz, 4.62, .0012, ww, r=0, varia=0)
        for i in range(13):
            p.add('tecido', '#b08d52', tampo(.19, .0012, .19, .001, .0002, 1, 1), -2.16 + i * .36, .0068, 0, ry=PI / 4, varia=.06)
            p.add('tecido', '#2f3d3a', tampo(.10, .0012, .10, .001, .0002, 1, 1), -2.16 + i * .36, .0076, 0, ry=PI / 4, varia=.06)
        for s in (-1, 1):
            for i in range(23):
                p.cx('tecido', '#c9b48c', s * 2.375, .001, -.44 + i * .04, .05, .003, .008, r=0, ry=rr(-.2, .2))
    # retratos da família descendo a escada, cada um torto para um lado
    for x, y, w, h, i, t in ((5.05, 1.95, .44, .54, 2, .07), (4.25, 1.72, .36, .44, 4, -.05), (3.50, 1.95, .44, .54, 3, .10), (1.75, 1.78, .52, .40, 0, -.06)):
        retrato(p, x, y, 6, 2, w, h, i, t)
    retrato(p, 2.88, 1.75, 0, 0, .34, .42, 5, -.08)
    retrato(p, 0, 1.75, 5.25, 1, .40, .50, 1, .09)
    # vaso alto com galhos secos, no canto sob os retratos
    with p.em(2.35, 0, 5.62):
        p.add('laca', '#4f6a72', torno([(0, 0), (.085, 0), (.095, .015), (.135, .16), (.125, .30), (.060, .42), (.055, .48), (.078, .52), (.066, .52), (.045, .47), (0, .44)], 22, liso=2, ang=60))
        sorte = np.random.default_rng(3)
        for i in range(7):
            a, ab = i * 2.4, sorte.uniform(.10, .26)
            fim = np.array([math.cos(a) * ab, sorte.uniform(.95, 1.25), math.sin(a) * ab])
            p.add('fosco', '#5a4638', tubo([(0, .44, 0), fim * (.45, .75, .45), fim], [.006, .003], 4, 3, ponta=False), varia=.15)
            for k in range(3):
                q = fim * (.45 + .25 * k, .75 + .12 * k, .45 + .25 * k)
                p.add('fosco', '#5a4638', tubo([q, q + sorte.normal(0, .06, 3) + (0, .06, 0)], .0025, 4, 1, ponta=False), varia=.15)
        p.solido('vaso_de_galhos', 0, 0, 0, .24, .50, .24)
    # a corda que segura a escada do sótão: roldana, furo na parede e a volta até a biblioteca
    roldana(p, 6.80, 3.02, 3.0)
    p.add('metal', FERRO, tubo([(6.80, 3.08, 3.0), (6.80, 3.19, 3.0)], .008, 6, 1))
    p.add('metal', LATAO, torno([(.016, 0), (.040, 0), (.038, .008), (.016, .010)], 14), 6.93, 3.055, 3.0, rz=PI / 2)
    corda(p, [(6.80, 3.063, 3.0), (6.94, 3.055, 3.0)])
    lampada(p, bri, 3.35, TETO - .15, 2.42, 1.82, luzes, 'lampada_hall_1', 'hall_escadaria', 'interruptor_hall')
    lampada(p, bri, 4.30, TETO - .15, 2.42, 4.20, luzes, 'lampada_hall_2', 'hall_escadaria', 'interruptor_hall')
    teia(p, .02, 3.18, .02, (1, 0, 0), (0, -1, 0), .55)
    teia(p, .02, 3.18, 5.98, (1, 0, 0), (0, -.8, -.6), .50)
    return p


# ---------- biblioteca ----------

def estante(p, x0, x1, topo, prof, prateleiras, cheia=True):
    """Estante de jacarandá na parede z = 6, com o alto exatamente em `topo`. prateleiras: alturas das tábuas."""
    J, w, c = JACARANDA, x1 - x0, (x0 + x1) / 2
    with p.em(c, 0, 5.985 - prof / 2, 2):
        for s in (-1, 1):
            p.cx('madeira_velha', J, s * (w / 2 - .018), .09, 0, .036, topo - .15, prof, r=.005, fio=1)
        p.cx('madeira_velha', '#3a261c', 0, .09, -prof / 2 + .010, w - .06, topo - .15, .014, r=0, fio=1)
        p.cx('madeira_velha', J, 0, 0, .006, w + .03, .11, prof + .015, r=.010)
        p.cx('madeira_velha', J, 0, topo - .095, .008, w + .03, .045, prof + .018, r=.012, s=2)
        p.cx('madeira_velha', J, 0, topo - .050, .012, w + .07, .050, prof + .030, r=.012, s=2, varia=0)
        n = max(round(w / .85), 1)
        for k in range(1, n):
            p.cx('madeira_velha', J, -w / 2 + w * k / n, .11, .004, .030, topo - .20, prof - .02, r=.004, fio=1)
        alt = [.11, *prateleiras, topo - .095]
        for i, y in enumerate(alt[:-1]):
            if i:
                p.cx('madeira_velha', J, 0, y - .026, .004, w - .05, .026, prof - .02, r=.004)
            for k in range(n):
                xa = -w / 2 + w * k / n + .030
                livros(p, xa, y, prof / 2 - .125, w / n - .060, alt[i + 1] - y - .03, .17, .90 if cheia else .74)


def biblioteca(leve, luzes, brilhos):
    p, e = Peca('biblioteca'), Peca('biblioteca_estantes')  # os livros à parte: o celular simplifica cada malha pela distância
    # estante em degraus: módulo médio (1,60) e módulo alto (2,50)
    estante(e, 8.05, 9.55, 1.60, .40, (.48, .85, 1.20))
    p.solido('estante_antiga_media', 8.80, 0, 5.77, 1.54, 1.60, .43)
    estante(e, 9.60, 11.62, 2.50, .40, (.48, .86, 1.24, 1.62, 2.02))
    p.solido('estante_antiga_topo', 10.61, 0, 5.77, 2.06, 2.50, .43)
    interruptor(p, 11.20, 2.68, 5.99, 2)
    # móvel de gavetas sobre pés altos, entre as janelas: esconderijo
    with p.em(10.20, 0, .27):
        for i in (-1, 1):
            for j in (-1, 1):
                pe_torneado(p, i * .30, 0, j * .13, .24, .028)
        p.cx('madeira_velha', IMBUIA, 0, .23, 0, .72, .60, .38, r=.007, fio=0)
        for y in (.25, .445, .64):
            for s in (-1, 1):
                almofadado(p, 'madeira_velha', IMBUIA, s * .175, y, .191, .33, .175)
                botao(p, s * .175, y + .088, .205, LATAO, .011)
        p.add('madeira_velha', IMBUIA, tampo(.80, .030, .44, .014, .009, 3), 0, .83, 0)
        p.solido('gaveteiro', 0, .23, 0, .78, .63, .42)
    for k, (ww, g) in enumerate(((.24, .1), (.21, -.12), (.19, .3))):
        with p.em(10.05, .86 + .034 * k, .26, ry=g):
            p.cx('couro', ('#6e2f2a', '#2f4a40', '#7a5a2c')[k], 0, 0, 0, ww, .033, .16, r=.004)
    # mesa de leitura, com couro no tampo
    with p.em(8.80, 0, 4.72):
        w, d = 1.50, .78
        for i in (-1, 1):
            for j in (-1, 1):
                pe_torneado(p, i * (w / 2 - .09), 0, j * (d / 2 - .09), .62, .042)
            p.add('madeira_velha', JACARANDA, tubo([(i * (w / 2 - .09), .16, -d / 2 + .10), (i * (w / 2 - .09), .16, d / 2 - .10)], .018, 7, 1))
        p.add('madeira_velha', JACARANDA, tubo([(-w / 2 + .09, .16, 0), (w / 2 - .09, .16, 0)], .018, 7, 1))
        p.cx('madeira_velha', JACARANDA, 0, .60, 0, w - .10, .14, d - .10, r=.006, fio=0)
        for s in (-1, 1):
            for xx in (-.40, .40):
                with p.em(r=0 if s > 0 else 2):
                    almofadado(p, 'madeira_velha', JACARANDA, xx, .612, d / 2 - .052, .62, .115)
                    botao(p, xx, .67, d / 2 - .038, LATAO, .012)
        p.add('madeira_velha', JACARANDA, tampo(w, .040, d, .020, .012, 4, 3), 0, .739, 0, varia=0)
        p.add('couro', '#4c5f4d', tampo(w - .20, .0016, d - .20, .008, .0006, 3, 1), 0, .7788, 0, varia=0)
        p.solido('mesa_leitura', 0, .60, 0, w, .18, d)
        for i in (-1, 1):
            p.solido('mesa_leitura', i * (w / 2 - .09), 0, 0, .09, .60, d - .10)
    lampiao(p, 9.38, .78, 4.52, luzes, 'lampiao_da_mesa', 'biblioteca', alca=False, forca=1.0)
    with p.em(8.72, .7806, 4.62, ry=.18):  # livro aberto
        for s in (-1, 1):
            t = np.linspace(0, 1, 7)
            perf = [(s * a * .135, .004 + .020 * math.sin(a * PI * .9) ** .7 * (1 - a * .4)) for a in t]
            P = np.stack([np.stack([np.array([q[0] for q in perf]), np.array([q[1] for q in perf]), np.full(7, z)], -1) for z in (-.10, .10)])
            p.add('fosco', '#e6d9b8', malha(P, P[..., [0, 2]], ang=80, vira=s > 0), varia=.03)
            for k in range(7):
                p.cx('fosco', '#6b6152', s * .070, .0245 - .002 * abs(k - 3) * 0, -.075 + k * .024, .092, .0004, .006, r=0, rz=-s * .06, varia=.2)
        p.cx('couro', '#5a2f28', 0, 0, 0, .29, .004, .215, r=.001)
    cadeira(Antigo(p), 'cadeira_da_biblioteca', 8.55, 4.02, 0, 0, JACARANDA, '#6a3f38')
    # lareira de pedra, com brasas
    with p.em(14.0, 0, 2.20, 3):
        for s in (-1, 1):
            for k in range(5):
                w = .30 - .03 * (k % 2)
                p.cx('pedra', '#efe6d6', s * (.80 - w / 2), k * .205, .21, w, .20, .42, r=.022, s=2, varia=.08)
        for k in range(7):  # verga em aduelas
            a = (k - 3) * .19
            p.cx('pedra', '#efe6d6', math.sin(a) * .95, 1.00 + math.cos(a) * .95 - .95 + .0, .21, .185, .24, .42, r=.018, s=2, rz=-a, varia=.08)
        p.cx('tijolo', '#5a4a44', 0, 0, .02, 1.04, 1.05, .03, r=0, varia=0)
        for s in (-1, 1):
            p.cx('tijolo', '#5a4a44', s * .505, 0, .20, .03, 1.02, .36, r=0, varia=0)
        p.cx('tijolo', '#4a3e3a', 0, 1.00, .20, 1.04, .02, .36, r=0, varia=0)
        p.cx('pedra', '#d9d0c0', 0, 0, .33, 1.72, .045, .66, r=.012)
        p.add('madeira_velha', JACARANDA, tampo(1.86, .065, .52, .012, .016, 3, 3), 0, 1.235, .25, varia=0)
        p.add('madeira_velha', JACARANDA, perfilado([(0, 0), (.0, .10), (.055, .10), (.050, .05), (.016, .02), (.012, 0)], 1.70), 0, 1.135, .42)
        for s in (-1, 1):  # cães de ferro e lenha
            p.add('metal', FERRO, tubo([(s * .26, .05, .10), (s * .26, .11, .14), (s * .26, .11, .34), (s * .26, .28, .38)], .013, 6, 3))
            p.add('metal', FERRO, esfera(.026, 9, 6), s * .26, .30, .38)
        for x, y, z, l, ry in ((0, .16, .16, .72, .06), (.03, .16, .27, .66, -.08), (-.04, .245, .21, .60, .22)):
            g = tubo([(-l / 2, 0, 0), (0, .012, .010), (l / 2, 0, 0)], [.044, .050, .040], 8, 3)
            p.add('madeira_velha', '#3b2a22', g, x, y, z, ry=ry)
        sorte = np.random.default_rng(8)
        for _ in range(26):
            a, b = sorte.normal(0, .17), sorte.uniform(.09, .33)
            p.add('brasa' if sorte.random() < .6 else 'fosco', '#ff7a30' if sorte.random() < .8 else '#3a302c', esfera(sorte.uniform(.018, .036), 6, 4, .7), a, .055 + sorte.uniform(0, .03), b, varia=.25)
        for x in (-.12, .02, .14):
            p.add('chama', '#ff9a48', torno([(0, 0), (.026, .02), (.030, .05), (.014, .11), (0, .17)], 8, ang=80), x, .20, .21, rz=x, varia=.1)
        p.solido('lareira', 0, 0, .21, 1.62, 1.30, .46)
        for x, hh in ((-.66, .16), (-.57, .11), (.62, .14)):
            vela(p, x, 1.30, .22, hh, .017)
        p.add('laca', '#5d6f7c', torno([(0, 0), (.055, 0), (.075, .05), (.060, .13), (.030, .17), (.040, .20), (.030, .20), (0, .17)], 18, liso=2, ang=60), .40, 1.30, .22)
        luzes.append(dict(nome='brasas_da_lareira', tipo='chama', comodo='biblioteca', pos=[14.0 - .62, .42, 2.20], forca=1.9))
        luzes.append(dict(nome='velas_da_lareira', tipo='chama', comodo='biblioteca', pos=[14.0 - .42, 1.56, 1.62], forca=.7))
    retrato(p, 14.0, 2.10, 2.20, 3, .78, .78, 2, .045, DOURADO, '#c2a07a')
    # poltrona coberta diante do fogo e o tapete
    coberto(p, 'poltrona_coberta', 12.55, 3.62, 2, [(0, 0, .05, .62, .42, .58), (0, 0, -.28, .70, .98, .14), (-.36, 0, .03, .12, .60, .60), (.36, 0, .03, .12, .60, .60)], 2.25, 2.25, seed=2)
    g = quad((-1.3, 0, .95), (2.6, 0, 0), (0, 0, -1.9))
    uv = np.array([[0, 0], [1, 0], [1, 1], [0, 1]], float)
    p.add('tapete', '#b9a58c', (g[0], g[1], uv[g[1]], g[3]), 10.55, .006, 2.35, varia=0)
    p.cx('tecido', '#6e4a3c', 10.55, 0, 2.35, 2.62, .0052, 1.92, r=0, varia=0)
    # corda do lustre: roldana sobre o hook, volta pela parede e a ponta grossa até o chão
    corda(p, [(7.07, 3.055, 3.0), (7.30, 3.06, 3.05)])
    corda(p, [(7.30, 3.06, 3.05), (10.60, 3.10, 4.05), (11.40, 3.08, 4.42)], .012, k=3)
    roldana(p, 7.30, 3.02, 3.05)
    roldana(p, 11.40, 3.03, 4.42)
    for x, z in ((7.30, 3.05), (11.40, 4.42)):
        p.add('metal', FERRO, tubo([(x, 3.08, z), (x, 3.2, z)], .008, 6, 1))
    corda(p, [(11.45, 3.03, 4.42), (11.45, .55, 4.42)], .013)
    p.add('madeira_velha', IMBUIA, torno([(0, -.10), (.030, -.09), (.052, -.03), (.045, .04), (.018, .08), (0, .085)], 14, liso=2, ang=70), 11.45, .47, 4.42)
    corda(p, [(11.45, .37, 4.42), (11.46, .10, 4.43), (11.50, .018, 4.50), (11.62, .014, 4.52), (11.60, .014, 4.36), (11.42, .014, 4.32), (11.36, .014, 4.46), (11.50, .030, 4.52)], .013, k=4)
    # pilha de livros no chão e globo de rodapé
    for k in range(6):
        with p.em(7.42, .037 * k, 5.55, ry=rr(-.35, .35)):
            p.cx('couro', ('#51283a', '#4a3524', '#2c3a52', '#7a5a2c', '#6e2f2a', '#3a3a34')[k], 0, 0, 0, .25 - k * .012, .036, .18 - k * .006, r=.004)
    p.solido('pilha_de_livros', 7.42, 0, 5.55, .26, .22, .22)
    retrato(p, 7.07, 1.80, 1.60, 1, .46, .56, 3, -.07)
    retrato(p, 10.20, 1.75, 0, 0, .38, .46, 4, .08)
    teia(p, 13.98, 3.02, .02, (-1, 0, 0), (0, -1, 0), .50)
    teia(p, 7.10, 3.02, 5.98, (1, 0, 0), (0, -.8, -.6), .55)
    teia(p, 13.95, 3.02, 5.95, (-.8, 0, -.6), (0, -1, 0), .60)
    return p, e


def lustre():
    """Lustre de ferro e cristal, com a origem no gancho do forro (y = 0). Devolve a peça, o brilho dos bulbos e as caixas."""
    p, bri = Peca('lustre'), Peca('lustre_brilho')
    p.add('metal', '#8a7142', torno([(0, -.05), (.060, -.05), (.075, -.02), (.070, 0), (0, 0)], 16, ang=50))
    for k in range(9):  # corrente
        p.add('metal', '#8a7142', toro(.017, .0045, 9, 4), 0, -.065 - k * .036, 0, rx=PI / 2, ry=k * PI / 2)
    p.add('metal', '#8a7142', torno([(0, -.98), (.016, -.97), (.030, -.94), (.018, -.90), (.050, -.84), (.062, -.80), (.030, -.74), (.022, -.62), (.040, -.56), (.024, -.50), (.034, -.44), (.012, -.39), (0, -.38)], 14, liso=2, ang=60))
    p.add('metal', '#8a7142', toro(.44, .014, 36, 6), 0, -.80, 0)
    n = 8
    for i in range(n):
        a = i * TAU / n
        c, s = math.cos(a), math.sin(a)
        r = lambda q, y: (q * c, y, q * s)
        p.add('metal', '#8a7142', tubo([r(.04, -.80), r(.16, -.90), r(.32, -.88), r(.44, -.80), r(.47, -.74)], [.012, .011, .010, .010, .012], 6, 4))
        p.add('metal', '#8a7142', torno([(0, 0), (.018, 0), (.046, .012), (.044, .018), (.014, .014), (.014, .030), (0, .030)], 12, ang=50), *r(.47, -.745))
        p.add('fosco', '#e8dfc8', cil(.011, .011, .075, 8), *r(.47, -.72))
        bri.add('luz', '#ffd79a', torno([(0, 0), (.013, .010), (.015, .022), (.007, .046), (0, .058)], 9, ang=80), *r(.47, -.645), varia=0)
        p.add('vidro_copo', '#e8e2d0', torno([(0, 0), (.0135, .010), (.0155, .022), (.0075, .046), (0, .060)], 9, ang=80), *r(.47, -.6455), varia=0)
        for q, y in ((.44, -.83), (.24, -.92)):  # pingentes
            p.add('vidro_copo', '#dfe9ee', torno([(0, -.050), (.011, -.026), (.005, -.006), (0, 0)], 6, ang=20), *r(q, y), varia=.1)
        b = a + TAU / n / 2  # fio de contas em catenária
        for k in range(1, 6):
            t = k / 6
            q = .06 + .37 * t
            y = -.52 - .29 * t - .10 * math.sin(t * PI)
            p.add('vidro_copo', '#dfe9ee', esfera(.0095, 6, 4), q * math.cos(b), y, q * math.sin(b), varia=.1)
    return p, bri, [(-.44, -.84, -.44, .44, -.76, .44)]


# ---------- porão ----------

def porao(leve, luzes, brilhos):
    p, q, bri = Peca('porao_moveis'), Peca('porao_leste'), brilhos('chave_geral')
    # caldeira de ferro rebitada, com a boca acesa
    with p.em(.72, PY, .80):
        F = '#5b4a40'
        for i in range(3):
            a = i * TAU / 3 + .5
            p.add('metal', FERRO, tubo([(.26 * math.cos(a), .20, .26 * math.sin(a)), (.33 * math.cos(a), 0, .33 * math.sin(a))], [.034, .024], 7, 1))
        p.add('metal', F, torno([(0, .16), (.30, .16), (.36, .20), (.38, .26), (.38, 1.26), (.345, 1.38), (.22, 1.47), (.105, 1.50), (.105, 1.72)], 28, ang=40))
        for y in (.30, .74, 1.20):
            p.add('metal', '#4a3c34', torno([(.380, y - .028), (.392, y - .024), (.392, y + .024), (.380, y + .028)], 28, ang=30))
            for k in range(14):
                a = k * TAU / 14
                p.add('metal', '#6b584a', esfera(.012, 6, 4), .392 * math.cos(a), y, .392 * math.sin(a))
        with p.em(ry=.55 + PI / 4):  # porta da fornalha virada para o cômodo
            p.cx('metal', '#3d322c', 0, .40, .365, .34, .26, .05, r=.020, s=2)
            p.cx('brasa', '#ff8a3c', 0, .435, .384, .24, .17, .012, r=.004, varia=0)
            for k in range(6):
                p.cx('metal', '#3d322c', -.10 + k * .04, .43, .394, .016, .18, .012, r=.003)
            p.add('metal', LATAO, tubo([(.12, .60, .39), (.16, .60, .44), (.16, .54, .45)], .009, 6, 3))
            p.add('laca', '#e8e0cc', cil(.060, .060, .018, 20), 0, 1.02, .372, rx=PI / 2)  # manômetro
            p.add('metal', LATAO, toro(.061, .008, 20, 6), 0, 1.02, .391, rx=PI / 2)
            p.add('fosco', '#8a2a20', tubo([(0, 1.02, .392), (.026, 1.05, .392)], .003, 4, 1))
        p.solido('caldeira', 0, 0, 0, .74, 1.50, .74)
        luzes.append(dict(nome='boca_da_caldeira', tipo='chama', comodo='porao', pos=[1.30, PY + .52, 1.38], forca=1.9))
    # o cano do teto: da caldeira até dentro da gaiola, com o alto em 2,20 para a Zilu andar
    yc, zc, R = PY + 2.10, .40, .10
    p.add('metal', ZINABRE, tubo([(.72, PY + 1.62, .80), (.72, PY + 1.90, .80), (.74, yc, .62), (1.05, yc, .42)], R - .005, 14, 5))
    p.add('metal', ZINABRE, tubo([(1.02, yc, zc), (4.0, yc, zc), (7.42, yc, zc)], R, 14, 1), varia=.02)
    for x in (1.10, 2.35, 3.95, 5.55, 6.90):
        p.add('metal', FERRUGEM, torno([(.095, -.030), (.138, -.028), (.138, .028), (.095, .030)], 14, ang=30), x, yc, zc, rz=PI / 2, s=(.72, 1, 1))
        for k in range(6):
            a = k * TAU / 6 + .5
            p.add('metal', FERRUGEM, cil(.011, .011, .076, 6), x + .038, yc + .080 * math.sin(a) * .9, zc + .116 * math.cos(a), rz=PI / 2)
    for x in (1.75, 3.45, 4.75, 6.20):  # tirantes por fora, longe das patas
        for s in (-1, 1):
            p.add('metal', FERRUGEM, tubo([(x, yc - .06, zc + s * .108), (x, -.07, zc + s * .155)], .007, 5, 1))
        p.add('metal', FERRUGEM, tubo([(x, yc - .06, zc - .108), (x, yc - .112, zc), (x, yc - .06, zc + .108)], .008, 5, 4))
    p.solido('cano_porao', 4.10, PY + 2.0, zc, 6.0, .20, .22)
    # pilha de caixotes sob o cano: tampo em 0,95
    for k, (x, z, w, h, d, g, y) in enumerate(((2.82, .74, .60, .47, 1.00, .02, 0), (3.44, .72, .58, .47, 1.02, -.02, 0), (2.83, .74, .58, .48, .98, -.03, .47), (3.43, .73, .60, .48, 1.00, .02, .47))):
        caixote_velho(p, x, PY + y, z, w, h, d, g, (CINZENTA, '#8f7d64', '#a08e74', '#8a795f')[k])
    p.solido('caixotes_porao', 3.13, PY, .73, 1.22, .95, 1.04)
    for x, z in ((2.62, .40), (3.62, .36)):  # palha e poeira nas bordas
        p.add('tecido', '#9a875f', esfera(.07, 8, 5, .25), x, PY + .955, z, varia=.1)
    # bancada de ferramentas na parede oeste. O vão de baixo é esconderijo
    with p.em(.36, PY, 4.05, 1):
        for i in (-1, 1):
            for j in (-1, 1):
                p.cx('madeira_velha', IMBUIA, i * .60, 0, j * .22, .09, .79, .09, r=.010, fio=1)
            p.cx('madeira_velha', CARCOMIDA, i * .60, .30, 0, .05, .07, .42, r=.006)
        for k in range(4):
            p.cx('madeira_velha', CARCOMIDA, 0, .79, -.24 + k * .155, 1.46, .055, .150, r=.007, fio=0, varia=.10)
        p.solido('bancada_do_porao', 0, .74, 0, 1.46, .105, .62)
        for i in (-1, 1):
            p.solido('bancada_do_porao', i * .60, 0, 0, .10, .74, .52)
        with p.em(.42, .845, .10):  # torno de bancada
            p.cx('metal', '#4c5a5c', 0, 0, 0, .10, .07, .16, r=.012, s=2)
            p.cx('metal', '#4c5a5c', 0, .07, .05, .14, .07, .035, r=.006)
            p.cx('metal', '#4c5a5c', 0, .07, .13, .14, .07, .035, r=.006)
            p.add('metal', ESTANHO, tubo([(0, .05, .14), (0, .05, .24)], .012, 7, 1))
            p.add('metal', ESTANHO, tubo([(-.07, .05, .235), (.07, .05, .235)], .006, 6, 1))
        for k, c in enumerate((CHUMBO, '#7a5a3a', '#5f6f60')):
            p.add('metal', c, torno([(0, 0), (.040, 0), (.042, .004), (.040, .008), (.040, .095), (.043, .100), (.036, .100), (.036, .090), (0, .088)], 14, ang=40), -.55 + k * .10, .845, -.18)
        p.cx('madeira_velha', CARCOMIDA, 0, 1.02, -.335, 1.40, .62, .022, r=.004, fio=0)  # painel com o que sobrou das ferramentas
        for x in (-.55, -.42, -.29):
            p.cx('metal', ESTANHO, x, 1.14, -.315, .020, .20, .006, r=.002)
            p.add('madeira_velha', '#8c4a34', cil(.016, .012, .10, 8), x, 1.34, -.312)
        p.add('metal', '#6d7274', malha(np.stack([np.stack([np.linspace(-.02, .44, 9), np.full(9, 1.42), np.full(9, -.316)], -1), np.stack([np.linspace(-.02, .44, 9), 1.20 + .02 * np.linspace(0, 6, 9), np.full(9, -.316)], -1)]), np.zeros((2, 9, 2)), ang=80, vira=True))
        p.add('madeira_velha', '#8c5a3a', tubo([(.44, 1.31, -.315), (.52, 1.37, -.313), (.56, 1.30, -.313), (.50, 1.25, -.313), (.44, 1.29, -.315)], .014, 6, 3))
    # estante de conservas e tralha, ao lado da porta da adega
    with q.em(7.74, PY, 4.75, 3):
        for x in (-.80, 0, .80):
            q.cx('madeira_velha', CARCOMIDA, x, 0, .13, .06, 1.75, .045, r=.006, fio=1)
            q.cx('madeira_velha', CARCOMIDA, x, 0, -.13, .06, 1.75, .045, r=.006, fio=1)
        sorte = np.random.default_rng(12)
        for y in (.18, .66, 1.14, 1.62):
            q.cx('madeira_velha', CARCOMIDA, 0, y, 0, 1.72, .035, .34, r=.006, fio=0)
            x = -.76
            while x < .74 and y < 1.5:
                t = sorte.random()
                r = sorte.uniform(.040, .066)
                x += r
                if t < .52:
                    h = sorte.uniform(.13, .20)
                    q.add('laca', ('#6f8a72', '#a37b42', '#8a4b3a', '#9aa58a')[int(sorte.integers(4))], torno([(0, 0), (r * .9, 0), (r, .010), (r, h * .74), (r * .72, h * .88), (r * .72, h)], 11, ang=50), x, y + .035, sorte.uniform(-.05, .04), varia=.15)
                    q.add('metal', ESTANHO, cil(r * .76, r * .76, .016, 11), x, y + .035 + h, sorte.uniform(-.005, .005))
                elif t < .78:
                    q.add('metal', ('#7a4a3a', '#5a6a6c', '#8c7a4a')[int(sorte.integers(3))], torno([(0, 0), (r, 0), (r, .16), (r * .9, .165), (0, .158)], 13, ang=40), x, y + .035, sorte.uniform(-.04, .03), varia=.12)
                else:
                    caixa_papelao(q, x + .06, y + .035, 0, .20, sorte.uniform(.14, .24), .24, sorte.uniform(-.2, .2))
                    x += .13
                x += r + sorte.uniform(.012, .07)
        q.solido('estante_de_conservas', 0, 0, 0, 1.74, 1.77, .36)
    # carvão, sacos, roda de carroça e barrica
    sorte = np.random.default_rng(9)
    for _ in range(44):
        a, r = sorte.uniform(0, TAU), sorte.uniform(0, .36) ** 1.0
        p.add('fosco', '#2b2724', esfera(sorte.uniform(.035, .075), 6, 4, .8), 1.62 + r * math.cos(a), PY + max(.02, .20 - r * .55) * sorte.uniform(.3, 1), .32 + r * .72 * math.sin(a), rx=sorte.uniform(0, 3), varia=.35)
    p.solido('monte_de_carvao', 1.62, PY, .30, .56, .18, .50)
    for x, z, w, h, g in ((6.55, 5.62, .46, .44, .15), (7.02, 5.70, .40, .36, -.25)):
        with q.em(x, PY, z, ry=g):
            q.cx('tecido', '#a8946a', 0, 0, 0, w - .04, h, .36, r=.12, s=3, div=4, fofo=(.03, 0, .03), amassa=.012, varia=.08)
            q.add('tecido', '#6d5a3a', tubo([(-w * .30, h * .99, 0), (0, h * 1.03, .01), (w * .30, h * .99, 0)], .012, 6, 4))
    q.solido('sacos_do_porao', 6.78, PY, 5.66, .86, .38, .36)
    with q.em(5.98, PY + .47, 5.90, rx=.16):  # roda encostada na parede do fundo
        q.add('madeira_velha', CARCOMIDA, toro(.44, .032, 30, 7), rx=PI / 2)
        q.add('metal', FERRUGEM, toro(.468, .010, 30, 5), rx=PI / 2)
        q.add('madeira_velha', IMBUIA, cil(.060, .060, .12, 12), 0, 0, -.06, rx=PI / 2)
        for k in range(10):
            a = k * TAU / 10
            q.add('madeira_velha', CARCOMIDA, tubo([(0, 0, 0), (.43 * math.cos(a), .43 * math.sin(a), 0)], .016, 6, 1))
    q.solido('roda_de_carroca', 5.98, PY, 5.86, .92, .92, .14)
    # gaiola de ferro do quadro de luz: em cima entra a Zilu pelo duto, embaixo a Belinha segura a alavanca
    gaiola(q)
    # lampião no esteio, junto da escada
    p.add('metal', FERRO, tubo([(4.0, PY + 1.72, 4.60), (4.0, PY + 1.80, 4.48), (4.0, PY + 1.76, 4.40), (4.0, PY + 1.70, 4.40)], .009, 6, 4))
    lampiao(p, 4.0, PY + 1.35, 4.40, luzes, 'lampiao_do_esteio', 'porao', forca=1.5)
    # caixas de papelão embaixo da escada e o canto da caixa de areia
    caixa_papelao(p, 3.72, PY, 5.66, .46, .40, .42, .12)
    caixa_papelao(p, 3.70, PY + .40, 5.68, .36, .27, .32, -.2, True)
    p.solido('caixas_sob_a_escada', 3.72, PY, 5.67, .46, .66, .44)
    p.add('tecido', '#7c6a52', tampo(.86, .006, .66, .04, .002), 4.95, PY + .001, 5.45)
    lampada(p, bri, 2.30, BARROTE, PY + 2.12, 2.55, luzes, 'lampada_porao_1', 'porao', 'chave_geral', forca=1.15)
    lampada(p, bri, 5.80, BARROTE, PY + 2.12, 2.55, luzes, 'lampada_porao_2', 'porao', 'chave_geral', forca=1.15)
    teia(p, .02, -.10, 5.98, (1, 0, 0), (0, -.8, -.6), .60)
    teia(p, .02, -.10, .02, (0, 0, 1), (0, -1, 0), .50)
    teia(p, 4.10, BARROTE - .22, 1.45, (0, -1, 0), (0, 0, 1), .38)
    return p, q


def gaiola(p):
    x, zm, zf = GAIOLA
    y0, y1 = PY, BARROTE + .20
    F = '#4b423c'

    def barra(a, b, r=.0085):
        p.add('metal', F, tubo([a, b], r, 5, 1))
    # quadro
    for z in (.02, zm, zf):
        p.cx('metal', F, x, y0, z, .045, y1 - y0, .045, r=.004, fio=1)
    for y in (PY + .02, PY + 1.35, y1 - .05):
        for za, zb in ((.02, zm), (zm, zf)):
            if y < PY + .5 and za == zm:
                continue
            p.cx('metal', F, x, y, (za + zb) / 2, .030, .040, zb - za, r=.003)
    # grade da frente, com o buraco do duto e o vão da alavanca
    for i in range(1, 9):
        z = .02 + (zm - .02) * i / 9
        topo = DUTO[2] - .22 if DUTO[0] - .03 < z < DUTO[1] + .03 else y1
        barra((x, y0, z), (x, topo, z))
        if topo < y1:
            barra((x, DUTO[3], z), (x, y1, z))
    for i in range(1, 10):
        z = zm + (zf - zm) * i / 10
        barra((x, VAO_ALAVANCA[3] if VAO_ALAVANCA[0] - .02 < z < VAO_ALAVANCA[1] + .02 else y0, z), (x, y1, z))
    # chapas em volta do duto e do vão
    a, b, c, d = DUTO
    for q in ((a - .025, c - .02, .05, d - c + .06), (b + .025, c - .02, .05, d - c + .06), ((a + b) / 2, d, b - a + .10, .05)):
        p.cx('metal', LATAO, x - .014, q[1], q[0], .012, q[3], q[2], r=.002)
    a, b, c, d = VAO_ALAVANCA
    for q in ((a - .030, c, .06, d - c + .06), (b + .030, c, .06, d - c + .06), ((a + b) / 2, d, b - a, .06)):
        p.cx('metal', F, x - .012, q[1], q[0], .020, q[3], q[2], r=.003)
    # lateral norte e divisória
    for z in (zm, zf):
        for y in (PY + .02, PY + 1.35, y1 - .05):
            p.cx('metal', F, (x + 7.93) / 2, y, z, 7.93 - x, .040, .030, r=.003)
        for i in range(1, 8):
            xx = x + (7.93 - x) * i / 8
            barra((xx, y0, z), (xx, y1, z))
    p.cx('laca', '#c9a23a', x - .022, PY + 1.52, 1.45, .006, .22, .30, r=.004, varia=0)      # placa de perigo com o raio
    raio = np.array([(.02, .19), (-.055, .10), (-.005, .10), (-.03, .025), (.055, .125), (.005, .125)])
    with p.em(x - .026, PY + 1.52, 1.45, 3):
        p.add('fosco', '#1c1814', geo(np.column_stack([raio, np.zeros(6)]), [[0, 1, 2], [0, 2, 5], [5, 2, 4], [2, 3, 4]], raio[np.array([[0, 1, 2], [0, 2, 5], [5, 2, 4], [2, 3, 4]])]), varia=0)
        p.add('fosco', '#1c1814', geo(np.column_stack([raio, np.zeros(6)]), [[2, 1, 0], [5, 2, 0], [4, 2, 5], [4, 3, 2]], raio[np.array([[2, 1, 0], [5, 2, 0], [4, 2, 5], [4, 3, 2]])]), z=.0008, varia=0)
    # colisores
    w = .05
    ht = y1 - PY + .04
    p.solido('gaiola', x, PY, .135, w, ht, .27)
    p.solido('gaiola', x, PY, .74, w, ht, .42)
    p.solido('gaiola', x, PY, .40, w, 1.98, .26)
    p.solido('gaiola', x, DUTO[3], .40, w, PY + ht - DUTO[3], .26)
    a, b, _, d = VAO_ALAVANCA
    p.solido('gaiola', x, PY, (zm + a) / 2, w, ht, a - zm)
    p.solido('gaiola', x, PY, (b + zf) / 2, w, ht, zf - b)
    p.solido('gaiola', x, d, (a + b) / 2, w, PY + ht - d, b - a)
    for z in (zm, zf):
        p.solido('gaiola', (x + 8) / 2, PY, z, 8 - x, ht, w)
    # quadro de luz: chave de faca, fusíveis, isoladores e o fio solto. A prateleira devolve a Zilu ao cano
    with p.em(7.93, PY, .46, 3):
        p.cx('madeira_velha', JACARANDA, 0, 1.18, .016, .74, .66, .032, r=.006, fio=1)
        p.cx('granito', '#5a5c60', 0, 1.23, .036, .62, .56, .016, r=.004, varia=0)
        for x_ in (-.18, 0, .18):
            for y_ in (1.34, 1.60):
                p.cx('metal', '#b8794a', x_, y_, .050, .038, .055, .026, r=.004)
            p.cx('metal', '#b8794a', x_, 1.38, .072, .020, .25, .010, r=.002, rx=-.32)
        p.cx('laca', '#26221f', 0, 1.62, .150, .46, .028, .028, r=.010, s=2, rx=0)
        for x_ in (-.24, -.12, 0, .12, .24):
            p.add('laca', '#ece6d6', torno([(0, 0), (.022, 0), (.024, .010), (.018, .018), (.024, .026), (.018, .040), (0, .040)], 12, ang=40), x_, 1.27, .044, rx=PI / 2, varia=.04)
        p.cx('laca', '#ff6a4a', .29, 1.72, .046, .024, .024, .010, r=.008, s=2, varia=0)
        p.add('fosco', '#2a2320', tubo([(.27, 1.25, .05), (.31, 1.12, .10), (.24, 1.02, .17), (.10, 1.06, .22)], .0065, 6, 5))
        p.add('metal', '#d08a55', tubo([(.10, 1.06, .22), (.06, 1.08, .235)], .003, 5, 1))
        for x_ in (-.18, 0, .18):
            p.add('fosco', '#2a2320', tubo([(x_, 1.84, .02), (x_, 2.2, .02), (x_, 2.52, .02)], .008, 6, 1))
        p.cx('madeira_velha', CARCOMIDA, 0, .865, .19, .82, .035, .36, r=.006)
        for s in (-1, 1):
            p.add('metal', FERRUGEM, tubo([(s * .34, .60, .01), (s * .34, .86, .33)], .010, 5, 1))
        p.solido('prateleira_do_quadro', 0, .865, .19, .84, .035, .36)
    p.cx('metal', '#3d3732', 7.905, PY + .28, 1.45, .05, .56, .26, r=.010, s=2)  # caixa da alavanca, na parede
    p.cx('laca', '#8a2f26', 7.878, PY + .74, 1.45, .010, .05, .16, r=.003, varia=0)
    p.solido('caixa_da_alavanca', 7.905, PY + .28, 1.45, .05, .56, .26)


# ---------- adega ----------

def adega(leve, luzes, brilhos):
    p, bri = Peca('adega_moveis'), brilhos('chave_geral')
    # barril deitado, com o alto em 0,80, encostado na prateleira de vinhos
    berco_de_barril(p, 10.40, PY, 1.06, .52, .70, .12)
    barril(p, 10.40, PY + .06, 1.06, .37, 1.02, 'x', cor=IMBUIA)
    p.solido('barril', 10.40, PY, 1.06, 1.00, .80, .34)
    p.solido('barril', 10.40, PY + .10, 1.06, 1.00, .62, .66)
    # prateleira de vinhos, tampo em 1,70
    with p.em(10.40, PY, .27):
        w, d = 1.90, .44
        for x in (-w / 2 + .03, 0, w / 2 - .03):
            for z in (-d / 2 + .03, d / 2 - .03):
                p.cx('madeira_velha', IMBUIA, x, 0, z, .055, 1.66, .055, r=.007, fio=1)
        for y in (.16, .54, .92, 1.30):
            for z in (-d / 2 + .07, d / 2 - .07):
                p.cx('madeira_velha', CARCOMIDA, 0, y, z, w - .04, .045, .030, r=.005, fio=0)
            for k in range(14):
                x = -w / 2 + .115 + k * .129
                if abs(x) < .055 or rng.random() < .16:
                    continue
                garrafa_deitada(p, x, y + .040, -.10, (VERDE_GARRAFA, AMBAR, '#2c3f38')[int(rng.integers(3))])
        p.cx('madeira_velha', IMBUIA, 0, 1.655, 0, w + .04, .045, d + .04, r=.010, s=2, fio=0, varia=0)
        p.solido('prateleira_vinhos', 0, 0, 0, w, 1.70, d + .02)
    # tonéis grandes na parede leste
    for k, z in enumerate((1.20, 2.42, 3.64)):
        berco_de_barril(p, 13.42, PY, z, .60, .92, .16)
        barril(p, 13.42, PY + .10, z, .54, .94, 'x', cor=(IMBUIA, JACARANDA, IMBUIA)[k], torneira=True)
        p.solido('toneis', 13.42, PY, z, .94, 1.18, .76)
        p.solido('toneis', 13.42, PY + .30, z, .94, .68, 1.06)
        p.cx('fosco', '#d9cba8', 12.945, PY + .74, z, .004, .10, .17, r=0, varia=.05)
    # adega de nichos em losango na parede norte
    with p.em(9.62, PY, 5.80, 2):
        w, h, d = 2.30, 1.86, .36
        for s in (-1, 1):
            p.cx('madeira_velha', IMBUIA, s * (w / 2 - .02), 0, 0, .04, h, d, r=.006, fio=1)
        for y in (.02, h - .04):
            p.cx('madeira_velha', IMBUIA, 0, y, 0, w, .045, d, r=.006, fio=0)
        p.cx('fosco', '#1a1410', 0, .04, -d / 2 + .02, w - .06, h - .08, .01, r=0, varia=0)
        passo, m = .455, math.sqrt(2)
        W, H = w - .08, h - .10
        for s in (-1, 1):  # tábuas cruzadas a 45 graus, aparadas no quadro
            for k in range(-6, 12):
                c = k * passo
                a, b = max(0.0, -c), min(H, W - c)
                if b - a < .12:
                    continue
                xm, ym, l = c + (a + b) / 2, (a + b) / 2, (b - a) * m
                p.cx('madeira_velha', CARCOMIDA, s * (xm - W / 2), .05 + ym - .010, .0, l - .02, .020, d - .03, r=0, rz=s * PI / 4, fio=0)
        for j in range(8):
            for i in range(11):
                x, y = (i + .5 * (j % 2)) * passo / 2 * 1.0, j * passo / 2
                xx, yy = x * 1.0 - W / 2 + passo * .5, .05 + y + passo * .23
                if abs(xx) > W / 2 - .10 or yy > h - .20 or rng.random() < .25 or (i + j) % 2:
                    continue
                garrafa_deitada(p, xx, yy - .06, -.06, (VERDE_GARRAFA, AMBAR, '#2c3f38')[int(rng.integers(3))])
        p.solido('adega_de_nichos', 0, 0, 0, w, h, d + .02)
    # barrica em pé com o lampião
    barril(p, 8.55, PY, .62, .30, .78, 'y')
    p.solido('barrica_do_lampiao', 8.55, PY, .62, .52, .78, .52)
    lampiao(p, 8.55, PY + .78, .62, luzes, 'lampiao_da_barrica', 'adega', forca=1.7)
    # contrapeso do monta-cargas: prancha presa por correntes, ao lado da boca
    with p.em(11.42, PY, 5.40):
        p.cx('madeira_velha', IMBUIA, 0, .004, 0, .82, .032, .78, r=.008, fio=0)
        for x in (-.30, 0, .30):
            p.cx('metal', FERRUGEM, x, .034, 0, .05, .004, .76, r=.001)
        for sx in (-1, 1):
            for sz in (-1, 1):
                p.add('metal', FERRUGEM, tubo([(sx * .38, .03, sz * .36), (sx * .10, 1.55, sz * .10), (0, 1.90, 0)], .006, 5, 1))
        p.add('metal', FERRUGEM, tubo([(0, 1.90, 0), (0, 2.62, 0)], .008, 5, 1))
        p.solido('prancha_do_contrapeso', 0, 0, 0, .82, .038, .78)
        with p.em(0, 2.44, 0):
            roldana(p, 0, 0, 0, .09, 'x')
    p.cx('laca', '#8d7a45', 12.50, PY + 1.185, 5.0 - .025, .34, .085, .008, r=.003, varia=0)  # placa: carga
    # garrafões, caixote de rolhas e barris menores
    for x, z, s in ((8.42, 2.05, 1.0), (8.50, 1.68, .82)):
        p.add('vidro_copo', '#4f6f55', torno([(0, 0), (.13 * s, 0), (.155 * s, .03 * s), (.155 * s, .24 * s), (.10 * s, .34 * s), (.035 * s, .38 * s), (.032 * s, .46 * s), (0, .46 * s)], 18, liso=1, ang=60), x, PY + .008, z, varia=0)
        p.add('tecido', '#8a6f45', torno([(0, 0), (.150 * s, 0), (.168 * s, .02), (.168 * s, .16 * s), (.160 * s, .17 * s)], 18, ang=50), x, PY, z, varia=.06)
        p.add('madeira_velha', '#a98a5c', cil(.024 * s, .030 * s, .05, 9), x, PY + .455 * s, z)
        p.solido('garrafoes', x, PY, z, .32 * s, .44 * s, .32 * s)
    caixote_velho(p, 11.98, PY, .36, .56, .34, .46, .10, CINZENTA, False)
    for i in range(6):
        garrafa(p, 11.82 + (i % 3) * .155, PY + .05, .27 + (i // 3) * .17, (VERDE_GARRAFA, AMBAR)[i % 2], '#d3c49c' if i % 3 else None, 9)
    p.solido('caixote_de_garrafas', 11.98, PY, .36, .58, .36, .48)
    lampada(p, bri, 10.60, BARROTE, PY + 2.12, 3.25, luzes, 'lampada_adega', 'adega', 'chave_geral', forca=1.3)
    teia(p, 13.98, -.10, .02, (-1, 0, 0), (0, -1, 0), .55)
    teia(p, 8.09, -.10, 5.98, (1, 0, 0), (0, -.8, -.6), .55)
    return p


# ---------- sótão ----------

def sotao(leve, luzes, brilhos):
    p, o, bri = Peca('sotao_moveis'), Peca('sotao_leste'), brilhos('cordinha_sotao')
    # baú de viagem embaixo da viga: tampo em 0,55
    bau(p, 5.40, SY, 2.50, .98, .55, .54, 0, IMBUIA)
    p.solido('bau_sotao', 5.40, SY, 2.50, .98, .55, .54)
    # canto da caixa de areia, com malas e o abajur aceso
    p.add('tecido', '#8a6f5c', tampo(1.02, .006, .74, .05, .002), 1.86, SY + .001, 4.55)
    mala(p, 1.55, SY, 5.52, .66, .20, .44, '#7a5236', .06)
    mala(p, 1.52, SY + .20, 5.52, .56, .17, .38, '#5d4a38', -.08)
    p.solido('malas_do_abajur', 1.54, SY, 5.52, .70, .37, .46)
    with p.em(1.50, SY + .37, 5.50):
        p.add('laca', '#5f7a74', torno([(0, 0), (.070, 0), (.074, .012), (.034, .034), (.058, .100), (.064, .135), (.044, .190), (.016, .230), (.012, .270), (0, .270)], 18, liso=2, ang=60))
        p.add('cupula', '#e8c48c', torno([(.150, .245), (.148, .250), (.086, .420), (.084, .418)], 24, ang=60), varia=0)
        for r, y in ((.150, .246), (.086, .420)):
            p.add('tecido', '#8a5a44', toro(r, .006, 24, 5), 0, y, 0)
        for k in range(24):
            a = k * TAU / 24
            p.add('tecido', '#8a5a44', tubo([(.150 * math.cos(a), .246, .150 * math.sin(a)), (.152 * math.cos(a), .216, .152 * math.sin(a))], .003, 3, 1, ponta=False))
    luzes.append(dict(nome='abajur_do_sotao', tipo='chama', comodo='sotao', pos=[1.50, SY + .72, 5.42], forca=1.7))
    # manequim de costura
    with p.em(1.95, SY, .98, ry=.6):
        for i in range(3):
            a = i * TAU / 3
            p.add('madeira_velha', JACARANDA, tubo([(0, .16, 0), (.12 * math.cos(a), .10, .12 * math.sin(a)), (.21 * math.cos(a), .012, .21 * math.sin(a))], [.016, .014, .011], 6, 4))
        p.add('madeira_velha', JACARANDA, cil(.014, .014, .52, 8), 0, .12, 0)
        p.add('tecido', '#a48e74', torno([(0, .60), (.125, .60), (.160, .66), (.162, .74), (.118, .90), (.128, 1.02), (.148, 1.10), (.130, 1.19), (.060, 1.25), (.046, 1.30), (0, 1.31)], 22, liso=2, ang=80), s=(1.12, 1, .82))
        p.add('madeira_velha', JACARANDA, torno([(0, 1.30), (.045, 1.30), (.030, 1.325), (.014, 1.35), (.020, 1.37), (0, 1.38)], 12))
        p.add('tecido', '#e2d8c0', tubo([(-.12, 1.20, .055), (-.05, 1.10, .125), (.02, .92, .105), (.10, .72, .142)], .006, 4, 4))
        p.solido('manequim', 0, 0, 0, .30, 1.36, .28)
    # móveis cobertos
    coberto(p, 'poltrona_do_sotao', 3.30, .98, 0, [(0, 0, .04, .60, .42, .56), (0, 0, -.27, .66, .92, .13), (-.34, 0, .02, .12, .58, .58), (.34, 0, .02, .12, .58, .58)], 2.15, 2.1, SY, 3)
    coberto(p, 'espelho_coberto', 6.95, 5.15, 2, [(0, 0, 0, .70, 1.38, .10), (0, 0, 0, .74, .06, .42)], 1.75, 2.5, SY, 4, 34, 48, [(0, 0, 0, .74, 1.36, .30)])
    coberto(o, 'piano_coberto', 10.95, .62, 0, [(0, 0, -.12, 1.42, 1.10, .36), (0, .0, .20, 1.42, .68, .30)], 2.75, 2.3, SY, 5, 58, 46)
    # gramofone sobre um caixote
    caixote_velho(p, 4.25, SY, 5.42, .52, .46, .46, -.12)
    p.solido('caixote_do_gramofone', 4.25, SY, 5.42, .54, .47, .48)
    with p.em(4.25, SY + .46, 5.42, ry=2.7):
        p.cx('madeira_velha', JACARANDA, 0, 0, 0, .34, .15, .34, r=.010, s=2)
        p.cx('madeira_velha', JACARANDA, 0, 0, 0, .37, .025, .37, r=.008)
        p.add('fosco', '#1c1a1a', cil(.135, .135, .008, 28), 0, .152, .01, varia=0)
        p.add('laca', '#8a2f26', cil(.040, .040, .0015, 18, 0), 0, .160, .01, varia=0)
        p.add('metal', LATAO, tubo([(.17, .08, 0), (.215, .08, 0), (.215, .025, 0), (.25, .025, 0)], .006, 6, 1))
        p.add('metal', LATAO, tubo([(0, .19, .02), (0, .235, -.06), (0, .25, -.15), (0, .30, -.18), (0, .36, -.14)], [.010, .011, .014, .018, .024], 8, 5))
        petalas, r0, comp = 9, .024, .36
        t, q = np.linspace(0, TAU, petalas * 4 + 1), np.linspace(0, 1, 9)
        R = r0 + .19 * q[:, None] ** 2.1 * (1 + .09 * q[:, None] * np.cos(petalas * t[None]))
        P = np.stack([R * np.cos(t)[None], q[:, None] * comp * np.ones_like(t)[None], R * np.sin(t)[None]], -1)
        P[:, -1] = P[:, 0]
        for v in (False, True):  # campânula: dentro e fora
            p.add('metal', '#a87c3c' if v else '#8a5a34', malha(P, P[..., [0, 2]], ang=50, vira=v), 0, .36, -.14, rx=.95, varia=0)
    # caixas de papelão e tapete enrolado junto da parede baixa
    for x, z, w, h, d, g, y, ab in ((6.62, .48, .56, .44, .48, .10, 0, False), (7.18, .42, .46, .36, .42, -.16, 0, True), (6.60, .50, .42, .30, .38, -.12, .44, False), (4.72, .40, .50, .38, .44, .06, 0, False)):
        caixa_papelao(p, x, SY + y, z, w, h, d, g, ab)
    p.solido('caixas_do_sotao', 6.88, SY, .46, 1.06, .40, .50)
    p.solido('caixas_do_sotao', 6.60, SY + .40, .50, .42, .34, .38)
    p.solido('caixa_do_sotao_2', 4.72, SY, .40, .52, .38, .46)
    with p.em(5.42, SY + .085, 5.60, ry=.05):
        t = np.linspace(0, TAU * 3, 60)
        r = .030 + .055 * t / t[-1]
        P = np.stack([np.stack([np.full(60, x), r * np.sin(t), r * np.cos(t)], -1) for x in (-.62, .62)])
        p.add('tecido', '#7a3a34', malha(P, np.stack([np.broadcast_to(t * .06, (2, 60)), P[..., 0]], -1), ang=60), varia=0)
        p.add('tecido', '#7a3a34', malha(P, np.stack([np.broadcast_to(t * .06, (2, 60)), P[..., 0]], -1), ang=60, vira=True), varia=0)
        for x in (-.35, .35):
            p.add('tecido', '#b7a070', toro(.090, .006, 16, 5), x, 0, 0, rz=PI / 2)
    p.solido('tapete_enrolado', 5.42, SY, 5.60, 1.26, .17, .19)
    # barricada: atravessa o sótão, com 1,30 de altura. O único vão é o do baú pesado
    barricada(p)
    # lampião no chão, ao lado do vão: chama o olho para o baú pesado
    lampiao(p, 8.02, SY, 3.80, luzes, 'lampiao_da_barricada', 'sotao', forca=1.0)
    p.solido('lampiao_da_barricada', 8.02, SY, 3.80, .14, .30, .14)
    # lado leste: estante baixa com lampião, berço, cadeira e quadros encostados
    with o.em(10.45, SY, 5.72, 2):
        w, h, d = 1.90, 1.12, .34
        for x in (-w / 2 + .02, 0, w / 2 - .02):
            o.cx('madeira_velha', CARCOMIDA, x, 0, 0, .035, h - .04, d, r=.005, fio=1)
        for y in (.06, .42, .76):
            o.cx('madeira_velha', CARCOMIDA, 0, y, 0, w - .04, .028, d - .01, r=.004, fio=0)
        o.cx('madeira_velha', IMBUIA, 0, h - .04, 0, w + .04, .04, d + .03, r=.008, fio=0)
        ripa(o, '#4a3a2c', 0, .06, -d / 2 + .008, w - .04, h - .10, .010)
        livros(o, -.90, .088, .02, .86, .32, .17, .70)
        livros(o, .04, .448, .02, .82, .30, .17, .62)
        for x, y, c in ((-.78, .448, '#6f7f88'), (-.55, .448, '#a3835a'), (-.20, .448, '#7a4a3a')):
            o.add('laca', c, torno([(0, 0), (.050, 0), (.075, .08), (.060, .16), (.034, .20), (.044, .23), (0, .22)], 14, liso=1, ang=60), x, y, .02, varia=.08)
        mala(o, -.45, .788, 0, .58, .22, .28, '#6b4a34')
        caixa_papelao(o, .30, .088, 0, .40, .26, .28, .06)
        caixa_papelao(o, .52, .788, .0, .36, .24, .28, -.05)
        o.solido('estante_empoeirada', 0, 0, 0, w + .04, h, d + .02)
    lampiao(o, 9.95, SY + 1.12, 5.70, luzes, 'lampiao_do_sotao', 'sotao', forca=1.5)
    with o.em(12.30, SY, 1.45, 1):  # berço de grades
        for i in (-1, 1):
            for j in (-1, 1):
                pe_torneado(o, i * .44, 0, j * .26, .86, .024, '#b9ab96')
            for y in (.26, .78):
                o.cx('madeira_velha', '#b9ab96', i * .44, y, 0, .030, .045, .50, r=.006, fio=2)
            for k in range(4):
                o.add('madeira_velha', '#b9ab96', tubo([(i * .44, .28, -.16 + k * .107), (i * .44, .79, -.16 + k * .107)], .008, 6, 1))
        for j in (-1, 1):
            for y in (.26, .78):
                o.cx('madeira_velha', '#b9ab96', 0, y, j * .26, .86, .045, .028, r=.006, fio=0)
            for k in range(8):
                o.add('madeira_velha', '#b9ab96', tubo([(-.36 + k * .103, .28, j * .26), (-.36 + k * .103, .79, j * .26)], .008, 6, 1))
        o.cx('colcha', '#c9b9a4', 0, .30, 0, .82, .10, .47, r=.035, s=3, div=3, fofo=.008, amassa=.004)
        o.solido('berco', 0, 0, 0, .94, .84, .56)
    cadeira(Antigo(o), 'cadeira_do_sotao', 11.65, 3.95, 3, SY, CARCOMIDA, '#7a6a58')
    for k, (z, w, h, i, inc) in enumerate(((4.10, .52, .64, 1, -.14), (4.32, .44, .54, 0, -.22))):
        with o.em(12.90 - k * .10, SY + h / 2 + .06, z, 3, rx=inc):
            retrato(o, 0, 0, 0, 0, w, h, i)
            o.cx('madeira_velha', CARCOMIDA, 0, -h / 2 - .03, -.012, w + .08, h + .06, .014, r=.003)
    o.solido('quadros_encostados', 12.83, SY, 4.20, .24, .66, .74)
    # cordinha: pende da cumeeira, ao lado da viga, ao alcance de quem anda nela
    with p.em(7.0, 0, 3.24):
        p.add('metal', FERRO, cil(.030, .034, .03, 12), 0, float(ROOF(3.24)) - .035, 0)
        p.add('tecido', '#d8cba8', tubo([(0, float(ROOF(3.24)) - .03, 0), (.006, SY + 2.35, .004), (0, SY + 2.10, 0)], .0045, 5, 3))
        p.add('madeira_velha', IMBUIA, torno([(0, -.045), (.014, -.040), (.024, -.012), (.014, .012), (.005, .018), (0, .018)], 12, ang=70), 0, SY + 2.09, 0)
    lampada(p, bri, 4.05, SY + 1.61, SY + 1.24, 3.55, luzes, 'lampada_sotao_1', 'sotao', 'cordinha_sotao', forca=1.1)
    lampada(o, bri, 9.30, SY + 1.61, SY + 1.24, 3.55, luzes, 'lampada_sotao_2', 'sotao', 'cordinha_sotao', forca=1.1)
    teia(p, 1.02, SY + 1.28, .02, (1, 0, 0), (0, -.9, .2), .60)
    teia(o, 12.98, SY + 1.28, 5.98, (-1, 0, 0), (0, -.9, -.2), .55)
    teia(p, 4.12, SY + 1.77, 3.97, (0, 1, 0), (0, 0, 1), .42)
    teia(o, 9.37, SY + 1.60, 2.03, (0, -1, 0), (1, 0, 0), .40)
    return p, o


def barricada(p):
    """Móveis amontoados em x = 8,25..8,95. Topo em 1,30: a Zilu pula por cima, a Belinha só passa empurrando o baú."""
    velho = Antigo(p)
    X = 8.60
    # lado sul: cômoda, caixotes e mala
    comoda(velho, 'barricada', X, 1.92, 3, 1.10, .84, .52, SY, IMBUIA, 3, 2)
    caixote_velho(p, X, SY + .84, 1.98, .60, .46, .66, .04, CINZENTA)
    mala(p, X, SY + .84, 1.52, .44, .20, .28, '#5f4636', PI / 2)
    mala(p, X, SY + 1.04, 1.52, .40, .18, .26, '#7a5a40', PI / 2 + .1)
    caixote_velho(p, X, SY, .98, .66, .62, .70, .02, '#8f7d64')
    caixote_velho(p, X, SY + .62, .98, .60, .66, .64, -.04, '#a08e74')
    caixote_velho(p, X, SY, .34, .64, .70, .56, .05, CINZENTA)
    caixa_papelao(p, X, SY + .70, .36, .50, .42, .44, .12)
    # mesa que cobre o vão, com caixotes em cima
    with p.em(X, SY, 2.95):
        for i in (-1, 1):
            for j in (-1, 1):
                p.cx('madeira_velha', IMBUIA, i * .28, 0, j * .495, .065, .74, .065, r=.010, fio=1)
        for i in (-1, 1):
            p.cx('madeira_velha', IMBUIA, i * .29, .745, 0, .025, .07, 1.0, r=.004)
        for k in range(4):
            p.cx('madeira_velha', IMBUIA, -.27 + k * .18, .80, 0, .172, .035, 1.14, r=.006, fio=2, varia=.10)
    caixote_velho(p, X, SY + .835, 2.68, .58, .465, .50, -.03, '#8a795f')
    caixote_velho(p, X, SY + .835, 3.22, .60, .465, .52, .05, CINZENTA)
    # lado norte: guarda-roupa deitado, caixotes e papelão
    with p.em(X, SY, 4.20, 1):
        p.cx('madeira_velha', JACARANDA, 0, 0, 0, 1.36, .56, .62, r=.012, s=2, fio=0)
        for s in (-1, 1):
            almofadado(p, 'madeira_velha', JACARANDA, s * .33, .06, .310, .58, .42)
            botao(p, s * .05, .28, .325, LATAO, .014)
            with p.em(r=2):
                almofadado(p, 'madeira_velha', JACARANDA, s * .33, .06, .310, .58, .42)
    caixote_velho(p, X, SY + .56, 3.90, .62, .74, .70, .03, '#a08e74')
    caixa_papelao(p, X, SY + .56, 4.60, .54, .40, .58, -.08)
    caixa_papelao(p, X, SY + .96, 4.62, .46, .32, .46, .14)
    caixote_velho(p, X, SY, 5.24, .64, .64, .66, -.05, '#8f7d64')
    caixa_papelao(p, X, SY + .64, 5.22, .50, .46, .50, .10)
    caixote_velho(p, X, SY, 5.76, .60, .52, .42, .02, CINZENTA)
    caixa_papelao(p, X, SY + .52, 5.74, .46, .44, .34, -.06)
    COLISORES.pop('barricada', None)  # a cômoda grava o colisor dela: vale o do conjunto
    p.solido('barricada', X, SY, 1.25, .68, 1.30, 2.50)
    p.solido('barricada', X, SY, 4.70, .68, 1.30, 2.60)
    p.solido('barricada', X, SY + .745, 2.95, .68, .555, .90)
