"""Gera todos os SFX de Gatas em Ação v2 por síntese procedural (só biblioteca padrão).

Uso: python v2/assets_src/audio/generate_sfx.py
Saída: v2/game/audio/sfx/<categoria>/*.wav e v2/game/audio/sfx_manifest.json
A mesma versão do script gera sempre os mesmos arquivos (semente fixa por arquivo).
"""
import json
import math
import random
import shutil
import struct
import zlib
from pathlib import Path

SR = 44100
PEAK = 10 ** (-1.5 / 20)  # folga sob o teto de -1 dBFS
AUDIO = Path(__file__).resolve().parents[2] / "game" / "audio"
TAU = 2 * math.pi


# ---------- blocos de síntese ----------

def buf(dur):
    return [0.0] * int(dur * SR)


def curve(points, t):
    """Interpolação linear em [(t, valor), ...]."""
    if t <= points[0][0]:
        return points[0][1]
    for (t0, v0), (t1, v1) in zip(points, points[1:]):
        if t <= t1:
            return v0 + (v1 - v0) * (t - t0) / (t1 - t0)
    return points[-1][1]


def env(i, n, attack, decay):
    t = i / SR
    a = min(1.0, t / attack) if attack else 1.0
    release = min(1.0, (n - i) / (0.004 * SR))  # evita clique no corte
    return a * math.exp(-t / decay) * release


def add(out, part, at=0.0, gain=1.0, wrap=False):
    start = int(at * SR)
    for i, v in enumerate(part):
        j = start + i
        if wrap:
            j %= len(out)
        elif j >= len(out):
            break
        out[j] += v * gain


def tone(dur, freq, decay=1e9, attack=0.002, harmonics=(1.0,), vib=(0, 0)):
    """freq: número ou [(t, hz), ...]. vib: (taxa_hz, profundidade relativa)."""
    n = int(dur * SR)
    pts = freq if isinstance(freq, list) else [(0, freq)]
    out, phase = [], 0.0
    for i in range(n):
        t = i / SR
        f = curve(pts, t) * (1 + vib[1] * math.sin(TAU * vib[0] * t))
        phase += TAU * f / SR
        s = sum(a * math.sin(phase * (k + 1)) for k, a in enumerate(harmonics) if f * (k + 1) < SR / 2)
        out.append(s * env(i, n, attack, decay))
    return out


def svf(x, cutoff, q=0.7, mode="lp"):
    """Filtro de estado variável (TPT). cutoff: número ou [(t, hz), ...]."""
    pts = cutoff if isinstance(cutoff, list) else [(0, cutoff)]
    k, ic1, ic2, out = 1 / q, 0.0, 0.0, []
    for i, v0 in enumerate(x):
        if i % 32 == 0:
            g = math.tan(math.pi * min(curve(pts, i / SR), SR * 0.45) / SR)
            a1 = 1 / (1 + g * (g + k))
            a2, a3 = g * a1, g * g * a1
        v3 = v0 - ic2
        v1 = a1 * ic1 + a2 * v3
        v2 = ic2 + a2 * ic1 + a3 * v3
        ic1, ic2 = 2 * v1 - ic1, 2 * v2 - ic2
        out.append(v2 if mode == "lp" else v1 * k if mode == "bp" else v0 - k * v1 - v2)
    return out


def noise(rng, dur, cutoff, q=0.7, mode="lp", decay=1e9, attack=0.001):
    n = int(dur * SR)
    out = svf([rng.uniform(-1, 1) for _ in range(n)], cutoff, q, mode)
    return [v * env(i, n, attack, decay) for i, v in enumerate(out)]


def partials(dur, freqs, decay, rng):
    """Corpo ressonante (vidro, metal): parciais inarmônicas, as agudas morrem antes."""
    out = buf(dur)
    for k, f in enumerate(freqs):
        add(out, tone(dur, f * rng.uniform(0.99, 1.01), decay / (1 + 0.4 * k), 0.0005), 0, 1 / (1 + 0.5 * k))
    return out


# ---------- passos ----------

def passo_ceramica(rng):
    out = buf(0.14)
    add(out, noise(rng, 0.05, rng.uniform(3200, 4200), 1.5, "bp", 0.008), 0, 1.0)
    add(out, tone(0.08, rng.uniform(900, 1100), 0.012), 0, 0.35)
    add(out, noise(rng, 0.04, 6500, 0.7, "hp", 0.006), rng.uniform(0.018, 0.03), 0.3)  # unha no piso
    return out


