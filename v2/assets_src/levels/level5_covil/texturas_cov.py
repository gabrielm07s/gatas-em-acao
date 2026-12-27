"""Fase 5: as texturas do covil. Madeira velha, papelão, reboco e tecido vêm das Fases 1 e 4 pelo caminho res://.

Uso: blender -b --factory-startup --python v2/assets_src/levels/level5_covil/texturas_cov.py -- <pasta de saída> [nomes...]
"""
import sys
from pathlib import Path

import bpy
import numpy as np

sys.dont_write_bytecode = True
sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parents[1] / 'level4_casarao')]
import texturas_cas  # noqa: E402  (registra as medidas da Fase 4 e empresta o tijolo)
from texturas import METROS, N, X, Y, celulas, grava, placas, rampa, ruido, suave  # noqa: E402

# o kit usa METROS para a UV sair na escala real. rotulos e fita levam a UV pronta, de 0 a 1
METROS.update(piso_covil=2.0, azulejo_velho=1.5, tijolo_umido=1.0, reboco_umido=3.0, ferro_velho=1.0, rotulos=1.0, fita=1.0)
CELULAS = 2, 6  # colunas e linhas do atlas de rótulos
hexa = lambda h: np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)])


def piso_covil():
    """Ladrilho de despensa, 25 cm, creme e verde-acinzentado, gasto, trincado e com o molhado que o ralo deixou."""
    m, alt, r, am = placas(8, 8, .007, 2, 501, .0022)
    xadrez = ((X * 8).astype(int) + (Y * 8).astype(int)) % 2
    bruto = ruido(502, 1.7)[am]
    t = .52 + .10 * bruto + (r[..., 0] - .5) * .26 + .05 * ruido(503, .6)
    cor = np.where(xadrez[..., None], rampa(t, '#8f8a78', '#b5ae99', '#d0c9b4', '#e2dcc9'), rampa(t, '#55665f', '#71847b', '#8b9d92', '#a5b3a7'))
    racha = suave(.030, .010, np.abs(ruido(504, 2.0))[am]) * suave(.74, .80, r[..., 1])
    lasca = suave(1.95, 2.10, ruido(505, 1.5) + .8 * (1 - suave(0, .02, np.minimum(np.minimum(X * 8 % 1, 1 - X * 8 % 1), np.minimum(Y * 8 % 1, 1 - Y * 8 % 1)) * .25)))
    lodo = suave(.7, 2.1, ruido(506, 2.1))
    molhado = suave(.35, 1.2, ruido(507, 2.4))
    cor = cor * (1 - .55 * racha - .16 * molhado)[..., None]
    cor = cor * (1 - lasca[..., None]) + rampa(.5 + .2 * ruido(508, .9), '#75695a', '#a09280') * lasca[..., None]
    cor = cor * (1 - .34 * lodo[..., None]) + hexa('#5b5c3c') * .34 * lodo[..., None]
    junta = rampa(.5 + .2 * ruido(509, 1.0), '#2f2c25', '#565043')
    cor = cor * m[..., None] + junta * (1 - m[..., None])
    alt = alt * 1.6 + bruto * .00016 - racha * .0010 - lasca * .0026 * m
    return cor, alt, np.clip(.46 + .05 * ruido(510, 1.4) - .30 * molhado + .3 * lasca + (1 - m) * .3 * (1 - molhado), .12, 1)


def azulejo_velho():
    """Azulejo branco de 15 cm com craquelê, cantos lascados, placas caídas e escorrido de ferrugem."""
    m, alt, r, am = placas(10, 10, .004, 1.5, 521, .003)
    t = .62 + (r[..., 0] - .5) * .30 + .06 * ruido(522, 1.8)
    cor = rampa(t, '#aeb5a8', '#cdd2c5', '#e4e6da', '#f0efe4')
    d1, d2, _ = celulas(60, 523)
    craq = suave(.05, .01, d2 - d1) * suave(.45, .75, r[..., 1])
    escorre = suave(.7, 2.2, ruido(524, 1.7, .6, 5))
    caiu = suave(.955, .960, r[..., 2])
    quina = suave(2.0, 2.15, ruido(525, 1.3) + 1.0 * (1 - m))
    falta = np.maximum(caiu, quina)
    cor = cor * (1 - .30 * craq)[..., None]
    cor = cor * (1 - .24 * escorre[..., None] * np.array([.42, .78, 1.15]))
    junta = rampa(.5 + .2 * ruido(526, .9), '#3e3a2f', '#6c6553')
    cor = cor * m[..., None] + junta * (1 - m[..., None])
    fundo = rampa(.5 + .22 * ruido(527, 1.1), '#7d705e', '#a49680', '#bdb09a')
    cor = cor * (1 - falta[..., None]) + fundo * falta[..., None]
    alt = alt * 2.0 * (1 - falta) - falta * .004 + falta * ruido(528, .8) * .0008 - craq * .0002
    return cor, alt, np.clip(.17 + .04 * ruido(529, 1.5) + .6 * falta + .22 * escorre + (1 - m) * .55, .08, 1)


