#!/usr/bin/env python3
"""
Darius Gaiden (1994 Taito EN / ES5505 + ES5510) Inspired Soundtrack & SFX Synthesizer.
Uses scipy.signal IIR formant resonators, Schroeder ES5510 cathedral reverb,
wavetable/FM metallic synthesis, and syncopated 1994 breakbeats to recreate the
unmistakable Zuntata (Visionnerz / Burst Out / E.E.G / FAKE) atmosphere!
Output: lightweight 22.05 kHz mono 16-bit WAVs ideal for PortMaster H700.
"""

import os
import wave
import numpy as np
from scipy import signal

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AUDIO_DIR = os.path.join(ROOT, "assets", "audio")
os.makedirs(AUDIO_DIR, exist_ok=True)

SR = 22050


def midi_to_hz(m: float) -> float:
    return 440.0 * (2.0 ** ((m - 69.0) / 12.0))


def save_wav(samples: np.ndarray, name: str, peak: float = 0.88):
    mx = float(np.max(np.abs(samples)))
    if mx > 1e-6:
        samples = samples * (peak / mx)
    # Soft analog tape / ES5505 warmth saturation
    samples = np.tanh(samples * 1.15) / np.tanh(1.15)
    pcm = (np.clip(samples, -1.0, 1.0) * 32767.0).astype(np.int16)
    with wave.open(os.path.join(AUDIO_DIR, name), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())


def bandpass(x: np.ndarray, f_lo: float, f_hi: float, order: int = 2) -> np.ndarray:
    nyq = SR * 0.5
    lo = max(20.0, min(nyq - 200.0, f_lo)) / nyq
    hi = max(lo * nyq + 40.0, min(nyq - 50.0, f_hi)) / nyq
    sos = signal.butter(order, [lo, hi], btype="bandpass", output="sos")
    return signal.sosfilt(sos, x)


def lowpass(x: np.ndarray, cutoff: float, order: int = 2) -> np.ndarray:
    nyq = SR * 0.5
    wn = max(40.0, min(nyq - 60.0, cutoff)) / nyq
    sos = signal.butter(order, wn, btype="lowpass", output="sos")
    return signal.sosfilt(sos, x)


def highpass(x: np.ndarray, cutoff: float, order: int = 2) -> np.ndarray:
    nyq = SR * 0.5
    wn = max(30.0, min(nyq - 100.0, cutoff)) / nyq
    sos = signal.butter(order, wn, btype="highpass", output="sos")
    return signal.sosfilt(sos, x)


def es5510_reverb(x: np.ndarray, wet: float = 0.34, decay: float = 0.56, loop_wrap: bool = True) -> np.ndarray:
    """
    Models the lush metallic cathedral/abyssal reverb of Taito EN's ES5510 DSP!
    Uses 4 prime-delay damped comb filters + 2 allpass diffusers.
    When loop_wrap=True, wraps reverb tail seamlessly back into the loop start!
    """
    n = len(x)
    pad = int(SR * 1.4) if loop_wrap else int(SR * 0.6)
    buf = np.concatenate([x, np.zeros(pad, dtype=np.float64)])
    total = len(buf)
    comb_sum = np.zeros(total, dtype=np.float64)

    # 4 prime-spaced ES5510 delay taps
    for d_ms, g in [(31.0, decay), (43.0, decay * 0.96), (59.0, decay * 0.92), (73.0, decay * 0.88)]:
        d = int(SR * d_ms / 1000.0)
        b_coef = np.zeros(d + 1)
        b_coef[d] = 1.0
        a_coef = np.zeros(d + 1)
        a_coef[0] = 1.0
        a_coef[d] = -g
        y = signal.lfilter(b_coef, a_coef, buf)
        comb_sum += y * 0.25

    # Gentle high-cut damping inside reverb tank (authentic 1994 29kHz ES5510 sheen)
    comb_sum = lowpass(comb_sum, 4800.0, order=2)

    # 2 series allpass diffusers
    ap = comb_sum
    for d_ms, g in [(6.1, 0.5), (2.3, 0.48)]:
        d = int(SR * d_ms / 1000.0)
        b_ap = np.zeros(d + 1)
        b_ap[0] = -g
        b_ap[d] = 1.0
        a_ap = np.zeros(d + 1)
        a_ap[0] = 1.0
        a_ap[d] = -g
        ap = signal.lfilter(b_ap, a_ap, ap)

    if loop_wrap:
        # Fold tail back into start of loop for 100% seamless Zuntata reverb tail!
        tail = ap[n:]
        wet_sig = ap[:n].copy()
        wrap_len = min(len(tail), n)
        wet_sig[:wrap_len] += tail[:wrap_len]
        return x * (1.0 - wet * 0.35) + wet_sig * wet
    return (buf * (1.0 - wet * 0.35) + ap * wet)[:n]