def passo_madeira(rng):
    out = buf(0.18)
    add(out, tone(0.14, [(0, rng.uniform(210, 260)), (0.1, 130)], 0.03), 0, 1.0)
    add(out, noise(rng, 0.06, rng.uniform(700, 950), 2.5, "bp", 0.014), 0, 0.9)
    return out


def passo_tapete_sofa(rng):
    out = buf(0.2)
    add(out, noise(rng, 0.18, rng.uniform(420, 620), 0.7, "lp", 0.04, 0.008), 0, 1.0)
    add(out, noise(rng, 0.12, 2400, 0.6, "bp", 0.025, 0.012), 0.01, 0.12)  # fibras
    return out


# ---------- gatas ----------

def meow(rng, dur, pitch, f1, f2, vib):
    src = tone(dur, pitch, 1e9, 0.02, [1 / k for k in range(1, 14)], vib)
    breath = noise(rng, dur, 3000, 0.7, "bp")
    src = [s + 0.08 * b for s, b in zip(src, breath)]
    out = [0.25 * v for v in svf(src, 4000)]
    add(out, svf(src, f1, 5, "bp"))
    add(out, svf(src, f2, 7, "bp"), 0, 0.7)
    shape = [(0, 0), (0.03, 1), (dur * 0.65, 0.85), (dur, 0)]
    return [v * curve(shape, i / SR) for i, v in enumerate(out)]


def miado_ziluzinha(rng):  # agudo, seco e descendente: ordem
    d = 0.34
    return meow(rng, d, [(0, 720), (0.07, 940), (0.2, 860), (d, 610)],
                [(0, 500), (0.1, 1150), (d, 700)], [(0, 2900), (0.1, 2300), (d, 1400)], (7, 0.01))


def miado_bilili(rng):  # "mrrp?": trinado no começo e sobe no fim
    d = 0.52
    out = meow(rng, d, [(0, 420), (0.12, 520), (0.3, 470), (d, 760)],
               [(0, 350), (0.16, 850), (d, 600)], [(0, 1100), (0.16, 1700), (d, 2300)], (5, 0.015))
    return [v * (1 - 0.6 * max(0, math.sin(TAU * 28 * i / SR)) if i < 0.12 * SR else 1) for i, v in enumerate(out)]


def ronronar(rng):
    d = 3.0
    body = noise(rng, d, 320, 0.8)
    add(body, tone(d, 52, harmonics=(1, 0.6, 0.35, 0.2)), 0, 0.25)
    out = []
    for i, v in enumerate(body):
        t = i / SR
        pulse = max(0.0, math.sin(TAU * 26 * t)) ** 2
        breath = 0.6 + 0.4 * math.sin(TAU * 0.75 * t + 0.9)
        out.append(v * (0.12 + pulse) * breath * curve([(0, 0.4), (0.08, 1), (2.6, 1), (d, 0)], t))
    return out


def comer_tigela(rng):
    out = buf(0.75)
    for k in range(4):
        at = k * 0.16
        for _ in range(5):
            add(out, noise(rng, 0.03, rng.uniform(1500, 3800), 2, "bp", 0.006), at + rng.uniform(0, 0.05), rng.uniform(0.4, 1))
        add(out, partials(0.12, [1850, 2930, 4400], 0.025, rng), at, 0.12)  # tigela
    return out


def cavar_areia(rng):
    out = buf(1.9)  # duração do clip interact_litter
    for k, at in enumerate([0.0, 0.25, 0.5, 0.75, 1.0, 1.3]):
        c = 2600 if k % 2 else 1900
        add(out, noise(rng, 0.24, [(0, c), (0.2, c * 0.45)], 0.8, "bp", 0.07, 0.015), at, 1.0)
        for _ in range(30):
            add(out, noise(rng, 0.006, rng.uniform(2500, 7000), 3, "bp", 0.0015), at + rng.uniform(0.02, 0.3), rng.uniform(0.1, 0.5))
    return out


def zoomies(rng):
    out = buf(0.9)
    add(out, tone(0.55, [(0, 220), (0.45, 1760)], 0.5, 0.01, (1, 0.4, 0.2)), 0, 0.6)
    add(out, noise(rng, 0.7, [(0, 500), (0.5, 6000)], 1.5, "bp", 0.4, 0.05), 0, 0.9)
    for k, f in enumerate([1319, 1568, 2093, 2637]):
        add(out, tone(0.25, f, 0.07), 0.4 + 0.07 * k, 0.4)
    return out


