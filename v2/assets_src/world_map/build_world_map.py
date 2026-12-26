"""Diorama do Mapa da Vizinhança, gerado por script e exportado em GLB (PC e celular).

Uso: blender -b --factory-startup --python v2/assets_src/world_map/build_world_map.py
As casas saem de specs/data/levels.json: posição em map_node, desenho pelo map_node.icon
(ícone desconhecido vira uma casinha genérica). Cada casa é um nó com o id da fase.
"""
import json
import math
import random
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.stdout.reconfigure(encoding='utf8')
REPO = Path(__file__).resolve().parents[3]
OUT = REPO / 'v2/game/world_map'
LEVELS = sorted(json.loads((REPO / 'specs/data/levels.json').read_text(encoding='utf8'))['levels'], key=lambda l: l['order'])
MAP_W, MAP_H = 34.0, 22.0  # o mesmo MAPA de v2/game/world_map/world_map.gd
CHAO = (-19.5, -12.5, 22.5, 14.0)  # x0, y0, x1, y1: sobra à direita e ao fundo para casas novas
LOTES = [(0.50, 0.11), (0.99, 0.20), (0.36, 0.93)]  # terrenos vagos, nas coordenadas do mapa
DETALHE = 1.0  # 1 = PC, 0 = celular


def no_mapa(u, v):
    return Vector(((u - .5) * MAP_W, (.5 - v) * MAP_H, 0))


def seg(pc, cel):
    return pc if DETALHE else cel


