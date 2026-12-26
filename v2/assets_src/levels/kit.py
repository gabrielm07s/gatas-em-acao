"""Kit de modelagem dos cenários (Blender 4.5, sem interface).

As peças são descritas nos eixos do jogo: metros, +Y para cima, frente em +Z. A troca para os eixos do Blender
acontece só em Peca.objeto(). Cada peça vira triângulos com normal própria, UV em metros e cor de vértice linear.
"""
import contextlib
import math
import sys
from pathlib import Path

import bpy
import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).parent))
from texturas import METROS  # noqa: E402

PI, TAU = math.pi, math.tau
rng = np.random.default_rng(77)
rr = lambda a, b: float(rng.uniform(a, b))


def linear(h):
    """'#rrggbb' ou (r, g, b) sRGB para linear."""
    c = np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]) if isinstance(h, str) else np.asarray(h, float)
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


def gira(rx=0, ry=0, rz=0):
    cx, sx, cy, sy, cz, sz = math.cos(rx), math.sin(rx), math.cos(ry), math.sin(ry), math.cos(rz), math.sin(rz)
    X = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
    Y = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    Z = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    return Y @ X @ Z


# ---------- geometria: (vértices, triângulos, uv por canto em metros, normal por canto) ----------

def normais(v, f, ang=40):
    """Normal suave por canto, que só mistura faces com menos de `ang` graus entre si."""
    p = v[f]
    n = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])  # o comprimento já pesa pela área
    u = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    _, vid = np.unique(np.round(v, 5), axis=0, return_inverse=True)
    canto = vid.ravel()[f].ravel()
    face = np.repeat(np.arange(len(f)), 3)
    ordem = np.argsort(canto, kind='stable')
    _, ini, qtd = np.unique(canto[ordem], return_index=True, return_counts=True)
    a = np.repeat(ordem, np.repeat(qtd, qtd))
    base = np.repeat(ini, qtd * qtd)
    dentro = np.arange(len(a)) - np.repeat(np.cumsum(qtd * qtd) - qtd * qtd, qtd * qtd)
    b = ordem[base + dentro % np.repeat(qtd, qtd * qtd)]
    ok = (u[face[a]] * u[face[b]]).sum(1) > math.cos(math.radians(ang))
    out = np.zeros((len(canto), 3))
    np.add.at(out, a[ok], n[face[b[ok]]])
    out /= np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-12)
    return out.reshape(-1, 3, 3)


def geo(v, f, uv, n=None, ang=40, fechado=False):
    v, f = np.asarray(v, float), np.asarray(f, int)
    p = v[f]
    area = np.linalg.norm(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]), axis=1)
    bom = area > 1e-10
    f, uv = f[bom], np.asarray(uv, float)[bom]
    n = None if n is None else n[bom]
    if fechado:
        q = v[f] - v.mean(0)
        if np.einsum('ij,ij->', q[:, 0], np.cross(q[:, 1], q[:, 2])) < 0:
            f, uv = f[:, ::-1], uv[:, ::-1]
    return v, f, uv, normais(v, f, ang) if n is None else n


def malha(P, UV, ang=60, fecha_u=False, vira=False):
    """Grade de pontos (linhas, colunas, 3)."""
    r, c = P.shape[:2]
    i = np.arange(r * c).reshape(r, c)
    q = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4)
    f = np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]])
    if vira:
        f = f[:, ::-1]
    uv = UV.reshape(-1, 2)[f]
    return geo(P.reshape(-1, 3), f, uv, ang=ang)


def junta(*gs):
    v, f, uv, n, k = [], [], [], [], 0
    for g in gs:
        v.append(g[0]); f.append(g[1] + k); uv.append(g[2]); n.append(g[3])
        k += len(g[0])
    return tuple(np.concatenate(x) for x in (v, f, uv, n))


def move(g, x=0, y=0, z=0, rx=0, ry=0, rz=0, s=1):
    R = gira(rx, ry, rz)
    return (g[0] * s) @ R.T + (x, y, z), g[1], g[2], g[3] @ R.T


def _eixo(meia, r, s, div):
    """Coordenadas de uma face da caixa: centro interno e tangente do ângulo, do canto ao meio."""
    t = np.tan(np.linspace(-PI / 4, 0, s + 1)) if r else np.zeros(1)
    meio = np.linspace(-1, 1, div + 2)[1:-1] * (meia - r)
    return (np.concatenate([np.full(len(t), -(meia - r)), meio, np.full(len(t), meia - r)]),
            np.concatenate([t, np.zeros(len(meio)), -t[::-1]]))


