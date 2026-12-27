"""Fase 4: as texturas do casarão. As comuns (madeira, reboco, tecido, couro, quadros, tapete...) vêm da Fase 1 pelo caminho res://.

Uso: blender -b --factory-startup --python v2/assets_src/levels/level4_casarao/texturas_cas.py -- <pasta de saída> [nomes...]
"""
import sys
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from texturas import METROS, N, X, Y, celulas, grava, rampa, ruido, suave, veios  # noqa: E402

# o kit usa METROS para a UV sair na escala real: registrar antes de modelar
METROS.update(tabua_velha=2.4, madeira_velha=1.2, pedra=2.0, lajeado=2.4, reboco_velho=3.0, papel_parede=1.2, tijolo=1.0, papelao=.6)


def _fileiras(larguras, metros, seed, emendas):
    """Fileiras de altura variada em Y, cada uma cortada em `emendas` peças de comprimento variado em X.

    Devolve distância à borda em metros, número da peça e a posição dentro da fileira (0 a 1)."""
    rng = np.random.default_rng(seed)
    cortes = np.concatenate([[0], np.cumsum(larguras)]) / np.sum(larguras)
    lin = np.clip(np.searchsorted(cortes, Y, 'right') - 1, 0, len(larguras) - 1)
    fv = (Y - cortes[lin]) / (cortes[lin + 1] - cortes[lin])
    alt = (cortes[lin + 1] - cortes[lin]) * metros
    d = np.minimum(fv, 1 - fv) * alt
    peca = np.zeros((N, N), int)
    for i in range(len(larguras)):
        m = lin == i
        q = (np.arange(emendas) + rng.uniform(-.28, .28, emendas)) / emendas + rng.random()
        q = np.sort(q % 1)
        x = X[m]
        k = np.searchsorted(q, x, 'right')
        ant, dep = np.where(k > 0, q[k - 1], q[-1] - 1), np.where(k < emendas, q[np.minimum(k, emendas - 1)], q[0] + 1)
        d[m] = np.minimum(d[m], np.minimum(x - ant, dep - x) * metros)
        peca[m] = i * emendas + k % emendas
    return d, peca, fv


def _desloca(peca, seed):
    """Cada peça lê o desenho num ponto diferente: é o que faz tábuas e pedras não se repetirem."""
    o = np.random.default_rng(seed).integers(0, N, (peca.max() + 1, 2))[peca]
    return ((Y * N).astype(int) + o[..., 0]) % N, ((X * N).astype(int) + o[..., 1]) % N


def tabua_velha():
    """Assoalho antigo: tábuas largas de medidas diferentes ao longo de X, com fresta, pregos, nós, rachas e o gasto do uso."""
    tom, poro = veios(401)
    tom, poro = tom.T, poro.T
    larg = np.array([.19, .24, .21, .27, .18, .23, .26, .20, .22, .25, .15])
    d, peca, fv = _fileiras(larg, 2.4, 402, 2)
    am = _desloca(peca, 403)
    r = np.random.default_rng(404).random((peca.max() + 1, 3))[peca]
    m = suave(.0012, .0032, d)
    quina = suave(.001, .011, d)
    racha = suave(1.9, 2.7, ruido(405, .9, 18, .22))[am] * suave(.1, .9, r[..., 1])
    gasto = suave(.2, 1.7, ruido(406, 2.2))
    t = tom[am] * .62 + (r[..., 0] - .5) * .44 + .20
    cor = rampa(t, '#4a3626', '#6d523a', '#8d7051', '#a98d6b')
    cinza = cor.mean(2, keepdims=True) * np.array([1.05, 1.0, .93])
    cor = cor + (cinza - cor) * (.18 + .30 * r[..., 2:3]) + .055 * gasto[..., None]  # madeira que acinzentou
    cor *= (1 - .10 * np.clip(poro[am], 0, 3) - .52 * racha - .05 * suave(.8, 2, ruido(407, 1.2)))[..., None]
    # pregos: dois por ponta de tábua, a 3 cm da emenda
    prego = np.zeros((N, N))
    ys, xs = np.nonzero((np.abs(d - .028) < .0014) & (np.abs(fv - .25) < .02))
    ys2, xs2 = np.nonzero((np.abs(d - .028) < .0014) & (np.abs(fv - .75) < .02))
    for yy, xx in list(zip(ys, xs))[::23] + list(zip(ys2, xs2))[::23]:
        dy, dx = np.minimum(np.abs(Y * N - yy), N - np.abs(Y * N - yy)), np.minimum(np.abs(X * N - xx), N - np.abs(X * N - xx))
        prego = np.maximum(prego, suave(2.6, 1.2, np.hypot(dx, dy)))
    cor = cor * (1 - .70 * prego[..., None])
    alt = m * .0018 + quina * .0011 - np.clip(poro[am], 0, 3) * .00006 - racha * .0013 + tom[am] * .0003 + (r[..., 1] - .5) * .0012 * m - prego * .0005
    return cor * (.13 + .87 * m[..., None]), alt, .60 + .06 * np.clip(poro[am], -1, 2) - .10 * gasto + (1 - m) * .3


