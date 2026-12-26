"""Texturas PBR dos cenários, geradas por conta própria: cor, normal (+Y) e ORM (oclusão, rugosidade, metal).

Uso: blender -b --factory-startup --python v2/assets_src/levels/texturas.py -- <pasta de saída> [nomes...]
Tudo se repete sem emenda. As neutras (madeira, reboco, tecido...) são tingidas pela cor de vértice da malha.
"""
import sys
from pathlib import Path

import bpy
import numpy as np

REPO = Path(__file__).resolve().parents[3]
N = 1024
# metros que uma repetição cobre: a malha usa isto para as UVs saírem na escala real
METROS = dict(piso_ceramica=2.0, assoalho=2.0, madeira=1.0, reboco=2.0, azulejo=1.0, ladrilho=.8, degrau=1.2,
              tecido=.5, couro=.5, granito=1.0, folha=1.0, colcha=.5, trico=.25, tapete=1.0, quadros=1.0)
Y, X = np.mgrid[0:N, 0:N] / N


def ruido(seed, beta=2.0, fx=1.0, fy=1.0, n=N):
    """Ruído periódico, média 0 e desvio 1. fx/fy > 1 estica o desenho naquele eixo."""
    rng = np.random.default_rng(seed)
    kx, ky = np.meshgrid(np.fft.fftfreq(n) * n * fx, np.fft.fftfreq(n) * n * fy)
    k = np.hypot(kx, ky)
    k[0, 0] = 1
    f = np.fft.fft2(rng.standard_normal((n, n))) / k ** (beta / 2 + .5)
    f[0, 0] = 0
    r = np.fft.ifft2(f).real
    return r / r.std()


def celulas(q, seed, n=N):
    """Voronoi periódico com q células por lado: distância à 1ª e à 2ª semente e o número da célula."""
    rng = np.random.default_rng(seed)
    p = rng.random((q, q, 2))
    y, x = np.mgrid[0:n, 0:n] / n * q
    cx, cy = x.astype(int), y.astype(int)
    d1, d2, idx = np.full((n, n), 9.), np.full((n, n), 9.), np.zeros((n, n), int)
    for j in (-1, 0, 1):
        for i in (-1, 0, 1):
            a, b = (cy + j) % q, (cx + i) % q
            d = np.hypot(cx + i + p[a, b, 0] - x, cy + j + p[a, b, 1] - y)
            m = d < d1
            d2 = np.where(m, d1, np.minimum(d2, d))
            idx = np.where(m, a * q + b, idx)
            d1 = np.minimum(d, d1)
    return d1, d2, idx


def suave(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def rampa(t, *cores):
    """Mistura em degradê entre cores sRGB '#rrggbb', com t de 0 a 1."""
    c = np.array([[int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)] for h in cores])
    t = np.clip(t, 0, 1) * (len(c) - 1)
    i = np.minimum(t.astype(int), len(c) - 2)
    return c[i] + (c[i + 1] - c[i]) * (t - i)[..., None]


def borra(a, s):
    ky, kx = (np.exp(-2 * (np.pi * s * np.fft.fftfreq(q)) ** 2) for q in a.shape)
    return np.fft.ifft2(np.fft.fft2(a) * np.outer(ky, kx)).real


def placas(nx, ny, junta, metros, seed, incl=.0012):
    """Grade de placas: (0 na junta e 1 na placa, altura em m, números aleatórios por placa, índice de amostra deslocado)."""
    rng = np.random.default_rng(seed)
    u, v = X * nx, Y * ny
    i, j = u.astype(int), v.astype(int)
    fu, fv = u - i, v - j
    lx, ly = metros / nx, metros / ny
    d = np.minimum(np.minimum(fu, 1 - fu) * lx, np.minimum(fv, 1 - fv) * ly)
    m = suave(junta * .5, junta * .5 + .0015, d)
    quina = suave(junta * .5, junta * .5 + .006, d)
    r = rng.random((ny, nx, 4))[j, i]
    # cada placa assentada com uma inclinação mínima: é o que quebra o reflexo do piso
    alt = m * .0012 + quina * .0006 + ((fu - .5) * (r[..., 0] - .5) + (fv - .5) * (r[..., 1] - .5)) * incl * m
    off = rng.integers(0, N, (ny, nx, 2))[j, i]
    amostra = ((Y * N).astype(int) + off[..., 0]) % N, ((X * N).astype(int) + off[..., 1]) % N
    return m, alt, r, amostra


