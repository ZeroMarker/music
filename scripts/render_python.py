"""Shared offline Python DSP renderer: converts <project>/score.json to stereo WAV."""

import argparse
import json
import math
import wave
from pathlib import Path

import numpy as np

SAMPLE_RATE = 44_100


def lowpass_1pole(signal, cutoff_hz):
    """Simple one-pole low-pass filter for shaping noise and pads."""
    if cutoff_hz >= SAMPLE_RATE * 0.45:
        return signal
    rc = 1.0 / (2.0 * math.pi * max(20.0, cutoff_hz))
    dt = 1.0 / SAMPLE_RATE
    alpha = dt / (rc + dt)
    out = np.empty_like(signal)
    acc = 0.0
    for i, x in enumerate(signal):
        acc += alpha * (x - acc)
        out[i] = acc
    return out


def synthesize_acoustic(voice, event, hold_seconds, sample_count):
    """Additive synthesis for piano and bowed strings (used by Canon and acoustic scores)."""
    attack = max(1e-4, min(voice.get("attack", 0.02), hold_seconds / 2))
    release = max(1e-4, voice.get("release", 0.3))
    count = min(sample_count, math.ceil((hold_seconds + release) * SAMPLE_RATE))
    time = np.arange(count) / SAMPLE_RATE
    frequency = 440.0 * 2.0 ** ((event["note"] - 69) / 12.0)
    phase = 2.0 * np.pi * frequency * time
    bowed = voice["name"] in {"cello", "viola", "violin"} or voice.get("synth") == "bowed"
    if bowed:
        phase += (0.075 * np.sin(2.0 * np.pi * 5.2 * time)) * np.minimum(1.0, time / 0.2)
        partials = (1.0, 0.37, 0.24, 0.15, 0.11, 0.08, 0.06)
        decay = 0.8 + 0.2 * np.exp(-2.2 * time)
    else:
        partials = (1.0, 0.18, 0.25, 0.07, 0.09, 0.04, 0.03)
        decay = 0.37 + 0.63 * np.exp(-4.4 * time)

    cutoff = voice.get("filter", 2400.0)
    tone = np.zeros(count)
    for harmonic, weight in enumerate(partials, start=1):
        harmonic_hz = harmonic * frequency
        if harmonic_hz >= SAMPLE_RATE / 2:
            break
        attenuation = 1.0 / math.sqrt(1.0 + (harmonic_hz / cutoff) ** 4)
        tone += weight * attenuation * np.sin(harmonic * phase)

    envelope = np.minimum(time / attack, 1.0) * np.clip(1.0 - (time - hold_seconds) / release, 0.0, 1.0) ** 2
    return tone * decay * envelope * event["amp"]


def synthesize_pad(voice, event, hold_seconds, sample_count):
    """Warm detuned ambient pad with slow attack and low-pass harmonic roll-off."""
    attack = max(0.01, min(voice.get("attack", 0.6), hold_seconds * 0.7))
    release = max(0.05, voice.get("release", 1.2))
    count = min(sample_count, math.ceil((hold_seconds + release) * SAMPLE_RATE))
    time = np.arange(count) / SAMPLE_RATE
    frequency = 440.0 * 2.0 ** ((event["note"] - 69) / 12.0)
    cutoff = voice.get("filter", 950.0)

    tone = np.zeros(count)
    # Three slightly detuned oscillators for lush stereo width
    for detune, level in ((0.996, 0.34), (1.0, 0.42), (1.004, 0.34)):
        f0 = frequency * detune
        for harmonic in range(1, 7):
            h_hz = harmonic * f0
            if h_hz >= SAMPLE_RATE / 2:
                break
            attenuation = 1.0 / math.sqrt(1.0 + (h_hz / cutoff) ** 4)
            tone += (level / harmonic) * attenuation * np.sin(2.0 * np.pi * h_hz * time)

    env_attack = 0.5 - 0.5 * np.cos(np.minimum(time / attack, 1.0) * np.pi)
    env_release = np.clip(1.0 - (time - hold_seconds) / release, 0.0, 1.0) ** 1.8
    return tone * env_attack * env_release * event["amp"]