def linear(hexa):
    c = [int(hexa[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c]


def mistura(a, b, t):
    t = min(max(t, 0), 1)
    return [x + (y - x) * t for x, y in zip(a, b)]


def cor(c, v=0.0):
    """Hex ou RGB linear, com variação v de brilho."""
    c = linear(c) if isinstance(c, str) else c
    k = 1 + random.uniform(-v, v)
    return [min(x * k, 1) for x in c]


class Malha:
    """Acumula polígonos com material e cor de vértice. Um Malha vira um objeto."""

    def __init__(self, nome, ancora=(0, 0, 0), giro=0.0, ao=True):
        self.nome, self.ancora, self.ao = nome, Vector(ancora), ao
        self.xf = Matrix.Rotation(math.radians(giro), 4, 'Z')
        self.v, self.f, self.mat, self.col, self.uv, self.liso = [], [], [], [], [], []
        self.mats = []

    def poli(self, pts, mat, c, centro=None, liso=False, cores=None):
        pts = [self.xf @ Vector(p) for p in pts]
        n = Vector()
        for i, p in enumerate(pts):
            q = pts[(i + 1) % len(pts)]
            n += Vector(((p.y - q.y) * (p.z + q.z), (p.z - q.z) * (p.x + q.x), (p.x - q.x) * (p.y + q.y)))
        if n.length < 1e-9:
            return
        if centro is not None and n.dot(sum(pts, Vector()) / len(pts) - self.xf @ Vector(centro)) < 0:
            pts.reverse()
            cores = cores[::-1] if cores else None
            n.negate()
        a = max(range(3), key=lambda i: abs(n[i]))  # projeção em caixa, em metros
        i0 = len(self.v)
        self.v += pts
        self.f.append(list(range(i0, i0 + len(pts))))
        if mat not in self.mats:
            self.mats.append(mat)
        self.mat.append(self.mats.index(mat))
        self.liso.append(liso)
        for k, p in enumerate(pts):
            sombra = min(.66 + p.z * .42, 1) if self.ao else 1  # oclusão falsa junto ao chão
            self.col.append([x * sombra for x in (cores[k] if cores else c)] + [1])
            self.uv.append(((p.y if a == 0 else p.x), (p.y if a == 2 else p.z)))

    def caixa(self, x, y, z, sx, sy, sz, mat, c, b=.04, giro=0.0):
        """Caixa chanfrada com a base em z."""
        h = Vector((sx / 2, sy / 2, sz / 2))
        o = Vector((x, y, z + sz / 2))
        r = Matrix.Rotation(math.radians(giro), 3, 'Z')
        b = min(b, min(h) * .45) if DETALHE else 0

        def p(s, eixo):
            return o + r @ Vector([s[i] * (h[i] - (0 if i == eixo else b)) for i in range(3)])

        cantos = [(i, j, k) for i in (-1, 1) for j in (-1, 1) for k in (-1, 1)]
        for a in range(3):
            u, w = [i for i in range(3) if i != a]
            for sinal in (-1, 1):
                q = []
                for su, sw in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                    s = [0, 0, 0]
                    s[a], s[u], s[w] = sinal, su, sw
                    q.append(p(s, a))
                self.poli(q, mat, c, centro=o)
        if not b:
            return
        for e in range(3):
            i, j = [a for a in range(3) if a != e]
            for si in (-1, 1):
                for sj in (-1, 1):
                    s1, s2 = [0, 0, 0], [0, 0, 0]
                    s1[i] = s2[i] = si
                    s1[j] = s2[j] = sj
                    s1[e], s2[e] = -1, 1
                    self.poli([p(s1, i), p(s2, i), p(s2, j), p(s1, j)], mat, c, centro=o)
        for s in cantos:
            self.poli([p(s, 0), p(s, 1), p(s, 2)], mat, c, centro=o)

    def haste(self, a, b, r0, r1, mat, c, n=8, tampa=True):
        """Cilindro ou cone entre dois pontos."""
        a, b = Vector(a), Vector(b)
        eixo = (b - a).normalized()
        u = eixo.orthogonal().normalized()
        w = eixo.cross(u)
        aneis = [[p + (u * math.cos(t) + w * math.sin(t)) * r for t in (2 * math.pi * i / n for i in range(n))]
                 for p, r in ((a, r0), (b, r1))]
        meio = (a + b) / 2
        for i in range(n):
            j = (i + 1) % n
            self.poli([aneis[0][i], aneis[0][j], aneis[1][j], aneis[1][i]], mat, c, centro=meio, liso=n > 6)
        if tampa:
            for anel, r in zip(aneis, (r0, r1)):
                if r > 1e-4:
                    self.poli(anel, mat, c, centro=meio)

    def cil(self, x, y, z, r0, r1, h, mat, c, n=10):
        self.haste((x, y, z), (x, y, z + h), r0, r1, mat, c, n)

    def bolha(self, centro, raio, mat, c, sub=None, ruido=.16):
        o = Vector(centro)
        verts, faces = ICO[seg(2, 1) if sub is None else sub]
        r = Vector((raio,) * 3 if isinstance(raio, (int, float)) else raio)
        desl = [1 + random.uniform(-ruido, ruido) for _ in verts]
        pts = [o + Vector((v.x * r.x, v.y * r.y, v.z * r.z)) * d for v, d in zip(verts, desl)]
        claro = [[x * (.78 + .3 * (v.z + 1) / 2) for x in c] for v in verts]
        for f in faces:
            self.poli([pts[i] for i in f], mat, c, centro=o, liso=True, cores=[claro[i] for i in f])

    def objeto(self, materiais):
        me = bpy.data.meshes.new(self.nome)
        me.from_pydata([tuple(p) for p in self.v], [], self.f)
        for m in self.mats:
            me.materials.append(materiais[m])
        me.polygons.foreach_set('material_index', self.mat)
        me.polygons.foreach_set('use_smooth', self.liso)
        me.uv_layers.new(name='UVMap').data.foreach_set('uv', np.array(self.uv, 'f').ravel())
        me.color_attributes.new('Col', 'FLOAT_COLOR', 'CORNER').data.foreach_set('color', np.array(self.col, 'f').ravel())
        if any(self.liso):  # solda os vértices das partes lisas para a normal ficar macia
            bm = bmesh.new()
            bm.from_mesh(me)
            bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
            bm.to_mesh(me)
            bm.free()
        ob = bpy.data.objects.new(self.nome, me)
        ob.location = self.ancora
        bpy.context.scene.collection.objects.link(ob)
        return ob


def icosferas():
    out = {}
    for sub in (1, 2, 3):
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1)
        bm.verts.index_update()
        out[sub] = ([v.co.copy() for v in bm.verts], [[v.index for v in f.verts] for f in bm.faces])
        bm.free()
    return out


ICO = icosferas()


# ---------------------------------------------------------------- texturas e materiais

def ruido(n, celulas, semente):
    g = np.random.default_rng(semente).random((celulas, celulas))
    t = np.arange(n) * celulas / n
    i = t.astype(int)
    f = t - i
    f = f * f * (3 - 2 * f)
    a = g[i % celulas][:, i % celulas]
    b = g[i % celulas][:, (i + 1) % celulas]
    c = g[(i + 1) % celulas][:, i % celulas]
    d = g[(i + 1) % celulas][:, (i + 1) % celulas]
    return (a * (1 - f) + b * f) * (1 - f[:, None]) + (c * (1 - f) + d * f) * f[:, None]


def alturas(tipo, n):
    """Mapa de altura ladrilhável, de 0 a 1."""
    if tipo == 'reboco':
        return .5 * ruido(n, 8, 1) + .3 * ruido(n, 32, 2) + .2 * ruido(n, 128, 3)
    if tipo == 'grama':
        return .35 * ruido(n, 6, 4) + .25 * ruido(n, 24, 5) + .4 * ruido(n, 128, 6)
    if tipo == 'madeira':
        y, x = np.mgrid[0:n, 0:n] / n
        veio = np.sin((x * 14 + ruido(n, 6, 7) * 2.2) * 2 * np.pi) * .5 + .5
        tabua = ((x * 4) % 1 > .04).astype(float)
        return (.35 * veio + .35 * ruido(n, 64, 8) + .3) * (.6 + .4 * tabua)
    # pedra: paralelepípedos em fiadas desencontradas
    y, x = np.mgrid[0:n, 0:n] / n
    fx = x * 6 + (np.floor(y * 6) % 2) * .5 + (ruido(n, 12, 9) - .5) * .25
    fy = y * 6 + (ruido(n, 12, 10) - .5) * .25
    borda = np.minimum(1 - np.abs((fx % 1) * 2 - 1), 1 - np.abs((fy % 1) * 2 - 1))
    tom = np.random.default_rng(11).random((6, 6))[np.floor(fy).astype(int) % 6, np.floor(fx).astype(int) % 6]
    return np.clip(borda * 3, 0, 1) * (.7 + .3 * tom) + .08 * ruido(n, 96, 12)


def imagem(nome, rgb, dado=False):
    n = rgb.shape[0]
    im = bpy.data.images.new(nome, n, n, alpha=True)
    if dado:
        im.colorspace_settings.name = 'Non-Color'
    im.pixels.foreach_set(np.dstack([rgb, np.ones((n, n))]).astype('f').ravel())
    im.pack()
    return im


def texturas():
    n = 512 if DETALHE else 256
    faixa = {'reboco': (.86, 1), 'grama': (.62, 1), 'madeira': (.6, 1), 'pedra': (.45, 1)}
    relevo = {'reboco': 1.2, 'pedra': 5.0, 'madeira': 1.5}
    out = {}
    for tipo, (lo, hi) in faixa.items():
        h = np.clip(alturas(tipo, n), 0, 1)
        albedo = imagem(f'{tipo}_cor', np.dstack([lo + (hi - lo) * h] * 3))
        normal = None
        if tipo in relevo:
            dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * relevo[tipo] * n / 512
            dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * relevo[tipo] * n / 512
            v = np.dstack([-dx, -dy, np.ones_like(h)])
            v /= np.linalg.norm(v, axis=2, keepdims=True)
            normal = imagem(f'{tipo}_normal', v * .5 + .5, dado=True)
        out[tipo] = (albedo, normal)
    return out


def materiais():
    tex = texturas()
    out = {}

    def novo(nome, rugoso=.85, metal=0.0, textura=None, escala=1.0, brilho=None):
        m = bpy.data.materials.new(nome)
        m.use_nodes = True
        nt = m.node_tree
        b = nt.nodes['Principled BSDF']
        b.inputs['Roughness'].default_value = rugoso
        b.inputs['Metallic'].default_value = metal
        out[nome] = m
        if brilho:
            b.inputs['Base Color'].default_value = (*linear(brilho[0]), 1)
            b.inputs['Emission Color'].default_value = (*linear(brilho[0]), 1)
            b.inputs['Emission Strength'].default_value = brilho[1]
            return
        vc = nt.nodes.new('ShaderNodeVertexColor')
        vc.layer_name = 'Col'
        if not textura:
            nt.links.new(vc.outputs['Color'], b.inputs['Base Color'])
            return
        uv = nt.nodes.new('ShaderNodeUVMap')
        mp = nt.nodes.new('ShaderNodeMapping')
        mp.inputs['Scale'].default_value = (escala, escala, 1)
        nt.links.new(uv.outputs['UV'], mp.inputs['Vector'])
        albedo, normal = tex[textura]
        it = nt.nodes.new('ShaderNodeTexImage')
        it.image = albedo
        nt.links.new(mp.outputs['Vector'], it.inputs['Vector'])
        mix = nt.nodes.new('ShaderNodeMix')
        mix.data_type, mix.blend_type = 'RGBA', 'MULTIPLY'
        mix.inputs['Factor'].default_value = 1
        nt.links.new(it.outputs['Color'], mix.inputs[6])
        nt.links.new(vc.outputs['Color'], mix.inputs[7])
        nt.links.new(mix.outputs[2], b.inputs['Base Color'])
        if normal:
            tn = nt.nodes.new('ShaderNodeTexImage')
            tn.image = normal
            nm = nt.nodes.new('ShaderNodeNormalMap')
            nt.links.new(mp.outputs['Vector'], tn.inputs['Vector'])
            nt.links.new(tn.outputs['Color'], nm.inputs['Color'])
            nt.links.new(nm.outputs['Normal'], b.inputs['Normal'])

    novo('liso')
    novo('reboco', .92, textura='reboco', escala=.6)
    novo('telha', .72, textura='reboco', escala=1.4)
    novo('grama', 1, textura='grama', escala=.22)
    novo('pedra', .9, textura='pedra', escala=.55)
    novo('madeira', .7, textura='madeira', escala=.9)
    novo('vidro', .14, .15)
    novo('metal', .42, .65)
    novo('ouro', .28, .9)
    novo('luz_quente', brilho=('ffbe62', 2.4))
    novo('luz_toxica', brilho=('43c91f', 1.1))
    novo('neon', brilho=('ff4fb0', 2.2))
    return out


# ---------------------------------------------------------------- peças de casa

def agua_telhado(m, a, b, sobe, recuo, c):
    """Uma água: beiral de a até b, 'sobe' vai do beiral à cumeeira, 'recuo' encurta a cumeeira (quatro águas)."""
    a, b, sobe = Vector(a), Vector(b), Vector(sobe)
    larg = (b - a).length
    lado = (b - a) / larg
    normal = lado.cross(sobe).normalized()
    if normal.z < 0:
        normal.negate()

    def ponto(s, t, alt=0.0):
        return a + lado * s + sobe * t + normal * alt

    m.poli([a, b, ponto(larg - recuo, 1), ponto(recuo, 1)], 'telha', [x * .55 for x in c], centro=ponto(larg / 2, .5, -1))
    n = max(int(larg / seg(.27, .42)), 1)
    passo = larg / n
    perfil = [(math.cos(t), math.sin(t)) for t in (math.pi * i / seg(4, 2) for i in range(seg(4, 2) + 1))]
    fiadas = seg(5, 2)
    for i in range(n):
        s = (i + .5) * passo
        topo = min(1.0, s / recuo, (larg - s) / recuo) if recuo else 1.0
        total = math.ceil(topo * fiadas - .35)
        for k in range(max(total, 1)):
            t0, t1 = k / fiadas, min((k + 1) / fiadas, topo) + .02
            if t1 - t0 < .05:
                continue
            tom = cor(c, .13)
            r0, r1 = passo * .46, passo * .36
            baixo = [ponto(s - r0 * x, t0, .045 + r0 * .75 * y) for x, y in perfil]
            cima = [ponto(s - r1 * x, t1, .012 + r1 * .75 * y) for x, y in perfil]
            eixo = ponto(s, (t0 + t1) / 2, -.2)
            for j in range(len(perfil) - 1):
                m.poli([baixo[j], baixo[j + 1], cima[j + 1], cima[j]], 'telha', tom, centro=eixo, liso=True)
            m.poli(baixo, 'telha', [x * .5 for x in tom], centro=ponto(s, t1))


def telhado(m, x, y, z, w, d, alt, c, parede=None, quatro=False, beiral=.35):
    """Cumeeira no eixo X. Com 'parede', fecha os oitões do duas águas."""
    W, D = w / 2 + beiral, d / 2 + beiral
    queda = alt * beiral / (d / 2)
    z0 = z - queda
    recuo = min(D, W * .8) if quatro else 0
    topo = z + alt
    agua_telhado(m, (x - W, y - D, z0), (x + W, y - D, z0), (0, D, topo - z0), recuo, c)
    agua_telhado(m, (x + W, y + D, z0), (x - W, y + D, z0), (0, -D, topo - z0), recuo, c)
    if quatro:
        for s in (-1, 1):
            agua_telhado(m, (x + s * W, y - s * D, z0), (x + s * W, y + s * D, z0), (-s * recuo, 0, topo - z0), D, c)
    m.haste((x - W + recuo, y, topo + .03), (x + W - recuo, y, topo + .03), .11, .11, 'telha', cor(c, .05), seg(8, 5))
    if parede:
        for s in (-1, 1):
            px = x + s * w / 2
            m.poli([(px, y - d / 2, z), (px, y + d / 2, z), (px, y, topo - .08)], 'reboco', cor(parede), centro=(x, y, z))


def janela(m, x, y, z, w, h, moldura, vidro='5f87a3', aceso=False, folhas=None, arco=False, lado=0):
    """Janela numa fachada. lado 0 olha para -Y; -1 e 1 olham para -X e +X."""
    base = m.xf.copy()
    m.xf = base @ Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(lado * 90), 4, 'Z')
    mc = cor(moldura)
    m.caixa(0, -.03, -.06, w + .16, .1, h + .12, 'liso', mc, .025)
    vm, vc = ('luz_quente', [1, 1, 1]) if aceso else ('vidro', cor(vidro, .1))
    m.caixa(0, -.07, 0, w, .06, h, vm, vc, 0)
    if arco:
        m.haste((0, -.02, h), (0, -.12, h), w / 2 + .08, w / 2 + .08, 'liso', mc, seg(14, 8))
        m.haste((0, -.06, h), (0, -.135, h), w / 2, w / 2, vm, vc, seg(14, 8))
    if DETALHE:
        m.caixa(0, -.105, 0, .035, .02, h, 'liso', mc, 0)
        m.caixa(0, -.105, h * .55, w, .02, .035, 'liso', mc, 0)
    m.caixa(0, -.09, -.11, w + .24, .2, .06, 'liso', mc, .02)
    if folhas:
        for s in (-1, 1):
            m.caixa(s * (w / 2 + .2), -.075, -.02, w * .46, .06, h + .04, 'madeira', cor(folhas, .06), .015)
            for k in range(seg(4, 0)):
                m.caixa(s * (w / 2 + .2), -.11, .08 + k * h / 4.4, w * .34, .02, .045, 'madeira', cor(folhas, .1), 0)
    m.xf = base