def _umidade(cor, seed):
    """Mancha escura que sobe, salitre branco na borda dela e limo verde."""
    n = ruido(seed, 2.2, .8, 1.4)
    dentro, borda = suave(-.3, 1.7, n), np.exp(-((n - .1) / .22) ** 2)
    limo = suave(1.0, 2.0, ruido(seed + 1, 1.7)) * dentro
    cor = cor * (1 - .34 * dentro)[..., None]
    cor = cor + (hexa('#d8d6c8') - cor) * (0.26 * borda * suave(-.6, .8, ruido(seed + 2, .8)))[..., None]
    return cor * (1 - .42 * limo[..., None]) + hexa('#55613c') * .42 * limo[..., None], dentro


def tijolo_umido():
    """O tijolo de olaria da Fase 4, encharcado."""
    m, cor, alt = texturas_cas._tijolos(4, 14, 1.0, 541)
    arg = rampa(.5 + .18 * ruido(546, 1.0), '#6f665a', '#8e8473', '#a99d89')
    cor = cor + (cor.mean(2, keepdims=True) * np.array([1.12, 1.0, .88]) - cor) * .38  # tijolo encardido, menos vermelho
    cor, dentro = _umidade(cor * m[..., None] + arg * (1 - m[..., None]), 547)
    return cor, alt, np.clip(.86 - .46 * dentro + .05 * ruido(550, 1.2), .2, 1)


def reboco_umido():
    """Reboco de cal azulado que está largando da parede, com muito tijolo à mostra e umidade."""
    base = .58 + .12 * ruido(561, 2.3) + .05 * ruido(562, 1.0)
    cor = rampa(base, '#8b978f', '#a9b4aa', '#c5ccc0', '#dadfd2')
    q = ruido(563, 2.0) + .16 * ruido(564, 1.0)
    caiu, beira = suave(1.38, 1.43, q), suave(1.05, 1.41, q)
    m, tij, alt_t = texturas_cas._tijolos(12, 42, 3.0, 565)
    tij = tij + (tij.mean(2, keepdims=True) * np.array([1.12, 1.0, .88]) - tij) * .38
    tij = tij * m[..., None] + hexa('#8f8473') * (1 - m[..., None])
    trinca = suave(.022, .005, np.abs(ruido(570, 2.0) + .10 * ruido(571, .9))) * suave(0, 1.0, ruido(572, 2.2))
    escorre = suave(.5, 2.1, ruido(573, 1.7, .7, 5))
    cor = cor * (1 - .5 * trinca - .16 * (beira - caiu))[..., None] * (1 - .28 * escorre[..., None] * np.array([.6, .85, 1.1]))
    cor = cor * (1 - caiu[..., None]) + tij * caiu[..., None]
    cor, dentro = _umidade(cor, 574)
    alt = (1 - caiu) * (.013 + ruido(577, 1.6) * .0008 + ruido(578, 2.6, 1, 2) * .0014 - trinca * .002) + caiu * alt_t * .8
    return cor, alt, np.clip(.88 - .36 * dentro + .04 * ruido(579, 1.2), .25, 1)