def troca_personagem(rng):
    out = buf(0.42)
    add(out, noise(rng, 0.2, [(0, 600), (0.18, 4500)], 1.2, "bp", 0.1, 0.03), 0, 0.8)
    add(out, tone(0.12, 660, 0.05, 0.003, (1, 0.3)), 0.06, 0.6)
    add(out, tone(0.25, 988, 0.08, 0.003, (1, 0.3)), 0.15, 0.7)
    return out


# ---------- combate ----------

def unhada_arranhao(rng):
    out = buf(0.24)
    add(out, noise(rng, 0.11, [(0, 1200), (0.09, 6000)], 1.2, "bp", 0.06, 0.02), 0, 0.8)  # corte no ar
    for k in range(3):
        add(out, noise(rng, 0.09, [(0, 5200), (0.08, 2400)], 3, "bp", 0.025), 0.06 + 0.018 * k, 0.9)
    return out


def barrigada_sismica(rng):
    out = buf(1.4)
    add(out, tone(1.0, [(0, 120), (0.1, 58), (0.8, 32)], 0.32, 0.001, (1, 0.35, 0.15)), 0, 1.3)
    add(out, noise(rng, 0.2, 1800, 0.7, "lp", 0.04), 0, 0.9)
    rumble = noise(rng, 1.35, 130, 0.9, "lp", 0.45)
    add(out, [v * (0.6 + 0.4 * math.sin(TAU * 17 * i / SR)) for i, v in enumerate(rumble)], 0.04, 2.5)  # tremor
    for _ in range(14):
        add(out, noise(rng, 0.03, rng.uniform(900, 3000), 4, "bp", 0.007), rng.uniform(0.12, 0.8), 0.18)  # louça
    return out


def kick(rng, big=False):
    d = 0.3 if big else 0.08
    out = tone(d, [(0, 260 if big else 330), (d * 0.7, 60 if big else 120)], 0.09 if big else 0.022)
    add(out, noise(rng, d, 2200 if big else 1500, 0.8, "lp", 0.04 if big else 0.012), 0, 0.8)
    return out


def coelhinho(rng):
    out = buf(1.0)
    for k in range(7):  # 0.092 = kick_interval_s em characters.json
        add(out, kick(rng), k * 0.092, rng.uniform(0.6, 0.85))
    add(out, kick(rng, True), 7 * 0.092, 1.4)
    return out


def dano_gata(rng):
    out = buf(0.3)
    add(out, noise(rng, 0.08, 1400, 0.8, "lp", 0.02), 0, 1.0)
    add(out, tone(0.25, [(0, 880), (0.05, 700), (0.22, 340)], 0.09, 0.004, (1, 0.5, 0.3), (32, 0.04)), 0.01, 0.6)
    return out


def bloqueio_carapaca(rng):  # "toc-tlim" seco e oco: golpe imune
    out = buf(0.35)
    add(out, partials(0.3, [523, 1187, 1931, 2753, 3889], 0.07, rng), 0, 0.7)
    add(out, noise(rng, 0.09, 380, 6, "bp", 0.02), 0, 1.6)
    add(out, noise(rng, 0.02, 5000, 0.7, "hp", 0.004), 0, 0.5)
    return out


# ---------- baratas e chefão ----------

def barata_patinhas(rng):  # loop
    out = buf(0.4)
    for k in range(16):
        tap = noise(rng, 0.018, rng.uniform(3000, 6500), 4, "bp", 0.0035)
        add(out, tap, k * 0.025 + (rng.uniform(0, 0.006) if k else 0), rng.uniform(0.5, 1), wrap=True)
    return out


def barata_asas(rng):  # loop: 0.5 s com ciclos inteiros de 140 Hz, 24 Hz e 6 Hz
    d, fade = 0.5, int(0.05 * SR)
    hiss = noise(rng, d + 0.05, 2600, 1.2, "bp")
    for i in range(fade):  # emenda a sobra no começo
        w = i / fade
        hiss[i] = hiss[i] * w + hiss[int(d * SR) + i] * (1 - w)
    out = []
    for i in range(int(d * SR)):
        t = i / SR
        flap = 0.3 + 0.7 * abs(math.sin(math.pi * 140 * t))
        wobble = 1 + 0.18 * math.sin(TAU * 24 * t) + 0.12 * math.sin(TAU * 6 * t)
        buzz = sum(math.sin(TAU * 140 * k * t) / k for k in range(1, 9))
        out.append((0.35 * buzz + 1.2 * hiss[i]) * flap * wobble)
    return out


