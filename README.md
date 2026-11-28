# AudioSynth01

A small Python audio synthesizer that renders WAV files using additive and FM synthesis. It depends only on `numpy` and the standard library.

## Files

- `synth.py`: the synthesis library (note conversion, ADSR envelopes, additive and FM voices, sequencing, WAV writing).
- `generate.py`: command-line script that renders demo files into `output/`.
- `requirements.txt`: Python dependencies (`numpy`).

## Setup

Requires Python 3 (the included virtual environment uses 3.12).

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Usage

Render all demos into `./output`:

```bash
python generate.py
```

This produces:

- `additive_<preset>_melody.wav` for each additive preset
- `fm_<preset>_melody.wav` for each FM preset
- `fm_index_sweep.wav`, an FM modulation index sweep from 0 to 10
- `additive_harmonic_buildup.wav`, harmonics fading in one by one over a 220 Hz fundamental

Render and play each file afterward (macOS only, uses `afplay`):

```bash
python generate.py --play
```

Render a single note:

```bash
python generate.py --method fm --preset bell --note A4 --duration 3
```

The result is written to `output/<method>_<preset>_<note>.wav`, for example `output/fm_bell_A4.wav`.

### Options

| Option | Description | Default |
|---|---|---|
| `--method {additive,fm}` | Render a single note instead of the full demo set | none |
| `--preset NAME` | Preset to use with `--method` | `bell` |
| `--note NAME` | Note name such as `A4`, `C#5`, `Bb3` | `A4` |
| `--duration SECONDS` | Note length in seconds | `2.0` |
| `--play` | Play the rendered files with `afplay` | off |

`--preset`, `--note` and `--duration` only apply when `--method` is given.

### Presets

- Additive: `sine`, `saw`, `square`, `organ`, `bell`
- FM: `epiano`, `bell`, `brass`, `bass`, `metallic`

## Using the library

```python
import synth

voice = synth.FM_PRESETS["epiano"]
signal = voice.render(synth.note_to_freq("C4"), duration=2.0)
synth.write_wav("note.wav", synth.normalize(signal))
```

To play a sequence, pass a list of `(note, beats)` tuples to `synth.sequence`. Use `None` for a rest and a list of note names for a chord:

```python
melody = [("C4", 1), ("E4", 1), ("G4", 1), (None, 1), (["C4", "E4", "G4"], 3)]
signal = synth.sequence(synth.ADDITIVE_PRESETS["organ"], melody, bpm=120)
synth.write_wav("melody.wav", synth.normalize(signal))
```

## Output format

Mono, 16-bit PCM WAV at 44.1 kHz. Files play in QuickTime, Music, or with `afplay` on macOS.