def porta(m, x, y, z, w, h, c, moldura):
    m.caixa(x, y - .03, z, w + .18, .1, h + .09, 'liso', cor(moldura), .025)
    m.caixa(x, y - .08, z, w, .07, h, 'madeira', cor(c), .02)
    m.bolha((x + w * .3, y - .14, z + h * .47), .045, 'ouro', cor('e8b84a'), sub=1, ruido=0)
    m.caixa(x, y - .2, z - .08, w + .36, .34, .08, 'pedra', cor('b8ab97'), .02)


def vaso(m, x, y, z, flor, escala=1.0):
    m.cil(x, y, z, .11 * escala, .16 * escala, .22 * escala, 'liso', cor('b9603f', .1), seg(9, 6))
    m.bolha((x, y, z + .33 * escala), .18 * escala, 'liso', cor('4f7d3a', .1), sub=1, ruido=.25)
    for _ in range(seg(6, 3)):
        a = random.uniform(0, 6.28)
        m.bolha((x + math.cos(a) * .12 * escala, y + math.sin(a) * .12 * escala, z + random.uniform(.36, .46) * escala),
                .05 * escala, 'liso', cor(flor, .1), sub=1, ruido=0)


def cerca(m, pontos, c, h=.55, passo=.3, ferro=False):
    mat = 'metal' if ferro else 'madeira'
    for a, b in zip(pontos, pontos[1:]):
        a, b = Vector((*a, 0)), Vector((*b, 0))
        n = max(int((b - a).length / (passo * seg(1, 1.7))), 1)
        for i in range(n + 1):
            p = a.lerp(b, i / n)
            r = .03 if ferro else .045
            m.cil(p.x, p.y, 0, r, r * .9, h, mat, cor(c, .1), 6)
            m.cil(p.x, p.y, h, r * 1.5, 0, .11 if ferro else .08, mat, cor(c, .1), 6)
        for alt in (h * .35, h * .82):
            m.haste((a.x, a.y, alt), (b.x, b.y, alt), .022, .022, mat, cor(c), 5)


# ---------------------------------------------------------------- as casas

