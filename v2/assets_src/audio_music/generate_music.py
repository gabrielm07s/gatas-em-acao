"""Trilha e ambientes de Gatas em Ação v2 por síntese procedural (só biblioteca padrão).

Uso: python v2/assets_src/audio_music/generate_music.py [--out PASTA]
Saída (padrão v2/game/audio): music/*.wav, ambience/*.wav e music/music_manifest.json
Melodias originais. A mesma versão do script gera sempre os mesmos bytes.

Loop sem estalo: tudo é escrito num buffer circular (caudas de notas, eco e filtros dão a volta),
e no fim o buffer é girado para começar num cruzamento por zero.
"""
import argparse
import json
import math
import random
import struct
import zlib
from functools import lru_cache
from pathlib import Path

SR = 22050
TAU = 2 * math.pi
MUSIC_PEAK_DB = -4.0
AMB_PEAK_DB = -10.0


# ---------- blocos ----------

def add(out, part, start, gain=1.0):
    """Soma circular: o que passa do fim volta para o começo."""
    n = len(out)
    for i, v in enumerate(part):
        out[(start + i) % n] += v * gain


def lowpass(x, hz):
    a = 1 - math.exp(-TAU * hz / SR)
    y, s = list(x), 0.0
    for _ in range(2):  # 1ª volta só aquece o filtro, para a emenda não ter degrau
        for i, v in enumerate(x):
            s += a * (v - s)
            y[i] = s
    return y


def highpass(x, hz):
    return [v - low for v, low in zip(x, lowpass(x, hz))]


def echo(x, delay_s, gain, passes=4):
    n, d = len(x), int(delay_s * SR)
    y = list(x)
    for _ in range(passes):
        for i in range(n):
            y[i] = x[i] + gain * y[(i - d) % n]
    return y


def noise(n, rng):
    return [rng.uniform(-1, 1) for _ in range(n)]


def edges(n, i, attack, release):
    t = i / SR
    return min(1.0, t / attack, (n - 1 - i) / SR / release)


def partials(freq, dur, parts, attack=0.004, release=0.02, vib=(0.0, 0.0)):
    """parts: [(razão, ganho, decaimento_s)]. Parciais acima de Nyquist são descartados."""
    n = int(dur * SR)
    out = [0.0] * n
    for ratio, gain, decay in parts:
        f = freq * ratio
        if f >= SR * 0.45:
            continue
        for i in range(n):
            t = i / SR
            phase = TAU * f * t
            if vib[1]:
                phase += f * vib[1] / vib[0] * (1 - math.cos(TAU * vib[0] * t))
            out[i] += gain * math.exp(-t / decay) * math.sin(phase)
    for i in range(n):
        out[i] *= edges(n, i, attack, release)
    return out


# ---------- instrumentos ----------

@lru_cache(maxsize=None)
def instrument(name, midi, dur):
    f = 440.0 * 2 ** ((midi - 69) / 12)
    if name == "marimba":
        return partials(f, 0.6, [(1, 1, 0.22), (3.93, 0.25, 0.05), (9.2, 0.06, 0.02)])
    if name == "pizz":
        return partials(f, 0.4, [(1, 1, 0.12), (2, 0.45, 0.08), (3, 0.22, 0.05), (4, 0.1, 0.03)])
    if name == "bass":
        return partials(f, min(dur, 0.7), [(1, 1, 0.5), (2, 0.35, 0.25), (3, 0.12, 0.12)], 0.008, 0.05)
    if name == "celesta":
        return partials(f, 1.2, [(1, 1, 0.55), (2.76, 0.22, 0.25), (5.4, 0.06, 0.1)])
    if name == "theremin":
        return partials(f, dur, [(1, 1, 9), (2, 0.12, 9)], 0.09, 0.14, vib=(5.5, 0.012))
    if name == "brass":
        return partials(f, dur, [(k, 1 / k ** 1.3, 0.9) for k in range(1, 8)], 0.02, 0.04, vib=(6.0, 0.006))
    if name == "pad":
        return partials(f, dur, [(1, 1, 9), (2.005, 0.2, 9)], 0.25, 0.3)
    raise ValueError(name)