def barata_nuvem_toxica(rng):
    d = 4.0  # duração da nuvem em enemies.json
    out = noise(rng, d, [(0, 4500), (0.4, 1800), (d, 700)], 0.8, "bp", 1.6, 0.004)
    for _ in range(45):
        f = rng.uniform(180, 600)
        add(out, tone(0.06, [(0, f), (0.05, f * 2)], 0.02, 0.008), rng.uniform(0.05, 3.2), rng.uniform(0.05, 0.22))
    return out


def barata_abate(rng):
    out = buf(0.3)
    add(out, noise(rng, 0.07, 2800, 1.0, "bp", 0.018), 0, 1.0)  # crec
    for _ in range(7):
        add(out, noise(rng, 0.012, rng.uniform(2000, 6000), 3, "bp", 0.002), rng.uniform(0, 0.06), 0.8)
    add(out, tone(0.18, [(0, 520), (0.15, 90)], 0.06), 0.015, 0.6)  # "pof" cartunesco
    add(out, noise(rng, 0.22, 700, 0.7, "lp", 0.06, 0.01), 0.02, 0.5)
    return out


def baratona_rugido(rng):  # clip roar: 1.4 s
    d = 1.5
    src = tone(d, [(0, 85), (0.25, 170), (0.9, 140), (d, 70)], harmonics=[1 / k for k in range(1, 20)], vib=(9, 0.05))
    src = [s * (0.65 + 0.35 * math.sin(TAU * 38 * i / SR)) + rng.uniform(-0.5, 0.5) for i, s in enumerate(src)]
    out = svf(src, [(0, 500), (0.3, 900), (d, 400)], 3, "bp")
    add(out, svf(src, [(0, 1500), (0.3, 2600), (d, 1200)], 5, "bp"), 0, 0.6)
    add(out, svf(src, 220, 1.0), 0, 0.5)
    return [math.tanh(1.6 * v) * curve([(0, 0.15), (0.2, 1), (1.1, 0.9), (d, 0)], i / SR) for i, v in enumerate(out)]


def baratona_quebra_estagio(rng):
    out = buf(1.8)
    add(out, noise(rng, 0.25, 3500, 0.6, "lp", 0.06), 0, 1.0)
    add(out, tone(0.8, [(0, 110), (0.6, 35)], 0.25, 0.001, (1, 0.4)), 0, 1.0)
    for _ in range(18):  # tampinhas voando
        f = rng.uniform(1400, 3600)
        add(out, partials(0.2, [f, f * 1.73, f * 2.41], 0.04, rng), rng.uniform(0.05, 0.9), rng.uniform(0.15, 0.4))
    add(out, tone(0.9, [(0, 700), (0.8, 180)], 0.6, 0.05, (1, 0.5, 0.25), (11, 0.06)), 0.55, 0.45)  # chilique
    return out


# ---------- objetos (chaves "sound" de levels.json) ----------

def prop_clink(rng):
    out = partials(0.6, [2210, 3520, 5170, 7040], 0.14, rng)
    add(out, partials(0.3, [2650, 4230, 6100], 0.06, rng), 0.11, 0.5)  # segundo quique
    add(out, noise(rng, 0.02, 6000, 0.7, "hp", 0.004), 0, 0.8)
    return out


def prop_crash(rng):
    out = buf(0.9)
    add(out, noise(rng, 0.2, 2500, 0.6, "bp", 0.05), 0, 1.3)
    add(out, tone(0.2, [(0, 180), (0.15, 70)], 0.05), 0, 0.8)
    for _ in range(22):  # cacos
        f = rng.uniform(1500, 5000)
        add(out, partials(0.18, [f, f * 1.61], rng.uniform(0.015, 0.06), rng), rng.uniform(0.02, 0.45), rng.uniform(0.1, 0.45))
    return out


def prop_clang(rng):
    out = partials(1.1, [437, 1013, 1678, 2521, 3407, 4630], 0.35, rng)
    add(out, noise(rng, 0.03, 3000, 0.8, "bp", 0.006), 0, 0.8)
    return out


def prop_plastic(rng):
    out = buf(0.35)
    for at, g in [(0, 1.0), (0.11, 0.55), (0.18, 0.3)]:  # quicadas
        add(out, tone(0.06, [(0, 640), (0.05, 470)], 0.014, 0.001, (1, 0.4, 0.3)), at, g)
        add(out, noise(rng, 0.03, 2100, 2.5, "bp", 0.006), at, g)
    return out