def grava(pasta, nome, cor, alt, rug, metros, ao=1.0, metal=0.0, lado=N, q=88):
    """alt em metros, já na escala real."""
    passo = metros / alt.shape[0]
    dx = (np.roll(alt, -1, 1) - np.roll(alt, 1, 1)) / (2 * passo)
    dy = (np.roll(alt, -1, 0) - np.roll(alt, 1, 0)) / (2 * passo)
    nor = np.dstack([-dx, -dy, np.ones_like(dx)])
    nor /= np.linalg.norm(nor, axis=2, keepdims=True)
    fundo = np.clip((alt - borra(alt, 6)) / (np.abs(alt - borra(alt, 6)).max() + 1e-9), -1, 0)
    orm = np.dstack([np.clip(ao + fundo * .5, 0, 1) * np.ones_like(alt), np.clip(rug, .04, 1) * np.ones_like(alt), metal * np.ones_like(alt)])
    for suf, a, qual in (('cor', cor, q), ('nor', nor * .5 + .5, 94), ('orm', orm, 88)):
        h, w = a.shape[:2]
        img = bpy.data.images.new(nome + suf, w, h, alpha=False)
        img.pixels.foreach_set(np.dstack([np.clip(a, 0, 1), np.ones((h, w))]).astype(np.float32).ravel())
        if lado != w:
            img.scale(lado, lado * h // w)
        img.file_format = 'WEBP'
        img.filepath_raw = str(pasta / f'{nome}_{suf}.webp')
        img.save(quality=qual)
        bpy.data.images.remove(img)


def veios(seed):
    """Tom da madeira de 0 a 1, com o fio ao longo de Y."""
    torce = ruido(seed, 2.4, 1, 5) * .055 + ruido(seed + 1, 1.8, 1, 9) * .012
    anel = np.sin(2 * np.pi * (X * 9 + torce * 9))
    fio = ruido(seed + 2, .7, .35, 26)
    poro = ruido(seed + 3, .3, .25, 16)
    return .5 + .17 * anel + .13 * fio + .07 * ruido(seed + 4, 2.2, 1, 3), poro


def piso_ceramica():
    m, alt, r, am = placas(4, 4, .004, 2, 3)
    nuvem = (.5 + .19 * ruido(11, 1.9))[am] + (r[..., 2] - .5) * .16 + .035 * ruido(12, .8)
    veia = np.exp(-(np.abs(ruido(13, 2.2)) / .035) ** 1.0)[am]
    cor = rampa(nuvem, '#a77f5c', '#c39b75', '#d6b48f', '#e2c7a6')
    cor = cor * (1 - .13 * veia[..., None])
    cor = cor * m[..., None] + rampa(.5 + .2 * ruido(14, 1), '#7a6a58', '#94836e') * (1 - m[..., None])
    return cor, alt + ruido(15, 2.6) * .00006, .24 + .045 * ruido(16, 1.6) + (1 - m) * .6


def assoalho():
    tom, poro = veios(21)
    tom, poro = tom.T, poro.T  # tábuas ao longo de X
    rng = np.random.default_rng(5)
    nl, comp = 16, 2
    lin = (Y * nl).astype(int)
    desl = rng.random(nl)[lin]
    u = X * comp + desl
    col = u.astype(int) % comp
    fu, fv = u % 1, Y * nl - lin
    d = np.minimum(np.minimum(fu, 1 - fu) * 1.0, np.minimum(fv, 1 - fv) * .125)
    m = suave(.0006, .0016, d)
    r = rng.random((nl, comp, 3))[lin, col]
    o = rng.integers(0, N, (nl, comp, 2))[lin, col]
    am = ((Y * N).astype(int) + o[..., 0]) % N, ((X * N).astype(int) + o[..., 1]) % N
    t = tom[am] * .75 + (r[..., 0] - .5) * .42 + .14
    cor = rampa(t, '#5d3218', '#8a5330', '#ab7043', '#c58d5b') * (1 - .10 * np.clip(poro[am], 0, 3)[..., None])
    alt = m * .0009 + suave(.0006, .005, d) * .0004 - np.clip(poro[am], 0, 3) * .00003
    return cor * (.28 + .72 * m[..., None]), alt, .36 + .05 * ruido(23, 1.6) + .05 * np.clip(poro[am], -1, 2) + (1 - m) * .4


def madeira():
    tom, poro = veios(31)
    cor = rampa(tom, '#a88f7a', '#d3bfab', '#f0e2d3', '#fff6ea') * (1 - .12 * np.clip(poro, 0, 3)[..., None])
    return cor, -np.clip(poro, 0, 3) * .00005 + tom * .00008, .46 + .06 * np.clip(poro, -1, 2) + .04 * ruido(33, 1.8)


def reboco():
    h = ruido(41, 1.5) * .00022 + ruido(42, .5) * .00007 + ruido(43, 2.6, 1, 2) * .0006
    return rampa(.62 + .10 * ruido(44, 2.4) + .05 * ruido(45, .9), '#e2ddd6', '#f3f0ea', '#fffdf9'), h, .86 + .03 * ruido(46, 1.2)


def azulejo():
    m, alt, r, _ = placas(5, 5, .003, 1, 7, .0016)
    cor = rampa(.7 + (r[..., 2] - .5) * .4 + .05 * ruido(51, 2), '#dfe4e2', '#f1f4f1', '#fdfefb')
    cor = cor * m[..., None] + np.array([.70, .71, .69]) * (1 - m[..., None])
    return cor, alt + ruido(52, 3) * .00007, .10 + .02 * ruido(53, 1.6) + (1 - m) * .7


def ladrilho():
    m, alt, r, am = placas(4, 4, .0016, .8, 9, .0006)
    u, v = np.abs((X * 4) % 1 - .5) * 2, np.abs((Y * 4) % 1 - .5) * 2  # 0 no centro, 1 na borda
    rc, ro = np.hypot(u, v), np.hypot(1 - u, 1 - v)
    a = np.arctan2(v, u)
    petala = np.abs(np.cos(2 * a)) ** .7 * .66
    creme, azul, ocre, vinho = (np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]) for h in ('ece2cd', '2f5b6b', 'cf9c4d', '8e4636'))
    cor = np.broadcast_to(creme, (N, N, 3)).copy()
    pinta = lambda mask, c: cor.__setitem__(slice(None), cor * (1 - mask[..., None]) + c * mask[..., None])
    f = .02
    pinta(suave(-f, f, .74 - ro), azul)
    pinta(suave(-f, f, .58 - ro), creme)
    pinta(suave(-f, f, .46 - ro), ocre)
    pinta(suave(-f, f, .24 - ro), vinho)
    pinta(suave(-f, f, petala - rc), azul)
    pinta(suave(-f, f, petala * .66 - rc), ocre)
    pinta(suave(-f, f, .15 - rc), creme)
    cor *= (.95 + .05 * ruido(61, 1.4) + .02 * ruido(62, .4) + (r[..., 2] - .5) * .08)[..., None]
    cor = cor * m[..., None] + .55 * (1 - m[..., None])
    return cor, alt * .5, .34 + .05 * ruido(63, 1.5) + (1 - m) * .4


