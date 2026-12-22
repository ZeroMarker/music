"""《雨爱》DJ 混音（原创版）：在原曲实音频上重混。

流程：原曲（cue 检测 160 BPM 双倍频，实际按 80 BPM）用 rubberband 不变调
变速到 122 BPM → 截取高光段做 64 小节编排（Intro/Build/Drop/Break/Final/Outro）
→ 合成四拍鼓组 + 侧链式呼吸 + riser 转场 → 两遍 loudnorm 到 -14 LUFS。
鼓组与扫频滤波的合成方法复用 canon-river v3-dj 的实现风格（仅 numpy + wave）。
"""
import json
import os
import re
import subprocess
import wave

import numpy as np

SR = 48000
SRC_BPM = 80.0                      # 原曲实际拍速（cuebox 检测 160 为双倍频）
BPM = 122.0                         # 目标 DJ 节拍
TEMPO = BPM / SRC_BPM               # 1.525
BEAT = 60.0 / BPM
BAR = BEAT * 4.0
TOTAL_BARS = 64
DUR = TOTAL_BARS * BAR              # ≈125.9s
N = int(round(DUR * SR))
SRC_START_ORIG = 40.0               # 原曲取段起点（原时间轴秒）
SRC_START = SRC_START_ORIG / TEMPO  # 变速时间轴上的起点
# cuebox 对原曲测得 beat offset 0.227s（160 BPM 网格）；折算到变速后 122 网格：
OFFSET_STRETCHED = 0.227 / 2.0 / TEMPO  # 160 网格的半拍 ≈ 122 网格的整拍相位近似

ORIG_MP3 = "/home/ubuntu/.cuebox/media/soundcloud_1187831326.mp3"
OUT_DIR = "/home/ubuntu/music/yuai-dj"
STEMS = os.path.join(OUT_DIR, "stems")
os.makedirs(STEMS, exist_ok=True)
STRETCHED = os.path.join(STEMS, "yuai_original_122.wav")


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


def sweep_filter_fft(x, hp_curve=None, lp_curve=None, block=2048, hop=512):
    win = np.hanning(block).astype(np.float32)
    freqs = np.fft.rfftfreq(block, 1.0 / SR).astype(np.float32)
    out = np.zeros_like(x)
    norm = np.zeros(len(x), dtype=np.float32)
    for start in range(0, len(x) - block, hop):
        mid = start + block // 2
        g = np.ones_like(freqs)
        if hp_curve is not None:
            fc = max(20.0, float(hp_curve[mid]))
            g *= 1.0 / np.sqrt(1.0 + (fc / np.maximum(freqs, 1.0)) ** 4)
        if lp_curve is not None:
            fc = min(SR * 0.48, float(lp_curve[mid]))
            g *= 1.0 / np.sqrt(1.0 + (freqs / max(fc, 20.0)) ** 4)
        for ch in range(2):
            seg = x[start:start + block, ch] * win
            y = np.fft.irfft(np.fft.rfft(seg) * g, n=block).astype(np.float32)
            out[start:start + block, ch] += y * win
        norm[start:start + block] += win * win
    norm = np.maximum(norm, 1e-6)[:, None]
    return out / norm


def interp_curve(points):
    t_axis = np.arange(N, dtype=np.float32) / SR
    ts = np.array([p[0] for p in points], dtype=np.float32)
    vs = np.array([p[1] for p in points], dtype=np.float32)
    return np.interp(t_axis, ts, vs).astype(np.float32)


def make_kick():
    dur = 0.36
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    f_env = 48.0 + (145.0 - 48.0) * np.exp(-t * 28.0)
    phase = 2.0 * np.pi * np.cumsum(f_env) / SR
    body = np.sin(phase) * np.exp(-t * 8.2)
    click = np.sin(2.0 * np.pi * 1100.0 * t) * np.exp(-t * 140.0) * 0.14
    k = np.tanh((body + click) * 1.25) * 0.85
    k[-200:] *= np.linspace(1, 0, 200)
    return k.astype(np.float32)


def make_clap(rng):
    dur = 0.22
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    n = rng.standard_normal(len(t)).astype(np.float32)
    f = np.fft.rfftfreq(len(t), 1.0 / SR)
    bp = np.exp(-0.5 * ((f - 2100.0) / 900.0) ** 2)
    nf = np.fft.irfft(np.fft.rfft(n) * bp, n=len(t)).astype(np.float32)
    env = (np.exp(-t * 95.0) * 0.55
           + np.exp(-np.maximum(0, t - 0.011) * 80.0) * (t >= 0.011) * 0.65
           + np.exp(-np.maximum(0, t - 0.022) * 20.0) * (t >= 0.022) * 0.80)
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
    env = np.exp(-t * (24.0 if open_hat else 85.0))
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


