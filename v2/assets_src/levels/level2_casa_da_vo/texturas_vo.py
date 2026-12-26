"""Fase 2: as texturas que só a Casa da Vó usa. As comuns (madeira, reboco, tecido...) vêm da Fase 1 pelo caminho res://.

Uso: blender -b --factory-startup --python v2/assets_src/levels/level2_casa_da_vo/texturas_vo.py -- <pasta de saída> [nomes...]
"""
import sys
from pathlib import Path

import bpy
import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from texturas import METROS, N, X, Y, celulas, grava, placas, rampa, ruido, suave  # noqa: E402

# o kit usa METROS para a UV sair na escala real: registrar antes de modelar
METROS.update(ladrilho_vo=.8, azulejo_vo=.6, cimento=2.0, caquinho=1.0, terra=1.5, renda=.3)


def cor_de(h):
    return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])


def pintor(cor):
    def pinta(mask, c):
        cor[:] = cor * (1 - mask[..., None]) + cor_de(c) * mask[..., None]
    return pinta


def ladrilho_vo():
    """Ladrilho hidráulico da cozinha: roseta no centro e losango nos cantos, 4 x 4 peças de 20 cm."""
    m, alt, r, _ = placas(4, 4, .0018, .8, 19, .0006)
    u, v = np.abs((X * 4) % 1 - .5) * 2, np.abs((Y * 4) % 1 - .5) * 2
    rc, a = np.hypot(u, v), np.arctan2(v, u)
    canto = (1 - u) + (1 - v)
    cor = np.broadcast_to(cor_de('e6d9bd'), (N, N, 3)).copy()
    pinta, f = pintor(cor), .02
    pinta(suave(-f, f, .66 - canto), '37584a')
    pinta(suave(-f, f, .40 - canto), 'c08f3c')
    pinta(suave(-f, f, .16 - canto), '8d3529')
    pinta(suave(-f, f, .74 - rc - .20 * np.abs(np.sin(2 * a))), '8d3529')
    pinta(suave(-f, f, .52 - rc - .16 * np.abs(np.sin(2 * a))), 'e6d9bd')
    pinta(suave(-f, f, .42 * np.abs(np.cos(2 * a)) ** .6 + .04 - rc), '37584a')
    pinta(suave(-f, f, .17 - rc), 'c08f3c')
    pinta(suave(-f, f, .07 - rc), '2c2a27')
    pinta(suave(-f, f, np.maximum(u, v) - .93) * suave(.55, .6, canto), 'b8a27c')  # filete na borda
    cor *= (.93 + .05 * ruido(161, 1.4) + .025 * ruido(162, .4) + (r[..., 2] - .5) * .09)[..., None]
    cor = cor * m[..., None] + cor_de('6f6254') * (1 - m[..., None])
    return cor, alt * .6, .30 + .06 * ruido(163, 1.5) + (1 - m) * .5


def azulejo_vo():
    """Azulejo antigo branco com flor de cobalto, 4 x 4 peças de 15 cm."""
    m, alt, r, _ = placas(4, 4, .002, .6, 23, .0016)
    u, v = np.abs((X * 4) % 1 - .5) * 2, np.abs((Y * 4) % 1 - .5) * 2
    rc, a = np.hypot(u, v), np.arctan2(v, u)
    ro, ao = np.hypot(1 - u, 1 - v), np.arctan2(1 - v, 1 - u)
    cor = np.broadcast_to(cor_de('eef0ea'), (N, N, 3)).copy()
    pinta, f = pintor(cor), .025
    pinta(suave(-f, f, .50 * np.abs(np.cos(2 * a)) ** .5 - rc), '2f5590')
    pinta(suave(-f, f, .13 - rc), 'eef0ea')
    pinta(suave(-f, f, .07 - rc), '2f5590')
    pinta(suave(-f, f, .46 - ro) * suave(-f, f, ro - .36), '41699f')
    pinta(suave(-f, f, .30 * np.abs(np.sin(2 * ao)) ** .5 + .03 - ro), '2f5590')
    pinta(suave(-f, f, .05 - np.abs(np.abs(u - v))) * suave(.56, .6, rc) * suave(.50, .55, ro), '7d97bd')
    cor *= (.97 + .03 * ruido(171, 2) + (r[..., 2] - .5) * .07)[..., None]
    cor = cor * m[..., None] + cor_de('b4b0a6') * (1 - m[..., None])
    return cor, alt + ruido(172, 3) * .00008, .11 + .02 * ruido(173, 1.6) + (1 - m) * .7