@lru_cache(maxsize=None)
def drum(name):
    rng = random.Random(zlib.crc32(name.encode()))
    if name == "kick":
        n, phase, out = int(0.16 * SR), 0.0, []
        for i in range(n):
            phase += TAU * (50 + 90 * math.exp(-i / SR / 0.03)) / SR
            out.append(math.sin(phase) * math.exp(-i / SR / 0.06) * edges(n, i, 0.002, 0.02))
        return out
    if name == "wood":
        return partials(820, 0.1, [(1, 1, 0.025), (2.4, 0.4, 0.012)], 0.001, 0.01)
    dur, decay, hp = {"snare": (0.16, 0.05, 1200), "hat": (0.05, 0.012, 5000), "shaker": (0.09, 0.03, 3500)}[name]
    n = int(dur * SR)
    x = highpass(noise(n, rng), hp)
    attack = 0.02 if name == "shaker" else 0.001
    return [v * math.exp(-i / SR / decay) * edges(n, i, attack, 0.01) for i, v in enumerate(x)]


# ---------- música ----------

NOTES = {"c": 0, "d": 2, "e": 4, "f": 5, "g": 7, "a": 9, "b": 11}


def midi(name):
    """'c4', 'f#5', 'bb3' -> número MIDI."""
    pc = NOTES[name[0]] + name[1:-1].count("#") - name[1:-1].count("b")
    return 12 * (int(name[-1]) + 1) + pc


CHORDS = {
    "C": "c e g", "Dm": "d f a", "Em": "e g b", "E": "e g# b", "F": "f a c", "G": "g b d",
    "Gm": "g bb d", "A": "a c# e", "Am": "a c e", "Bb": "bb d f",
}


def chord(name, octave):
    tones = [midi(t + str(octave)) for t in CHORDS[name].split()]
    return [tones[0]] + [t if t > tones[0] else t + 12 for t in tones[1:]]


def phrase(bar):
    """8 colcheias: nota, '.' pausa, '-' prolonga a anterior -> [(passo, midi, passos)]."""
    steps = bar.split()
    assert len(steps) == 8, f"compasso sem 8 colcheias: {bar}"
    out = []
    for i, s in enumerate(steps):
        if s == "-" and out:
            out[-1][2] += 1
        elif s not in ".-":
            out.append([i, midi(s), 1])
    return out


def song(bpm, chords, melody, lead, lead_gain, bass, comp, drums, echo_s=0.0, echo_gain=0.0):
    """bass/comp/drums são padrões de 8 colcheias repetidos em todo compasso."""
    assert len(chords) == len(melody)
    step = 30 / bpm
    n = round(len(chords) * 8 * step * SR)
    mel, back, perc = [0.0] * n, [0.0] * n, [0.0] * n
    for b, (ch, bar) in enumerate(zip(chords, melody)):
        def at(i):
            return round((b * 8 + i) * step * SR)

        for i, note, length in phrase(bar):
            add(mel, instrument(lead, note, round(length * step, 4)), at(i), lead_gain)
        low, high = chord(ch, 2), chord(ch, 4)
        for i, c in enumerate(bass):  # 1 = fundamental, 3 = terça, 5 = quinta, 8 = oitava
            if c != ".":
                note = {"1": low[0], "3": low[1], "5": low[2], "8": low[0] + 12}[c]
                add(back, instrument("bass", note, round(step * 1.6, 4)), at(i), 0.55)
        for i, c in enumerate(comp[0]):
            if c == "x":
                for note in high:
                    dur = round(step * (8 if comp[1] == "pad" else 1), 4)
                    add(back, instrument(comp[1], note, dur), at(i), comp[2])
        for name, pattern, gain in drums:
            for i, c in enumerate(pattern):
                if c == "x":
                    add(perc, drum(name), at(i), gain)
    if echo_gain:
        mel = echo(mel, echo_s, echo_gain)
    return [m + b + p for m, b, p in zip(mel, back, perc)]