def synth_operatic_choir(midi: float, dur: float, vowel: str = "AH", vib_depth: float = 0.011) -> np.ndarray:
    """
    Signature Darius Gaiden / Zuntata synthetic operatic vocal choir (Visionnerz style)!
    Detuned sawtooth cluster shaped by 3 resonant vocal formant bandpass filters.
    """
    n = int(round(dur * SR))
    if n <= 4:
        return np.zeros(max(1, n))
    t = np.arange(n) / float(SR)
    f0 = midi_to_hz(midi)
    vib = 1.0 + vib_depth * np.sin(2 * np.pi * 5.6 * t) * np.minimum(1.0, t / 0.16)

    # 3 detuned sawtooth oscillators for lush ES5505 ensemble choir richness
    raw = np.zeros(n)
    for det in (-0.006, 0.0, 0.0065):
        ph = 2 * np.pi * np.cumsum(f0 * (1.0 + det) * vib) / SR
        # Band-limited-ish saw via 7 harmonics
        for h in range(1, 8):
            raw += (np.sin(h * ph) / float(h)) * (0.45 if h == 1 else 0.35)

    # Vocal vowel formant frequencies (F1, F2, F3)
    formants = {
        "OO": [(310, 90, 1.0), (820, 140, 0.7), (2450, 260, 0.35)],
        "AH": [(710, 140, 1.0), (1180, 180, 0.85), (2650, 280, 0.45)],
        "EE": [(290, 90, 0.9), (2200, 240, 0.9), (2950, 300, 0.5)],
    }[vowel]

    shaped = np.zeros(n)
    for fc, bw, gain in formants:
        shaped += bandpass(raw, max(80.0, fc - bw), fc + bw, order=2) * gain

    # Expressive operatic swell envelope
    att = min(0.11, dur * 0.28)
    rel = min(0.14, dur * 0.30)
    env = np.minimum(1.0, t / max(1e-4, att)) * np.minimum(1.0, (dur - t) / max(1e-4, rel))
    return shaped * env * 0.42


def synth_glass_bell(midi: float, dur: float) -> np.ndarray:
    """Shimmering Zuntata crystalline FM glass/aquatic bell."""
    n = int(round(dur * SR))
    t = np.arange(n) / float(SR)
    f = midi_to_hz(midi)
    ph = 2 * np.pi * f * t
    mod = np.sin(2.756 * ph) * 2.2 * np.exp(-t * 6.5)
    sig = (np.sin(ph + mod) + 0.35 * np.sin(2.0 * ph)) * np.exp(-t * 4.2)
    return sig * 0.34


def synth_industrial_bass(midi: float, dur: float, grit: float = 1.6) -> np.ndarray:
    """Punchy ES5505 resonant wavetable/acid slap bass."""
    n = int(round(dur * SR))
    t = np.arange(n) / float(SR)
    f = midi_to_hz(midi)
    ph = 2 * np.pi * f * t
    raw = np.sin(ph) * 0.65 + np.sin(2 * ph + grit * np.sin(ph)) * 0.45 + np.sign(np.sin(ph)) * 0.22
    filt = lowpass(raw, 1400.0, order=2)
    env = np.minimum(1.0, t / 0.006) * np.exp(-t * 8.5)
    return np.tanh(filt * 1.4) * env * 0.45


def synth_brass_stab(notes: list, dur: float) -> np.ndarray:
    """1994 Darius Gaiden dramatic orchestral/synth brass stab."""
    n = int(round(dur * SR))
    t = np.arange(n) / float(SR)
    out = np.zeros(n)
    for m in notes:
        f = midi_to_hz(m)
        ph = 2 * np.pi * f * t
        s = np.zeros(n)
        for h in range(1, 7):
            s += np.sin(h * ph + 0.4 * np.sin(ph)) / (h ** 0.85)
        out += s
    out = lowpass(out, 2800.0, order=2)
    env = np.minimum(1.0, t / 0.015) * np.exp(-t * 4.8)
    return out * env * (0.28 / max(1, len(notes)))