def make_riser(rng, dur_s):
    n_len = int(round(dur_s * SR))
    t = np.linspace(0, 1, n_len, dtype=np.float32)
    noise = rng.standard_normal((n_len, 2)).astype(np.float32)
    seg = np.zeros((n_len, 2), dtype=np.float32)
    env = (t ** 2) * 0.5
    seg[:] = noise * env[:, None]
    hp = np.linspace(400.0, 6500.0, n_len, dtype=np.float32)
    return sweep_filter_fft(seg, hp_curve=hp)


def add_mono(dst, sig, start_s, gain=1.0):
    i0 = int(round(start_s * SR))
    if i0 < 0 or i0 >= N:
        return
    i1 = min(N, i0 + len(sig))
    dst[i0:i1, 0] += sig[:i1 - i0] * gain
    dst[i0:i1, 1] += sig[:i1 - i0] * gain


def add_stereo(dst, sig, start_s, gain=1.0):
    i0 = int(round(start_s * SR))
    if i0 < 0 or i0 >= N:
        return
    i1 = min(N, i0 + len(sig))
    dst[i0:i1] += sig[:i1 - i0] * gain


def section_of_bar(bar):
    if bar < 8:
        return "intro"
    if bar < 16:
        return "build"
    if bar < 32:
        return "drop1"
    if bar < 40:
        return "break"
    if bar < 56:
        return "final"
    return "outro"