def sobrado(m):
    """Fase 1: sobrado de dois andares da Área 2, amarelo de fim de tarde, com sacada."""
    parede, barra, mold, verde = 'e9b45c', 'a8583c', 'fbf3e2', '2f7a68'
    m.caixa(0, 0, 0, 4.1, 2.9, .28, 'pedra', cor('9d8a76'))
    m.caixa(0, 0, .25, 3.8, 2.6, 1.5, 'reboco', cor(parede))
    m.caixa(0, 0, .25, 3.86, 2.66, .34, 'reboco', cor(barra))
    m.caixa(0, 0, 1.72, 3.94, 2.74, .14, 'liso', cor(mold), .03)
    m.caixa(0, 0, 1.86, 3.8, 2.6, 1.4, 'reboco', cor(parede))
    m.caixa(0, 0, 3.2, 3.94, 2.74, .13, 'liso', cor(mold), .03)
    telhado(m, 0, 0, 3.33, 3.8, 2.6, 1.05, linear('b5522f'), parede)
    porta(m, -.95, -1.3, .28, .66, 1.12, '7a3f2a', mold)
    janela(m, .35, -1.3, .75, .62, .72, mold, folhas=verde, aceso=True)
    janela(m, 1.4, -1.3, .75, .46, .72, mold)
    janela(m, -1.05, -1.3, 2.2, .6, .74, mold, folhas=verde)
    janela(m, .9, -1.3, 2.2, .7, .78, mold, aceso=True)
    for y in (-.5, .55):
        janela(m, -1.9, y, .8, .55, .68, mold, lado=-1)
        janela(m, -1.9, y, 2.22, .55, .68, mold, lado=-1, folhas=verde)
        janela(m, 1.9, y, 2.22, .55, .68, mold, lado=1)
    m.caixa(.9, -1.66, 1.82, 1.7, .72, .12, 'pedra', cor('cbbfa8'))  # sacada
    cerca(m, [(.08, -1.3), (.08, -1.98), (1.72, -1.98), (1.72, -1.3)], '4a4038', h=0, ferro=True)
    for i in range(seg(10, 6)):
        px = .08 + i * 1.64 / seg(9, 5)
        m.haste((px, -1.98, 1.94), (px, -1.98, 2.42), .018, .018, 'metal', cor('3d362f'), 5)
    for px in (.08, 1.72):
        m.haste((px, -1.3, 2.42), (px, -1.98, 2.42), .03, .03, 'metal', cor('3d362f'), 5)
    m.haste((.08, -1.98, 2.42), (1.72, -1.98, 2.42), .03, .03, 'metal', cor('3d362f'), 5)
    vaso(m, .3, -1.82, 1.94, 'e0527a', .8)
    vaso(m, -1.6, -1.6, 0, 'f2a03d')
    vaso(m, .0, -1.6, 0, 'e0527a')
    m.caixa(-1.3, .5, 3.6, .34, .34, .9, 'reboco', cor('c98a5a'))  # chaminé
    m.caixa(-1.3, .5, 4.5, .46, .46, .1, 'pedra', cor('9d8a76'))
    cerca(m, [(-2.6, -.6), (-2.6, -2.3), (-1.55, -2.3)], 'f3ead6')
    cerca(m, [(-.35, -2.3), (2.6, -2.3), (2.6, .2)], 'f3ead6')


def casinha_fogao(m):
    """Fase 2: Casa da Vó, térrea, com varanda, fogão a lenha fumegando e quintalzinho."""
    parede, mold, azul = 'f2e3c6', 'fdf8ec', '3f74a8'
    m.caixa(0, .35, 0, 4.3, 2.7, .34, 'pedra', cor('a3917c'))
    m.caixa(0, .55, .3, 3.9, 2.2, 1.55, 'reboco', cor(parede))
    m.caixa(0, .55, .3, 3.96, 2.26, .42, 'reboco', cor(azul))
    telhado(m, 0, .55, 1.85, 3.9, 2.2, 1.15, linear('a84a2c'), parede, beiral=.3)
    m.caixa(0, -1.0, 0, 4.3, 1.1, .34, 'madeira', cor('a9774a'))  # varanda
    for px in (-2.0, -.68, .68, 2.0):
        m.cil(px, -1.42, .34, .075, .065, 1.18, 'madeira', cor('6e4a2e'), seg(8, 6))
        m.caixa(px, -1.42, 1.45, .22, .18, .09, 'madeira', cor('5d3d26'))
    agua_telhado(m, (-2.3, -1.72, 1.45), (2.3, -1.72, 1.45), (0, 1.15, .42), 0, linear('b35a35'))
    m.haste((-2.1, -1.45, 1.5), (2.1, -1.45, 1.5), .06, .06, 'madeira', cor('6e4a2e'), 6)
    cerca(m, [(-2.02, -1.45), (-.68, -1.45)], 'fdf8ec', h=.0)
    for x0, x1 in ((-2.0, -.68), (.68, 2.0)):  # guarda-corpo
        for i in range(seg(7, 4)):
            px = x0 + (x1 - x0) * (i + .5) / seg(7, 4)
            m.caixa(px, -1.45, .34, .06, .05, .42, 'madeira', cor('f1e6cf'), .01)
        m.caixa((x0 + x1) / 2, -1.45, .76, x1 - x0, .09, .07, 'madeira', cor('6e4a2e'), .015)
    porta(m, 0, -.55, .34, .68, 1.08, '3f74a8', mold)
    janela(m, -1.25, -.55, .82, .66, .6, mold, folhas=azul, aceso=True)
    janela(m, 1.25, -.55, .82, .66, .6, mold, folhas=azul)
    janela(m, -1.95, .55, .85, .6, .6, mold, lado=-1, folhas=azul)
    for k in range(3):
        m.caixa(0, -1.62 - k * .22, .22 - k * .11, .9, .24, .11, 'pedra', cor('b8ab97'), .02)
    for px, f in ((-1.75, 'd9435f'), (-.55, 'f2b33d'), (.55, 'b86ad0'), (1.75, 'd9435f')):
        vaso(m, px, -1.2, .34, f, .85)
    m.caixa(1.35, 1.0, 1.9, .42, .42, 1.55, 'pedra', cor('b4674a'))  # chaminé do fogão a lenha
    m.caixa(1.35, 1.0, 3.45, .56, .56, .12, 'pedra', cor('8d7a68'))
    for k, r in enumerate((.17, .24, .31, .38)):
        m.bolha((1.35 + k * .22, 1.0 + k * .1, 3.8 + k * .44), r, 'liso', cor('e9e4da'), ruido=.2)
    # quintalzinho: horta, varal e mangueira
    cerca(m, [(-2.2, -1.9), (-3.7, -1.9), (-3.7, 1.9), (-2.2, 1.9)], 'a9774a')
    for k in range(3):
        m.caixa(-3.0, -1.35 + k * .45, 0, 1.0, .28, .09, 'liso', cor('6b4a30', .1))
        for i in range(seg(6, 3)):
            m.bolha((-3.4 + i * .8 / seg(5, 2), -1.35 + k * .45, .16), .1, 'liso', cor('5d9440', .2), sub=1, ruido=.3)
    for py in (.2, 1.6):
        m.cil(-3.35, py, 0, .04, .04, 1.15, 'madeira', cor('7a5636'), 6)
    m.haste((-3.35, .2, 1.1), (-3.35, 1.6, 1.1), .012, .012, 'liso', cor('dddddd'), 4)
    for py, c, alt in ((.45, 'e96b6b', .42), (.85, 'f4efe2', .55), (1.3, '6fa8d6', .36)):
        m.caixa(-3.35, py, 1.08 - alt, .03, .3, alt, 'liso', cor(c), 0)
    arvore(m, -2.75, 1.25, 1.05, '4b7a32', fruta='f0a530')