def prop_paper(rng):
    out = buf(0.3)
    add(out, noise(rng, 0.12, 900, 0.9, "bp", 0.03), 0, 1.0)
    for _ in range(12):
        add(out, noise(rng, 0.02, rng.uniform(3000, 6000), 1.5, "bp", 0.004), rng.uniform(0, 0.2), 0.3)
    return out


def prop_thud(rng):  # queda pesada
    out = buf(0.55)
    add(out, tone(0.45, [(0, 140), (0.25, 48)], 0.11, 0.001, (1, 0.3)), 0, 1.2)
    add(out, noise(rng, 0.15, 500, 0.8, "lp", 0.035), 0, 1.4)
    return out


def prop_scrape(rng):
    d = 0.8
    out = noise(rng, d, 520, 3.5, "bp")
    add(out, tone(d, 92, harmonics=(1, 0.7, 0.5, 0.4, 0.3), vib=(13, 0.08)), 0, 0.12)
    return [v * (0.55 + 0.45 * abs(math.sin(TAU * 11 * i / SR))) * curve([(0, 0.3), (0.06, 1), (0.6, 1), (d, 0)], i / SR)
            for i, v in enumerate(out)]


# ---------- movimento e habilidades ----------

def pulo(rng):
    out = buf(0.22)
    add(out, noise(rng, 0.14, [(0, 500), (0.12, 2600)], 1.2, "bp", 0.07, 0.01), 0, 0.9)
    add(out, tone(0.14, [(0, 240), (0.12, 520)], 0.06, 0.004), 0, 0.5)
    return out


def pouso(rng):
    out = buf(0.2)
    add(out, tone(0.14, [(0, 170), (0.1, 70)], 0.035), 0, 1.0)
    add(out, noise(rng, 0.12, 800, 0.7, "lp", 0.025), 0, 1.2)
    add(out, noise(rng, 0.05, 3500, 1.5, "bp", 0.008), 0.035, 0.2)  # segunda dupla de patas
    return out


def sonico(rng, dur, pitch, low, high):
    """Miado carregado: voz com vibrato forte e eco em cone."""
    voice = meow(rng, dur, pitch, [(0, low), (dur * 0.3, low * 1.8), (dur, low)],
                 [(0, high), (dur * 0.3, high * 0.8), (dur, high * 0.6)], (18, 0.05))
    out = buf(dur + 0.45)
    for k, g in enumerate([1.0, 0.45, 0.22, 0.1]):
        add(out, voice, 0.11 * k, g)
    add(out, noise(rng, dur, [(0, 800), (dur, 5000)], 3, "bp", dur, 0.02), 0, 0.15 * max(map(abs, voice)))
    return out


def miado_sonico_agudo(rng):  # longo e estreito
    return sonico(rng, 0.9, [(0, 800), (0.25, 1250), (0.9, 1000)], 700, 2800)


def miado_sonico_grave(rng):  # curto e largo
    return sonico(rng, 0.6, [(0, 330), (0.15, 460), (0.6, 300)], 450, 1300)


def dueto_sonico(rng):
    out = buf(2.0)
    a, b = miado_sonico_agudo(rng), miado_sonico_grave(rng)
    add(out, a, 0, 1 / max(map(abs, a)))
    add(out, b, 0, 1 / max(map(abs, b)))
    add(out, tone(1.6, [(0, 110), (1.6, 55)], 0.8, 0.02, (1, 0.4)), 0.1, 0.6)  # onda que limpa o gás
    for k, f in enumerate([1047, 1568, 2093]):
        add(out, tone(0.7, f, 0.25, 0.01), 0.3 + 0.12 * k, 0.18)
    return out


def bote_aereo(rng):
    out = buf(0.5)
    add(out, noise(rng, 0.38, [(0, 700), (0.18, 4200), (0.36, 1500)], 1.5, "bp", 0.2, 0.04), 0, 1.0)
    add(out, tone(0.22, [(0, 420), (0.2, 900)], 0.09, 0.02, (1, 0.5, 0.25)), 0.02, 0.3)
    return out


def empurrao_pesado(rng):
    out = buf(0.7)
    add(out, kick(rng, True), 0, 1.0)  # ombrada
    add(out, prop_scrape(rng), 0.05, 0.6)
    return out[:int(0.75 * SR)]


