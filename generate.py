"""Generate demo WAV files with additive and FM synthesis.

Usage:
    python generate.py                       # render all demos into ./output
    python generate.py --play                # render, then play each with afplay
    python generate.py --method fm --preset bell --note A4 --duration 3
"""

import argparse
import subprocess
from pathlib import Path

import numpy as np

import synth

OUT = Path(__file__).parent / "output"

MELODY = [("C4", 1), ("E4", 1), ("G4", 1), ("C5", 2), (None, 1),
          ("B4", 1), ("G4", 1), ("E4", 1), (["C4", "E4", "G4"], 3)]


def render_demos():
    files = []
    for name, voice in synth.ADDITIVE_PRESETS.items():
        sig = synth.normalize(synth.sequence(voice, MELODY, bpm=120))
        files.append(save(f"additive_{name}_melody.wav", sig))
    for name, voice in synth.FM_PRESETS.items():
        sig = synth.normalize(synth.sequence(voice, MELODY, bpm=120))
        files.append(save(f"fm_{name}_melody.wav", sig))

    # Sweep of FM modulation index: timbre brightens as index rises.
    t = synth.time_axis(4.0)
    index = np.linspace(0.0, 10.0, len(t))
    phase = synth.TWO_PI * 220.0 * t + index * np.sin(synth.TWO_PI * 220.0 * t)
    sweep = 0.8 * np.sin(phase) * synth.adsr(4.0, attack=0.05, decay=0, sustain=1, release=0.2)
    files.append(save("fm_index_sweep.wav", sweep))

    # Additive build-up: harmonics fade in one by one over a 220 Hz fundamental.
    t = synth.time_axis(6.0)
    out = np.zeros_like(t)
    for k in range(1, 13):
        onset = (k - 1) * 0.4
        gate = np.clip((t - onset) / 0.2, 0.0, 1.0)
        out += gate * np.sin(synth.TWO_PI * 220.0 * k * t) / k
    files.append(save("additive_harmonic_buildup.wav",
                      synth.normalize(out) * synth.adsr(6.0, attack=0.02, release=0.3)))
    return files


def save(filename, signal):
    OUT.mkdir(exist_ok=True)
    path = OUT / filename
    synth.write_wav(path, signal)
    print(f"wrote {path.relative_to(Path(__file__).parent)}")
    return path


def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--method", choices=["additive", "fm"], help="render a single note")
    p.add_argument("--preset", default="bell")
    p.add_argument("--note", default="A4")
    p.add_argument("--duration", type=float, default=2.0)
    p.add_argument("--play", action="store_true", help="play results with afplay (macOS)")
    args = p.parse_args()

    if args.method:
        presets = synth.ADDITIVE_PRESETS if args.method == "additive" else synth.FM_PRESETS
        if args.preset not in presets:
            p.error(f"preset must be one of: {', '.join(presets)}")
        sig = synth.normalize(presets[args.preset].render(
            synth.note_to_freq(args.note), args.duration))
        files = [save(f"{args.method}_{args.preset}_{args.note}.wav", sig)]
    else:
        files = render_demos()

    if args.play:
        for f in files:
            print(f"playing {f.name}")
            subprocess.run(["afplay", str(f)], check=True)


if __name__ == "__main__":
    main()