def predio(m):
    """Fase 3: apartamento moderno, quatro andares, vidro, sacadas e néon."""
    branco, grafite, madeira = 'ece9e4', '46505c', 'b07c4f'
    m.caixa(0, 0, 0, 3.9, 3.0, .22, 'pedra', cor('8f9198'))
    m.caixa(-.45, .1, .2, 2.5, 2.4, 4.8, 'reboco', cor(branco), .06)
    m.caixa(1.15, .25, .2, 1.0, 2.1, 5.5, 'reboco', cor(grafite), .06)
    for k in range(4):
        z = .2 + k * 1.2
        m.caixa(-.45, .1, z + 1.12, 2.66, 2.56, .1, 'liso', cor('c9c6c0'), .025)
        if k:
            m.caixa(-.6, -1.35, z, 1.75, .55, .09, 'liso', cor(branco))
            m.caixa(-.6, -1.6, z + .09, 1.75, .04, .42, 'vidro', cor('a7d3de'), 0)
            m.haste((-1.48, -1.6, z + .53), (.28, -1.6, z + .53), .025, .025, 'metal', cor('cfd4d8'), 6)
            vaso(m, -1.3 if k % 2 else .05, -1.32, z + .09, 'ff8f6b', .7)
        for i, px in enumerate((-1.05, -.2)):
            janela(m, px, -1.1, z + (.3 if k else .22), .62, .68, grafite, '4f8fae', aceso=(k + i) % 3 == 0)
        janela(m, .55, -1.1, z + .38, .34, .52, grafite, '4f8fae')
        janela(m, -1.7, -.35, z + .32, .6, .62, grafite, '4f8fae', lado=-1, aceso=k == 2)
        janela(m, -1.7, .65, z + .32, .6, .62, grafite, '4f8fae', lado=-1)
        janela(m, 1.15, -.8, z + .5, .4, .62, branco, '6aa6bf')
        if DETALHE and k in (1, 3):
            m.caixa(.62, -1.2, z + .08, .34, .18, .2, 'metal', cor('dfe2e4'), .02)  # ar-condicionado
    for i in range(seg(9, 5)):
        m.caixa(-.45 - 1.02 + i * 2.04 / seg(8, 4), -1.17, .2, .05, .05, 1.0, 'madeira', cor(madeira), 0)
    porta(m, 1.15, -.8, .22, .55, .92, '2e3842', 'e9e6e0')
    m.caixa(1.15, -1.1, 1.24, .95, .55, .09, 'liso', cor(madeira))
    m.caixa(1.66, -.82, .4, .05, .05, 5.1, 'neon', [1, 1, 1], 0)
    m.caixa(-.45, -1.21, 4.93, 2.5, .05, .06, 'neon', [1, 1, 1], 0)
    m.caixa(-.45, .1, 5.0, 2.7, 2.6, .2, 'liso', cor('b9b6b0'))
    for i in range(3):  # caixa-d'água e placas solares
        m.caixa(-1.3 + i * .55, -.4, 5.24, .42, .8, .06, 'vidro', cor('22324f'), .01)
    m.cil(.05, .75, 5.2, .42, .46, .55, 'liso', cor('3f7fc2'), seg(14, 8))
    m.cil(.05, .75, 5.75, .5, .06, .18, 'liso', cor('356ca8'), seg(14, 8))
    m.haste((1.3, .7, 5.7), (1.3, .7, 6.7), .02, .012, 'metal', cor('777f88'), 5)
    for px, py in ((-2.1, -1.5), (-2.1, -.7), (1.95, -1.5)):
        m.caixa(px, py, 0, .5, .5, .34, 'pedra', cor('6e7279'))
        m.bolha((px, py, .55), .28, 'liso', cor('4f8a45', .1), ruido=.2)


def casarao(m):
    """Fase 4: casarão antigo, noturno, de telhado escuro, mirante e árvores secas."""
    parede, mold, telha = '5c6480', 'b9b4c6', '3d3552'
    m.caixa(0, 0, 0, 5.2, 3.0, .5, 'pedra', cor('5a5566'))
    m.caixa(0, 0, .48, 4.8, 2.6, 2.6, 'reboco', cor(parede, .03))
    m.caixa(0, 0, 1.74, 4.92, 2.72, .13, 'liso', cor(mold), .03)
    m.caixa(0, 0, 3.02, 5.0, 2.8, .16, 'liso', cor(mold), .03)
    telhado(m, 0, 0, 3.18, 4.8, 2.6, 1.25, linear(telha), quatro=True, beiral=.3)
    for px in (-2.42, 2.42):
        for py in (-1.32, 1.32):
            m.caixa(px, py, .48, .2, .2, 2.56, 'pedra', cor('8c869a'))
    for i, px in enumerate((-1.75, -.95, .95, 1.75)):
        janela(m, px, -1.3, .75, .42, .66, mold, '26304f', arco=True, aceso=i == 3)
        janela(m, px, -1.3, 2.05, .42, .6, mold, '26304f', arco=True, aceso=i == 1)
    for py in (-.55, .55):
        janela(m, -2.4, py, .75, .42, .66, mold, '26304f', lado=-1, arco=True)
        janela(m, -2.4, py, 2.05, .42, .6, mold, '26304f', lado=-1, arco=True, aceso=py < 0)
    porta(m, 0, -1.3, .5, .8, 1.15, '3a2633', mold)
    m.haste((0, -1.33, 1.65), (0, -1.42, 1.65), .5, .5, 'liso', cor(mold), seg(14, 8))
    janela(m, 0, -1.3, 2.05, .6, .6, mold, '26304f', arco=True)
    for k in range(3):
        m.caixa(0, -1.72 - k * .24, .36 - k * .14, 1.5 + k * .2, .26, .14, 'pedra', cor('6e6979'), .02)
    m.caixa(0, -.55, 3.4, 1.15, 1.0, .95, 'reboco', cor(parede))  # mirante do sótão
    janela(m, 0, -1.05, 3.62, .45, .42, mold, arco=True, aceso=True)
    telhado(m, 0, -.55, 4.35, 1.15, 1.0, .75, linear(telha), quatro=True, beiral=.2)
    m.haste((0, -.55, 5.1), (0, -.55, 5.65), .025, .008, 'metal', cor('2b2833'), 5)
    for px in (-1.7, 1.7):
        m.caixa(px, .5, 3.6, .3, .3, 1.15, 'pedra', cor('6b5a62'))
    cerca(m, [(-3.2, 1.2), (-3.2, -2.55), (-.75, -2.55)], '24212e', h=.75, passo=.26, ferro=True)
    cerca(m, [(.75, -2.55), (3.2, -2.55), (3.2, 1.2)], '24212e', h=.75, passo=.26, ferro=True)
    for px in (-.75, .75):
        m.caixa(px, -2.55, 0, .26, .26, 1.05, 'pedra', cor('625d70'))
        m.bolha((px, -2.55, 1.22), .13, 'luz_quente', [1, 1, 1], sub=1, ruido=0)
    arvore_seca(m, -3.6, -.4, 1.25)
    arvore_seca(m, 3.55, .7, 1.05)