def tapa_arremessador(rng):
    out = buf(0.5)
    add(out, noise(rng, 0.03, 2400, 1.2, "bp", 0.008), 0, 1.4)  # estalo
    add(out, tone(0.08, [(0, 500), (0.06, 180)], 0.02), 0, 0.7)
    add(out, noise(rng, 0.35, [(0, 3500), (0.3, 700)], 2.5, "bp", 0.14, 0.03), 0.02, 0.8)  # objeto voando
    return out


# ---------- ataques da Dona Baratona (ids de enemies.json) ----------

def baratona_investida(rng):  # aviso de 0.9 s e disparada
    out = buf(1.9)
    add(out, tone(0.9, [(0, 70), (0.9, 190)], 2, 0.01, [1 / k for k in range(1, 10)], (24, 0.08)), 0, 0.35)
    for k in range(12):
        add(out, kick(rng), 0.9 + 0.075 * k, 0.4 + 0.05 * k)
    add(out, noise(rng, 1.0, [(0, 300), (0.9, 1800)], 0.9, "bp", 1.5, 0.1), 0.9, 0.7)
    return out


def baratona_pisao(rng):
    out = buf(1.0)
    add(out, barrigada_sismica(rng)[:int(0.8 * SR)], 0, 0.8)
    add(out, partials(0.5, [330, 790, 1270], 0.1, rng), 0, 0.25)
    return [v * curve([(0, 1), (0.6, 1), (1.0, 0)], i / SR) for i, v in enumerate(out)]


def baratona_rasante(rng):
    d = 1.6
    wings = barata_asas(rng)
    out = []
    for i in range(int(d * SR)):
        t = i / SR
        out.append(wings[int(i * 0.6) % len(wings)] * curve([(0, 0.25), (0.8, 1), (d, 0)], t))
    add(out, noise(rng, d, [(0, 400), (0.8, 3000), (d, 500)], 1.5, "bp", 3, 0.3), 0, 0.8)
    return out


def baratona_chuva_de_tampinhas(rng):
    out = buf(1.6)
    add(out, tone(0.6, [(0, 1800), (0.55, 700)], 0.5, 0.01), 0, 0.3)  # assobio de queda
    for k in range(24):
        f = rng.uniform(1800, 4200)
        add(out, partials(0.16, [f, f * 1.73, f * 2.41], 0.03, rng), 0.35 + k * 0.045 + rng.uniform(0, 0.03), rng.uniform(0.2, 0.6))
    return out


def baratona_chilique(rng):  # clip tantrum: 2.2 s
    out = buf(2.2)
    for k, at in enumerate([0.0, 0.35, 0.65, 1.0]):
        add(out, tone(0.33, [(0, 420 + 60 * k), (0.1, 900 + 80 * k), (0.32, 380)], 0.3, 0.01,
                      [1 / h for h in range(1, 9)], (22, 0.08)), at, 0.45)
    for k in range(12):
        add(out, kick(rng, k % 4 == 3), 0.1 + 0.17 * k, rng.uniform(0.5, 0.9))
    return out


def baratona_gas_condominial(rng):  # aviso de 1.2 s (inflando) e estouro
    out = buf(2.8)
    add(out, noise(rng, 1.2, [(0, 200), (1.2, 2400)], 4, "bp", 5, 0.3), 0, 0.5)
    add(out, tone(1.2, [(0, 60), (1.2, 240)], 5, 0.2, (1, 0.5, 0.3), (9, 0.05)), 0, 0.35)
    add(out, kick(rng, True), 1.2, 1.2)
    add(out, barata_nuvem_toxica(rng)[:int(1.6 * SR)], 1.2, 1.3)
    return [v * curve([(0, 1), (2.3, 1), (2.8, 0)], i / SR) for i, v in enumerate(out)]


# ---------- interface e voz de diálogo ----------

def ui_clique(rng):
    out = tone(0.05, 1400, 0.009, 0.0005, (1, 0.3))
    add(out, noise(rng, 0.01, 4000, 0.7, "hp", 0.002), 0, 0.3)
    return out


def dialogo_blip_ziluzinha(rng):  # "tic" alto e decidido
    return tone(0.07, [(0, 1050), (0.05, 990)], 0.035, 0.003, (1, 0, 0.33, 0, 0.2))


def dialogo_blip_bilili(rng):  # "bloop" mais grave que sobe
    return tone(0.085, [(0, 520), (0.07, 700)], 0.045, 0.004, (1, 0.5, 0.15))


def petisco_coleta(rng):
    out = buf(0.5)
    for k, f in enumerate([988, 1319, 1976]):
        add(out, tone(0.35, f, 0.09, 0.002, (1, 0.3, 0.1)), 0.065 * k, 0.6)
    return out