def caixa(w, h, d, r=.01, s=1, div=0, fofo=0, fio=None, amassa=0):
    """Caixa de cantos arredondados, base em y = 0. fofo: quanto cada face estufa. fio: eixo do veio (0, 1 ou 2)."""
    m = np.array([w, h, d]) / 2
    r = min(r, m.min() * .98)
    fio = int(np.argmax(m)) if fio is None else fio
    off = rng.uniform(0, 1, 2)
    gs = []
    for e in range(3):
        a, b = (e + 1) % 3, (e + 2) % 3
        ca, ta = _eixo(m[a], r, s, div)
        cb, tb = _eixo(m[b], r, s, div)
        for lado in (-1, 1):
            P, D = np.zeros((len(cb), len(ca), 3)), np.zeros((len(cb), len(ca), 3))
            D[..., e], D[..., a], D[..., b] = lado, ta[None], tb[:, None]
            D /= np.linalg.norm(D, axis=2, keepdims=True)
            P[..., e], P[..., a], P[..., b] = lado * (m[e] - r), ca[None], cb[:, None]
            P += D * r
            if fofo:
                k = np.clip(1 - (P[..., a] / m[a]) ** 2, 0, 1) * np.clip(1 - (P[..., b] / m[b]) ** 2, 0, 1)
                P[..., e] += lado * (fofo if np.isscalar(fofo) else fofo[e]) * k ** .6
            ea, eb = (a, b) if fio != a else (b, a)  # v segue o veio
            UV = np.stack([P[..., ea], P[..., eb]], -1) + off
            gs.append((P, UV, lado < 0))
    if fofo or amassa:
        # uma malha só, para as normais fecharem nas quinas
        v, f, uv, k = [], [], [], 0
        for P, UV, inv in gs:
            g = malha(P, UV, vira=inv)
            v.append(g[0]); f.append(g[1] + k); uv.append(g[2]); k += len(g[0])
        v = np.concatenate(v)
        if amassa:
            fz = rng.uniform(0, TAU, 6)
            q = v / max(m)
            onda = (np.sin(q[:, 0] * 7 + fz[0] + 2 * np.sin(q[:, 2] * 4 + fz[1])) + np.sin(q[:, 2] * 9 + fz[2] + q[:, 1] * 6)
                    + .6 * np.sin(q[:, 0] * 15 + q[:, 2] * 11 + fz[3])) / 2.6
            v = v + v / np.maximum(np.linalg.norm(v / m, axis=1, keepdims=True), .3) / m * amassa * onda[:, None]
        g = geo(v, np.concatenate(f), np.concatenate(uv), ang=80)
    else:
        partes = []
        for P, UV, inv in gs:
            c = np.clip(P, -(m - r), m - r)
            n = P - c
            comp = np.linalg.norm(n, axis=2, keepdims=True)
            pl = malha(P, UV, vira=inv)
            if r > 0:
                n = (n / np.maximum(comp, 1e-12)).reshape(-1, 3)[pl[1]]
                partes.append((pl[0], pl[1], pl[2], n))
            else:
                partes.append(pl)
        g = junta(*partes)
    return g[0] + (0, h / 2, 0), g[1], g[2], g[3]


def contorno(w, d, rc=0, n=6, e=None):
    """Contorno anti-horário visto de cima: retângulo de cantos redondos ou superelipse de expoente e."""
    if e:
        t = np.linspace(0, TAU, n * 4, endpoint=False)
        c, s = np.cos(t), np.sin(t)
        return np.stack([np.sign(c) * np.abs(c) ** e * w / 2, np.sign(s) * np.abs(s) ** e * d / 2], -1)
    rc = min(rc, w / 2 * .999, d / 2 * .999)
    t = np.linspace(0, PI / 2, n)
    out = []
    for k, (sx, sz) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        out.append(np.stack([sx * (w / 2 - rc) + rc * np.cos(t + k * PI / 2), sz * (d / 2 - rc) + rc * np.sin(t + k * PI / 2)], -1))
    return np.concatenate(out)