def ralo_coroa(m):
    """Fase 5: despensa interditada sobre o ralo, com a coroa da Dona Baratona."""
    pedra = '6a5e58'
    m.caixa(0, .4, 0, 4.6, 3.0, .3, 'pedra', cor('55504f'))
    m.caixa(0, .6, .25, 3.8, 2.0, 2.35, 'pedra', cor(pedra))
    telhado(m, 0, .6, 2.6, 3.8, 2.0, .75, linear('5a3340'), beiral=.22)
    for s in (-1, 1):
        m.poli([(s * 1.9, -.4, 2.6), (s * 1.9, 1.6, 2.6), (s * 1.9, .6, 3.3)], 'madeira', cor('5d4535'), centro=(0, .6, 2.6))
    m.caixa(0, -.42, .25, 1.35, .14, 1.75, 'liso', cor('1a1216'), .02)  # vão escuro
    m.caixa(0, -.47, .25, 1.15, .04, .5, 'luz_toxica', [1, 1, 1], 0)
    for z, inc in ((.55, 9), (1.1, -12), (1.55, 5)):
        a, b = Vector((-.85, -.72, z - inc * .012)), Vector((.85, -.72, z + inc * .012))
        m.haste(a, b, .085, .085, 'madeira', cor('8a6440', .12), 4)
    for i in range(14):  # fita de interdição amarela e preta
        a, b = Vector((-1.5 + i * 3 / 14, -.86 - (i % 2) * .004, .95)), Vector((-1.5 + (i + 1) * 3 / 14, -.86, .95))
        desce = lambda x: .95 - .12 * (1 - (x / 1.5) ** 2)
        a.z, b.z = desce(a.x), desce(b.x)
        m.poli([a, b, b + Vector((0, 0, .15)), a + Vector((0, 0, .15))], 'liso', cor('ffcc1f' if i % 2 else '1d1a1a'), centro=(0, 1, 1))
    for px in (-1.35, 1.35):
        janela(m, px, -.4, 1.0, .5, .5, '4d3b30', aceso=False, vidro='2b3a22')
        m.haste((px - .34, -.72, .98), (px + .34, -.72, 1.52), .05, .05, 'madeira', cor('8a6440'), 4)
        m.haste((px - .34, -.72, 1.52), (px + .34, -.72, .98), .05, .05, 'madeira', cor('9a7048'), 4)
    # ralo gigante na frente
    m.cil(0, -1.85, 0, 1.05, 1.0, .12, 'metal', cor('7b828a'), seg(24, 12))
    m.cil(0, -1.85, .12, .86, .86, .02, 'luz_toxica', [1, 1, 1], seg(24, 12))
    for i in range(-3, 4):
        half = math.sqrt(max(.86 ** 2 - (i * .24) ** 2, .02))
        m.caixa(i * .24, -1.85, .13, .1, half * 2, .07, 'metal', cor('4a5058'), .02)
    for s in (-1, 1):  # antenas espiando
        pts = [Vector((s * .12, -1.85, .15)), Vector((s * .25, -2.0, .75)), Vector((s * .55, -2.15, 1.15)), Vector((s * .95, -2.2, 1.25))]
        for i, (a, b) in enumerate(zip(pts, pts[1:])):
            m.haste(a, b, .045 - i * .012, .033 - i * .012, 'liso', cor('4a2a1c'), 6)
        m.bolha((s * .17, -2.12, .24), .09, 'luz_quente', [1, 1, 1], sub=1, ruido=0)
    # coroa flutuando sobre a cumeeira
    zc = 4.0
    m.haste((0, .6, 3.3), (0, .6, zc), .06, .05, 'metal', cor('4a4048'), 6)
    n = 16
    for i in range(n):
        a, b = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        pa, pb = Vector((math.cos(a) * .72, .6 + math.sin(a) * .72, zc)), Vector((math.cos(b) * .72, .6 + math.sin(b) * .72, zc))
        alto = Vector((0, 0, .36))
        m.poli([pa, pb, pb + alto, pa + alto], 'ouro', cor('f4bd3a'), centro=(0, .6, zc))
        m.poli([pa, pb, pb + alto, pa + alto], 'ouro', cor('c8902a'), centro=(pa + pb) * 2 - Vector((0, .6, zc)) * 3)
        if i % 2 == 0:
            topo = (pa + pb) / 2 + Vector((0, 0, .85))
            m.poli([pa + alto, pb + alto, topo], 'ouro', cor('f4bd3a'), centro=(0, .6, zc))
            m.bolha(topo, .09, 'neon' if i % 4 == 0 else 'luz_toxica', [1, 1, 1], sub=1, ruido=0)
    for px, py, r in ((-2.0, -1.0, .24), (-2.35, -.55, .2), (-2.15, -.75, .18), (2.1, -1.1, .26), (2.35, -.6, .2)):
        z = .3 if r == .18 else 0
        m.cil(px, py, z, r, r, r * 2.1, 'metal', cor(random.choice(['a9563d', '56707d', '8a8f95']), .1), seg(12, 8))
        m.cil(px, py, z + r * 2.1, r * 1.06, r * 1.06, .04, 'metal', cor('c3c7cb'), seg(12, 8))
    for px, py in ((1.75, -1.9), (-1.6, -2.3), (1.4, -.9), (-1.0, -.8)):
        m.bolha((px, py, .03), (random.uniform(.2, .4), random.uniform(.18, .3), .05), 'luz_toxica', [1, 1, 1], sub=1, ruido=.3)
    for s in (-1, 1):
        for k in range(2):
            x = s * (2.5 - k * .1)
            m.cil(x, -2.3 + k * .9, 0, .14, .04, .55, 'liso', cor('e8641f'), 8)
            m.cil(x, -2.3 + k * .9, .2, .098, .075, .1, 'liso', cor('f7f2e8'), 8)


def casinha(m):
    """Reserva para fases futuras sem desenho próprio."""
    m.caixa(0, 0, 0, 3.2, 2.4, 1.6, 'reboco', cor('d9c3a0'))
    telhado(m, 0, 0, 1.6, 3.2, 2.4, 1.0, linear('a84a2c'), 'd9c3a0')
    porta(m, 0, -1.2, 0, .65, 1.05, '6e4a2e', 'fdf8ec')


CASAS = {'sobrado': (sobrado, 8), 'casinha_fogao': (casinha_fogao, -6), 'predio': (predio, 10),
         'casarao': (casarao, -8), 'ralo_coroa': (ralo_coroa, -14)}


# ---------------------------------------------------------------- natureza, rua e terreno

def arvore(m, x, y, s, verde, fruta=None):
    m.cil(x, y, 0, .15 * s, .08 * s, 1.0 * s, 'madeira', cor('6d4c33', .1), seg(7, 5))
    tom = cor(verde, .12)
    for dx, dy, dz, r in ((0, 0, 1.45, .66), (-.38, .1, 1.15, .45), (.4, -.08, 1.2, .42), (.05, -.1, 1.9, .4)):
        m.bolha((x + dx * s, y + dy * s, dz * s), r * s, 'liso', cor(tom, .1), ruido=.18)
    if fruta:
        for _ in range(seg(10, 4)):
            a = random.uniform(3.6, 5.8)
            m.bolha((x + math.cos(a) * .6 * s, y + math.sin(a) * .6 * s, random.uniform(1.1, 1.8) * s), .07 * s, 'liso', cor(fruta), sub=1, ruido=0)


def pinheiro(m, x, y, s, verde):
    m.cil(x, y, 0, .1 * s, .08 * s, .4 * s, 'madeira', cor('5f4330'), 6)
    tom = cor(verde, .12)
    for k in range(3):
        m.cil(x, y, (.3 + k * .48) * s, (.62 - k * .14) * s, 0, .85 * s, 'liso', cor(tom, .06), seg(10, 6))