def fanfarra(notes, chord):
    out = buf(len(notes) * 0.14 + (1.1 if chord else 0.6))
    brass = (1, 0.6, 0.4, 0.25, 0.15)
    for k, f in enumerate(notes):
        add(out, tone(0.3, f, 0.16, 0.008, brass), 0.14 * k, 0.7)
    for f in chord:
        add(out, tone(1.0, f, 0.5, 0.02, brass, (5.5, 0.006)), 0.14 * len(notes), 0.4)
    return out


def fanfarra_petisco_1(rng):
    return fanfarra([523, 784], [])


def fanfarra_petisco_2(rng):
    return fanfarra([523, 659, 784], [523, 1047])


def fanfarra_petisco_3(rng):
    return fanfarra([523, 659, 784, 1047, 988], [523, 659, 784, 1047])


# ---------- catálogo ----------
# (categoria, gerador, bus, volume_db, pitch_min, pitch_max, variações, loop)
EVENTS = [
    ("passos", passo_ceramica, "SFX", -12, 0.92, 1.08, 3, False),
    ("passos", passo_madeira, "SFX", -12, 0.92, 1.08, 3, False),
    ("passos", passo_tapete_sofa, "SFX", -12, 0.9, 1.1, 3, False),
    ("gatas", miado_ziluzinha, "Voice", -3, 0.97, 1.05, 1, False),
    ("gatas", miado_bilili, "Voice", -3, 0.95, 1.05, 1, False),
    ("gatas", ronronar, "Voice", -6, 0.95, 1.05, 1, False),
    ("gatas", comer_tigela, "SFX", -8, 0.94, 1.06, 1, False),
    ("gatas", cavar_areia, "SFX", -8, 0.96, 1.04, 1, False),
    ("gatas", zoomies, "SFX", -5, 1.0, 1.0, 1, False),
    ("gatas", troca_personagem, "SFX", -6, 0.98, 1.02, 1, False),
    ("movimento", pulo, "SFX", -10, 0.94, 1.08, 1, False),
    ("movimento", pouso, "SFX", -10, 0.92, 1.08, 1, False),
    ("gatas", miado_sonico_agudo, "Voice", -2, 0.98, 1.03, 1, False),
    ("gatas", miado_sonico_grave, "Voice", -2, 0.97, 1.03, 1, False),
    ("gatas", dueto_sonico, "Voice", 0, 1.0, 1.0, 1, False),
    ("combate", bote_aereo, "SFX", -5, 0.95, 1.06, 1, False),
    ("combate", empurrao_pesado, "SFX", -5, 0.94, 1.06, 1, False),
    ("combate", tapa_arremessador, "SFX", -5, 0.94, 1.08, 1, False),
    ("baratas", baratona_investida, "SFX", -2, 0.98, 1.02, 1, False),
    ("baratas", baratona_pisao, "SFX", -1, 0.96, 1.03, 1, False),
    ("baratas", baratona_rasante, "SFX", -3, 0.97, 1.03, 1, False),
    ("baratas", baratona_chuva_de_tampinhas, "SFX", -3, 0.97, 1.04, 1, False),
    ("baratas", baratona_chilique, "SFX", -1, 0.98, 1.02, 1, False),
    ("baratas", baratona_gas_condominial, "SFX", -2, 0.98, 1.02, 1, False),
    ("combate", unhada_arranhao,"SFX", -6, 0.9, 1.12, 1, False),
    ("combate", barrigada_sismica, "SFX", 0, 0.95, 1.03, 1, False),
    ("combate", coelhinho, "SFX", -3, 0.96, 1.06, 1, False),
    ("combate", dano_gata, "SFX", -4, 0.92, 1.1, 1, False),
    ("combate", bloqueio_carapaca, "SFX", -5, 0.94, 1.06, 1, False),
    ("baratas", barata_patinhas, "SFX", -14, 0.9, 1.15, 1, True),
    ("baratas", barata_asas, "SFX", -12, 0.92, 1.08, 1, True),
    ("baratas", barata_nuvem_toxica, "SFX", -6, 0.95, 1.05, 1, False),
    ("baratas", barata_abate, "SFX", -5, 0.88, 1.15, 1, False),
    ("baratas", baratona_rugido, "SFX", -1, 0.97, 1.03, 1, False),
    ("baratas", baratona_quebra_estagio, "SFX", -1, 1.0, 1.0, 1, False),
    ("objetos", prop_clink, "SFX", -6, 0.92, 1.1, 1, False),
    ("objetos", prop_crash, "SFX", -3, 0.92, 1.08, 1, False),
    ("objetos", prop_clang, "SFX", -5, 0.93, 1.07, 1, False),
    ("objetos", prop_plastic, "SFX", -7, 0.9, 1.12, 1, False),
    ("objetos", prop_paper, "SFX", -10, 0.9, 1.12, 1, False),
    ("objetos", prop_thud, "SFX", -3, 0.9, 1.08, 1, False),
    ("objetos", prop_scrape, "SFX", -8, 0.92, 1.08, 1, False),
    ("ui", ui_clique, "UI", -8, 1.0, 1.0, 1, False),
    ("ui", dialogo_blip_ziluzinha, "Voice", -10, 0.95, 1.08, 1, False),
    ("ui", dialogo_blip_bilili, "Voice", -10, 0.92, 1.1, 1, False),
    ("ui", petisco_coleta, "UI", -5, 1.0, 1.0, 1, False),
    ("ui", fanfarra_petisco_1, "UI", -4, 1.0, 1.0, 1, False),
    ("ui", fanfarra_petisco_2, "UI", -4, 1.0, 1.0, 1, False),
    ("ui", fanfarra_petisco_3, "UI", -4, 1.0, 1.0, 1, False),
]