def cimento():
    """Cimento queimado vermelhão, com juntas de 1 m."""
    m, alt, r, _ = placas(2, 2, .003, 2.0, 29, .0003)
    t = .52 + .16 * ruido(181, 2.3) + .06 * ruido(182, 1.0) + (r[..., 2] - .5) * .10
    cor = rampa(t, '#6e2a20', '#8c382a', '#a14636', '#b25b47')
    gasto = suave(.9, 2.2, ruido(183, 1.8))
    cor = cor * (1 - .25 * gasto[..., None]) + cor_de('b98e78') * .25 * gasto[..., None]
    cor = cor * (.55 + .45 * m[..., None])
    return cor, alt * .4 + ruido(184, 2.4) * .00012, .26 + .08 * ruido(185, 1.5) + gasto * .3


def caquinho():
    """Caco de cerâmica vermelho com um ou outro amarelo e preto, o piso de quintal mineiro."""
    d1, d2, idx = celulas(14, 31)
    junta = suave(.035, .085, d2 - d1)
    rng = np.random.default_rng(32)
    q = rng.random(14 * 14)
    tons = np.where(q[:, None] < .08, cor_de('d8ad48'), np.where(q[:, None] < .14, cor_de('35302c'), cor_de('a4483a')))
    tons = tons * (.82 + .36 * rng.random(14 * 14))[:, None]
    cor = tons[idx] * (.93 + .07 * ruido(191, 1.6) + .03 * ruido(192, .5))[..., None]
    cor = cor * junta[..., None] + cor_de('b3a896') * (.9 + .08 * ruido(193, 1.0))[..., None] * (1 - junta[..., None])
    return cor, junta * .0016 + ruido(194, 2.2) * .0003, .46 + .08 * ruido(195, 1.4) + (1 - junta) * .4


def terra():
    """Neutra e granulada: a cor de vértice faz terra ou grama."""
    d1, _, idx = celulas(60, 33)
    pedra = suave(.45, .2, d1) * (np.random.default_rng(34).random(3600)[idx] > .72)
    h = ruido(201, 2.0) * .004 + ruido(202, .8) * .0016 + pedra * .006
    t = .50 + .17 * ruido(203, 1.3) + .10 * ruido(204, .4) + .22 * pedra
    return rampa(t, '#8a857d', '#c4beb4', '#eae5da', '#fffcf4'), h, .93


def renda():
    """Renda de crochê: fio claro em roda e xadrez, com furos de verdade no canal alfa."""
    u, v = (X * 4) % 1 - .5, (Y * 4) % 1 - .5
    rc, a = np.hypot(u, v), np.arctan2(v, u)
    fio = lambda d, w: suave(w + .006, w - .006, np.abs(d))
    m = fio(rc - .40, .045) + fio(rc - .24 - .05 * np.cos(8 * a), .035) + suave(.135, .11, rc - .03 * np.cos(6 * a))
    m += fio(np.abs(u) - .5, .05) + fio(np.abs(v) - .5, .05)
    m += fio(np.sin(a * 8), .28) * (rc > .26) * (rc < .40) + fio(np.sin(a * 4 + .78), .2) * (rc > .1) * (rc < .24)
    m += suave(.16, .13, np.hypot(np.abs(u) - .5, np.abs(v) - .5))
    m = np.clip(m, 0, 1)
    tom = .80 + .14 * ruido(211, .4) + .04 * ruido(212, 2)
    cor = rampa(tom, '#c9bfa8', '#eee6d2', '#fffaee')
    return cor, m * .0022, .9, m


TODAS = (ladrilho_vo, azulejo_vo, cimento, caquinho, terra, renda)

if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1:]
    saida = Path(args[0]).resolve()
    saida.mkdir(parents=True, exist_ok=True)
    for f in TODAS:
        if args[1:] and f.__name__ not in args[1:]:
            continue
        cor, alt, rug, *alfa = f()
        nome = f.__name__
        grava(saida, nome, cor, alt, rug, METROS[nome], lado=512 if nome in ('terra', 'renda') else N)
        if alfa:  # a renda precisa do alfa, que grava() não escreve
            h, w = alfa[0].shape
            img = bpy.data.images.new('a', w, h, alpha=True)
            img.pixels.foreach_set(np.dstack([np.clip(cor, 0, 1), alfa[0]]).astype(np.float32).ravel())
            img.scale(512, 512)
            img.file_format, img.filepath_raw = 'WEBP', str(saida / f'{nome}_cor.webp')
            img.save(quality=90)
        print('textura', nome, flush=True)