def arvore_seca(m, x, y, s):
    c = cor('3b2f38')

    def galho(p, dir_, comp, r, nivel):
        q = p + dir_ * comp
        m.haste(p, q, r, r * .65, 'madeira', c, seg(7, 5), tampa=False)
        if nivel:
            for _ in range(2 + (nivel == 3)):
                d = (dir_ + Vector((random.uniform(-.9, .9), random.uniform(-.6, .6), random.uniform(-.1, .7)))).normalized()
                galho(q, d, comp * .72, r * .62, nivel - 1)

    galho(Vector((x, y, 0)), Vector((random.uniform(-.1, .1), 0, 1)).normalized(), 1.0 * s, .16 * s, seg(3, 2))


def poste(m, x, y):
    m.cil(x, y, 0, .11, .07, .22, 'pedra', cor('7b7672'), 8)
    m.cil(x, y, .2, .045, .035, 1.65, 'metal', cor('2f3438'), 8)
    m.haste((x, y, 1.8), (x + .28, y, 1.95), .025, .025, 'metal', cor('2f3438'), 6)
    m.bolha((x + .3, y, 1.83), .1, 'luz_quente', [1, 1, 1], sub=1, ruido=0)
    m.cil(x + .3, y, 1.9, .16, .05, .1, 'metal', cor('2f3438'), 8)


def catmull(pts, por_trecho):
    p = [pts[0] * 2 - pts[1]] + pts + [pts[-1] * 2 - pts[-2]]
    out = []
    for i in range(1, len(p) - 2):
        for k in range(por_trecho):
            t = k / por_trecho
            a, b, c, d = p[i - 1], p[i], p[i + 1], p[i + 2]
            out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return out + [pts[-1]]


def fita(m, linha, larg, z, mat, c, desloca=0.0, altura=0.0):
    lados = []
    for i, p in enumerate(linha):
        d = (linha[min(i + 1, len(linha) - 1)] - linha[max(i - 1, 0)]).normalized()
        n = Vector((-d.y, d.x, 0))
        lados.append((p + n * (desloca + larg / 2) + Vector((0, 0, z)), p + n * (desloca - larg / 2) + Vector((0, 0, z))))
    for (a, b), (c2, d2) in zip(lados, lados[1:]):
        tom = cor(c, .04)
        sobe = Vector((0, 0, altura))
        m.poli([a + sobe, b + sobe, d2 + sobe, c2 + sobe], mat, tom, centro=(a + b) / 2 - Vector((0, 0, 1)))
        if altura:
            meio = (a + b + c2 + d2) / 4
            m.poli([a, c2, c2 + sobe, a + sobe], mat, tom, centro=meio)
            m.poli([b, d2, d2 + sobe, b + sobe], mat, tom, centro=meio)


def terreno(t, trechos, ancoras):
    x0, y0, x1, y1 = CHAO
    passo = seg(.75, 1.5)
    nx, ny = int((x1 - x0) / passo), int((y1 - y0) / passo)
    base, seco = linear('7fa650'), linear('a3ad55')
    manchas = np.random.default_rng(5).random((10, 14))

    def cor_chao(p):
        u, v = (p.x - x0) / (x1 - x0) * 13, (p.y - y0) / (y1 - y0) * 9
        i, j = int(u), int(v)
        fu, fv = u - i, v - j
        a = manchas[j % 10, i % 14] * (1 - fu) + manchas[j % 10, (i + 1) % 14] * fu
        b = manchas[(j + 1) % 10, i % 14] * (1 - fu) + manchas[(j + 1) % 10, (i + 1) % 14] * fu
        c = mistura(base, seco, (a * (1 - fv) + b * fv - .35) * 1.6)
        for icone, alvo, raio in (('casarao', '3b4a5e', 6.5), ('ralo_coroa', '5b5a3f', 5.5)):
            for nivel, anc in ancoras:
                if nivel['map_node']['icon'] == icone:
                    c = mistura(c, linear(alvo), (1 - (p - anc).length / raio) * 1.7)
        return c

    pts = [[Vector((x0 + (x1 - x0) * i / nx, y0 + (y1 - y0) * j / ny, 0)) for i in range(nx + 1)] for j in range(ny + 1)]
    cores = [[cor(cor_chao(p), .035) for p in linha] for linha in pts]
    for j in range(ny):
        for i in range(nx):
            quad = [(j, i), (j, i + 1), (j + 1, i + 1), (j + 1, i)]
            t.poli([pts[a][b] for a, b in quad], 'grama', None, cores=[cores[a][b] for a, b in quad])
    # bloco do diorama: borda de grama, terra e rocha
    cx, cy, w, h = (x0 + x1) / 2, (y0 + y1) / 2, x1 - x0, y1 - y0
    t.caixa(cx, cy, -.3, w + .25, h + .25, .29, 'grama', cor('5f8a3a'), .1)
    t.caixa(cx, cy, -1.4, w, h, 1.12, 'reboco', cor('8a5a3a'), .12)
    t.caixa(cx, cy, -2.3, w - .5, h - .5, .95, 'pedra', cor('6b5b55'), .2)
    # rua entre as casas, na ordem das fases, com calçada
    for linha in trechos:
        fita(t, linha, 1.3, .03, 'pedra', linear('a89c90'))
        for s in (-1, 1):
            fita(t, linha, .32, .02, 'pedra', linear('d8cdb8'), desloca=s * .84, altura=.07)
    # quintal de cada casa
    for nivel, anc in ancoras:
        noite = nivel['map_node']['icon'] in ('casarao', 'ralo_coroa')
        t.cil(anc.x, anc.y - .15, -.04, 3.15, 3.15, .08, 'pedra', cor('7d7582' if noite else 'd2c3a8'), seg(36, 18))
        fim = anc + Vector((0, -3.3, 0))
        t.caixa(anc.x, (anc.y - 2.6 + fim.y) / 2, 0, 1.0, abs(fim.y - anc.y + 2.6) + .6, .06, 'pedra', cor('b9ad9c'), .02)


def lote(t, m, p):
    """Terreno vago: onde a próxima casa vai entrar."""
    t.caixa(p.x, p.y, 0, 3.8, 3.0, .04, 'liso', cor('9b7a52', .05), .01)
    for sx in (-1, 1):
        for k in range(8):
            t.caixa(p.x + sx * 1.9, p.y - 1.45 + k * .41, .02, .09, .22, .05, 'liso', cor('efe6d2'), 0)
    for sy in (-1, 1):
        for k in range(9):
            t.caixa(p.x - 1.8 + k * .45, p.y + sy * 1.5, .02, .25, .09, .05, 'liso', cor('efe6d2'), 0)
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.cil(p.x + sx * 1.9, p.y + sy * 1.5, 0, .06, .05, .45, 'madeira', cor('8a6440'), 6)
            m.cil(p.x + sx * 1.9, p.y + sy * 1.5, .45, .075, .075, .08, 'liso', cor('e8641f'), 6)
    for px in (-.35, .35):
        m.cil(p.x + px, p.y, 0, .05, .05, .75, 'madeira', cor('7a5636'), 6)
    m.caixa(p.x, p.y - .04, .6, 1.15, .08, .62, 'madeira', cor('c49a66'), .02)
    m.caixa(p.x, p.y - .09, .86, .5, .02, .11, 'liso', cor('fdf8ec'), 0)  # sinal de mais: tem vaga
    m.caixa(p.x, p.y - .09, .665, .11, .02, .5, 'liso', cor('fdf8ec'), 0)
    for _ in range(5):
        m.bolha((p.x + random.uniform(-1.6, 1.6), p.y + random.uniform(-1.2, -.5), .08), random.uniform(.1, .2), 'pedra', cor('9a948c', .1), sub=1, ruido=.3)