def finish(x, loop):
    """Tira DC, apara silêncio das pontas e normaliza o pico."""
    mean = sum(x) / len(x)
    x = [v - mean for v in x]
    peak = max(map(abs, x))
    if not loop:
        floor = peak * 0.01  # -40 dB
        first = next(i for i, v in enumerate(x) if abs(v) > floor)
        last = next(i for i in range(len(x) - 1, -1, -1) if abs(x[i]) > floor * 0.3)
        x = x[first:last + 1]
        for i in range(min(44, len(x))):  # 1 ms de fade-in
            x[i] *= i / 44
        for i in range(min(220, len(x))):
            x[-1 - i] *= i / 220
    gain = PEAK / max(map(abs, x))
    return [v * gain for v in x]


def write_wav(path, x, loop):
    data = struct.pack("<%dh" % len(x), *(round(v * 32767) for v in x))
    chunks = b"fmt " + struct.pack("<IHHIIHH", 16, 1, 1, SR, SR * 2, 2, 16)
    chunks += b"data" + struct.pack("<I", len(data)) + data
    if loop:  # chunk smpl: o importador do Godot detecta o loop sozinho
        smpl = struct.pack("<9I6I", 0, 0, 10 ** 9 // SR, 60, 0, 0, 0, 1, 0, 0, 0, 0, len(x) - 1, 0, 0)
        chunks += b"smpl" + struct.pack("<I", len(smpl)) + smpl
    path.write_bytes(b"RIFF" + struct.pack("<I", len(chunks) + 4) + b"WAVE" + chunks)


def main():
    shutil.rmtree(AUDIO / "sfx", ignore_errors=True)
    events, total_bytes, total_files = {}, 0, 0
    for category, fn, bus, volume_db, lo, hi, variations, loop in EVENTS:
        name, files, durations = fn.__name__, [], []
        folder = AUDIO / "sfx" / category
        folder.mkdir(parents=True, exist_ok=True)
        for v in range(variations):
            stem = f"{name}_{v + 1}" if variations > 1 else name
            x = finish(fn(random.Random(zlib.crc32(stem.encode()))), loop)
            path = folder / f"{stem}.wav"
            write_wav(path, x, loop)

            peak_db = 20 * math.log10(max(map(abs, x)))
            assert peak_db < -1, f"{stem}: pico {peak_db:.2f} dBFS"
            assert max(map(abs, x[:SR // 200])) > 0.01, f"{stem}: silêncio nos primeiros 5 ms"
            total_bytes += path.stat().st_size
            total_files += 1
            files.append(f"res://audio/sfx/{category}/{stem}.wav")
            durations.append(round(len(x) / SR, 3))
            print(f"{stem:28s} {len(x) / SR:6.3f} s  {path.stat().st_size / 1024:7.1f} KB  {peak_db:.2f} dBFS")
        events[name] = {"category": category, "bus": bus, "files": files, "duration_s": durations,
                        "volume_db": volume_db, "pitch_scale": [lo, hi], "loop": loop}
    manifest = {"schema_version": 1, "events": events}
    (AUDIO / "sfx_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(f"\n{len(events)} eventos, {total_files} arquivos, {total_bytes / 1024:.0f} KB")


if __name__ == "__main__":
    main()