def main():
    rng = np.random.default_rng(20261221)

    # 1) 原曲变速到 122 BPM（rubberband 不变调），输出 48k wav
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-i", ORIG_MP3,
         "-filter:a", f"rubberband=tempo={TEMPO}",
         "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s24le", STRETCHED],
        check=True)
    stretched = load_wav(STRETCHED)
    print(f"stretched: {len(stretched) / SR:.2f}s (from {SRC_BPM} -> {BPM} BPM)")

    # 节拍网格：变速时间轴上原曲拍点偏移折算后，段内第一个拍点位置
    first_beat = (OFFSET_STRETCHED - SRC_START) % BEAT
    bar0_t = first_beat  # 第 0 小节的第一个拍点（安排表从此处计小节）

    def bar_time(b):
        return bar0_t + b * BAR

    # 2) 音乐总线：截取变速后高光段，LP 扫频 + 段落增益 + 侧链呼吸在后面施加
    music = np.zeros((N, 2), dtype=np.float32)
    src0 = int(round(SRC_START * SR))
    seg = stretched[src0:src0 + N]
    music[:len(seg)] = seg
    # 最后 2 小节整体淡出由结尾统一处理；这里先施 LP 包络
    lp = interp_curve([
        (0.0, 700.0), (bar_time(8), 4200.0), (bar_time(16), 9500.0),
        (bar_time(32), 9500.0), (bar_time(36), 1400.0),
        (bar_time(40), 9500.0), (bar_time(56), 9000.0), (DUR, 450.0),
    ])
    music = sweep_filter_fft(music, lp_curve=lp)

    # 3) 鼓组
    drums = np.zeros((N, 2), dtype=np.float32)
    kick = make_kick()
    clap = make_clap(rng)
    hat_closed = make_hat(rng, open_hat=False)
    hat_open = make_hat(rng, open_hat=True)
    kick_times = []
    for bar in range(TOTAL_BARS):
        sec = section_of_bar(bar)
        for beat_idx in range(4):
            tb = bar_time(bar) + beat_idx * BEAT
            if sec in ("build",) and bar >= 12:
                add_mono(drums, kick, tb, 0.85)
                kick_times.append(tb)
            if sec in ("drop1", "final"):
                add_mono(drums, kick, tb, 1.0)
                kick_times.append(tb)
                if beat_idx in (1, 3):
                    add_mono(drums, clap, tb, 0.9)
                add_mono(drums, hat_open, tb + BEAT / 2, 0.8)
            if sec in ("build", "drop1", "final"):
                add_mono(drums, hat_closed, tb + BEAT / 2, 0.85)
                add_mono(drums, hat_closed, tb, 0.35)
            if sec == "final":
                for sub in range(4):
                    add_mono(drums, hat_closed, tb + sub * BEAT / 4, 0.28)
            if sec == "outro" and bar < 60:
                add_mono(drums, kick, tb, max(0.0, 1.0 - (bar - 56) * 0.3))
                kick_times.append(tb)
    crash = make_crash(rng)
    add_stereo(drums, crash, bar_time(16), 0.9)
    add_stereo(drums, crash, bar_time(40), 1.0)

    # 4) FX：两个 riser（build 尾、break 尾）
    fx = np.zeros((N, 2), dtype=np.float32)
    add_stereo(fx, make_riser(rng, BAR * 4), bar_time(12), 0.55)
    add_stereo(fx, make_riser(rng, BAR * 4), bar_time(36), 0.45)

    # 5) 侧链呼吸：鼓点处压低音乐总线，随后指数恢复
    pumped = music.copy()
    for tb in kick_times:
        bar = int((tb - bar0_t) // BAR)
        sec = section_of_bar(bar)
        depth = {"build": 0.22, "drop1": 0.36, "final": 0.36, "outro": 0.18}.get(sec, 0.0)
        if depth <= 0:
            continue
        i0 = int(round(tb * SR))
        seg_len = min(int(BEAT * 0.95 * SR), N - i0)
        if seg_len <= 0:
            continue
        tt = np.arange(seg_len, dtype=np.float32) / SR
        g = (1.0 - depth) + depth * (1.0 - np.exp(-tt / (BEAT * 0.28)))
        pumped[i0:i0 + seg_len] *= g[:, None]

    # 段落电平：intro 略低、drop 适中、break 抬高人声段
    sec_gain = interp_curve([
        (0.0, 0.88), (bar_time(16), 0.85), (bar_time(32), 0.85),
        (bar_time(34), 1.02), (bar_time(40), 0.88), (DUR, 0.85),
    ])
    pumped *= sec_gain[:, None]

    # 结尾 2 小节统一淡出
    fade_len = int(BAR * 2 * SR)
    t = np.linspace(0, 1, fade_len, dtype=np.float32)
    fade = (np.maximum(0.0, np.cos(0.5 * np.pi * t)) ** 1.4)[:, None]
    pumped[-fade_len:] *= fade
    drums[-fade_len:] *= fade

    premix = pumped + drums * 0.9 + fx * 0.8
    peak = np.abs(premix).max()
    if peak > 0.89:
        premix *= 0.89 / peak
    save_wav24(os.path.join(STEMS, "yuai_music.wav"), pumped)
    save_wav24(os.path.join(STEMS, "yuai_drums.wav"), drums)
    save_wav24(os.path.join(STEMS, "yuai_fx.wav"), fx)
    premix_path = os.path.join(STEMS, "yuai_premix.wav")
    save_wav24(premix_path, premix)

    # 6) 两遍 loudnorm（-14 LUFS / TP -1.5）
    meas = subprocess.run(
        ["ffmpeg", "-nostdin", "-i", premix_path, "-filter:a",
         "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"],
        capture_output=True, text=True, check=True)
    m = re.search(r'\{[^{}]*"input_i"[^{}]*\}', meas.stderr, re.S)
    assert m, "loudnorm measure JSON not found in ffmpeg output"
    j = json.loads(m.group(0))
    lin = "true" if float(j["input_tp"]) <= -1.5 else "false"
    filt = (f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={j['input_i']}:measured_TP={j['input_tp']}"
            f":measured_LRA={j['input_lra']}:measured_thresh={j['input_thresh']}"
            f":offset={j['target_offset']}:linear={lin}")
    out_wav = os.path.join(OUT_DIR, "yuai-djmix-full.wav")
    out_mp3 = os.path.join(OUT_DIR, "yuai-djmix-full.mp3")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", premix_path,
                    "-filter:a", filt, "-ar", str(SR),
                    "-c:a", "pcm_s24le", out_wav], check=True)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", out_wav,
                    "-c:a", "libmp3lame", "-q:a", "2", out_mp3], check=True)

    # 段落 RMS 概览
    print("sections (bar range, pumped-music RMS dB, drums RMS dB):")
    for name, b0, b1 in [("intro", 0, 8), ("build", 8, 16), ("drop1", 16, 32),
                         ("break", 32, 40), ("final", 40, 56), ("outro", 56, 64)]:
        i0 = int(bar_time(b0) * SR)
        i1 = min(N, int(bar_time(b1) * SR))
        def rms_db(x):
            return float(20 * np.log10(np.sqrt(np.mean(x[i0:i1] ** 2)) + 1e-12))
        print(f"  {name:6s} bars {b0:2d}-{b1:2d} music {rms_db(pumped):6.1f} drums {rms_db(drums):6.1f}")
    print(f"done: {out_wav} / {out_mp3}  ({DUR:.1f}s, {BPM} BPM, {TOTAL_BARS} bars)")


if __name__ == "__main__":
    main()