def synth_percussion(rng: np.random.Generator, kind: str, n: int) -> np.ndarray:
    t = np.arange(n) / float(SR)
    if kind == "kick":
        f = 155.0 * np.exp(-t * 42.0) + 46.0
        body = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 16.0)
        click = rng.uniform(-1, 1, n) * np.exp(-t * 180.0) * 0.45
        return np.tanh((body + click) * 1.4) * 0.58
    if kind == "snare":
        tone = np.sin(2 * np.pi * (210.0 * np.exp(-t * 18.0) + 125.0) * t) * np.exp(-t * 22.0)
        wires = bandpass(rng.uniform(-1, 1, n), 1400.0, 5600.0) * np.exp(-t * 19.0)
        return (tone * 0.45 + wires * 0.95) * 0.42
    if kind == "ghost":
        wires = bandpass(rng.uniform(-1, 1, n), 1600.0, 5000.0) * np.exp(-t * 32.0)
        return wires * 0.22
    if kind == "hat":
        hh = highpass(rng.uniform(-1, 1, n), 5800.0) * np.exp(-t * 62.0)
        return hh * 0.16
    if kind == "clang":
        # Iconic Zuntata industrial metallic anvil hit!
        sig = np.zeros(n)
        for freq, amp in [(486, 0.5), (712, 0.45), (1140, 0.38), (1890, 0.30), (2740, 0.22)]:
            sig += np.sin(2 * np.pi * freq * t) * amp
        sig += bandpass(rng.uniform(-1, 1, n), 900.0, 4200.0) * 0.35
        return sig * np.exp(-t * 13.0) * 0.36
    if kind == "tom":
        f = 190.0 * np.exp(-t * 16.0) + 78.0
        return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 12.0) * 0.48
    return np.zeros(n)


def add_at(buf: np.ndarray, pos: int, sig: np.ndarray):
    n = len(buf)
    m = len(sig)
    if pos >= n:
        return
    end = min(n, pos + m)
    buf[pos:end] += sig[: end - pos]
    # Seamless wrap overflow into loop beginning!
    if pos + m > n:
        rem = (pos + m) - n
        buf[: min(n, rem)] += sig[end - pos : end - pos + min(n, rem)]


# ---------------------------------------------------------------------------
# 1. ZUNTATA SOUNDTRACKS (4 Distinct Darius Gaiden-Inspired Loops!)
# ---------------------------------------------------------------------------
def build_bgm_title():
    """PREMONITION / E.E.G homage: eerie abyssal choir, sub-drone, distant glass sonar."""
    bpm = 104.0
    step_s = 60.0 / bpm / 4.0
    steps = 128  # 8 bars (~18.5s)
    total = int(round(steps * step_s * SR))
    dry = np.zeros(total)
    wet_bus = np.zeros(total)
    rng = np.random.default_rng(1994)

    # Haunting C# Phrygian/Dorian choir chord progression (2 bars each!)
    chords = [
        (0,  [49, 56, 61, 64], "OO"),   # C#m
        (32, [45, 52, 57, 63], "AH"),   # Amaj7#11 (uncanny Zuntata harmony!)
        (64, [42, 49, 54, 59], "OO"),   # F#m11
        (96, [44, 51, 56, 61], "EE"),   # G#sus4
    ]
    for st, notes, vw in chords:
        pos = int(st * step_s * SR)
        dur = 32 * step_s
        for m in notes:
            add_at(wet_bus, pos, synth_operatic_choir(m, dur, vw, 0.012) * 0.55)
        # Deep pulsing sub-oceanic drone
        t = np.arange(int(dur * SR)) / float(SR)
        sub = np.sin(2 * np.pi * midi_to_hz(notes[0] - 12) * t) * (0.30 + 0.12 * np.sin(2 * np.pi * 1.4 * t))
        add_at(dry, pos, sub)

    # Ghostly distant sonar glass chimes
    sonar = [(0, 80), (12, 76), (24, 73), (40, 83), (54, 80), (68, 78), (84, 73), (104, 75), (118, 76)]
    for st, m in sonar:
        add_at(wet_bus, int(st * step_s * SR), synth_glass_bell(m, 1.4) * 0.72)

    # Sparse distant heartbeat kick + metallic ping
    for st in range(0, steps, 16):
        add_at(dry, int(st * step_s * SR), synth_percussion(rng, "kick", int(SR * 0.25)) * 0.65)
        add_at(wet_bus, int((st + 8) * step_s * SR), synth_percussion(rng, "clang", int(SR * 0.35)) * 0.38)

    mix = dry + es5510_reverb(wet_bus, wet=0.58, decay=0.68, loop_wrap=True)
    save_wav(mix, "bgm_title.wav")