def ferro_velho():
    """Ferro e aço gastos: metal riscado onde a pintura sobrou e ferrugem empolada no resto. A cor de vértice dá o tom."""
    q = ruido(581, 1.7) + .30 * ruido(582, .7)
    fer = suave(.35, 1.25, q)
    risco = ruido(583, .5, .3, 22) * .5 + ruido(584, .5, 22, .3) * .5
    pit = suave(1.3, 2.4, ruido(585, .6))
    cor = rampa(.60 + .09 * ruido(586, 1.8) + .05 * risco, '#8f9292', '#bcbfbe', '#dcdedb', '#f2f3ef')
    oxido = rampa(.5 + .22 * ruido(587, 1.0), '#5d2f1a', '#94502a', '#bd7440', '#cf9058')
    cor = cor * (1 - fer[..., None]) + oxido * fer[..., None]
    cor = cor * (1 - .4 * pit)[..., None]
    alt = fer * .0007 + fer * ruido(588, .7) * .00025 - pit * .0006 + risco * .00002
    return cor, alt, np.clip(.36 + .42 * fer + .05 * risco + .15 * pit, .2, 1), .88 * (1 - fer) ** 1.4


# ---------- impressos ----------

def texto(frase, w, h, larg=.88, alto=.6):
    """Máscara (h, w) de um texto centrado, com a fonte do próprio Blender. A linha 0 é a de baixo."""
    c = bpy.data.curves.new('t', 'FONT')
    c.body, c.align_x = frase, 'CENTER'
    o = bpy.data.objects.new('t', c)
    bpy.context.scene.collection.objects.link(o)
    me = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    me.calc_loop_triangles()
    v = np.array([q.co[:2] for q in me.vertices])
    tri = np.array([t.vertices[:] for t in me.loop_triangles])
    bpy.data.objects.remove(o)
    a, b = v.min(0), v.max(0)
    S = 3  # amostras por pixel, para a borda sair lisa
    s = min(w * larg / (b[0] - a[0]), h * alto / (b[1] - a[1])) * S
    p = (v - (a + b) / 2) * s + np.array([w, h]) * S / 2
    out = np.zeros((h * S, w * S), bool)
    for t in p[tri]:
        x0, y0 = np.maximum(np.floor(t.min(0)).astype(int), 0)
        x1, y1 = np.minimum(np.ceil(t.max(0)).astype(int) + 1, [w * S, h * S])
        if x1 <= x0 or y1 <= y0:
            continue
        yy, xx = np.mgrid[y0:y1, x0:x1] + .5
        e = [(t[(i + 1) % 3, 0] - t[i, 0]) * (yy - t[i, 1]) - (t[(i + 1) % 3, 1] - t[i, 1]) * (xx - t[i, 0]) for i in range(3)]
        out[y0:y1, x0:x1] |= ((e[0] >= 0) & (e[1] >= 0) & (e[2] >= 0)) | ((e[0] <= 0) & (e[1] <= 0) & (e[2] <= 0))
    return out.reshape(h, S, w, S).mean((1, 3))


