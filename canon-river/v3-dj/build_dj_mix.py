import os
import wave
import numpy as np

SR = 48000
BPM = 80.0
BEAT = 60.0 / BPM        # 0.75 s
BAR = BEAT * 4.0         # 3.00 s
TOTAL_BARS = 40
DUR = TOTAL_BARS * BAR   # 120.0 s
N = int(round(DUR * SR))

OUT_DIR = "/home/ubuntu/music/canon-river/v3-dj"
STEMS = os.path.join(OUT_DIR, "stems")
os.makedirs(STEMS, exist_ok=True)


def load_wav(path):
    with wave.open(path, "rb") as wf:
        assert wf.getframerate() == SR, f"expected {SR}, got {wf.getframerate()}"
        ch = wf.getnchannels()
        sw = wf.getsampwidth()
        raw = wf.readframes(wf.getnframes())
    if sw == 2:
        x = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    elif sw == 3:
        b = np.frombuffer(raw, dtype=np.uint8).reshape(-1, 3)
        v = (b[:, 0].astype(np.int32)
             | (b[:, 1].astype(np.int32) << 8)
             | (b[:, 2].astype(np.int32) << 16))
        v = np.where(v & 0x800000, v - 0x1000000, v)
        x = v.astype(np.float32) / 8388608.0
    else:
        raise ValueError(f"unsupported sample width {sw}")
    x = x.reshape(-1, ch)
    if ch == 1:
        x = np.repeat(x, 2, axis=1)
    return x