def paisagem(v, linha, ocupados):
    x0, y0, x1, y1 = CHAO
    # morros de Minas no fundo, com a igrejinha
    for px, r, h in ((-16.5, 4.5, 2.2), (-10.5, 3.6, 1.5), (-4.5, 3.0, 1.1), (5.0, 3.2, 1.2), (12.5, 4.2, 2.0), (18.8, 3.4, 1.6)):
        v.bolha((px, y1 - 1.6, -.2), (r, 1.45, h), 'grama', cor('5e8c46', .08), sub=3, ruido=.05)
    ix, iy = -16.5, y1 - 1.8
    v.caixa(ix, iy, 1.85, 1.2, .8, 1.0, 'reboco', cor('f4efe4'))
    telhado(v, ix, iy, 2.85, 1.2, .8, .5, linear('a84a2c'), 'f4efe4', beiral=.14)
    v.caixa(ix - .85, iy, 1.85, .55, .55, 1.75, 'reboco', cor('f4efe4'))
    v.cil(ix - .85, iy, 3.6, .44, 0, .65, 'telha', cor('3f6f9a'), 4)
    v.caixa(ix - .85, iy, 4.2, .05, .05, .35, 'metal', cor('e8b84a'), 0)
    v.caixa(ix - .85, iy, 4.38, .2, .05, .05, 'metal', cor('e8b84a'), 0)
    janela(v, ix, iy - .4, 2.05, .25, .4, '3f74a8', arco=True)
    escuras = [p for n, p in ocupados if n == 'casarao']
    lugares, tentativas = [], 0
    while len(lugares) < 120 and tentativas < 5000:
        tentativas += 1
        p = Vector((random.uniform(x0 + .9, x1 - .9), random.uniform(y0 + .9, y1 - 3.0), 0))
        perto_casa = any(abs(p.x - q.x) < 4.0 and -4.6 < p.y - q.y < 3.6 for _, q in ocupados)
        if perto_casa or any((p - q).length < 1.7 for q in linha) or any((p - q).length < 1.25 for q in lugares):
            continue
        lugares.append(p)
        sombrio = any((p - q).length < 6.5 for q in escuras)
        tipo = random.random()
        s = random.uniform(.65, 1.05) * (.8 if p.y < -8 else 1)
        if sombrio and tipo < .4:
            arvore_seca(v, p.x, p.y, s * .8)
        elif sombrio:
            pinheiro(v, p.x, p.y, s, '2f5248')
        elif tipo < .4:
            arvore(v, p.x, p.y, s, random.choice(['4f8838', '5c9a3f', '3f7a3a']))
        elif tipo < .48:
            arvore(v, p.x, p.y, s, random.choice(['f2c230', 'e783ae', 'a97bd1']))  # ipês
        elif tipo < .62:
            pinheiro(v, p.x, p.y, s, '39703f')
        elif tipo < .85:
            for dx in (-.25, .2):
                v.bolha((p.x + dx, p.y + random.uniform(-.2, .2), .22), random.uniform(.25, .38), 'liso', cor('568c3c', .2), ruido=.22)
        else:
            flor = cor(random.choice(['f7e05a', 'ffffff', 'ef6f8f', 'b58cf0']))
            for _ in range(seg(12, 5)):
                f = p + Vector((random.uniform(-.55, .55), random.uniform(-.55, .55), 0))
                v.haste(f, f + Vector((0, 0, .14)), .012, .012, 'liso', cor('4c7a32'), 3, tampa=False)
                v.bolha(f + Vector((0, 0, .17)), .06, 'liso', flor, sub=1, ruido=0)


# ---------------------------------------------------------------- montagem

def constroi(mats):
    random.seed(7)
    ancoras = [(l, no_mapa(l['map_node']['x'], l['map_node']['y'])) for l in LEVELS]
    frentes = [a + Vector((0, -3.55, 0)) for _, a in ancoras]
    trechos = []
    pontos = [frentes[0] + Vector((-3.6, -.2, 0))]
    for i, f in enumerate(frentes):
        if i:  # curva no meio do caminho, afastada das casas
            meio = (frentes[i - 1] + f) / 2 + Vector((0, -1.3 if i % 2 else -.7, 0))
            meio.y = max(meio.y, CHAO[1] + 1.6)
            pontos.append(meio)
        pontos.append(f)
    pontos.append(frentes[-1] + Vector((5.0, .8, 0)))
    linha = catmull(pontos, seg(14, 7))
    trechos.append(linha)
    lotes = [no_mapa(u, v) for u, v in LOTES]
    for p in lotes:  # picada de terra até cada lote
        de = min(linha, key=lambda q: (q - p).length)
        trechos.append([de.lerp(p + Vector((0, -1.6, 0)), k / 10) for k in range(11)])

    t = Malha('terreno', ao=False)
    terreno(t, [trechos[0]], ancoras)
    for tr in trechos[1:]:
        fita(t, tr, .7, .025, 'liso', linear('b08a5c'))
    v = Malha('vegetacao')
    mob = Malha('rua')
    for p in lotes:
        lote(t, mob, p)
    passo = len(linha) // 9
    for k, i in enumerate(range(passo // 2, len(linha) - 1, passo)):
        d = (linha[i + 1] - linha[i]).normalized()
        n = Vector((-d.y, d.x, 0)) * (1.15 if k % 2 else -1.15)
        p = linha[i] + n
        if CHAO[0] + .5 < p.x < CHAO[2] - .5 and all((p - a).length > 3.9 for _, a in ancoras):
            poste(mob, p.x, p.y)
    ocupados = [(l['map_node']['icon'], a) for l, a in ancoras] + [('lote', p) for p in lotes]
    paisagem(v, [p for tr in trechos for p in tr], ocupados)
    objetos = [m.objeto(mats) for m in (t, v, mob)]
    for nivel, anc in ancoras:
        fn, giro = CASAS.get(nivel['map_node']['icon'], (casinha, 0))
        casa = Malha(nivel['id'], anc, giro)
        random.seed(nivel['order'])
        fn(casa)
        objetos.append(casa.objeto(mats))
    return objetos


def main():
    global DETALHE
    OUT.mkdir(parents=True, exist_ok=True)
    for DETALHE, nome in ((1, 'world_map'), (0, 'world_map_mobile')):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        objetos = constroi(materiais())
        for o in objetos:
            o.data.calc_loop_triangles()
        tris = sum(len(o.data.loop_triangles) for o in objetos)
        superficies = sum(len(o.data.materials) for o in objetos)
        destino = OUT / f'{nome}.glb'
        bpy.ops.export_scene.gltf(filepath=str(destino), export_format='GLB', export_yup=True, export_apply=True,
                                  export_animations=False, export_image_format='AUTO')
        print(f'{nome}: {len(objetos)} objetos, {superficies} superfícies, {tris} triângulos, {destino.stat().st_size / 1e6:.1f} MB')
        assert tris <= (400_000 if DETALHE else 150_000), 'acima do orçamento'
        assert {l['id'] for l in LEVELS} <= {o.name for o in objetos}, 'fase sem casa'


main()