def rotulos():
    """Atlas 2 x 6: oito rótulos de lata, dois carimbos de caixote e duas placas de interdição."""
    lw, lh = N // CELULAS[0], N // CELULAS[1]
    cor = np.ones((N, N, 3)) * .5
    y, x = np.mgrid[0:lh, 0:lw]
    v, u = y / lh, x / lw
    pinta = lambda im, mask, c: im * (1 - mask[..., None]) + hexa(c) * mask[..., None]

    def poe(k, im):
        c, l = k % 2, k // 2
        topo = N - (l + 1) * lh
        cor[topo:topo + lh, c * lw:(c + 1) * lw] = im

    # frase, fundo, faixa, letra e fruta
    for k, (frase, fundo, faixa, letra, fruta) in enumerate((
            ('SARDINHA', '#2f6f8f', '#f0e3c0', '#8f2f2a', '#b9c7cc'), ('ERVILHA', '#3f7a45', '#f3ecd0', '#28532f', '#8fc25a'), ('MILHO', '#d9a520', '#f8f0d2', '#7a3a18', '#ffd84a'),
            ('TOMATE', '#b83a2c', '#f6e8cc', '#8c2219', '#e2553a'), ('PÊSSEGO', '#e08a4a', '#fbeed6', '#8a3f1f', '#ffc07a'), ('ATUM', '#27466e', '#e9e4d2', '#1f3557', '#9fb4c4'),
            ('FEIJÃO', '#6b3527', '#f0dcb4', '#4c2016', '#a35a3c'), ('CAFÉ', '#4b2d6b', '#f2e2c0', '#3a2050', '#7a4a2c'))):
        im = np.broadcast_to(hexa(fundo), (lh, lw, 3)).copy()
        im = pinta(im, suave(.31, .30, np.abs(v - .5)), faixa)
        for s in (.08, .92):
            im = pinta(im, suave(.022, .016, np.abs(v - s)), '#d9b04a')
        for cx in (.25, .75):  # a mesma arte nos dois lados da lata
            j = suave(.125, .118, np.hypot((u - cx) * 1.0, (v - .5) * lh / lw * .95))
            im = pinta(im, j, fundo)
            for q in range(5):
                a = q * 2 * np.pi / 5 + .3
                im = pinta(im, suave(.040, .034, np.hypot(u - cx - .062 * np.cos(a), (v - .5) * lh / lw - .042 * np.sin(a))), fruta)
        for cx in (0, .5):
            t = texto(frase, lw // 4, lh, .94, .30)
            t = np.roll(np.pad(t, ((0, 0), (0, lw - lw // 4))), int(cx * lw) - lw // 8, 1)
            im = pinta(im, t, letra)
        poe(k, im)
    pinho = lambda s: rampa(.5 + .16 * ruido(s, .8, 26, .4)[:lh, :lw] + .06 * ruido(s + 1, 1.8)[:lh, :lw], '#7f6547', '#a98a63', '#c4a67c')
    for k, frase, tinta in ((8, 'SABÃO DA RAINHA', '#7a2230'), (9, 'FRÁGIL', '#2b2a2c')):
        gasto = .45 + .55 * suave(-1.6, -.2, ruido(590 + k, .9)[:lh, :lw])
        im = pinho(600 + k)
        moldura = suave(.045, .05, np.minimum(u * 3, np.minimum((1 - u) * 3, np.minimum(v, 1 - v)))) * suave(.085, .08, np.minimum(u * 3, np.minimum((1 - u) * 3, np.minimum(v, 1 - v))))
        poe(k, pinta(im, np.maximum(texto(frase, lw, lh, .84, .46), moldura) * gasto * .9, tinta))
    for k, frase in ((10, 'INTERDITADO'), (11, 'DEDETIZAÇÃO')):
        im = np.broadcast_to(hexa('#f2c222'), (lh, lw, 3)).copy()
        faixa = (v < .17) | (v > .83)
        im = pinta(im, (faixa & (((u * lw + v * lh) / 34 % 1) < .5)).astype(float), '#1b1a1b')
        poe(k, pinta(im, texto(frase, lw, lh, .90, .42), '#1b1a1b'))
    suja = suave(.6, 2.4, ruido(620, 1.9))
    cor = cor * (1 - .34 * suja[..., None] * np.array([.8, 1, 1.2])) * (1 + .03 * ruido(621, .5))[..., None]
    return cor, ruido(622, 1.8) * .00004, .50 + .08 * ruido(623, 1.6) + .15 * suja


def fita():
    """Fita zebrada de interdição. Um módulo de 1024 x 128, repetido ao longo do comprimento."""
    h = N // 8
    y, x = np.mgrid[0:h, 0:N]
    listra = suave(.47, .53, np.abs(((x + y) / 128) % 1 - .5) * 2)
    im = hexa('#f4c423') * (1 - listra[..., None]) + hexa('#17171a') * listra[..., None]
    meio = suave(.31, .30, np.abs(x / N - .5))
    im = im * (1 - meio[..., None]) + hexa('#f4c423') * meio[..., None]
    t = texto('INTERDITADO', N, h, .54, .60)
    im = im * (1 - t[..., None]) + hexa('#17171a') * t[..., None]
    r = ruido(630, 1.4)[:h]
    return im * (.95 + .04 * r)[..., None], r * .0004, .42 + .05 * r


TODAS = (piso_covil, azulejo_velho, tijolo_umido, reboco_umido, ferro_velho, rotulos, fita)

if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1:]
    saida = Path(args[0]).resolve()
    saida.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for f in TODAS:
        if args[1:] and f.__name__ not in args[1:]:
            continue
        cor, alt, rug, *metal = f()
        grava(saida, f.__name__, cor, alt, rug, METROS[f.__name__], metal=metal[0] if metal else 0.0)
        print('textura', f.__name__, flush=True)
