#!/usr/bin/env python3
"""저작권 걱정 없는 배경음악을 직접 합성한다 (운동/정보 쇼츠용 경쾌한 비트).

사용법: python3 tools/make_bgm.py -o bgm.wav --seconds 45 [--style upbeat|lofi] [--bpm 118]
구성: 킥(4박) + 클랩(2·4박) + 하이햇(엇박) + 베이스 + 부드러운 패드 코드 (Am-F-C-G)
      + 3마디째부터 플럭 아르페지오
"""
import argparse
import wave

import numpy as np

SR = 44100


def env(n, attack=0.005, release=0.2):
    t = np.arange(n) / SR
    return np.minimum(1, t / attack) * np.exp(-t / release)


def lowpass(x, cutoff):
    a = np.exp(-2 * np.pi * cutoff / SR)
    y = np.empty_like(x)
    acc = 0.0
    for i, v in enumerate(x):
        acc = (1 - a) * v + a * acc
        y[i] = acc
    return y


def kick(n):
    t = np.arange(n) / SR
    freq = 50 + 90 * np.exp(-t * 30)
    return np.sin(2 * np.pi * np.cumsum(freq) / SR) * env(n, 0.001, 0.18)


def noise_hit(n, release, rng, cutoff_hp=True):
    x = rng.standard_normal(n)
    if cutoff_hp:
        x = x - lowpass(x, 6000)   # 고역만 남겨 하이햇처럼
    return x * env(n, 0.001, release)


def saw(freq, n, detune=0.0):
    t = np.arange(n) / SR
    out = np.zeros(n)
    for d in (-detune, 0, detune):
        ph = (t * freq * (1 + d)) % 1.0
        out += 2 * ph - 1
    return out / 3


def note(midi):
    return 440.0 * 2 ** ((midi - 69) / 12)