def tema_menu_mapa():
    return song(
        108, ["C", "Am", "F", "G", "C", "Em", "F", "G"],
        ["e5 . g5 . c6 - b5 g5", "a5 . e5 . c5 d5 e5 .", "f5 . a5 . c6 - a5 f5", "g5 f5 e5 d5 g5 - . .",
         "e5 . g5 . c6 - d6 c6", "b5 . g5 . e5 f#5 g5 .", "a5 g5 f5 a5 c6 - a5 .", "b5 . d6 . g5 . . ."],
        "marimba", 0.55, "1...5...", (". x . x . x . x".split(), "pizz", 0.13),
        [("shaker", "xxxxxxxx", 0.07), ("wood", "......x.", 0.12)], 0.278, 0.2)


def tema_casa_diurna():
    return song(
        126, ["F", "Dm", "Gm", "C", "F", "Dm", "Bb", "C", "Bb", "C", "F", "C"],
        ["a4 c5 . a4 f5 . e5 .", "d5 . f5 . a5 g5 f5 .", "g4 bb4 . d5 g5 . f5 .", "e5 f5 e5 d5 c5 . . .",
         "a4 c5 . a4 f5 . g5 .", "a5 . f5 . d5 e5 f5 .", "bb5 a5 g5 f5 d5 . f5 .", "g5 - e5 . c5 . . .",
         "d5 . d5 f5 bb5 - a5 g5", "e5 . e5 g5 c6 - bb5 g5", "a5 f5 c5 f5 a5 . c6 .", "g5 e5 c5 e5 g5 . c5 ."],
        "marimba", 0.55, "1.5.1.5.", (". . x . . . x .".split(), "pizz", 0.16),
        [("kick", "x...x...", 0.35), ("snare", "..x...x.", 0.14), ("hat", ".x.x.x.x", 0.09)], 0.238, 0.15)


def tema_casarao_noturno():
    return song(
        92, ["Am", "Am", "Dm", "E", "Am", "F", "Dm", "E"],
        ["e5 - - - c5 - a4 -", ". . b4 c5 e5 - - -", "f5 - - - a5 - f5 -", "g#5 - - - e5 - . .",
         "a5 - - g5 e5 - c5 -", "f5 - - - c5 - a4 -", "d5 - f5 - a5 - g#5 a5", "g#5 - - - - - . ."],
        "theremin", 0.22, "1.3.5.3.", (". . . x . . . x".split(), "celesta", 0.1),
        [("wood", "x...x.x.", 0.1), ("shaker", "..x...x.", 0.05)], 0.326, 0.35)


def tema_dona_baratona():
    return song(
        148, ["Dm", "Dm", "Bb", "A", "Dm", "Gm", "A", "A", "Bb", "C", "Dm", "A"],
        ["d5 . d5 f5 a5 - g5 f5", "e5 f5 d5 . a4 . . .", "f5 . f5 bb5 d6 - c6 bb5", "a5 - - - c#5 e5 a5 .",
         "d5 . d5 f5 a5 - d6 .", "g5 . bb5 . d6 c6 bb5 g5", "a5 g#5 a5 g#5 a5 . e5 .", "c#6 - a5 - e5 - . .",
         "bb5 - - . f5 . bb5 .", "c6 - - . g5 . c6 .", "d6 c6 a5 f5 d5 f5 a5 d6", "c#6 . a5 . e6 - . ."],
        "brass", 0.3, "18181818", (". x . x . x . x".split(), "pizz", 0.17),
        [("kick", "x..xx...", 0.42), ("snare", "..x...x.", 0.2), ("hat", "xxxxxxxx", 0.08)])


def tema_zoomies_loop():
    return song(
        180, ["C", "F", "C", "F", "Dm", "G"],
        ["c5 e5 g5 c6 e6 c6 g5 e5", "f5 a5 c6 f6 a5 c6 f6 .", "g5 c6 e6 g6 e6 c6 g5 c6",
         "a5 f5 a5 c6 f6 - c6 a5", "d5 f5 a5 d6 f5 a5 d6 f6", "g5 b5 d6 g6 g6 . g6 ."],
        "marimba", 0.5, "18181818", (". x . x . x . x".split(), "pizz", 0.15),
        [("kick", "x.x.x.x.", 0.36), ("snare", "..x...x.", 0.15), ("hat", "xxxxxxxx", 0.1)])