def madeira_velha():
    """Viga e móvel antigo, neutra: a cor de vértice tinge. Fio ao longo de Y, com rachas compridas, nós e marca de enxó."""
    tom, poro = veios(411)
    racha = suave(1.7, 2.6, ruido(412, .9, .22, 18))
    no = np.zeros((N, N))
    for x, y, s in ((.22, .31, .024), (.71, .78, .030), (.50, .08, .018)):
        dx, dy = (X - x + .5) % 1 - .5, (Y - y + .5) % 1 - .5
        rr = np.hypot(dx, dy * .55)
        no = np.maximum(no, suave(s * 1.5, s * .5, rr) * (.7 + .3 * np.sin(rr / s * 16)))
    enxo = ruido(413, 1.9, 1, 1.7)
    t = tom * .8 + .10 + .045 * enxo
    cor = rampa(t, '#8f8173', '#b9a994', '#d8cab6', '#f0e6d6') * (1 - .15 * np.clip(poro, 0, 3) - .62 * racha - .45 * no)[..., None]
    alt = tom * .0004 - np.clip(poro, 0, 3) * .0001 - racha * .0028 + enxo * .00055 - no * .0006
    return cor, alt, .66 + .06 * np.clip(poro, -1, 2) + .12 * racha


def pedra():
    """Alvenaria de pedra de mão, com argamassa de cal funda e irregular."""
    # as sementes das células são espremidas em Y pela própria malha: 7 x 7 pedras de uns 28 cm
    d1, d2, idx = celulas(7, 421)
    torto = .040 * ruido(422, 1.6) + .016 * ruido(423, .8)
    borda = d2 - d1 + torto
    m = suave(.06, .19, borda)
    r = np.random.default_rng(424).random((49, 4))[idx]
    am = _desloca(idx, 425)
    bruto = ruido(426, 1.5)[am]
    t = .46 + (r[..., 0] - .5) * .42 + .11 * bruto + .05 * ruido(427, .5)
    cor = rampa(t, '#55504a', '#79736a', '#9b9488', '#b9b1a2')
    ocre = np.array([1.10, 1.0, .84])
    cor = cor * (1 + (ocre - 1) * suave(.45, .95, r[..., 1:2]))
    musgo = suave(.7, 1.9, ruido(428, 1.9))
    arg = rampa(.5 + .16 * ruido(429, 1.0), '#8b8273', '#a99f8d', '#c3baa7')
    cor = cor * m[..., None] + arg * (1 - m[..., None]) * (.74 + .26 * suave(.0, .06, borda))[..., None]
    cor = cor * (1 - .20 * musgo[..., None]) + np.array([.30, .32, .24]) * .20 * musgo[..., None]
    cupula = np.clip(borda, 0, .75) ** .55
    alt = m * (.010 + .016 * cupula + (r[..., 2] - .5) * .006) + bruto * m * .0021 + ruido(430, 1.0) * .0009
    return cor, alt, .86 + .05 * ruido(431, 1.2)