def casca(aneis, ang=40, tampa0=True, tampa1=True, deita=False, inverte=False):
    """Liga anéis de mesmo número de pontos (n, 3). Tampa as pontas com leque. deita: o veio corre ao longo do anel."""
    A = np.stack(aneis)
    A = np.concatenate([A, A[:, :1]], 1)
    per = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(A.max(0) * 0 + A[len(A) // 2], axis=0), axis=1))])
    alt = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(A, axis=0), axis=2).mean(1))])
    off = rng.uniform(0, 1, 2)
    UV = np.stack(np.broadcast_arrays(per[None], alt[:, None]), -1) + off
    if deita:
        UV = UV[..., ::-1]
    r, c = A.shape[:2]
    i = np.arange(r * c).reshape(r, c)
    q = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4)
    v = [A.reshape(-1, 3)]
    f = [np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]])]
    uv = [UV.reshape(-1, 2)[f[0]]]
    k = r * c
    for liga, anel, sinal in ((tampa0, A[0, :-1], 1), (tampa1, A[-1, :-1], -1)):
        if liga:
            n = len(anel)
            j = np.arange(n)
            t = np.stack([np.full(n, n), (j + 1) % n, j], -1)[:, ::sinal]
            pts = np.vstack([anel, anel.mean(0)])
            plano = pts[:, [0, 2]] if np.ptp(pts[:, 1]) < 1e-3 or np.ptp(pts[:, 0]) + np.ptp(pts[:, 2]) > np.ptp(pts[:, 1]) * 2 else pts[:, [0, 1]]
            if np.ptp(plano[:, 0]) > np.ptp(plano[:, 1]):
                plano = plano[:, ::-1]
            v.append(pts); f.append(t + k); uv.append(plano[t] + off)
            k += n + 1
    g = geo(np.concatenate(v), np.concatenate(f), np.concatenate(uv), ang=ang, fechado=True)
    return (g[0], g[1][:, ::-1], g[2][:, ::-1], -g[3][:, ::-1]) if inverte else g


def anel(w, d, y, rc=0, n=6, e=None, x=0, z=0):
    c = contorno(w, d, rc, n, e)
    return np.stack([c[:, 0] + x, np.full(len(c), y), c[:, 1] + z], -1)


def tampo(w, h, d, rc=.03, r=.006, n=6, s=2):
    """Placa de cantos redondos na planta e quina quebrada."""
    q = [(r * (1 - math.sin(t)), r * (1 - math.cos(t))) for t in np.linspace(0, PI / 2, s + 1)]
    an = [anel(w - 2 * a, d - 2 * a, b, max(rc - a, .0005), n) for a, b in q]
    an += [anel(w - 2 * a, d - 2 * a, h - b, max(rc - a, .0005), n) for a, b in q[::-1]]
    return casca(an, ang=50, deita=True)


def torno(perfil, n=20, ang=38, liso=0):
    """Gira o perfil [(raio, y)...] em volta de Y. liso: pontos extras por trecho, em curva suave."""
    p = np.array(perfil, float)
    if liso:
        p = curva(p, liso)
    t = np.linspace(0, TAU, n + 1)
    P = np.stack([p[:, 0:1] * np.cos(t), np.repeat(p[:, 1:2], n + 1, 1), p[:, 0:1] * np.sin(t)], -1)
    alt = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    UV = np.stack(np.broadcast_arrays(t[None] * max(p[:, 0].max(), .01), alt[:, None]), -1) + rng.uniform(0, 1, 2)
    g = malha(P, UV, ang=ang)
    c = g[0].mean(0)
    # fora = longe do eixo no primeiro trecho que sobe
    q = g[0][g[1]]
    vol = np.einsum('ij,ij->', q[:, 0] - c, np.cross(q[:, 1] - c, q[:, 2] - c))
    return g if vol > 0 else (g[0], g[1][:, ::-1], g[2][:, ::-1], -g[3][:, ::-1])


def curva(p, k):
    """Catmull-Rom com k pontos por trecho."""
    p = np.asarray(p, float)
    q = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    out = []
    for i in range(1, len(q) - 2):
        for t in np.arange(k) / k:
            a, b, c, d = q[i - 1:i + 3]
            out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return np.vstack(out + [p[-1]])