def synthesize_lead(voice, event, hold_seconds, sample_count):
    """Expressive synth lead with subtle vibrato and warm harmonic profile."""
    attack = max(0.005, min(voice.get("attack", 0.06), hold_seconds * 0.4))
    release = max(0.05, voice.get("release", 0.45))
    count = min(sample_count, math.ceil((hold_seconds + release) * SAMPLE_RATE))
    time = np.arange(count) / SAMPLE_RATE
    frequency = 440.0 * 2.0 ** ((event["note"] - 69) / 12.0)
    cutoff = voice.get("filter", 1900.0)
    phase = 2.0 * np.pi * frequency * time + (0.045 * np.sin(2.0 * np.pi * 4.8 * time)) * np.minimum(1.0, time / 0.25)

    tone = np.zeros(count)
    for harmonic, weight in enumerate((1.0, 0.32, 0.22, 0.12, 0.06), start=1):
        h_hz = harmonic * frequency
        if h_hz >= SAMPLE_RATE / 2:
            break
        attenuation = 1.0 / math.sqrt(1.0 + (h_hz / cutoff) ** 4)
        tone += weight * attenuation * np.sin(harmonic * phase)

    envelope = np.minimum(time / attack, 1.0) * np.clip(1.0 - (time - hold_seconds) / release, 0.0, 1.0) ** 2
    return tone * envelope * event["amp"]


def synthesize_arp(voice, event, hold_seconds, sample_count):
    """Plucked crystalline arpeggio voice."""
    attack = max(0.002, min(voice.get("attack", 0.006), hold_seconds * 0.3))
    release = max(0.04, voice.get("release", 0.28))
    count = min(sample_count, math.ceil((hold_seconds + release) * SAMPLE_RATE))
    time = np.arange(count) / SAMPLE_RATE
    frequency = 440.0 * 2.0 ** ((event["note"] - 69) / 12.0)
    cutoff = voice.get("filter", 2600.0)

    tone = np.zeros(count)
    for harmonic, weight in ((1, 1.0), (2, 0.25), (3, 0.16), (5, 0.07)):
        h_hz = harmonic * frequency
        if h_hz >= SAMPLE_RATE / 2:
            break
        attenuation = 1.0 / math.sqrt(1.0 + (h_hz / cutoff) ** 4)
        tone += weight * attenuation * np.sin(2.0 * np.pi * h_hz * time)

    pluck = np.exp(-4.5 * time)
    envelope = np.minimum(time / attack, 1.0) * np.clip(1.0 - (time - hold_seconds) / release, 0.0, 1.0) ** 2
    return tone * (0.25 + 0.75 * pluck) * envelope * event["amp"]


def synthesize_bass(voice, event, hold_seconds, sample_count):
    """Deep sub + warm low harmonic electronic bass."""
    attack = max(0.005, min(voice.get("attack", 0.015), hold_seconds * 0.3))
    release = max(0.04, voice.get("release", 0.2))
    count = min(sample_count, math.ceil((hold_seconds + release) * SAMPLE_RATE))
    time = np.arange(count) / SAMPLE_RATE
    frequency = 440.0 * 2.0 ** ((event["note"] - 69) / 12.0)
    cutoff = voice.get("filter", 420.0)

    tone = np.zeros(count)
    for harmonic, weight in ((1, 1.0), (2, 0.35), (3, 0.12)):
        h_hz = harmonic * frequency
        attenuation = 1.0 / math.sqrt(1.0 + (h_hz / cutoff) ** 4)
        tone += weight * attenuation * np.sin(2.0 * np.pi * h_hz * time)

    envelope = np.minimum(time / attack, 1.0) * np.clip(1.0 - (time - hold_seconds) / release, 0.0, 1.0) ** 1.6
    return tone * envelope * event["amp"]


def synthesize_drum(event, sample_count, noise_rng):
    """GM drum synth: kick (36), light snare (38), closed hi-hat (42)."""
    midi_note = event["note"]
    amp = event["amp"]
    if midi_note in (35, 36):  # Kick: fast pitch-drop sine wave
        count = min(sample_count, round(0.32 * SAMPLE_RATE))
        time = np.arange(count) / SAMPLE_RATE
        freq = 48.0 + 115.0 * np.exp(-36.0 * time)
        phase = 2.0 * np.pi * np.cumsum(freq) / SAMPLE_RATE
        env = np.minimum(time / 0.002, 1.0) * np.exp(-11.0 * time)
        return np.sin(phase) * env * amp * 1.4
    if midi_note in (38, 40):  # Light snare: tone body + shaped noise
        count = min(sample_count, round(0.22 * SAMPLE_RATE))
        time = np.arange(count) / SAMPLE_RATE
        body = np.sin(2.0 * np.pi * 185.0 * time) * np.exp(-26.0 * time) * 0.45
        noise = noise_rng.standard_normal(count)
        filtered = lowpass_1pole(noise, 3400.0) - lowpass_1pole(noise, 500.0)
        snare = filtered * np.exp(-18.0 * time) * 0.75
        return (body + snare) * amp * 1.1
    # Closed hi-hat (42) or fallback percussion: high-passed crisp noise
    count = min(sample_count, round(0.085 * SAMPLE_RATE))
    time = np.arange(count) / SAMPLE_RATE
    noise = noise_rng.standard_normal(count)
    hihat = noise - lowpass_1pole(noise, 5500.0)
    env = np.minimum(time / 0.001, 1.0) * np.exp(-52.0 * time)
    return hihat * env * amp * 0.85