def lajeado():
    """Piso de lajes de pedra gasta, em fileiras desencontradas, com terra nas juntas."""
    larg = np.array([.46, .54, .40, .52, .48])
    d, peca, _ = _fileiras(larg, 2.4, 441, 4)
    d = d + .0022 * ruido(442, 1.0) + .003 * ruido(443, 2.0)
    m = suave(.004, .013, d)
    quina = suave(.004, .045, d)
    am = _desloca(peca, 444)
    r = np.random.default_rng(445).random((peca.max() + 1, 4))[peca]
    bruto = ruido(446, 1.7)[am]
    t = .48 + (r[..., 0] - .5) * .34 + .11 * bruto + .045 * ruido(447, .5)
    cor = rampa(t, '#5a554e', '#7b756b', '#989184', '#b3ab9c') * (1 + (np.array([1.06, 1, .90]) - 1) * r[..., 1:2])
    racha = suave(.028, .008, np.abs(ruido(448, 2.0))[am]) * suave(.72, .80, r[..., 2])
    umido = suave(.9, 2.0, ruido(449, 2.3))
    cor = cor * (1 - .45 * racha - .22 * umido)[..., None]
    cor = cor * m[..., None] + np.array([.22, .19, .155]) * (1 - m[..., None])
    alt = m * .0045 + quina * .0035 + bruto * .0011 * m - racha * .002 + (r[..., 3] - .5) * .003 * m
    return cor, alt, np.clip(.72 - .10 * quina + .05 * ruido(450, 1.4) - .26 * umido, .25, 1)


def _tijolos(nx, ny, metros, seed, junta=.010):
    rng = np.random.default_rng(seed)
    v = Y * ny
    j = v.astype(int)
    u = X * nx + (j % 2) * .5
    i = u.astype(int) % nx
    torto = .0016 * ruido(seed + 1, 1.2)
    d = np.minimum(np.minimum(u % 1, 1 - u % 1) * metros / nx, np.minimum(v % 1, 1 - v % 1) * metros / ny) + torto
    m = suave(junta * .4, junta * .4 + .004, d)
    r = rng.random((ny, nx, 3))[j, i]
    t = .46 + (r[..., 0] - .5) * .5 + .10 * ruido(seed + 2, 1.2) + .05 * ruido(seed + 3, .4)
    cor = rampa(t, '#5e3022', '#86452f', '#a45c40', '#bd7a58')
    cor = cor * (1 - .5 * suave(.86, .95, r[..., 1])[..., None])  # um ou outro queimado
    alt = m * .007 + (r[..., 2] - .5) * .003 * m + ruido(seed + 4, 1.3) * .0006
    return m, cor, alt


def tijolo():
    """Tijolo maciço de olaria, 25 x 6,5 cm, com cal esfarelada."""
    m, cor, alt = _tijolos(4, 14, 1.0, 461)
    arg = rampa(.5 + .18 * ruido(466, 1.0), '#8d8271', '#ab9f8b', '#c2b7a2')
    return cor * m[..., None] + arg * (1 - m[..., None]), alt, .84 + .05 * ruido(467, 1.2)


def reboco_velho():
    """Reboco de cal manchado, com trincas e placas caídas que mostram o tijolo. Quase neutro, tingido pela cor de vértice."""
    base = .60 + .12 * ruido(471, 2.3) + .05 * ruido(472, 1.2)
    cor = rampa(base, '#b9ad9a', '#d6ccba', '#ebe3d4', '#f8f3e8')
    escorre = suave(.6, 2.2, ruido(473, 1.7, .7, 5))  # escorrido de umidade, na vertical
    cor = cor * (1 - .22 * escorre[..., None] * np.array([.8, 1.0, 1.25]))
    trinca = suave(.020, .004, np.abs(ruido(474, 2.0) + .10 * ruido(475, .9))) * suave(.0, 1.2, ruido(476, 2.2))
    q = ruido(477, 2.1) + .13 * ruido(478, 1.0)
    caiu = suave(1.98, 2.04, q)
    beira = suave(1.74, 2.0, q) - caiu
    _, tij, alt_t = _tijolos(12, 42, 3.0, 479)
    m_t, _, _ = _tijolos(12, 42, 3.0, 479)
    tij = tij * m_t[..., None] + np.array([.62, .57, .49]) * (1 - m_t[..., None])
    cor = cor * (1 - .55 * trinca - .10 * beira)[..., None]
    cor = cor * (1 - caiu[..., None]) + tij * .92 * caiu[..., None]
    alt = (1 - caiu) * (.012 + ruido(484, 1.6) * .0007 + ruido(485, 2.6, 1, 2) * .0012 - trinca * .002) + caiu * alt_t * .8
    return cor, alt, .88 + .04 * ruido(486, 1.2)