def tubo(pts, r=.01, n=8, k=4, ponta=True):
    """Tubo ao longo de uma curva. r pode variar por ponto."""
    p = curva(pts, k) if k > 1 else np.asarray(pts, float)
    r = np.interp(np.linspace(0, 1, len(p)), np.linspace(0, 1, len(np.atleast_1d(r))), np.atleast_1d(r))
    t = np.gradient(p, axis=0)
    t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-9)
    a = np.array([0, 1, 0]) if abs(t[0][1]) < .9 else np.array([1, 0, 0])
    u = np.cross(t[0], a); u /= np.linalg.norm(u)
    ang = np.linspace(0, TAU, n, endpoint=False)
    aneis = []
    for i in range(len(p)):
        u = u - t[i] * (u @ t[i]); u /= np.linalg.norm(u)
        w = np.cross(t[i], u)
        aneis.append(p[i] + r[i] * (np.cos(ang)[:, None] * u + np.sin(ang)[:, None] * w))
    return casca(aneis, ang=50, tampa0=ponta, tampa1=ponta)


def cil(r0, r1, h, n=16, ch=.002):
    """Cilindro ou cone com quina quebrada. r0 embaixo, r1 em cima."""
    ch = min(ch, h * .3, max(r0, r1) * .4)
    return torno([(0, 0), (max(r0 - ch, 0), 0), (r0, ch), (r1, h - ch), (max(r1 - ch, 0), h), (0, h)], n)


def esfera(r, n=14, m=8, sy=1):
    t = np.linspace(-PI / 2, PI / 2, m)
    return torno([(max(r * math.cos(a), 0), r * sy * math.sin(a)) for a in t], n, ang=80)


def toro(R, r, n=24, m=8):
    t = np.linspace(0, TAU, n, endpoint=False)
    return tubo(np.stack([R * np.cos(t), 0 * t, R * np.sin(t)], -1)[np.r_[0:n, 0]], r, m, 1, ponta=False)


def perfilado(perfil, comp, ang=25, tampa=True):
    """Moldura: perfil [(z, y)...] fechado, esticado em X, centrado. O veio corre ao longo do comprimento."""
    p = np.array(perfil, float)
    q = np.vstack([p, p[:1]])
    per = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))])
    P = np.stack([np.stack([np.full(len(q), x), q[:, 1], q[:, 0]], -1) for x in (-comp / 2, comp / 2)])
    UV = np.stack([np.stack([per, np.full(len(q), x)], -1) for x in (0, comp)]) + rng.uniform(0, 1, 2)
    i = np.arange(2 * len(q)).reshape(2, -1)
    f = np.concatenate([np.stack([i[0, :-1], i[0, 1:], i[1, 1:]], -1), np.stack([i[0, :-1], i[1, 1:], i[1, :-1]], -1)])
    v, uv = P.reshape(-1, 3), UV.reshape(-1, 2)[f]
    if tampa:
        m = len(p)
        tri = np.array([[0, j, j + 1] for j in range(1, m - 1)])
        f = np.concatenate([f, tri[:, ::-1] + i[0, 0], tri + i[1, 0]])
        uv = np.concatenate([uv, p[tri[:, ::-1]], p[tri]])
    return geo(v, f, uv, ang=ang, fechado=True)


def almofada(w, h, d, n=12, canto=.10, amassa=.006, vivo=0):
    """Almofada costurada nas bordas: fofa no meio, com pontas e pregas. Centro em y = h / 2."""
    t = np.sin(np.linspace(-1, 1, n) * PI / 2)
    U, V = np.meshgrid(t, t)
    enc = 1 - canto * (1 - np.abs(U) ** 2) * np.abs(V) ** 3, 1 - canto * (1 - np.abs(V) ** 2) * np.abs(U) ** 3
    X, Z = U * enc[1] * w / 2, V * enc[0] * d / 2
    H = (np.clip(1 - U ** 4, 0, 1) * np.clip(1 - V ** 4, 0, 1)) ** .5
    fz = rng.uniform(0, TAU, 4)
    raio = np.arctan2(V, U)
    prega = np.sin(raio * 9 + fz[0]) * np.hypot(U, V) ** 2 * H * amassa + np.sin(U * 4 + fz[1]) * np.sin(V * 3 + fz[2]) * H * amassa * .7
    UV = np.stack([X, Z], -1) + rng.uniform(0, 1, 2)
    gs = []
    for s in (1, -1):
        gs.append((np.stack([X, h / 2 + s * (H * h / 2) + prega * (s > 0), Z], -1), UV, s > 0))
    a, b = malha(*gs[0][:2], vira=True), malha(*gs[1][:2])
    g = geo(np.vstack([a[0], b[0]]), np.vstack([a[1], b[1] + len(a[0])]), np.vstack([a[2], b[2]]), ang=75, fechado=True)
    if vivo:
        borda = np.concatenate([np.stack([X, 0 * X + h / 2, Z], -1)[x] for x in ((0, slice(None, -1)), (slice(None, -1), -1), (-1, slice(None, 0, -1)), (slice(None, 0, -1), 0))])
        g = junta(g, tubo(borda[np.r_[0:len(borda), 0]], vivo, 5, 1, ponta=False))
    return g