def degrau():
    m, alt, r, am = placas(3, 3, .004, 1.2, 13)
    t = (.5 + .20 * ruido(71, 1.5) + .06 * ruido(72, .4))[am] + (r[..., 2] - .5) * .14
    cor = rampa(t, '#7d553a', '#a0734e', '#bb8f66', '#cfa981')
    pinta = np.clip(ruido(73, .6)[am] - 1.5, 0, 1)
    cor = cor * (1 - .45 * pinta[..., None])
    return cor * m[..., None] + np.array([.36, .30, .25]) * (1 - m[..., None]), alt + ruido(74, 1.8) * .00008, .33 + .05 * ruido(75, 1.4) + (1 - m) * .5


def tecido():
    q = 128
    a, b = (X * q).astype(int), (Y * q).astype(int)
    fu, fv = X * q - a, Y * q - b
    cima = (a + b) % 2
    urd, tra = np.sin(np.pi * fu) ** .6, np.sin(np.pi * fv) ** .6
    h = np.where(cima, urd * (.55 + .45 * np.sin(np.pi * fv)), tra * (.55 + .45 * np.sin(np.pi * fu)))
    grosso = ruido(81, .3, .1, 12) * (cima == 1) + ruido(82, .3, 12, .1) * (cima == 0)
    t = .52 + .28 * (h - .5) + .10 * grosso + .05 * ruido(83, 1.8)
    return rampa(t, '#a9a39b', '#d9d4cc', '#f4f0e9', '#fffdf8'), h * .00045 + ruido(84, 2.4) * .0002, .90 + .04 * grosso * .5