def save_wav24(path, x):
    x = np.clip(x, -0.9999, 0.9999)
    i32 = (x * 8388607.0).astype(np.int32)
    b = np.empty((i32.size, 3), dtype=np.uint8)
    u = i32.view(np.uint32).reshape(-1)
    b[:, 0] = u & 0xFF
    b[:, 1] = (u >> 8) & 0xFF
    b[:, 2] = (u >> 16) & 0xFF
    with wave.open(path, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(3)
        wf.setframerate(SR)
        wf.writeframes(b.tobytes())


def place_loop(dst, src, start_s, end_s, xfade_s=1.8, fade_in_s=0.0, fade_out_s=0.0):
    i0 = int(round(start_s * SR))
    i1 = min(N, int(round(end_s * SR)))
    seg_len = i1 - i0
    if seg_len <= 0:
        return
    src_len = len(src)
    xf = min(int(round(xfade_s * SR)), src_len // 4)
    buf = np.zeros((seg_len, 2), dtype=np.float32)
    pos = 0
    first = True
    while pos < seg_len:
        take = min(src_len, seg_len - pos)
        chunk = src[:take].copy()
        if not first and xf > 0 and take > xf:
            t = np.linspace(0, 1, xf, dtype=np.float32)[:, None]
            fade_in = np.sin(0.5 * np.pi * t)
            fade_out = np.cos(0.5 * np.pi * t)
            ov_start = max(0, pos - xf)
            ov_len = pos - ov_start
            if ov_len > 0:
                buf[ov_start:pos] *= fade_out[:ov_len]
                buf[ov_start:pos] += src[:ov_len] * fade_in[:ov_len]
                rest = min(src_len - ov_len, seg_len - pos)
                buf[pos:pos + rest] = src[ov_len:ov_len + rest]
                pos += rest
                first = False
                continue
        buf[pos:pos + take] = chunk
        pos += take
        first = False
    if fade_in_s > 0:
        fi = min(seg_len, int(round(fade_in_s * SR)))
        t = np.linspace(0, 1, fi, dtype=np.float32)[:, None]
        buf[:fi] *= np.sin(0.5 * np.pi * t)
    if fade_out_s > 0:
        fo = min(seg_len, int(round(fade_out_s * SR)))
        t = np.linspace(0, 1, fo, dtype=np.float32)[:, None]
        buf[-fo:] *= np.maximum(0.0, np.cos(0.5 * np.pi * t)) ** 1.4
    dst[i0:i1] += buf


def sweep_filter_fft(x, hp_curve=None, lp_curve=None, block=2048, hop=512):
    """Smooth overlap-add FFT time-varying HPF/LPF filter with zero zipper noise."""
    win = np.hanning(block).astype(np.float32)
    freqs = np.fft.rfftfreq(block, 1.0 / SR).astype(np.float32)
    out = np.zeros_like(x)
    norm = np.zeros(len(x), dtype=np.float32)
    for start in range(0, len(x) - block, hop):
        mid = start + block // 2
        g = np.ones_like(freqs)
        if hp_curve is not None:
            fc = max(20.0, float(hp_curve[mid]))
            # Smooth 2nd-order Butterworth-like highpass magnitude
            g *= 1.0 / np.sqrt(1.0 + (fc / np.maximum(freqs, 1.0)) ** 4)
        if lp_curve is not None:
            fc = min(SR * 0.48, float(lp_curve[mid]))
            g *= 1.0 / np.sqrt(1.0 + (freqs / max(fc, 20.0)) ** 4)
        for ch in range(2):
            seg = x[start:start + block, ch] * win
            spec = np.fft.rfft(seg)
            y = np.fft.irfft(spec * g, n=block).astype(np.float32)
            out[start:start + block, ch] += y * win
        norm[start:start + block] += win * win
    norm = np.maximum(norm, 1e-6)[:, None]
    return out / norm


def simple_reverb_wash(x, wet_curve, delays_ms=(67, 113, 179, 251, 337)):
    """Lush stereo feedback-free multitap wash for DJ transition tails."""
    wet = np.zeros_like(x)
    gains = [0.42, 0.34, 0.26, 0.19, 0.13]
    for i, (dm, gn) in enumerate(zip(delays_ms, gains)):
        d = int(SR * dm / 1000.0)
        if d >= len(x):
            continue
        if i % 2 == 0:
            wet[d:, 0] += x[:-d, 0] * gn
            wet[d:, 1] += x[:-d, 1] * (gn * 0.75)
        else:
            wet[d:, 0] += x[:-d, 1] * (gn * 0.75)
            wet[d:, 1] += x[:-d, 0] * gn
    # Gentle lowpass on wash so it stays warm
    wet = sweep_filter_fft(wet, lp_curve=np.full(len(x), 3600.0, dtype=np.float32))
    return x + wet * wet_curve[:, None]


def interp_curve(points):
    """points: list of (time_s, value) -> length N float32 curve."""
    t_axis = np.arange(N, dtype=np.float32) / SR
    ts = np.array([p[0] for p in points], dtype=np.float32)
    vs = np.array([p[1] for p in points], dtype=np.float32)
    return np.interp(t_axis, ts, vs).astype(np.float32)


def make_kick():
    dur = 0.36
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    # Pitch envelope: 145 Hz -> 48 Hz
    f_env = 48.0 + (145.0 - 48.0) * np.exp(-t * 28.0)
    phase = 2.0 * np.pi * np.cumsum(f_env) / SR
    body = np.sin(phase) * np.exp(-t * 8.2)
    # Soft transient click
    click = np.sin(2.0 * np.pi * 1100.0 * t) * np.exp(-t * 140.0) * 0.14
    k = np.tanh((body + click) * 1.25) * 0.85
    k[-200:] *= np.linspace(1, 0, 200)
    return k.astype(np.float32)


def make_clap(rng):
    dur = 0.22
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    n = rng.standard_normal(len(t)).astype(np.float32)
    # Simple bandpass around 1.2-3.5 kHz using FFT
    f = np.fft.rfftfreq(len(t), 1.0 / SR)
    bp = np.exp(-0.5 * ((f - 2100.0) / 900.0) ** 2)
    nf = np.fft.irfft(np.fft.rfft(n) * bp, n=len(t)).astype(np.float32)
    env = (
        np.exp(-t * 95.0) * 0.55
        + np.exp(-np.maximum(0, t - 0.011) * 80.0) * (t >= 0.011) * 0.65
        + np.exp(-np.maximum(0, t - 0.022) * 20.0) * (t >= 0.022) * 0.80
    )
    sig = nf * env
    sig /= (np.abs(sig).max() + 1e-6)
    return sig * 0.34


def make_hat(rng, open_hat=False):
    dur = 0.16 if open_hat else 0.055
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    n = rng.standard_normal(len(t)).astype(np.float32)
    f = np.fft.rfftfreq(len(t), 1.0 / SR)
    hp = 1.0 / np.sqrt(1.0 + (6200.0 / np.maximum(f, 1.0)) ** 4)
    nf = np.fft.irfft(np.fft.rfft(n) * hp, n=len(t)).astype(np.float32)
    decay = 24.0 if open_hat else 85.0
    env = np.exp(-t * decay)
    sig = nf * env
    sig /= (np.abs(sig).max() + 1e-6)
    return sig * (0.14 if open_hat else 0.11)


def make_crash(rng):
    dur = 3.2
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    n = rng.standard_normal((len(t), 2)).astype(np.float32)
    f = np.fft.rfftfreq(len(t), 1.0 / SR)
    hp = 1.0 / np.sqrt(1.0 + (3400.0 / np.maximum(f, 1.0)) ** 4)
    lp = 1.0 / np.sqrt(1.0 + (f / 11500.0) ** 4)
    env = np.exp(-t * 1.45) * np.minimum(1.0, t / 0.02)
    out = np.zeros_like(n)
    for ch in range(2):
        out[:, ch] = np.fft.irfft(np.fft.rfft(n[:, ch]) * hp * lp, n=len(t)) * env
    out /= (np.abs(out).max() + 1e-6)
    return (out * 0.22).astype(np.float32)


def add_mono_stereo(dst, sig, start_s, gain=1.0, pan=0.0):
    i0 = int(round(start_s * SR))
    if i0 < 0 or i0 >= N:
        return
    i1 = min(N, i0 + len(sig))
    gl = gain * np.cos((pan + 1.0) * 0.25 * np.pi)
    gr = gain * np.sin((pan + 1.0) * 0.25 * np.pi)
    dst[i0:i1, 0] += sig[:i1 - i0] * gl
    dst[i0:i1, 1] += sig[:i1 - i0] * gr


def add_stereo(dst, sig, start_s, gain=1.0):
    i0 = int(round(start_s * SR))
    if i0 < 0 or i0 >= N:
        return
    i1 = min(N, i0 + len(sig))
    dst[i0:i1] += sig[:i1 - i0] * gain


def midi_to_hz(m):
    return 440.0 * (2.0 ** ((m - 69.0) / 12.0))


def build_pad_and_bass():
    pad = np.zeros((N, 2), dtype=np.float32)
    bass = np.zeros((N, 2), dtype=np.float32)

    # Neutral C-major chord progression tailored to each section (1 bar = 3.0s)
    # C: [48,55,60,64,67], G: [43,55,59,62,67], Am: [45,52,57,60,64], F: [41,53,57,60,65]
    chords = {
        "C":  ([48, 55, 60, 64, 67], 36),
        "G":  ([43, 55, 59, 62, 67], 31),
        "Am": ([45, 52, 57, 60, 64], 33),
        "F":  ([41, 53, 57, 60, 65], 29),
    }

    # Cycle order: Canon sections favor C-G-Am-F, River sections favor Am-F-C-G
    for bar in range(TOTAL_BARS):
        if 19 <= bar < 28:
            name = ["Am", "F", "C", "G"][(bar - 19) % 4]
        else:
            name = ["C", "G", "Am", "F"][bar % 4]
        notes, root = chords[name]
        s0 = int(bar * BAR * SR)
        # Overlap slightly for smooth pad crossfade
        pad_len = int((BAR + 0.65) * SR)
        pad_len = min(pad_len, N - s0)
        t = np.arange(pad_len, dtype=np.float32) / SR
        env = np.minimum(1.0, t / 0.55) * np.minimum(1.0, (pad_len / SR - t) / 0.65)
        env = np.maximum(env, 0.0)
        seg = np.zeros((pad_len, 2), dtype=np.float32)
        for ni, m in enumerate(notes):
            f0 = midi_to_hz(m)
            # Soft detuned stereo pair (warm sine + gentle 2nd harmonic)
            det = 0.0032 * (1 if ni % 2 == 0 else -1)
            wl = np.sin(2 * np.pi * f0 * (1 - det) * t) + 0.18 * np.sin(2 * np.pi * 2 * f0 * (1 - det) * t)
            wr = np.sin(2 * np.pi * f0 * (1 + det) * t) + 0.18 * np.sin(2 * np.pi * 2 * f0 * (1 + det) * t)
            w_pan = 0.5 + 0.25 * (1 if ni % 2 == 0 else -1)
            seg[:, 0] += wl * w_pan
            seg[:, 1] += wr * (1.0 - w_pan * 0.6)
        pad[s0:s0 + pad_len] += seg * (env[:, None] * 0.055)

        # Sub-bass plays cleanly during main groove sections (bars 8..36, excluding bar 28 breakdown)
        if 8 <= bar < 36 and bar != 28:
            b_len = min(int(BAR * SR), N - s0)
            tb = np.arange(b_len, dtype=np.float32) / SR
            fb = midi_to_hz(root)
            # Gentle pulse on every beat + smooth release
            b_env = np.minimum(1.0, tb / 0.04) * np.exp(-tb * 0.55)
            # Subtle 8th-bar filter warmth
            sub = np.sin(2 * np.pi * fb * tb) * 0.78 + np.sin(2 * np.pi * 2 * fb * tb) * 0.18
            bass[s0:s0 + b_len, 0] += sub * b_env * 0.30
            bass[s0:s0 + b_len, 1] += sub * b_env * 0.30

    # Warm filter envelope on pad (opens up in drops, closes in intro/outro)
    pad_lp = interp_curve([
        (0.0, 550.0), (15.0, 1200.0), (24.0, 3200.0), (45.0, 2900.0),
        (57.0, 3300.0), (81.0, 2800.0), (86.0, 1400.0), (90.0, 3800.0),
        (108.0, 2900.0), (120.0, 500.0)
    ])
    pad = sweep_filter_fft(pad, lp_curve=pad_lp)
    return pad, bass


def build_riser(rng, start_s, dur_s, peak_gain=0.18):
    n_len = int(round(dur_s * SR))
    t = np.linspace(0, 1, n_len, dtype=np.float32)
    noise = rng.standard_normal((n_len, 2)).astype(np.float32)
    # Rising bandpass sweep 250 -> 5800 Hz
    fc_curve = 250.0 * ((5800.0 / 250.0) ** (t ** 1.3))
    out = sweep_filter_fft(noise, hp_curve=fc_curve * 0.55, lp_curve=fc_curve * 1.45)
    env = (t ** 2.2) * np.minimum(1.0, (1.0 - t) / 0.03)
    out *= (env[:, None] * peak_gain)
    dst = np.zeros((N, 2), dtype=np.float32)
    add_stereo(dst, out, start_s, 1.0)
    return dst


def main():
    rng = np.random.default_rng(20261219)
    print("Loading 80 BPM / C major piano stems...")
    canon_intro = load_wav(os.path.join(STEMS, "deckA_canon_intro.wav"))
    canon_climax = load_wav(os.path.join(STEMS, "deckA_canon_climax.wav"))
    river_main = load_wav(os.path.join(STEMS, "deckB_river_main.wav"))

    # --- 1. Deck A (Canon) & Deck B (River): ONE HERO AT A TIME ---
    print("Arranging alternating DJ decks (Deck A / Deck B)...")
    deck_a = np.zeros((N, 2), dtype=np.float32)
    place_loop(deck_a, canon_intro, 0.0, 24.5, xfade_s=1.8, fade_in_s=2.0, fade_out_s=1.5)
    place_loop(deck_a, canon_climax, 23.5, 57.5, xfade_s=2.0, fade_in_s=1.0, fade_out_s=2.0)
    place_loop(deck_a, canon_climax, 81.5, 120.0, xfade_s=2.0, fade_in_s=2.0, fade_out_s=5.5)

    deck_b = np.zeros((N, 2), dtype=np.float32)
    place_loop(deck_b, river_main, 45.0, 91.0, xfade_s=2.2, fade_in_s=2.0, fade_out_s=2.5)

    # DJ Filter & Gain curves so two pianos NEVER clash in the midrange
    # Deck A: full in 0..45s, HPF sweeps out 45..57s, returns via LPF 81.5..90s, full 90..108s, LPF closes outro
    a_hp = interp_curve([
        (0.0, 45.0), (45.0, 55.0), (50.0, 320.0), (57.0, 1400.0),
        (81.5, 850.0), (90.0, 50.0), (120.0, 50.0)
    ])
    a_lp = interp_curve([
        (0.0, 750.0), (12.0, 8500.0), (24.0, 15000.0), (45.0, 14000.0),
        (57.0, 7000.0), (81.5, 420.0), (90.0, 15500.0), (108.0, 13000.0),
        (120.0, 650.0)
    ])
    a_gain = interp_curve([
        (0.0, 0.72), (18.0, 0.85), (24.0, 0.96), (45.0, 0.96),
        (51.0, 0.45), (56.5, 0.0), (81.5, 0.0), (85.0, 0.42),
        (90.0, 1.00), (108.0, 0.92), (115.0, 0.48), (120.0, 0.0)
    ])
    a_wet = interp_curve([
        (0.0, 0.14), (45.0, 0.12), (52.0, 0.55), (57.0, 0.70),
        (82.0, 0.35), (90.0, 0.12), (108.0, 0.25), (120.0, 0.65)
    ])

    # Deck B: LPF sweeps in 45..57s, crisp solo lead 57..81s, HPF sweeps out with wash 81..90s
    b_hp = interp_curve([
        (0.0, 140.0), (57.0, 120.0), (81.0, 140.0), (86.0, 520.0), (91.0, 1400.0), (120.0, 1400.0)
    ])
    b_lp = interp_curve([
        (0.0, 350.0), (45.0, 380.0), (51.0, 2600.0), (57.0, 15000.0),
        (81.0, 14000.0), (91.0, 5000.0), (120.0, 5000.0)
    ])
    b_gain = interp_curve([
        (0.0, 0.0), (45.0, 0.0), (51.0, 0.52), (57.0, 1.02),
        (81.0, 1.00), (86.0, 0.42), (90.5, 0.0), (120.0, 0.0)
    ])
    b_wet = interp_curve([
        (0.0, 0.15), (45.0, 0.48), (57.0, 0.15), (81.0, 0.18),
        (86.0, 0.62), (91.0, 0.75), (120.0, 0.15)
    ])

    deck_a_f = simple_reverb_wash(sweep_filter_fft(deck_a, hp_curve=a_hp, lp_curve=a_lp), a_wet) * a_gain[:, None]
    deck_b_f = simple_reverb_wash(sweep_filter_fft(deck_b, hp_curve=b_hp, lp_curve=b_lp), b_wet) * b_gain[:, None]
    pianos = deck_a_f + deck_b_f

    # --- 2. DJ Drums (80 BPM Melodic Chill Groove) ---
    print("Synthesizing 80 BPM DJ drum groove...")
    drums = np.zeros((N, 2), dtype=np.float32)
    kick = make_kick()
    clap = make_clap(rng)
    hat_c = make_hat(rng, open_hat=False)
    hat_o = make_hat(rng, open_hat=True)
    crash = make_crash(rng)

    # Track kick trigger times for authentic sidechain pumping
    sc_env = np.ones(N, dtype=np.float32)
    kick_len = int(0.42 * SR)
    t_sc = np.arange(kick_len, dtype=np.float32) / SR
    sc_shape = 1.0 - 0.58 * np.exp(-t_sc * 7.8) * np.minimum(1.0, t_sc / 0.012)

    for bar in range(TOTAL_BARS):
        bt = bar * BAR
        # Kick pattern: full drops = bars 8..27 & 30..35; silent in intro/bar 28-29 breakdown/outro
        # Also leave beat 4 of bar 7 (drop 1) and bar 18 (handover to River) open for DJ impact!
        if 8 <= bar < 28 or 30 <= bar < 36:
            for b in range(4):
                if (bar == 18 and b == 3) or (bar == 27 and b == 3):
                    continue
                add_mono_stereo(drums, kick, bt + b * BEAT, gain=0.80 if bar >= 30 else 0.72, pan=0.0)
                idx = int(round((bt + b * BEAT) * SR))
                if idx + kick_len <= N:
                    sc_env[idx:idx + kick_len] = np.minimum(sc_env[idx:idx + kick_len], sc_shape)

        # Clap on beats 2 & 4
        if (8 <= bar < 28 or 30 <= bar < 36):
            for b in (1, 3):
                add_mono_stereo(drums, clap, bt + b * BEAT, gain=0.62, pan=0.04)

        # Crisp closed & offbeat open hi-hats
        if 3 <= bar < 38:
            hat_scale = 0.45 if bar < 8 else (0.55 if bar in (28, 29) else (0.85 if bar >= 30 else 0.70))
            if bar >= 36:
                hat_scale = 0.40 * (1.0 - (bar - 36) / 4.5)
            # 8th-note hats
            for e in range(8):
                t_hit = bt + e * (BEAT * 0.5)
                if e % 2 == 1 and 8 <= bar < 36 and bar not in (28, 29):
                    add_mono_stereo(drums, hat_o, t_hit, gain=0.72 * hat_scale, pan=-0.22 if e % 4 == 1 else 0.22)
                else:
                    vel = 0.85 if e % 2 == 0 else 0.55
                    add_mono_stereo(drums, hat_c, t_hit, gain=vel * hat_scale, pan=0.18 if e % 4 == 0 else -0.18)
            # Extra 16th-note shimmer hat during final drop (bars 30..35)
            if 30 <= bar < 36:
                for s in range(16):
                    if s % 2 == 1:
                        add_mono_stereo(drums, hat_c, bt + s * (BEAT * 0.25), gain=0.30, pan=0.28 if s % 4 == 1 else -0.28)

        # Build-up snare/clap roll on bar 7 (21..24s) and bar 29 (87..90s)
        if bar in (7, 29):
            for step in range(8):
                add_mono_stereo(drums, clap, bt + step * (BEAT * 0.5), gain=0.14 + step * 0.06, pan=-0.1 + 0.03 * step)

    # Soft crashes on every major DJ section entry
    for bar_drop, g in [(8, 0.70), (19, 0.60), (30, 0.85)]:
        add_stereo(drums, crash, bar_drop * BAR, gain=g)

    # --- 3. Warm Pad + Sub-Bass ---
    print("Synthesizing warm harmonic pad & sub-bass...")
    pad, bass = build_pad_and_bass()

    # Apply classic DJ sidechain pumping!
    # Strong pump on pad & bass, subtle tasteful glue pump on pianos
    sc_pad = (0.38 + 0.62 * sc_env)[:, None]
    sc_piano = (0.80 + 0.20 * sc_env)[:, None]
    pad_pumped = pad * sc_pad
    bass_pumped = bass * (0.28 + 0.72 * sc_env)[:, None]
    pianos_pumped = pianos * sc_piano

    # --- 4. Risers & Transition FX ---
    print("Synthesizing DJ transition risers & sweeps...")
    fx = (
        build_riser(rng, 16.5, 7.3, peak_gain=0.20)   # into Drop 1 (24.0s)
        + build_riser(rng, 50.5, 6.3, peak_gain=0.16) # into River Lead (57.0s)
        + build_riser(rng, 83.0, 6.8, peak_gain=0.22) # into Final Drop (90.0s)
    )

    # --- 5. Master Sum & Soft Glue Limiter ---
    mix = pianos_pumped * 0.90 + drums * 0.68 + pad_pumped * 0.92 + bass_pumped * 0.82 + fx * 0.78
    # Very gentle analog-style soft saturation for cohesion
    mix = np.tanh(mix * 1.12) / 1.12

    # Save stems & premaster
    save_wav24(os.path.join(STEMS, "v3_pianos.wav"), pianos_pumped * 0.90)
    save_wav24(os.path.join(STEMS, "v3_drums.wav"), drums * 0.68)
    save_wav24(os.path.join(STEMS, "v3_pad_bass.wav"), pad_pumped * 0.92 + bass_pumped * 0.82)
    save_wav24(os.path.join(STEMS, "v3_fx.wav"), fx * 0.78)
    premaster = os.path.join(OUT_DIR, "premaster.wav")
    save_wav24(premaster, mix)
    print(f"Saved premaster: {premaster} (peak={20*np.log10(np.abs(mix).max()+1e-9):.2f} dBFS)")


if __name__ == "__main__":
    main()