def pano(caminho, larg, nl=10, onda=.008, k=4, esp=0, seed=0):
    """Tecido que acompanha o caminho [(x, y)...] e tem `larg` em Z. As pontas ondulam mais."""
    p = curva(np.asarray(caminho, float), k)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    t = np.gradient(p, axis=0)
    t /= np.linalg.norm(t, axis=1, keepdims=True)
    nrm = np.stack([-t[:, 1], t[:, 0]], -1)
    z = np.linspace(-.5, .5, nl)
    f = np.random.default_rng(seed).uniform(0, TAU, 4)
    livre = np.clip(np.abs(s / s[-1] - .5) * 2, 0, 1) ** 2
    o = onda * (np.sin(z[None] * 17 + f[0] + s[:, None] * 5) + .6 * np.sin(z[None] * 31 + f[1])) * (.25 + livre[:, None])
    P = np.stack([p[:, 0:1] + nrm[:, 0:1] * (o + esp), p[:, 1:2] + nrm[:, 1:2] * (o + esp),
                  z[None] * larg * (1 + .03 * np.sin(s[:, None] * 6 + f[2])) + .01 * np.sin(s[:, None] * 9 + f[3])], -1)
    UV = np.stack(np.broadcast_arrays(z[None] * larg, s[:, None]), -1)
    return malha(P, UV, ang=80)


def coberta(w, l, alto, queda, pe=True, nx=26, nz=22, fofo=.012, seed=0, cabeca=.0):
    """Edredom: cobre um colchão w x l com topo em y = alto, cai pelos lados e, se pe, também em +Z."""
    f = np.random.default_rng(seed).uniform(0, TAU, 8)
    r = .055
    a = np.concatenate([np.linspace(-w / 2 - queda, -w / 2 - .001, 7), np.linspace(-w / 2 + r * .3, w / 2 - r * .3, nx), np.linspace(w / 2 + .001, w / 2 + queda, 7)])
    b = np.concatenate([np.linspace(-l / 2 + cabeca, l / 2 - r * .3, nz), np.linspace(l / 2 + .001, l / 2 + queda, 7) if pe else []])
    A, B = np.meshgrid(a, b)
    ox, oz = np.maximum(np.abs(A) - w / 2, 0), np.maximum(B - l / 2, 0)
    dr = np.hypot(ox, oz)
    dx, dz = np.where(dr > 0, ox / np.maximum(dr, 1e-6), 0) * np.sign(A), np.where(dr > 0, oz / np.maximum(dr, 1e-6), 0)
    corre = B * (np.abs(dx) > .5) + A * (np.abs(dz) > .5)
    dobra = (np.sin(corre * 13 + f[0]) + .6 * np.sin(corre * 23 + f[1]) + .5 * np.sin(np.arctan2(oz, ox) * 5)) * .013 * np.clip(dr / queda, 0, 1)
    sai = np.where(dr > 0, .012 + .022 * np.clip(dr / queda, 0, 1) + dobra, 0)
    dentro = np.clip(1 - (np.abs(A) / (w / 2)) ** 6, 0, 1) * np.clip(1 - np.clip(B / (l / 2), 0, 1) ** 8 * pe, 0, 1)
    ruga = (np.sin(A * 9 + f[2] + 2 * np.sin(B * 3 + f[3])) * np.sin(B * 6 + f[4]) + .5 * np.sin(A * 17 + B * 9 + f[5])) * .005
    Y = alto + fofo * dentro ** .5 + ruga * dentro - dr * .99 - .02 * (1 - dentro ** .4) * (dr == 0)
    P = np.stack([np.clip(A, -w / 2, w / 2) + dx * sai, Y, np.minimum(B, l / 2) + dz * sai], -1)
    return malha(P, np.stack([A, B], -1), ang=80, vira=True)