# ---------- ambientes ----------

def wind(n, rng, hz_low, hz_high, gusts):
    """Ruído filtrado com rajadas; 'gusts' é inteiro para a modulação fechar no loop."""
    x = lowpass(highpass(noise(n, rng), hz_low), hz_high)
    x = lowpass(x, hz_high)
    phase = rng.uniform(0, TAU)
    return [v * (0.65 + 0.35 * math.sin(TAU * gusts * i / n + phase)) for i, v in enumerate(x)]


def chirp(f0, f1, dur, trill=0.0):
    n, phase, out = int(dur * SR), 0.0, []
    for i in range(n):
        k = i / n
        phase += TAU * (f0 + (f1 - f0) * k + trill * math.sin(TAU * 28 * i / SR)) / SR
        out.append(math.sin(phase) * math.sin(math.pi * k) ** 2)
    return out


def amb_casa_dia(rng):
    n = 12 * SR
    out = [v * 1.6 for v in wind(n, rng, 120, 700, 2)]
    birds = [0.0] * n
    for at, base, count in ((0.9, 3200, 3), (3.8, 4100, 2), (6.4, 2700, 4), (9.7, 3600, 3)):
        for k in range(count):
            f = base * rng.uniform(0.94, 1.06)
            add(birds, chirp(f, f * rng.uniform(1.12, 1.3), 0.09), int((at + k * 0.13) * SR), 0.11)
    return [a + b for a, b in zip(out, echo(birds, 0.21, 0.3))]


def amb_apartamento(rng):
    n = 10 * SR
    out = [v * 1.8 for v in wind(n, rng, 40, 260, 1)]           # trânsito ao longe
    car = lowpass(noise(n, rng), 600)
    for i in range(n):
        out[i] += car[i] * 0.55 * math.exp(-((i / SR - 6.0) / 1.3) ** 2)  # um carro passando
    for hz, gain in ((60, 0.05), (120, 0.045), (240, 0.018), (360, 0.008)):  # 10 s: ciclos inteiros
        for i in range(n):
            out[i] += gain * math.sin(TAU * hz * i / SR)
    air = highpass(lowpass(noise(n, rng), 2500), 900)
    return [v + 0.05 * a for v, a in zip(out, air)]


def amb_casarao_noite(rng):
    n = 12 * SR
    out = [v * 1.4 for v in wind(n, rng, 180, 520, 3)]
    for hz, period, offset, gain in ((4300, 0.75, 0.0, 0.05), (3900, 1.2, 0.37, 0.032)):  # grilos
        pulse = chirp(hz, hz, 0.028)
        for c in range(round(n / SR / period)):
            for k in range(3):
                add(out, pulse, int((offset + c * period + k * 0.042) * SR), gain)
    for at, f0, f1 in ((2.6, 150, 96), (8.3, 118, 172)):  # madeira rangendo
        m = int(0.8 * SR)
        creak, phase = [], 0.0
        for i in range(m):
            k = i / m
            phase += (f0 + (f1 - f0) * k) * (1 + 0.04 * rng.uniform(-1, 1)) / SR
            creak.append(((phase % 1.0) ** 6 - 1 / 7) * math.sin(math.pi * k) ** 2)
        add(out, highpass(lowpass(creak + [0.0] * 2000, 1400), 200), int(at * SR), 0.35)
    return out


def amb_covil_ralo(rng):
    n = 11 * SR
    bed = [v * 0.9 for v in wind(n, rng, 60, 220, 2)]
    for i in range(n):
        bed[i] += 0.03 * math.sin(TAU * 55 * i / SR) + 0.02 * math.sin(TAU * 82 * i / SR)
    drips = [0.0] * n
    for at, f, gain in ((0.7, 900, 0.3), (3.1, 1250, 0.16), (4.9, 760, 0.24), (7.4, 1500, 0.1), (9.2, 880, 0.2)):
        add(drips, chirp(f, f * 1.9, 0.07), int(at * SR), gain)
    wet = echo(echo(drips, 0.173, 0.45), 0.419, 0.35)
    return [a + b for a, b in zip(bed, wet)]