def synthesize(voice, event, hold_seconds, sample_count, noise_rng):
    synth = voice.get("synth")
    if voice.get("percussion") or synth == "drums":
        return synthesize_drum(event, sample_count, noise_rng)
    if synth == "pad":
        return synthesize_pad(voice, event, hold_seconds, sample_count)
    if synth == "lead":
        return synthesize_lead(voice, event, hold_seconds, sample_count)
    if synth == "arp":
        return synthesize_arp(voice, event, hold_seconds, sample_count)
    if synth == "bass":
        return synthesize_bass(voice, event, hold_seconds, sample_count)
    return synthesize_acoustic(voice, event, hold_seconds, sample_count)


def render(score, duration, noise_seed=None):
    frames = round(duration * SAMPLE_RATE)
    mix = np.zeros((frames, 2), dtype=np.float32)
    seconds_per_beat = 60.0 / score["tempoBpm"]
    seed = score.get("noiseSeed", 0) if noise_seed is None else noise_seed
    noise_rng = np.random.default_rng(seed)

    for voice in score["voices"]:
        voice_bus = np.zeros((frames, 2), dtype=np.float32)
        angle = (voice.get("pan", 0.0) + 1.0) * math.pi / 4.0
        panning = np.array([math.cos(angle), math.sin(angle)], dtype=np.float32)
        for event in voice["notes"]:
            start = round(event["time"] * seconds_per_beat * SAMPLE_RATE)
            if start >= frames:
                continue
            signal = synthesize(voice, event, event["duration"] * seconds_per_beat, frames - start, noise_rng)
            voice_bus[start:start + len(signal)] += signal[:, None] * panning

        # Optional per-voice stereo ping-pong delay (e.g., for ambient lead melody)
        delay_beats = voice.get("delayBeats", 0.0)
        delay_mix = voice.get("delayMix", 0.0)
        if delay_beats > 0 and delay_mix > 0:
            delay_frames = round(delay_beats * seconds_per_beat * SAMPLE_RATE)
            if 0 < delay_frames < frames:
                delayed = voice_bus.copy()
                for tap, gain in ((1, delay_mix), (2, delay_mix * 0.45)):
                    shift = delay_frames * tap
                    if shift < frames:
                        src = delayed[:-shift, ::-1] if tap % 2 == 1 else delayed[:-shift]
                        voice_bus[shift:] += src * gain

        mix += voice_bus

    # Shared stereo room reverb
    dry = mix.copy()
    for delay_seconds, gain in ((0.037, 0.12), (0.071, 0.09), (0.113, 0.07), (0.173, 0.05), (0.239, 0.025)):
        delay = round(delay_seconds * SAMPLE_RATE)
        if delay < frames:
            mix[delay:] += gain * dry[:-delay, ::-1]

    fade = min(frames, round(0.25 * SAMPLE_RATE))
    mix[-fade:] *= np.linspace(1.0, 0.0, fade)[:, None]
    peak = float(np.max(np.abs(mix)))
    if not math.isfinite(peak) or peak <= 0:
        raise ValueError("The renderer produced silent or non-finite samples")
    gain = min(1.6, 0.9 / peak)
    return np.rint(mix * gain * 32_767).astype("<i2")


def main(default_project=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, default=Path(default_project) if default_project else Path("canon"),
                        help="Project directory containing score.json")
    parser.add_argument("--output", type=Path, help="Output WAV path (default: <project>/<name>_python.wav)")
    parser.add_argument("--duration", type=float, help="Override the render duration in seconds")
    parser.add_argument("--noise-seed", type=int, help="Override deterministic noise RNG seed")
    args = parser.parse_args()

    project_dir = args.project.resolve()
    score = json.loads((project_dir / "score.json").read_text(encoding="utf-8"))
    duration = args.duration if args.duration is not None else score["renderDurationSeconds"]
    if not math.isfinite(duration) or duration <= 0 or round(duration * SAMPLE_RATE) < 1:
        parser.error("--duration must be a positive duration of at least one sample")

    output = args.output or (project_dir / f"{project_dir.name}_python.wav")
    pcm = render(score, duration, noise_seed=args.noise_seed)
    output.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(output), "wb") as wav:
        wav.setparams((2, 2, SAMPLE_RATE, 0, "NONE", "not compressed"))
        wav.writeframes(pcm.tobytes())
    print(f"Wrote {output}")


if __name__ == "__main__":
    main()
