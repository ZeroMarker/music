"""Compose the 90 BPM ambient electronic prototype and write score.json.

Parameters (BPM, key/mode, random seed) control pitch construction, phrasing
variations, and duration while preserving the 22-bar (88-beat) four-section form.
"""

import argparse
import json
from pathlib import Path
import random

HERE = Path(__file__).resolve().parent

SCALES = {
    "minor": (0, 2, 3, 5, 7, 8, 10),
    "major": (0, 2, 4, 5, 7, 9, 11),
}

TONICS = {
    "C": 48,
    "C#": 49,
    "Db": 49,
    "D": 50,
    "D#": 51,
    "Eb": 51,
    "E": 52,
    "F": 53,
    "F#": 54,
    "Gb": 54,
    "G": 55,
    "G#": 56,
    "Ab": 56,
    "A": 57,
    "A#": 58,
    "Bb": 58,
    "B": 59,
}

# 4-bar chord cycle in 0-based scale degrees:
# In A minor: Am7 (0,2,4,6) -> Fmaj7 (5,0,2,4) -> Cmaj7 (2,4,6,1) -> G6 (6,1,3,4)
CYCLE_DEGREES = (
    (0, 2, 4, 6),
    (5, 7, 9, 11),
    (2, 4, 6, 8),
    (6, 8, 10, 11),
)

BARS = 22
BEATS_PER_BAR = 4
TOTAL_BEATS = BARS * BEATS_PER_BAR  # 88 beats
TAIL_SECONDS = 4.0 / 3.0  # ~1.333s -> 60.0s total at 90 BPM


def parse_key(key_name):
    parts = key_name.split("_")
    if len(parts) != 2 or parts[0] not in TONICS or parts[1] not in SCALES:
        valid_modes = ", ".join(SCALES)
        raise ValueError(f"Unsupported key '{key_name}'. Use e.g. A_minor, D_minor, C_major (modes: {valid_modes})")
    return TONICS[parts[0]], SCALES[parts[1]], parts[1]


def degree_to_midi(tonic, scale, degree, octave_offset=0):
    octaves, index = divmod(degree, 7)
    return tonic + scale[index] + 12 * (octaves + octave_offset)


def chord_pitches(tonic, scale, mode, bar_index):
    """Return chord MIDI notes for the given 0-based bar index."""
    if bar_index == 20:
        # Bar 21: V7 (E7 in A minor: E, G#, B, D)
        root = degree_to_midi(tonic, scale, 4, octave_offset=0)
        return [root, root + 4, root + 7, root + 10]
    if bar_index == 21:
        # Bar 22: tonic resolution (Am or A major)
        third = 3 if mode == "minor" else 4
        return [tonic, tonic + third, tonic + 7, tonic + 12]
    degrees = CYCLE_DEGREES[bar_index % 4]
    return [degree_to_midi(tonic, scale, d, octave_offset=0) for d in degrees]