def folha_planta(comp, larg, cai, n=6, dobra=.35):
    """Uma folha que nasce na origem, sobe em +Z e verga. UV de 0 a 1 na folha inteira."""
    v = np.linspace(0, 1, n)
    u = np.array([-1, -.5, 0, .5, 1])
    ang = .95 - v * cai
    dy, dz = np.sin(ang) * comp / (n - 1), np.cos(ang) * comp / (n - 1)
    y, z = np.cumsum(dy) - dy[0], np.cumsum(dz) - dz[0]
    lw = larg / 2 * np.sin(PI * np.clip(v, .02, 1) ** .75) ** .8 + .002
    P = np.stack([u[None] * lw[:, None], y[:, None] + np.abs(u[None]) * lw[:, None] * dobra, z[:, None] + 0 * u[None]], -1)
    return malha(P, np.stack(np.broadcast_arrays(u[None] * .5 + .5, v[:, None]), -1), ang=80, vira=True)


# ---------- montagem ----------

COLISORES = {}  # nome: caixas (x0, y0, z0, x1, y1, z1) no mundo

class Peca:
    """Junta peças de vários materiais num objeto só."""

    def __init__(self, nome):
        self.nome, self.p, self.M, self.T = nome, {}, np.eye(3), np.zeros(3)

    @contextlib.contextmanager
    def em(self, x=0, y=0, z=0, r=0, rx=0, ry=0, rz=0):
        """Muda a origem. r em quartos de volta: 1 vira a frente para +X, 2 para -Z e 3 para -X."""
        M, T = self.M, self.T
        self.T = T + M @ np.array([x, y, z], float)
        self.M = M @ gira(rx, ry + r * PI / 2, rz)
        yield self
        self.M, self.T = M, T

    def add(self, mat, cor, g, x=0, y=0, z=0, rx=0, ry=0, rz=0, s=1, varia=.05, uv=None):
        R = self.M @ gira(rx, ry, rz)
        s = np.broadcast_to(np.asarray(s, float), 3)
        n = g[3] / s
        n = n / np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-12)
        k = (uv or 1) / METROS.get(mat, 1)
        c = linear(cor) * (1 + rng.uniform(-varia, varia))
        self.p.setdefault(mat, []).append(((g[0] * s) @ R.T + self.M @ np.array([x, y, z], float) + self.T, g[1], g[2] * k, n @ R.T, np.clip(c, 0, 1)))
        return self

    def cx(self, mat, cor, x, y, z, w, h, d, r=.008, s=1, **k):
        """Caixa com base em y, centrada em x e z."""
        so_caixa = {q: k.pop(q) for q in ('div', 'fofo', 'fio', 'amassa') if q in k}
        return self.add(mat, cor, caixa(w, h, d, r, s, **so_caixa), x, y, z, **k)

    def solido(self, nome, x, y, z, w, h, d):
        """Colisor em caixa, base em y. O mesmo nome mais de uma vez vira um colisor com várias caixas."""
        a = self.M @ np.array([x - w / 2, y, z - d / 2]) + self.T
        b = self.M @ np.array([x + w / 2, y + h, z + d / 2]) + self.T
        COLISORES.setdefault(nome, []).append((*np.minimum(a, b).round(4), *np.maximum(a, b).round(4)))

    def tris(self):
        return sum(len(g[1]) for l in self.p.values() for g in l)

    def objeto(self, origem=(0, 0, 0), pai=None):
        mats = list(self.p)
        gs = [(i, g) for i, m in enumerate(mats) for g in self.p[m]]
        v = np.concatenate([g[0] for _, g in gs]) - np.array(origem, float)
        base = np.cumsum([0] + [len(g[0]) for _, g in gs])
        f = np.concatenate([g[1] + b for (_, g), b in zip(gs, base)])
        uv = np.concatenate([g[2] for _, g in gs]).reshape(-1, 2)
        n = np.concatenate([g[3] for _, g in gs]).reshape(-1, 3)
        cor = np.repeat(np.array([g[4] for _, g in gs]), [len(g[1]) * 3 for _, g in gs], 0)
        im = np.repeat([i for i, _ in gs], [len(g[1]) for _, g in gs])
        ax = lambda a: np.stack([a[:, 0], -a[:, 2], a[:, 1]], -1)  # eixos do jogo para os do Blender
        me = bpy.data.meshes.new(self.nome)
        me.vertices.add(len(v)); me.loops.add(len(f) * 3); me.polygons.add(len(f))
        me.vertices.foreach_set('co', ax(v).astype(np.float32).ravel())
        me.loops.foreach_set('vertex_index', f.astype(np.int32).ravel())
        me.polygons.foreach_set('loop_start', np.arange(0, len(f) * 3, 3, dtype=np.int32))
        me.polygons.foreach_set('loop_total', np.full(len(f), 3, np.int32))
        me.polygons.foreach_set('material_index', im.astype(np.int32))
        me.uv_layers.new(name='UVMap').data.foreach_set('uv', uv.astype(np.float32).ravel())
        c = me.color_attributes.new('Cor', 'FLOAT_COLOR', 'CORNER')
        c.data.foreach_set('color', np.hstack([cor, np.ones((len(cor), 1))]).astype(np.float32).ravel())
        me.color_attributes.active_color = c
        for m in mats:
            me.materials.append(bpy.data.materials.get(m) or bpy.data.materials.new(m))
        me.update()
        me.validate(clean_customdata=False)
        me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool))
        me.normals_split_custom_set(ax(n).astype(np.float32))
        ob = bpy.data.objects.new(self.nome, me)
        o = np.array(origem, float)
        ob.location = (o[0], -o[2], o[1])
        bpy.context.scene.collection.objects.link(ob)
        if pai:
            ob.parent = pai
        return ob


