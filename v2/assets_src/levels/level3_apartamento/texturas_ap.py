"""Fase 3: as texturas do apartamento. As comuns (madeira, reboco, tecido, couro, quadros...) vêm da Fase 1 pelo caminho res://.

Uso: blender -b --factory-startup --python v2/assets_src/levels/level3_apartamento/texturas_ap.py -- <pasta de saída> [nomes...]
"""
import sys
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from texturas import METROS, N, X, Y, celulas, grava, placas, rampa, ruido, suave, veios  # noqa: E402

# o kit usa METROS para a UV sair na escala real: registrar antes de modelar
METROS.update(vinilico=2.4, porcelanato=1.6, concreto=2.0, quartzo=1.0, fachada=6.0)


def vinilico():
    """Réguas claras de carvalho, 20 cm x 1,20 m, com junta fina e veio discreto."""
    tom, poro = veios(301)
    tom, poro = tom.T, poro.T  # réguas ao longo de X
    rng = np.random.default_rng(302)
    nl, comp = 12, 2
    lin = (Y * nl).astype(int)
    u = X * comp + rng.random(nl)[lin]
    col = u.astype(int) % comp
    fu, fv = u % 1, Y * nl - lin
    m = suave(.0004, .0014, np.minimum(np.minimum(fu, 1 - fu) * 1.2, np.minimum(fv, 1 - fv) * .2))
    r = rng.random((nl, comp, 3))[lin, col]
    o = rng.integers(0, N, (nl, comp, 2))[lin, col]
    am = ((Y * N).astype(int) + o[..., 0]) % N, ((X * N).astype(int) + o[..., 1]) % N
    t = tom[am] * .55 + (r[..., 0] - .5) * .30 + .26
    cor = rampa(t, '#9f8466', '#bea385', '#d4bc9d', '#e4d1b4') * (1 - .06 * np.clip(poro[am], 0, 3)[..., None])
    return cor * (.62 + .38 * m[..., None]), m * .0005 - np.clip(poro[am], 0, 3) * .000015, .40 + .04 * ruido(303, 1.6) + .03 * np.clip(poro[am], -1, 2) + (1 - m) * .3


def porcelanato():
    """Porcelanato acetinado de 80 x 80 cm, com rejunte fino e veio bem leve."""
    m, alt, r, am = placas(2, 2, .0022, 1.6, 311, .0004)
    nuvem = (.58 + .12 * ruido(312, 2.2))[am] + (r[..., 2] - .5) * .08 + .02 * ruido(313, .8)
    veia = np.exp(-(np.abs(ruido(314, 2.4)) / .028))[am]
    cor = rampa(nuvem, '#bdb6aa', '#d3cdc2', '#e3ded4', '#eeeae2') * (1 - .09 * veia[..., None])
    cor = cor * m[..., None] + np.array([.62, .60, .56]) * (1 - m[..., None])
    return cor, alt * .5 + ruido(315, 2.6) * .000025, .26 + .03 * ruido(316, 1.6) + (1 - m) * .6


def concreto():
    """Concreto aparente, com manchas de forma e os furos das travas a cada metro."""
    mancha = ruido(321, 2.3) * .10 + ruido(322, 1.4) * .05 + ruido(323, .4) * .025
    d = np.hypot((X * 2) % 1 - .5, (Y * 2) % 1 - .5) * 1.0  # em metros
    furo = suave(.016, .012, d)
    bolha = suave(2.6, 3.4, ruido(324, .5))
    linha = suave(.004, .001, np.abs((Y * 2) % 1 - .02) * 1.0)  # emenda das chapas
    cor = rampa(.55 + mancha, '#8f8c87', '#aaa7a1', '#bfbcb5', '#cfccc5') * (1 - .35 * furo - .22 * bolha - .10 * linha)[..., None]
    alt = ruido(325, 2.0) * .0004 - furo * .006 - bolha * .0012 - linha * .0008
    return cor, alt, .74 + .05 * ruido(326, 1.5)


def quartzo():
    """Quartzo branco com pontilhado fino."""
    _, _, idx = celulas(130, 331)
    grao = np.random.default_rng(332).random(130 * 130)[idx]
    cor = rampa(.62 + .10 * ruido(333, 2.2) + (grao - .5) * .34, '#b9b6af', '#dddad3', '#efece6', '#faf8f3')
    return cor, ruido(334, 2.8) * .00001, .14 + .02 * ruido(335, 1.2)


def fachada():
    """Fachada urbana de 6 x 6 m: dois andares, dois vãos. Parede neutra, tingida pela cor de vértice."""
    u, v = (X * 2) % 1, (Y * 2) % 1
    vao = (u > .14) & (u < .86) & (v > .26) & (v < .84)
    caixilho = vao & ((np.abs(u - .5) < .018) | (u < .17) | (u > .83) | (v < .29) | (v > .81))
    peitoril = (u > .11) & (u < .89) & (v > .23) & (v <= .26)
    laje = v < .06
    parede = (.90 + .03 * ruido(341, 1.8) + .02 * ruido(342, .5))[..., None] * np.ones(3)
    rng = np.random.default_rng(343)
    acesa = rng.random((2, 2))[(Y * 2).astype(int), (X * 2).astype(int)]
    reflexo = .5 + .9 * (v - .55) + .15 * ruido(344, 2.6) + (acesa - .5) * .5
    vidro = rampa(reflexo, '#3a4650', '#566673', '#8598a5', '#b9c8d2')
    cor = np.where(vao[..., None], vidro, parede)
    cor = np.where(caixilho[..., None], .34, cor)
    cor = np.where(peitoril[..., None], .98, cor)
    cor = np.where(laje[..., None], .78, cor)
    alt = np.where(vao, -.04, 0) + np.where(peitoril, .03, 0) + np.where(caixilho, .015, 0)
    return cor, alt, np.where(vao & ~caixilho, .12, .82)


TODAS = (vinilico, porcelanato, concreto, quartzo, fachada)

if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1:]
    saida = Path(args[0]).resolve()
    saida.mkdir(parents=True, exist_ok=True)
    for f in TODAS:
        if args[1:] and f.__name__ not in args[1:]:
            continue
        cor, alt, rug = f()
        grava(saida, f.__name__, cor, alt, rug, METROS[f.__name__], lado=512 if f.__name__ in ('quartzo', 'fachada') else N)
        print('textura', f.__name__, flush=True)