# ---------- saída ----------

def finish(x, peak_db):
    """Tira DC, normaliza e gira o loop para começar e terminar perto de zero."""
    mean = sum(x) / len(x)
    x = [v - mean for v in x]
    scale = 10 ** (peak_db / 20) / max(map(abs, x))
    x = [v * scale for v in x]
    n, w = len(x), SR // 10
    cut = min(range(-w, w), key=lambda k: abs(x[k % n]) + abs(x[(k - 1) % n])) % n
    return x[cut:] + x[:cut]


def write_wav(path, x):
    data = struct.pack("<%dh" % len(x), *(round(v * 32767) for v in x))
    chunks = b"fmt " + struct.pack("<IHHIIHH", 16, 1, 1, SR, SR * 2, 2, 16)
    chunks += b"data" + struct.pack("<I", len(data)) + data
    # chunk smpl: o importador do Godot detecta o loop sozinho (mesmo esquema do generate_sfx.py)
    smpl = struct.pack("<9I6I", 0, 0, 10 ** 9 // SR, 60, 0, 0, 0, 1, 0, 0, 0, 0, len(x) - 1, 0, 0)
    chunks += b"smpl" + struct.pack("<I", len(smpl)) + smpl
    path.write_bytes(b"RIFF" + struct.pack("<I", len(chunks) + 4) + b"WAVE" + chunks)


MUSIC = [tema_menu_mapa, tema_casa_diurna, tema_casarao_noturno, tema_dona_baratona, tema_zoomies_loop]
AMBIENCE = [amb_casa_dia, amb_apartamento, amb_casarao_noite, amb_covil_ralo]
MUSIC_DB, AMB_DB = -10, -12

# id -> (música, ambiente). Os ids de fase são os de specs/data/levels.json.
TRACKS = {
    "menu_mapa": ("tema_menu_mapa", None),
    "fase1_casa_araxa": ("tema_casa_diurna", "amb_casa_dia"),
    "fase2_casa_da_vo": ("tema_casa_diurna", "amb_casa_dia"),
    "fase3_apartamento_moderno": ("tema_casa_diurna", "amb_apartamento"),
    "fase4_casarao_antigo": ("tema_casarao_noturno", "amb_casarao_noite"),
    "fase5_covil_da_rainha": ("tema_dona_baratona", "amb_covil_ralo"),
    "zoomies": ("tema_zoomies_loop", None),
}


def manifest():
    tracks = {}
    for key, (music, amb) in TRACKS.items():
        tracks[key] = {
            "music": f"res://audio/music/{music}.wav", "bus": "Master", "volume_db": MUSIC_DB,
            "ambience": f"res://audio/ambience/{amb}.wav" if amb else None,
            "ambience_bus": "Ambience" if amb else None, "ambience_volume_db": AMB_DB if amb else None,
            "loop": True,
        }
    return {"schema_version": 1, "tracks": tracks}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=Path(__file__).resolve().parents[2] / "game" / "audio")
    out = parser.parse_args().out
    jobs = [("music", f, lambda f=f: finish(f(), MUSIC_PEAK_DB)) for f in MUSIC]
    jobs += [("ambience", f, lambda f=f: finish(f(random.Random(zlib.crc32(f.__name__.encode()))), AMB_PEAK_DB))
             for f in AMBIENCE]
    total = 0
    for folder, fn, render in jobs:
        x = render()
        path = out / folder / f"{fn.__name__}.wav"
        path.parent.mkdir(parents=True, exist_ok=True)
        write_wav(path, x)
        total += path.stat().st_size
        print(f"{fn.__name__:22s} {len(x) / SR:6.2f} s  {path.stat().st_size / 1024:7.1f} KB  "
              f"{20 * math.log10(max(map(abs, x))):6.2f} dBFS  costura {abs(x[0] - x[-1]):.4f}")
    (out / "music" / "music_manifest.json").write_text(
        json.dumps(manifest(), ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(f"{len(jobs)} arquivos, {total / 1024 / 1024:.2f} MB")


if __name__ == "__main__":
    main()