def papel_parede():
    """Papel de parede adamascado, desbotado, com manchas e emendas verticais. A cor de vértice dá o tom do cômodo."""
    def elipse(x, y, cx, cy, a, b, g):
        c, s = np.cos(g), np.sin(g)
        dx, dy = x - cx, y - cy
        return suave(1.12, .90, np.hypot((dx * c + dy * s) / a, (dy * c - dx * s) / b))

    def motivo(ox, oy):
        """Palmeta com folhas, dentro de uma ogiva, em metros a partir do centro. Espelhada em X."""
        x, y = np.abs((X * 3 - ox + .5) % 1 - .5) * .4, ((Y * 2 - oy + .5) % 1 - .5) * .6
        d = np.zeros((N, N))
        for k in range(5):  # leque de pétalas
            g = k * .42
            d = np.maximum(d, elipse(x, y, np.sin(g) * .062, .010 + np.cos(g) * .072, .013 + .003 * (k == 0), .050 - k * .004, -g))
        for k in range(3):  # folhas de baixo
            g = 2.0 + k * .42
            d = np.maximum(d, elipse(x, y, np.sin(g) * .056, -.045 + np.cos(g) * .050, .011, .038, -g))
        d = np.maximum(d, elipse(x, y, 0, -.018, .017, .017, 0))
        d = np.maximum(d, elipse(x, y, 0, .165, .010, .022, 0))
        og = .098 * np.cos(np.clip(y / .3, -1, 1) * np.pi / 2) ** .8 + .004  # a ogiva que amarra um motivo no outro
        d = np.maximum(d, suave(.0062, .0040, np.abs(x - og)))
        for k in range(-4, 5):  # folhinhas ao longo da ogiva
            yy = k * .058
            xx = .098 * np.cos(yy / .3 * np.pi / 2) ** .8
            d = np.maximum(d, elipse(x, y, xx - .016, yy + .008, .0062, .017, .75 if k >= 0 else 2.4))
        return d

    d = np.maximum(motivo(.5, .5), motivo(0, 0))
    trama = ruido(491, .4) * .02
    cor = rampa(.42 + .36 * d + trama + .05 * ruido(492, 2.2), '#a69d8c', '#c6bdaa', '#e1d9c7', '#f3ecdc')
    mancha = suave(.9, 2.3, ruido(493, 2.1))
    escorre = suave(1.0, 2.4, ruido(494, 1.8, .8, 6))
    cor = cor * (1 - .24 * mancha[..., None] * np.array([.7, 1.0, 1.35]) - .16 * escorre[..., None])
    emenda = suave(.0022, .0004, np.minimum(X * 2 % 1, 1 - X * 2 % 1) * .6)
    rasgo = suave(2.45, 2.52, ruido(495, 1.9))
    cor = cor * (1 - .30 * emenda[..., None])
    cor = cor * (1 - rasgo[..., None]) + np.array([.79, .74, .65]) * rasgo[..., None]
    return cor, d * .00022 + trama * .002 - emenda * .0003 - rasgo * .0008 + ruido(496, 2.4) * .0004, .80 - .16 * d + .04 * ruido(497, 1.4)


def papelao():
    """Papelão ondulado, com vincos e desgaste."""
    onda = np.sin(2 * np.pi * X * 100)
    t = .55 + .10 * ruido(501, 1.8) + .025 * onda + .05 * ruido(502, .5, 6, 1)
    vinco = suave(.02, .004, np.abs(ruido(503, 2.4)))
    return rampa(t, '#8a6a47', '#a98559', '#c39d6e', '#d8b585') * (1 - .14 * vinco[..., None]), onda * .00012 + vinco * -.0006 + ruido(504, 2.0) * .0005, .90


TODAS = (tabua_velha, madeira_velha, pedra, lajeado, reboco_velho, papel_parede, tijolo, papelao)

if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1:]
    saida = Path(args[0]).resolve()
    saida.mkdir(parents=True, exist_ok=True)
    for f in TODAS:
        if args[1:] and f.__name__ not in args[1:]:
            continue
        cor, alt, rug = f()
        grava(saida, f.__name__, cor, alt, rug, METROS[f.__name__], lado=512 if f.__name__ == 'papelao' else N)
        print('textura', f.__name__, flush=True)