def colisor(nome, caixas, tipo='convcolonly', inclinado=None):
    """Caixas (x0, y0, z0, x1, y1, z1) ou um prisma de 8 cantos num objeto só de colisão."""
    v, f = [], []
    quad = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    for b in ([inclinado] if inclinado is not None else caixas):
        k = len(v)
        v += list(b) if inclinado is not None else [(b[0 if i & 1 == 0 else 3], b[1 if i & 2 == 0 else 4], b[2 if i & 4 == 0 else 5]) for i in range(8)]
        f += [[k + i for i in q] for q in quad]
    me = bpy.data.meshes.new(f'{nome}-{tipo}')
    me.from_pydata([(x, -z, y) for x, y, z in v], [], f)
    me.update()
    # normais para fora: o Jolt usa a face da frente da malha côncava
    import bmesh
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(f'{nome}-{tipo}', me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def exporta(caminho, objetos):
    """GLB sem imagens: os materiais são os .tres do Godot, casados pelo nome."""
    bpy.ops.object.select_all(action='DESELECT')
    for o in objetos:
        o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=str(caminho), export_format='GLB', use_selection=True, export_yup=True, export_apply=False,
                              export_animations=False, export_skins=False, export_morph=False, export_image_format='NONE',
                              export_vertex_color='ACTIVE', export_all_vertex_colors=False, export_normals=True, export_tangents=False)


if __name__ == '__main__':  # autoteste: toda peça fechada precisa apontar para fora
    for nome, g in dict(caixa=caixa(1, 2, 3, .1, 2), fofa=caixa(1, .3, 1, .08, 3, 3, .02), tampo=tampo(1, .05, 2), torno=torno([(0, 0), (1, 0), (1, 1), (0, 1)]),
                        cil=cil(.2, .1, 1), esfera=esfera(1), toro=toro(1, .1), tubo=tubo([(0, 0, 0), (0, 1, 0), (1, 1, 0)], .1),
                        moldura=perfilado([(0, 0), (.02, 0), (.02, .08), (0, .1)], 2), almofada=almofada(.4, .15, .4)).items():
        p = g[0][g[1]]
        fn = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
        vol = np.einsum('ij,ij->', p[:, 0], np.cross(p[:, 1], p[:, 2])) / 6
        assert vol > 0, f'{nome}: normal para dentro ({vol})'
        assert ((fn * g[3].mean(1)).sum(1) > -1e-9).mean() > .97, f'{nome}: normal contra a face'
        print('kit', nome, len(g[1]), 'triângulos, volume', round(float(vol), 4))