def build_bgm_stage():
    """VISIONNERZ (Stage 1 Zone A) homage: soaring operatic choir + syncopated breakbeat + acid bass!"""
    bpm = 136.0
    step_s = 60.0 / bpm / 4.0
    steps = 192  # 12 bars (~21.2s)
    total = int(round(steps * step_s * SR))
    dry = np.zeros(total)
    wet_bus = np.zeros(total)
    rng = np.random.default_rng(19941)

    # Syncopated 1994 breakbeat + industrial metal percussion!
    for i in range(steps):
        pos = int(i * step_s * SR)
        bar_s = i % 16
        bar = i // 16
        if bar_s in (0, 6, 10):
            add_at(dry, pos, synth_percussion(rng, "kick", int(SR * 0.20)))
        if bar_s in (4, 12):
            add_at(dry, pos, synth_percussion(rng, "snare", int(SR * 0.18)))
            add_at(wet_bus, pos, synth_percussion(rng, "snare", int(SR * 0.18)) * 0.45)
        elif bar_s in (7, 15):
            add_at(dry, pos, synth_percussion(rng, "ghost", int(SR * 0.10)))
        if bar_s % 2 == 0 or bar_s == 15:
            add_at(dry, pos, synth_percussion(rng, "hat", int(SR * 0.07)))
        # Iconic metallic anvil hits on off-beats
        if (bar % 2 == 1 and bar_s in (2, 14)) or (bar % 4 == 3 and bar_s == 8):
            add_at(wet_bus, pos, synth_percussion(rng, "clang", int(SR * 0.32)) * 0.85)
        # Tribal tom fill at end of every 4th bar
        if bar % 4 == 3 and bar_s in (12, 13, 14, 15):
            add_at(dry, pos, synth_percussion(rng, "tom", int(SR * 0.16)) * 0.9)

    # Hypnotic E Phrygian / Aeolian ES5505 acid-wavetable bass ostinato
    roots = [40, 40, 41, 43, 40, 40, 38, 36, 40, 43, 45, 39]
    for i in range(steps):
        bar = i // 16
        bar_s = i % 16
        r = roots[bar % len(roots)]
        if bar_s in (0, 2, 3, 6, 8, 10, 12, 14):
            note = r + (12 if bar_s in (3, 10, 14) else 0)
            add_at(dry, int(i * step_s * SR), synth_industrial_bass(note, step_s * 1.4, grit=1.5))

    # Signature VISIONNERZ soaring synthetic operatic choir melody!
    choir_phrases = [
        # (start_step, duration_steps, midi, vowel)
        (0,  10, 64, "AH"), (10, 6, 67, "OO"), (16, 12, 71, "AH"), (28, 4, 69, "OO"),
        (32, 10, 67, "EE"), (42, 6, 65, "AH"), (48, 16, 64, "OO"),
        (64, 8,  67, "AH"), (72, 8, 72, "EE"), (80, 10, 71, "AH"), (90, 6, 67, "OO"),
        (96, 12, 69, "AH"), (108, 4, 67, "OO"), (112, 16, 66, "EE"),
        (128, 10, 76, "AH"), (138, 6, 74, "OO"), (144, 10, 71, "EE"), (154, 6, 69, "AH"),
        (160, 12, 67, "OO"), (172, 4, 64, "AH"), (176, 16, 63, "EE"),
    ]
    for st, d_st, m, vw in choir_phrases:
        pos = int(st * step_s * SR)
        dur = d_st * step_s
        add_at(wet_bus, pos, synth_operatic_choir(m, dur, vw, 0.013) * 1.05)
        # Subtle lower harmony fifth/octave choir shadow
        add_at(wet_bus, pos, synth_operatic_choir(m - 12, dur, "OO", 0.008) * 0.42)

    # Shimmering aquatic glass bell arpeggio weaving in & out
    arp_notes = [76, 79, 83, 88, 83, 79, 77, 83]
    for i in range(steps):
        if i % 2 == 0:
            note = arp_notes[(i // 2) % len(arp_notes)]
            if (i // 16) % 3 == 2:
                note += 2
            add_at(wet_bus, int(i * step_s * SR), synth_glass_bell(note, step_s * 3.2) * 0.45)

    mix = dry * 0.85 + es5510_reverb(wet_bus, wet=0.48, decay=0.62, loop_wrap=True)
    save_wav(mix, "bgm_stage.wav")


def build_bgm_stage_b():
    """AXON / INDUCTION (Zone B-F) homage: darker industrial electro-choir + brass stabs."""
    bpm = 144.0
    step_s = 60.0 / bpm / 4.0
    steps = 160  # 10 bars (~16.7s)
    total = int(round(steps * step_s * SR))
    dry = np.zeros(total)
    wet_bus = np.zeros(total)
    rng = np.random.default_rng(19942)

    roots = [38, 38, 39, 41, 38, 38, 36, 37, 43, 41]
    for i in range(steps):
        pos = int(i * step_s * SR)
        bar = i // 16
        bs = i % 16
        if bs in (0, 3, 8, 10):
            add_at(dry, pos, synth_percussion(rng, "kick", int(SR * 0.19)))
        if bs in (4, 12):
            add_at(dry, pos, synth_percussion(rng, "snare", int(SR * 0.17)))
            add_at(wet_bus, pos, synth_percussion(rng, "snare", int(SR * 0.17)) * 0.4)
        if bs in (6, 14):
            add_at(wet_bus, pos, synth_percussion(rng, "clang", int(SR * 0.26)) * 0.65)
        if bs % 2 == 1:
            add_at(dry, pos, synth_percussion(rng, "hat", int(SR * 0.06)))
        # Driving gritty bass
        r = roots[bar % len(roots)]
        if bs in (0, 2, 4, 6, 8, 10, 11, 14):
            n = r + (12 if bs in (4, 11) else 0)
            add_at(dry, pos, synth_industrial_bass(n, step_s * 1.25, grit=2.2))

    # Dramatic synth-brass chord stabs + eerie choir swells
    for bar in range(10):
        r = roots[bar] + 12
        pos = int(bar * 16 * step_s * SR)
        add_at(wet_bus, pos, synth_brass_stab([r, r + 3, r + 7, r + 10], step_s * 6.0) * 0.95)
        add_at(wet_bus, int((bar * 16 + 6) * step_s * SR), synth_brass_stab([r + 1, r + 7, r + 12], step_s * 4.0) * 0.72)
        vw = ["EE", "AH", "OO"][bar % 3]
        add_at(wet_bus, int((bar * 16 + 4) * step_s * SR), synth_operatic_choir(r + 12 + (bar % 3), step_s * 11.0, vw, 0.015) * 0.85)

    mix = dry * 0.85 + es5510_reverb(wet_bus, wet=0.44, decay=0.58, loop_wrap=True)
    save_wav(mix, "bgm_stage_b.wav")


def build_bgm_boss():
    """BURST OUT / FAKE / SELF Boss homage: frantic industrial breakbeat, tritone brass stabs, screaming choir!"""
    bpm = 156.0
    step_s = 60.0 / bpm / 4.0
    steps = 128  # 8 bars (~12.3s high-intensity loop!)
    total = int(round(steps * step_s * SR))
    dry = np.zeros(total)
    wet_bus = np.zeros(total)
    rng = np.random.default_rng(19943)

    bass_roots = [42, 42, 43, 45, 42, 48, 41, 44]
    for i in range(steps):
        pos = int(i * step_s * SR)
        bar = i // 16
        bs = i % 16
        # Relentless double-time breakbeat
        if bs in (0, 2, 6, 8, 10, 14):
            add_at(dry, pos, synth_percussion(rng, "kick", int(SR * 0.16)))
        if bs in (4, 12) or (bar % 2 == 1 and bs == 15):
            add_at(dry, pos, synth_percussion(rng, "snare", int(SR * 0.16)))
            add_at(wet_bus, pos, synth_percussion(rng, "snare", int(SR * 0.16)) * 0.5)
        if bs in (1, 5, 9, 13):
            add_at(dry, pos, synth_percussion(rng, "hat", int(SR * 0.05)))
        if bs in (3, 11):
            add_at(wet_bus, pos, synth_percussion(rng, "clang", int(SR * 0.25)) * 0.92)
        if bar in (3, 7) and bs >= 12:
            add_at(dry, pos, synth_percussion(rng, "tom", int(SR * 0.14)))

        # Aggressive industrial slap-bass
        r = bass_roots[bar % len(bass_roots)]
        note = r + (12 if bs % 4 == 2 else (6 if bs == 15 else 0))
        add_at(dry, pos, synth_industrial_bass(note, step_s * 1.05, grit=2.8))

    # Dissonant Zuntata boss brass/organ stabs (tritone & Phrygian terror!)
    stab_steps = [(0, [54, 60, 66]), (6, [55, 61, 67]), (12, [54, 60, 66]), (16, [57, 63, 69]),
                  (24, [54, 59, 65]), (32, [54, 60, 66]), (40, [58, 64, 70]), (48, [53, 59, 65])]
    for rep in (0, 64):
        for st, ch in stab_steps:
            add_at(wet_bus, int((rep + st) * step_s * SR), synth_brass_stab(ch, step_s * 5.0) * 1.15)

    # Screaming high operatic boss choir + frantic dissonant arpeggio lead!
    boss_choir = [
        (0, 12, 78, "EE"), (12, 4, 77, "AH"), (16, 12, 81, "EE"), (28, 4, 78, "AH"),
        (32, 16, 79, "AH"), (48, 16, 75, "EE"),
        (64, 12, 84, "EE"), (76, 4, 81, "AH"), (80, 12, 78, "EE"), (92, 4, 77, "AH"),
        (96, 16, 76, "AH"), (112, 16, 73, "OO"),
    ]
    for st, dst, m, vw in boss_choir:
        add_at(wet_bus, int(st * step_s * SR), synth_operatic_choir(m, dst * step_s, vw, 0.018) * 0.95)

    # Rapid 16th-note metallic bell-synth tension riff
    riff = [78, 84, 81, 78, 79, 85, 82, 79]
    for i in range(steps):
        if (i // 16) % 2 == 1:
            add_at(wet_bus, int(i * step_s * SR), synth_glass_bell(riff[i % len(riff)], step_s * 1.8) * 0.50)

    mix = dry * 0.84 + es5510_reverb(wet_bus, wet=0.40, decay=0.52, loop_wrap=True)
    save_wav(mix, "bgm_boss.wav")


# ---------------------------------------------------------------------------
# 2. AUTHENTIC TAITO EN (DARIUS GAIDEN) ARCADE SFX SUITE
# ---------------------------------------------------------------------------
def build_sfx():
    rng = np.random.default_rng(199409)

    # 1. Vulcan Shot: crisp punchy Taito ES5505 transient snap
    t = np.linspace(0, 0.09, int(SR * 0.09), endpoint=False)
    f = 1350.0 * np.exp(-t * 36.0) + 190.0
    ph = 2 * np.pi * np.cumsum(f) / SR
    sig = (np.sin(ph + 1.8 * np.sin(2.0 * ph)) * 0.7 + bandpass(rng.uniform(-1, 1, len(t)), 1500, 6000) * 0.35) * np.exp(-t * 32.0)
    save_wav(sig, "sfx_shot.wav", 0.75)

    # 2. Laser: sharp metallic plasma lance + brief ES5510 room slap
    t = np.linspace(0, 0.16, int(SR * 0.16), endpoint=False)
    f = 2200.0 * np.exp(-t * 20.0) + 320.0
    ph = 2 * np.pi * np.cumsum(f) / SR
    raw = (np.sin(ph + 2.4 * np.sin(1.5 * ph)) + 0.4 * np.sin(3.0 * ph)) * np.exp(-t * 18.0)
    save_wav(es5510_reverb(raw, wet=0.28, decay=0.35, loop_wrap=False), "sfx_laser.wav", 0.78)

    # 3. Darius Gaiden WAVE Beam: signature undulating resonant chorus-sweep shimmer!
    t = np.linspace(0, 0.22, int(SR * 0.22), endpoint=False)
    f0 = 760.0 + 380.0 * np.sin(2 * np.pi * 28.0 * t) * np.exp(-t * 6.0)
    ph = 2 * np.pi * np.cumsum(f0) / SR
    raw = (np.sin(ph + 2.0 * np.sin(2.0 * ph)) + 0.5 * np.sin(1.5 * ph)) * np.exp(-t * 10.5)
    raw = bandpass(raw, 400.0, 4800.0)
    save_wav(es5510_reverb(raw, wet=0.35, decay=0.45, loop_wrap=False), "sfx_wave.wav", 0.80)

    # 4. Missile launch: pressurized turbine whoosh + thump
    t = np.linspace(0, 0.18, int(SR * 0.18), endpoint=False)
    whoosh = bandpass(rng.uniform(-1, 1, len(t)), 800, 4500) * np.exp(-t * 14.0)
    thump = np.sin(2 * np.pi * np.cumsum(260 * np.exp(-t * 24.0) + 60) / SR) * np.exp(-t * 22.0)
    save_wav(whoosh * 0.75 + thump * 0.55, "sfx_missile.wav", 0.72)

    # 5. Metallic Armor Hit CLANG (classic Darius indestructible/boss armor ping!)
    t = np.linspace(0, 0.085, int(SR * 0.085), endpoint=False)
    clang = (np.sin(2 * np.pi * 1180 * t) + 0.8 * np.sin(2 * np.pi * 1790 * t) + 0.6 * np.sin(2 * np.pi * 2640 * t)) * np.exp(-t * 42.0)
    save_wav(es5510_reverb(clang, wet=0.22, decay=0.30, loop_wrap=False), "sfx_hit.wav", 0.65)

    # 6. Small Arcade Explosion: 12-bit crunchy blast + sub punch
    t = np.linspace(0, 0.30, int(SR * 0.30), endpoint=False)
    noise = lowpass(rng.uniform(-1, 1, len(t)), 2400.0)
    sub = np.sin(2 * np.pi * np.cumsum(160 * np.exp(-t * 9.0) + 38) / SR)
    raw = (noise * 0.8 + sub * 0.65) * np.exp(-t * 9.5)
    # Subtle 1994 ES5505 grit
    raw = np.round(raw * 64.0) / 64.0
    save_wav(es5510_reverb(raw, wet=0.28, decay=0.40, loop_wrap=False), "sfx_explode_small.wav", 0.86)

    # 7. Giant Boss Multi-Burst Detonation (staggered thunder + ES5510 cavern tail!)
    t = np.linspace(0, 1.05, int(SR * 1.05), endpoint=False)
    sig = np.zeros_like(t)
    for delay, scale in [(0.0, 1.0), (0.14, 0.85), (0.29, 0.95)]:
        s0 = int(delay * SR)
        n_b = len(t) - s0
        tb = np.arange(n_b) / float(SR)
        bn = lowpass(rng.uniform(-1, 1, n_b), 1800.0)
        bs = np.sin(2 * np.pi * np.cumsum(135 * np.exp(-tb * 4.2) + 28) / SR)
        sig[s0:] += (bn * 0.85 + bs * 0.70) * np.exp(-tb * 4.2) * scale
    save_wav(es5510_reverb(sig, wet=0.42, decay=0.58, loop_wrap=False), "sfx_explode_big.wav", 0.92)

    # 8. Powerup Orb: Zuntata crystalline poly-chime sparkle
    chimes = [(0.0, 72), (0.055, 76), (0.11, 79), (0.165, 83), (0.22, 86)]
    buf = np.zeros(int(SR * 0.65))
    for d, m in chimes:
        add_at(buf, int(d * SR), synth_glass_bell(m, 0.35))
    save_wav(es5510_reverb(buf, wet=0.45, decay=0.52, loop_wrap=False), "sfx_powerup.wav", 0.82)

    # 9. ARM Shield Deflect: resonant harmonic forcefield ping
    t = np.linspace(0, 0.24, int(SR * 0.24), endpoint=False)
    f = 520.0 + 620.0 * np.sin(2 * np.pi * 22.0 * t)
    ph = 2 * np.pi * np.cumsum(f) / SR
    raw = (np.sin(ph) + 0.5 * np.sin(2.5 * ph)) * np.exp(-t * 11.0)
    save_wav(es5510_reverb(raw, wet=0.38, decay=0.46, loop_wrap=False), "sfx_shield_hit.wav", 0.80)

    # 10. ICONIC Darius Gaiden Black Hole Bomb: vacuum gravity warp + colossal cosmic implosion!
    t = np.linspace(0, 1.85, int(SR * 1.85), endpoint=False)
    # Phase A (0..0.95s): spiraling vacuum pull downward in pitch
    f_pull = 880.0 * np.exp(-t * 2.3) + 52.0 + 140.0 * np.sin(2 * np.pi * (6.0 + t * 14.0) * t)
    ph = 2 * np.pi * np.cumsum(f_pull) / SR
    vortex = np.sin(ph + 2.2 * np.sin(0.5 * ph)) * np.minimum(1.0, t / 0.15) * np.exp(-np.maximum(0.0, t - 0.85) * 3.0)
    swirl = bandpass(rng.uniform(-1, 1, len(t)), 250, 2800) * (0.4 + 0.6 * np.sin(2 * np.pi * 8 * t)) * np.exp(-np.maximum(0, t - 0.7) * 2.5)
    # Phase B (0.85s): colossal implosion boom
    boom = np.zeros_like(t)
    s_b = int(0.82 * SR)
    tb = np.arange(len(t) - s_b) / float(SR)
    boom[s_b:] = (lowpass(rng.uniform(-1, 1, len(tb)), 1600.0) * 0.9 + np.sin(2 * np.pi * np.cumsum(110 * np.exp(-tb * 3.5) + 26) / SR)) * np.exp(-tb * 3.2)
    save_wav(es5510_reverb(vortex * 0.7 + swirl * 0.45 + boom * 0.95, wet=0.48, decay=0.62, loop_wrap=False), "sfx_blackhole.wav", 0.92)

    # 11. ICONIC Darius Gaiden Boss WARNING Klaxon + Sub Heartbeat + Metallic Cavern Echo!
    t = np.linspace(0, 1.35, int(SR * 1.35), endpoint=False)
    cyc = (t % 0.45) / 0.45
    f1 = 440.0 + 480.0 * np.sin(np.pi * cyc)
    f2 = f1 * 1.015  # eerie dual-klaxon detune
    p1 = 2 * np.pi * np.cumsum(f1) / SR
    p2 = 2 * np.pi * np.cumsum(f2) / SR
    siren = (np.tanh(np.sin(p1) * 2.2) + np.tanh(np.sin(p2) * 2.2)) * 0.38
    # Deep ominous heartbeat thump every 0.45s
    hb = np.zeros_like(t)
    for k in range(3):
        s0 = int(k * 0.45 * SR)
        add_at(hb, s0, synth_percussion(rng, "kick", int(SR * 0.22)) * 0.95)
    save_wav(es5510_reverb(siren + hb, wet=0.48, decay=0.58, loop_wrap=False), "sfx_warning.wav", 0.88)

    # 12. Player Ship Destruction: metallic shatter + downward blast
    t = np.linspace(0, 0.72, int(SR * 0.72), endpoint=False)
    shatter = bandpass(rng.uniform(-1, 1, len(t)), 600, 4600) * np.exp(-t * 5.2)
    drop = np.sin(2 * np.pi * np.cumsum(620 * np.exp(-t * 5.8) + 42) / SR) * np.exp(-t * 4.5)
    save_wav(es5510_reverb(shatter * 0.75 + drop * 0.75, wet=0.35, decay=0.45, loop_wrap=False), "sfx_player_die.wav", 0.90)

    # 13. Zone Clear: triumphant Zuntata operatic choir + crystalline bell fanfare!
    buf = np.zeros(int(SR * 1.65))
    fanfare = [(0.0, 64, 0.16), (0.14, 67, 0.16), (0.28, 71, 0.16), (0.42, 76, 0.36), (0.72, 74, 0.16), (0.86, 76, 0.72)]
    for d, m, dur in fanfare:
        add_at(buf, int(d * SR), synth_glass_bell(m, dur + 0.25) * 0.9)
        add_at(buf, int(d * SR), synth_operatic_choir(m, dur + 0.15, "AH", 0.01) * 0.85)
    save_wav(es5510_reverb(buf, wet=0.52, decay=0.60, loop_wrap=False), "sfx_zone_clear.wav", 0.88)


def main():
    build_bgm_title()
    build_bgm_stage()
    build_bgm_stage_b()
    build_bgm_boss()
    build_sfx()
    print("Generated complete Darius Gaiden (Zuntata / Taito EN) soundtrack & SFX suite!")


if __name__ == "__main__":
    main()