def make(seconds, bpm, seed=3, bright=False):
    rng = np.random.default_rng(seed)
    beat = 60 / bpm
    n_beats = int(np.ceil(seconds / beat)) + 4
    total = int(n_beats * beat * SR)
    drums = np.zeros(total)
    bass = np.zeros(total)
    pad = np.zeros(total)
    lead = np.zeros(total)

    chords = [(57, 60, 64), (53, 57, 60), (48, 52, 55), (55, 59, 62)]  # Am F C G
    roots = [33, 29, 36, 31]
    if bright:   # 밝은 장조 진행 C G Am F + 한 옥타브 높은 반짝이는 플럭
        chords = [(60, 64, 67), (59, 62, 67), (57, 60, 64), (57, 60, 65)]
        roots = [36, 31, 33, 29]
    kick_s, clap_s, hat_s = kick(int(0.4 * SR)), noise_hit(int(0.25 * SR), 0.06, rng, False), \
        noise_hit(int(0.08 * SR), 0.025, rng)
    clap_s = lowpass(clap_s, 3000) * 1.5

    def put(buf, sig, start, gain):
        s = int(start * SR)
        e = min(total, s + len(sig))
        if s < total:
            buf[s:e] += sig[:e - s] * gain

    for b in range(n_beats):
        t0 = b * beat
        bar = b // 4
        put(drums, kick_s, t0, 0.9)
        if b % 4 in (1, 3):
            put(drums, clap_s, t0, 0.35)
        put(drums, hat_s, t0 + beat / 2, 0.18)
        put(drums, hat_s, t0, 0.07)
        # 베이스: 8분음표
        r = note(roots[(bar // 1) % 4])
        for k in range(2):
            n = int(beat / 2 * SR * 0.9)
            put(bass, lowpass(saw(r, n, 0.002), 400) * env(n, 0.005, 0.15), t0 + k * beat / 2, 0.55)
        # 플럭 아르페지오: 8분음표로 코드 구성음을 한 옥타브 위에서 (멜로디감)
        if bar >= (0 if bright else 2):   # 처음 2마디는 비워 두고 들어오면서 분위기를 올린다
            pattern = [0, 1, 2, 1]
            for k in range(2):
                m = chords[bar % 4][pattern[(b % 4 * 2 + k) % 4]] + 12
                n = int(beat / 2 * SR)
                tt = np.arange(n) / SR
                tone = np.sin(2 * np.pi * note(m) * tt) + 0.3 * np.sin(4 * np.pi * note(m) * tt)
                put(lead, tone * env(n, 0.002, 0.12), t0 + k * beat / 2, 0.16)
        # 패드: 마디 시작마다 코드
        if b % 4 == 0:
            n = int(4 * beat * SR)
            chord = sum(saw(note(m), n, 0.004) for m in chords[bar % 4])
            a = np.minimum(1, np.arange(n) / (0.3 * SR)) * np.minimum(1, (n - np.arange(n)) / (0.3 * SR))
            put(pad, lowpass(chord, 1200) * a, t0, 0.12)

    # 패드에 킥 사이드체인 펌핑 느낌
    pump = np.ones(total)
    for b in range(n_beats):
        s = int(b * beat * SR)
        k = min(total - s, int(beat * SR))
        if k > 0:
            pump[s:s + k] = 0.45 + 0.55 * np.minimum(1, np.arange(k) / (beat * SR * 0.6))
    mix = drums + bass + pad * pump + lead
    mix = mix[:int(seconds * SR)]
    fade = int(1.5 * SR)
    mix[-fade:] *= np.linspace(1, 0, fade)
    mix /= np.max(np.abs(mix)) + 1e-9
    left = mix
    right = np.roll(mix, int(0.012 * SR)) * 0.9 + mix * 0.1   # 살짝 넓게
    return np.stack([left, right], axis=1) * 0.85


def fft_lowpass(x, cutoff, slope=0.15):
    """긴 신호용 로우패스 (주파수 영역, 부드러운 경사)."""
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    X *= 1 / (1 + (f / cutoff) ** (2 / slope * 0.25))
    return np.fft.irfft(X, len(x))


def make_lofi(seconds, bpm=80, seed=7):
    """잔잔한 브이로그용 로파이: 일렉피아노 7th 코드 + 스윙 하이햇 + 부드러운 킥/스네어 + 서브 베이스 + LP 잡음."""
    rng = np.random.default_rng(seed)
    beat = 60 / bpm
    bars = int(np.ceil(seconds / (4 * beat))) + 1
    total = int(bars * 4 * beat * SR) + SR
    keys, drums, bass = np.zeros(total), np.zeros(total), np.zeros(total)
    # Fmaj7 - Em7 - Dm7 - Cmaj7 (따뜻하고 밝은 진행)
    chords = [(53, 57, 60, 64), (52, 55, 59, 62), (50, 53, 57, 60), (48, 52, 55, 59)]
    roots = [41, 40, 38, 36]

    def put(buf, sig, start, gain):
        i = int(start * SR)
        if i >= len(buf):
            return
        k = min(len(sig), len(buf) - i)
        buf[i:i + k] += sig[:k] * gain

    def epiano(freq, n):
        t = np.arange(n) / SR
        tone = (np.sin(2 * np.pi * freq * t) + 0.25 * np.sin(4 * np.pi * freq * t) * np.exp(-t * 6)
                + 0.08 * np.sin(2 * np.pi * freq * 7 * t) * np.exp(-t * 25))   # 종소리 같은 어택
        trem = 1 + 0.12 * np.sin(2 * np.pi * 4.5 * t)
        return tone * trem * np.minimum(1, t / 0.004) * np.exp(-t / 1.6)

    k_n = int(0.35 * SR)
    tk = np.arange(k_n) / SR
    kick_s = np.sin(2 * np.pi * np.cumsum(45 + 70 * np.exp(-tk * 35)) / SR) * np.exp(-tk / 0.16)
    sn_n = int(0.3 * SR)
    snare_s = rng.standard_normal(sn_n) * np.exp(-np.arange(sn_n) / SR / 0.09)
    snare_s = lowpass(snare_s, 2500)
    hat_n = int(0.06 * SR)
    hat_s = rng.standard_normal(hat_n)
    hat_s = (hat_s - lowpass(hat_s, 7000)) * np.exp(-np.arange(hat_n) / SR / 0.02)
    swing = 0.06 * beat
    for bar in range(bars):
        t0 = bar * 4 * beat
        ch, r = chords[bar % 4], roots[bar % 4]
        # 코드: 1박에 길게, 3박 반에 살짝 다시 (사람이 치는 느낌으로 음마다 조금씩 늦게)
        for j, m in enumerate(ch):
            put(keys, epiano(note(m), int(3.4 * beat * SR)), t0 + j * 0.018, 0.22)
            put(keys, epiano(note(m + 12 if j == 3 else m), int(1.2 * beat * SR)), t0 + 2.5 * beat + j * 0.015, 0.1)
        # 베이스: 1박, 3박
        for b_, length in ((0, 1.8), (2, 1.6)):
            n = int(length * beat * SR)
            tt = np.arange(n) / SR
            put(bass, np.sin(2 * np.pi * note(r) * tt) * np.minimum(1, tt / 0.01) * np.exp(-tt / 0.9), t0 + b_ * beat, 0.5)
        if bar == 0:
            continue   # 첫 마디는 피아노만
        for b_ in range(4):
            tb = t0 + b_ * beat
            if b_ in (0, 2):
                put(drums, kick_s, tb, 0.7)
            if b_ == 2 and bar % 2 == 1:
                put(drums, kick_s, tb + 0.5 * beat + swing, 0.4)
            if b_ in (1, 3):
                put(drums, snare_s, tb, 0.28)
            put(drums, hat_s, tb, 0.12)
            put(drums, hat_s, tb + 0.5 * beat + swing, 0.08)
    crackle = np.zeros(total)
    pos = rng.integers(0, total, int(seconds * 25))
    crackle[pos] = rng.standard_normal(len(pos)) * 0.25
    hiss = rng.standard_normal(total) * 0.004
    mix = fft_lowpass(keys, 3500) + bass + fft_lowpass(drums, 5000) + fft_lowpass(crackle + hiss, 4000)
    mix = mix[:int(seconds * SR)]
    fade_in, fade = int(0.8 * SR), int(2.5 * SR)
    mix[:fade_in] *= np.linspace(0, 1, fade_in)
    mix[-fade:] *= np.linspace(1, 0, fade)
    mix /= np.max(np.abs(mix)) + 1e-9
    right = np.roll(mix, int(0.015 * SR)) * 0.85 + mix * 0.15
    return np.stack([mix, right], axis=1) * 0.85


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("-o", "--output", required=True)
    ap.add_argument("--seconds", type=float, default=60)
    ap.add_argument("--bpm", type=float, default=None)
    ap.add_argument("--style", default="upbeat", choices=["upbeat", "lofi", "bright"],
                    help="upbeat: 운동/정보 쇼츠용 118BPM, lofi: 잔잔한 브이로그용 80BPM, bright: 밝은 장조 브이로그용 112BPM")
    a = ap.parse_args()
    a.bpm = a.bpm or {"lofi": 80, "bright": 112}.get(a.style, 118)
    x = make_lofi(a.seconds, a.bpm) if a.style == "lofi" else make(a.seconds, a.bpm, bright=a.style == "bright")
    with wave.open(a.output, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes())
    print(f"BGM 저장: {a.output} ({a.seconds:.0f}초, {a.bpm:.0f} BPM)")