def couro():
    d1, d2, idx = celulas(70, 91)
    e1, e2, _ = celulas(28, 92)
    h = suave(0, .35, d2 - d1) * .6 + suave(0, .3, e2 - e1) * .4
    t = .55 + .18 * (h - .6) + .13 * ruido(93, 2.0) + .04 * ruido(94, .5)
    return rampa(t, '#a58d7b', '#d6c4b5', '#f6ebdf', '#fffaf2'), h * .00028 + ruido(95, 2.4) * .0003, .44 - .10 * h + .05 * ruido(96, 1.8)


def granito():
    rng = np.random.default_rng(6)
    cor = np.zeros((N, N, 3))
    for q, seed, peso in ((44, 101, .45), (90, 102, .35), (190, 103, .20)):
        _, _, idx = celulas(q, seed)
        cor += peso * rampa(rng.random(q * q) ** 1.25, '#17161a', '#4c4844', '#8d8379', '#d9cfc0')[idx]
    return cor * (.96 + .08 * ruido(104, 1.8))[..., None], ruido(105, 2.6) * .00002, .13 + .02 * ruido(106, 1.2)


def folha():
    u, v = np.abs(X - .5) * 2, Y
    nerv = np.exp(-(u / .035) ** 2)
    lat = np.exp(-((((v * 9 - u * 2.2) % 1) - .5) / .06) ** 2) * suave(0, .06, u)
    t = .42 + .16 * ruido(111, 2) + .20 * u + .12 * v
    cor = rampa(t, '#5f7d4c', '#8fae72', '#c3d9a0') * (1 - .16 * lat[..., None]) + nerv[..., None] * .16
    return cor, (-lat * .0015 - nerv * .004 + u * .004), .42 + .06 * ruido(112, 1.6)


def colcha():
    a, b = (X + Y) * 4 % 1, (X - Y) * 4 % 1
    h = (np.sin(np.pi * a) * np.sin(np.pi * b)) ** .5
    costura = np.minimum(np.minimum(a, 1 - a), np.minimum(b, 1 - b))
    ponto = np.exp(-(costura / .018) ** 2) * (np.sin(2 * np.pi * (X - Y) * 40) * .5 + .5)
    fio = ruido(121, .2)
    t = .56 + .22 * h + .03 * fio - .16 * ponto
    return rampa(t, '#8f8a84', '#cfcac3', '#f3efe9', '#fffefb'), h * .0045 + fio * .00006 + ruido(122, 2.2) * .0004, .88


def trico():
    nx, ny = 14, 18
    fu = X * nx % 1
    lado = np.abs(fu - .5) * 2
    fv = (Y * ny + lado * .9) % 1  # pontos em V
    fio = np.sin(np.pi * fv) ** .55 * np.sin(np.pi * np.clip(lado, .04, .98)) ** .45
    torce = np.sin(2 * np.pi * (fv * 3 + fu * 4)) * .08
    t = .20 + .60 * fio + torce + .05 * ruido(131, .5)
    return rampa(t, '#6f6860', '#c2bbb1', '#f1ece4', '#fffcf6'), (fio + torce * .6) * .0024, .93