def compose(bpm=90.0, key_name="A_minor", seed=42, noise_seed=101):
    tonic, scale, mode = parse_key(key_name)
    rng = random.Random(seed)
    seconds_per_beat = 60.0 / bpm
    render_duration = round(TOTAL_BEATS * seconds_per_beat + TAIL_SECONDS, 2)

    sections = [
        {"name": "intro", "startBar": 1, "endBar": 4, "startBeat": 0, "endBeat": 16, "startSeconds": 0.0},
        {"name": "development", "startBar": 5, "endBar": 12, "startBeat": 16, "endBeat": 48,
         "startSeconds": round(16 * seconds_per_beat, 2)},
        {"name": "climax", "startBar": 13, "endBar": 18, "startBeat": 48, "endBeat": 72,
         "startSeconds": round(48 * seconds_per_beat, 2)},
        {"name": "outro", "startBar": 19, "endBar": 22, "startBeat": 72, "endBeat": 88,
         "startSeconds": round(72 * seconds_per_beat, 2)},
    ]

    pad_notes = []
    bass_notes = []
    lead_notes = []
    arp_notes = []
    drum_notes = []

    def jitter(base, span=0.06):
        return round(base * (1.0 + rng.uniform(-span, span)), 4)

    # Short 4-note seed-dependent motif expressed in chord-tone indices / passing offsets
    motif_choices = (
        [(0.0, 2, 1.5), (1.5, 3, 1.0), (2.5, 1, 1.0)],
        [(0.0, 3, 1.0), (1.0, 2, 1.5), (2.5, 0, 1.0)],
        [(0.0, 1, 1.5), (1.5, 2, 1.0), (2.5, 3, 1.0)],
    )
    motif = rng.choice(motif_choices)

    for bar in range(BARS):
        bar_beat = bar * BEATS_PER_BAR
        chord = chord_pitches(tonic, scale, mode, bar)
        is_intro = bar < 4
        is_dev = 4 <= bar < 12
        is_climax = 12 <= bar < 18
        is_outro = bar >= 18

        # Dynamic arc across the four sections
        energy = 0.72 if is_intro else 0.92 if is_dev else 1.08 if is_climax else 0.68

        # 1. Pad chords: simultaneous chord notes on bar downbeat (supports polyphony!)
        pad_dur = 3.85 if bar < 21 else 3.6
        for idx, pitch in enumerate(chord):
            voicing = pitch if idx < 2 else pitch
            pad_notes.append({
                "time": float(bar_beat),
                "note": voicing,
                "duration": pad_dur,
                "amp": jitter(0.052 * energy * (1.0 if idx == 0 else 0.88), 0.04),
            })

        # 2. Bass: enters in development (bar 5), fades out in outro (bar 21-22 drop out)
        if 4 <= bar < 20:
            root = chord[0] - 12
            if root < 33:
                root += 12
            bass_amp = 0.115 * energy * (0.75 if is_outro else 1.0)
            bass_notes.append({"time": float(bar_beat), "note": root, "duration": 2.75, "amp": jitter(bass_amp)})
            # Passing tone leading to next bar's root
            next_chord = chord_pitches(tonic, scale, mode, min(bar + 1, BARS - 1))
            next_root = next_chord[0] - 12
            if next_root < 33:
                next_root += 12
            passing = root + (2 if next_root > root else -2)
            bass_notes.append({
                "time": float(bar_beat + 3.0),
                "note": passing,
                "duration": 0.85,
                "amp": jitter(bass_amp * 0.78),
            })

        # 3. Lead melody: motif in intro (bars 3-4), call-and-response in dev/climax, resolution in outro
        if bar in (2, 3):
            for offset, tone_idx, dur in motif:
                pitch = chord[tone_idx % len(chord)] + 12
                lead_notes.append({
                    "time": round(bar_beat + offset, 3),
                    "note": pitch,
                    "duration": dur,
                    "amp": jitter(0.072),
                })
        elif is_dev or is_climax:
            if bar % 2 == 0:
                # Statement bar: chord tones on strong beats
                for offset, tone_idx, dur in motif:
                    pitch = chord[tone_idx % len(chord)] + 12
                    if is_climax and offset == 2.5 and rng.random() < 0.5:
                        pitch += 12 if pitch <= 72 else 0
                    lead_notes.append({
                        "time": round(bar_beat + offset, 3),
                        "note": pitch,
                        "duration": dur,
                        "amp": jitter(0.088 * energy),
                    })
            else:
                # Answer bar: sparse breathing response with a passing scale step
                lead_notes.append({
                    "time": float(bar_beat),
                    "note": chord[2] + 12,
                    "duration": 1.25,
                    "amp": jitter(0.082 * energy),
                })
                step = rng.choice((-1, 1))
                passing_pitch = chord[1] + 12 + step
                lead_notes.append({
                    "time": float(bar_beat + 1.5),
                    "note": passing_pitch,
                    "duration": 0.75,
                    "amp": jitter(0.068 * energy),
                })
                lead_notes.append({
                    "time": float(bar_beat + 2.5),
                    "note": chord[0] + 12,
                    "duration": 1.35,
                    "amp": jitter(0.076 * energy),
                })
        elif bar == 20:
            # Leading tone tension over V7
            lead_notes.append({"time": float(bar_beat), "note": chord[1] + 12, "duration": 2.5, "amp": jitter(0.068)})
            lead_notes.append({"time": float(bar_beat + 2.5), "note": chord[3] + 12, "duration": 1.3, "amp": jitter(0.062)})
        elif bar == 21:
            # Final tonic resolution
            lead_notes.append({"time": float(bar_beat), "note": tonic + 12, "duration": 3.5, "amp": jitter(0.064)})

        # 4. Arpeggio: joins in climax (bars 13-18) and softens in early outro (bars 19-20)
        if 12 <= bar < 20:
            arp_order = (0, 1, 2, 3, 2, 1, 3, 2)
            step_beats = 0.5
            arp_amp = 0.056 * energy * (0.65 if is_outro else 1.0)
            for i, deg_idx in enumerate(arp_order):
                if is_outro and i >= 4:
                    break
                arp_notes.append({
                    "time": round(bar_beat + i * step_beats, 3),
                    "note": chord[deg_idx % len(chord)] + 12,
                    "duration": 0.36,
                    "amp": jitter(arp_amp * (1.0 if i % 2 == 0 else 0.82)),
                })

        # 5. Light drums: kick (36), light snare (38), closed hi-hat (42)
        # Enters bar 5 (dev), denser in climax (bars 13-18), strips out in bar 19-22
        if 4 <= bar < 18:
            drum_energy = 0.85 if is_dev else 1.05
            # Kick on beat 1 and syncopated 2.5 (plus beat 3 in climax)
            drum_notes.append({"time": float(bar_beat), "note": 36, "duration": 0.25, "amp": jitter(0.11 * drum_energy)})
            drum_notes.append({"time": float(bar_beat + 2.5), "note": 36, "duration": 0.25, "amp": jitter(0.095 * drum_energy)})
            if is_climax:
                drum_notes.append({"time": float(bar_beat + 3.5), "note": 36, "duration": 0.25, "amp": jitter(0.07 * drum_energy)})
            # Light snare on beats 2 and 4
            drum_notes.append({"time": float(bar_beat + 1.0), "note": 38, "duration": 0.2, "amp": jitter(0.068 * drum_energy)})
            drum_notes.append({"time": float(bar_beat + 3.0), "note": 38, "duration": 0.2, "amp": jitter(0.072 * drum_energy)})
            # Closed hi-hat on 8th notes
            hat_steps = 8 if is_climax else 4
            hat_stride = BEATS_PER_BAR / hat_steps
            for h in range(hat_steps):
                drum_notes.append({
                    "time": round(bar_beat + h * hat_stride, 3),
                    "note": 42,
                    "duration": 0.1,
                    "amp": jitter(0.042 * drum_energy * (1.0 if h % 2 == 0 else 0.7)),
                })
        elif bar == 18:
            # Outro bar 19: only quiet kick pulse before full strip-out
            drum_notes.append({"time": float(bar_beat), "note": 36, "duration": 0.25, "amp": jitter(0.065)})

    return {
        "tempoBpm": bpm,
        "renderDurationSeconds": render_duration,
        "beats": TOTAL_BEATS,
        "key": key_name,
        "seed": seed,
        "noiseSeed": noise_seed,
        "sections": sections,
        "voices": [
            {
                "name": "pad",
                "synth": "pad",
                "gm": 89,  # Warm Pad
                "filter": 950,
                "attack": 0.55,
                "release": 1.15,
                "pan": -0.15,
                "notes": pad_notes,
            },
            {
                "name": "bass",
                "synth": "bass",
                "gm": 38,  # Synth Bass 1
                "filter": 420,
                "attack": 0.015,
                "release": 0.2,
                "pan": -0.05,
                "notes": bass_notes,
            },
            {
                "name": "lead",
                "synth": "lead",
                "gm": 81,  # Saw Lead
                "filter": 1950,
                "attack": 0.055,
                "release": 0.45,
                "pan": 0.22,
                "delayBeats": 0.75,
                "delayMix": 0.26,
                "notes": lead_notes,
            },
            {
                "name": "arp",
                "synth": "arp",
                "gm": 98,  # Crystal
                "filter": 2600,
                "attack": 0.006,
                "release": 0.28,
                "pan": -0.25,
                "notes": arp_notes,
            },
            {
                "name": "drums",
                "synth": "drums",
                "percussion": True,
                "gm": 0,
                "filter": 8000,
                "attack": 0.002,
                "release": 0.1,
                "pan": 0.05,
                "notes": drum_notes,
            },
        ],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bpm", type=float, default=90.0, help="Tempo in BPM (default: 90)")
    parser.add_argument("--key", default="A_minor", help="Key and mode, e.g. A_minor, D_minor, C_major")
    parser.add_argument("--seed", type=int, default=42, help="Composition RNG seed (default: 42)")
    parser.add_argument("--noise-seed", type=int, default=101, help="DSP noise RNG seed (default: 101)")
    parser.add_argument("--output", type=Path, default=HERE / "score.json", help="Output score.json path")
    args = parser.parse_args()

    score = compose(bpm=args.bpm, key_name=args.key, seed=args.seed, noise_seed=args.noise_seed)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(score, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {args.output} ({args.key}, {args.bpm} BPM, {score['renderDurationSeconds']}s, seed={args.seed})")


if __name__ == "__main__":
    main()