def tapete():
    """Um desenho só, para o tapete inteiro (2,60 x 1,90 m). Não se repete."""
    cr, te, az, oc, vi = (np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]) for h in ('e9dcc2', 'b5593c', '3a5a6c', 'd39d4a', '6e2f2b'))
    q = 260, 190  # nós do tear, com serrilhado de kilim
    x, y = (X * q[0]).astype(int), (Y * q[1]).astype(int)
    bx, by = np.minimum(x, q[0] - 1 - x), np.minimum(y, q[1] - 1 - y)
    b = np.minimum(bx, by)
    cor = np.broadcast_to(te, (N, N, 3)).copy()
    dx, dy = np.abs((x - 130) // 2 * 2), np.abs((y - 95) // 2 * 2)
    for raio, c in ((86, vi), (78, cr), (66, az), (52, oc), (42, te), (28, cr), (18, vi), (8, oc)):
        cor[dx * .72 + dy < raio] = c
    canto = np.abs(((bx - 34) // 2) * 2) + np.abs(((by - 34) // 2) * 2)
    for raio, c in ((15, cr), (10, az), (5, oc)):
        cor[canto < raio] = c
    for a, z, c in ((0, 4, vi), (4, 7, cr), (7, 21, az), (21, 24, cr), (24, 26, vi)):
        cor[(b >= a) & (b < z)] = c
    s = np.where(by <= bx, x, y)
    fx = np.abs((s % 14) - 7) + np.abs(b - 14) * 1.0
    cor[(b >= 7) & (b < 21) & (fx < 6)] = oc
    cor[(b >= 7) & (b < 21) & (fx < 3)] = vi
    rng = np.random.default_rng(8)
    fila = rng.normal(0, .05, 191)[y]
    tr = np.sin(np.pi * (Y * 380 % 1)) ** .6
    cor = cor * (.90 + fila + .16 * (tr - .5) + .05 * ruido(141, .7) + .04 * ruido(142, 2))[..., None]
    return cor, tr * .0008 + ruido(143, .6) * .0002, .95


def quadros():
    """Atlas 4 x 2 de 512 px: serra, ipê, Zilu, Belinha, casario, folhas, abstrato e café."""
    n = 512
    y, x = np.mgrid[0:n, 0:n] / n
    pega = lambda s, b=1.2, **k: ruido(s, b, n=n, **k)
    papel = 1 + .035 * pega(150, .6)
    out = []
    # 0 serra ao pôr do sol
    im = rampa(y * 1.05, '#f3b878', '#f6cf96', '#e8b58f', '#8fa3b8')
    im = np.where((np.hypot(x - .66, y - .55) < .075)[..., None], np.array([1, .93, .72]), im)
    for k, c in enumerate(('#b98a86', '#8d6f7d', '#5e5a6b', '#3d4a4a')):
        cume = .56 - k * .115 + .055 * np.sin(x * (5 + k * 2.3) + k * 2) + .02 * np.sin(x * 23 + k)
        im = np.where((y < cume)[..., None], rampa(np.clip(cume - y, 0, 1), c, c), im)
    out.append(im)
    # 1 ipê-amarelo
    im = rampa(y, '#c7b07a', '#dfe3d2', '#b9d2dc')
    im = np.where((y < .24 + .015 * np.sin(x * 9))[..., None], rampa(y / .24, '#5f7440', '#93a35a'), im)
    tr = np.abs(x - .5 - .03 * np.sin(y * 9)) < .022 + .03 * np.clip(.28 - y, 0, 1)
    im = np.where((tr & (y > .14) & (y < .6))[..., None], np.array([.32, .22, .17]), im)
    copa = suave(-.02, .05, .27 - np.hypot((x - .5) * .95, (y - .66) * 1.15) + .045 * pega(151, 1.3))
    im = im * (1 - copa[..., None]) + rampa(.5 + .26 * pega(152, .9), '#b9820f', '#efb421', '#ffe06a') * copa[..., None]
    out.append(im)
    # 2 e 3 retratos das donas da casa, feitos na Etapa B
    for nome, a, b in (('ziluzinha_pose', '#7f4f58', '#d9a6a0'), ('bilili_animada', '#3e5f62', '#a9c6b8')):
        img = bpy.data.images.load(str(REPO / f'v2/game/portraits/retrato_{nome}.webp'))
        p = np.empty(n * n * 4, np.float32)
        img.pixels.foreach_get(p)
        p = p.reshape(n, n, 4)
        fundo = rampa(1 - np.hypot(x - .5, y - .55) * 1.3, a, b)
        out.append(fundo * (1 - p[..., 3:]) + p[..., :3] * p[..., 3:])
        bpy.data.images.remove(img)
    # 4 casario colonial
    im = rampa(y, '#e9dcc0', '#b8d0da')
    im = np.where((y < .16)[..., None], rampa(.5 + .2 * pega(153, .8), '#8b8178', '#b3a99c'), im)
    for k, (c, h) in enumerate((('#e8c15b', .60), ('#f1ece0', .70), ('#6f9fae', .56), ('#cf7a5c', .66))):
        a, b = .03 + k * .235, .03 + (k + 1) * .235
        cx = (x - a) / (b - a)
        d = (cx > 0) & (cx < 1)
        im[d & (y > .14) & (y < h)] = rampa(np.array(.5), c, c)
        tel = d & (y >= h) & (y < h + .10 * (1 - np.abs(cx - .5) * 1.5))
        im[tel] = np.array([.62, .30, .20]) * (1 - .18 * (np.sin(cx[tel] * 60) > 0))[..., None]
        for px, y0, y1, w in ((.28, .16, .36, .13), (.72, .24, .36, .11), (.28, h - .17, h - .06, .11), (.72, h - .17, h - .06, .11)):
            im[d & (np.abs(cx - px) < w + .035) & (y > y0 - .008) & (y < y1 + .012)] = (.97, .95, .90)
            im[d & (np.abs(cx - px) < w) & (y > y0) & (y < y1)] = (.24, .36, .38)
    out.append(im)
    # 5 folhas de costela-de-adão
    im = np.broadcast_to(np.array([.95, .92, .85]), (n, n, 3)).copy()
    for ox, oy, g, e, c in ((.46, .16, .25, .62, '#4f7a56'), (.60, .14, -.55, .50, '#7f9f63'), (.40, .14, .85, .46, '#2f5b4b')):
        xx, yy = x - ox, y - oy
        u, v = (xx * np.cos(g) + yy * np.sin(g)) / e, (yy * np.cos(g) - xx * np.sin(g)) / e
        v2 = np.clip(v, 0, 1)
        larg = .42 * np.sin(np.pi * v2 ** .72) * (1 - .32 * (np.sin(v * 38 - np.abs(u) * 9) > .55) * (np.abs(u) > .09))
        mk = suave(-.008, .008, larg - np.abs(u)) * (v > 0) * (v < 1)
        nv = np.exp(-(u / .012) ** 2) * .16
        im = im * (1 - mk[..., None]) + (rampa(.5 + .15 * pega(154, 1.6), c, c) + nv[..., None]) * mk[..., None]
        im = np.where(((np.abs(u) < .008) & (v > -.18) & (v <= 0))[..., None], np.array([.30, .42, .28]), im)
    out.append(im)
    # 6 abstrato
    im = np.broadcast_to(np.array([.93, .88, .79]), (n, n, 3)).copy()
    for cx, cy, r0, c in ((.36, .60, .23, '#c96f4a'), (.63, .42, .27, '#2f5b6b'), (.60, .72, .12, '#e0aa4e')):
        mk = suave(-.004, .004, r0 - np.hypot(x - cx, y - cy))[..., None]
        im = im * (1 - mk * .93) + rampa(.5 + .1 * pega(155), c, c) * mk * .93
    for k in range(3):
        im = np.where((np.abs(y - .16 - k * .035 - .02 * np.sin(x * 5)) < .005)[..., None] & ((x > .15) & (x < .85))[..., None], np.array([.2, .18, .17]), im)
    out.append(im)
    # 7 bule e xícara
    im = rampa(y, '#c98f63', '#efe2cb', '#f3ead8')
    corpo = (np.hypot((x - .40) / .19, (y - .40) / .22) < 1) & (y > .22)
    im = np.where(corpo[..., None], rampa(.35 + (x - .3) * 2, '#234b56', '#3f7482', '#7fb0b6'), im)
    im[(np.abs(x - .40) < .11) & (np.abs(y - .625) < .018)] = (.16, .30, .35)
    im[np.hypot(x - .40, y - .675) < .028] = (.80, .60, .28)
    bico = (np.abs(y - .42 - (x - .58) * 1.4) < .035) & (x > .55) & (x < .68)
    im[bico] = (.19, .38, .44)
    alca = np.abs(np.hypot((x - .20) / .8, y - .42) - .105) < .018
    im[alca & (x < .24)] = (.16, .30, .35)
    xic = (np.abs(x - .74) < .105 - np.clip(.33 - y, 0, 1) * .30) & (y > .22) & (y < .36)
    im[xic] = (.97, .95, .91)
    im[(np.abs(np.hypot(x - .86, y - .295) - .038) < .010) & (x > .845)] = (.97, .95, .91)
    out.append(im)
    cel = [np.clip(a * papel[..., None], 0, 1) for a in out]
    atlas = np.vstack([np.hstack(cel[4:]), np.hstack(cel[:4])])  # linha 0 da imagem fica embaixo
    return atlas, np.zeros(atlas.shape[:2]), .55


TODAS = (piso_ceramica, assoalho, madeira, reboco, azulejo, ladrilho, degrau, tecido, couro, granito, folha, colcha, trico, tapete, quadros)

if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1:]
    saida = Path(args[0]).resolve()
    saida.mkdir(parents=True, exist_ok=True)
    for f in TODAS:
        if not args[1:] or f.__name__ in args[1:]:
            cor, alt, rug = f()
            grava(saida, f.__name__, cor, alt, rug, METROS[f.__name__], lado=512 if f.__name__ == 'folha' else cor.shape[1])
            print('textura', f.__name__, flush=True)
