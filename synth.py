"""Digital audio waveform generator with additive and FM synthesis.

Signals are float64 numpy arrays in [-1, 1] at SAMPLE_RATE. WAV output uses the
standard library, so the files play on macOS with `afplay`, QuickTime, or Music.
"""

import wave
from dataclasses import dataclass, field

import numpy as np

SAMPLE_RATE = 44100
TWO_PI = 2.0 * np.pi

NOTE_OFFSETS = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


def note_to_freq(name: str) -> float:
    """Convert a note name like 'A4', 'C#5' or 'Bb3' to Hz (A4 = 440 Hz)."""
    letter, rest = name[0].upper(), name[1:]
    semitone = NOTE_OFFSETS[letter]
    if rest and rest[0] in "#b":
        semitone += 1 if rest[0] == "#" else -1
        rest = rest[1:]
    midi = 12 * (int(rest) + 1) + semitone
    return 440.0 * 2.0 ** ((midi - 69) / 12.0)


def time_axis(duration: float, sr: int = SAMPLE_RATE) -> np.ndarray:
    return np.arange(int(round(duration * sr))) / sr


# --------------------------------------------------------------------------
# Envelopes
# --------------------------------------------------------------------------

def adsr(duration, attack=0.01, decay=0.1, sustain=0.7, release=0.1,
         sr=SAMPLE_RATE) -> np.ndarray:
    """Linear ADSR envelope; the release ends exactly at `duration`."""
    n = int(round(duration * sr))
    t = np.arange(n) / sr
    rel_start = max(duration - release, 0.0)
    times = [0.0, attack, attack + decay, rel_start, duration]
    levels = [0.0, 1.0, sustain, sustain, 0.0]
    # np.interp needs non-decreasing times; clamp when the note is very short
    times = np.maximum.accumulate(np.minimum(times, duration))
    return np.interp(t, times, levels)


# --------------------------------------------------------------------------
# Additive synthesis
# --------------------------------------------------------------------------

@dataclass
class Partial:
    ratio: float          # frequency as a multiple of the fundamental
    amp: float            # relative amplitude
    decay: float = 0.0    # extra decay rate (1/s); higher partials fade faster


@dataclass
class AdditiveVoice:
    partials: list = field(default_factory=lambda: [Partial(1.0, 1.0)])
    envelope: dict = field(default_factory=dict)  # kwargs for adsr()

    def render(self, freq, duration, amp=0.8, sr=SAMPLE_RATE) -> np.ndarray:
        t = time_axis(duration, sr)
        out = np.zeros_like(t)
        for p in self.partials:
            f = freq * p.ratio
            if f >= sr / 2:           # skip partials above Nyquist (aliasing)
                continue
            out += p.amp * np.sin(TWO_PI * f * t) * np.exp(-p.decay * t)
        peak = np.max(np.abs(out))
        if peak > 0:
            out /= peak
        return amp * out * adsr(duration, sr=sr, **self.envelope)


def harmonic_series(n, rolloff, odd_only=False) -> list:
    """Partials k=1..n with amplitude 1/k**rolloff (rolloff=1 -> sawtooth)."""
    ks = range(1, n + 1, 2) if odd_only else range(1, n + 1)
    return [Partial(float(k), 1.0 / k ** rolloff) for k in ks]


ADDITIVE_PRESETS = {
    "sine": AdditiveVoice([Partial(1, 1)], {"attack": 0.02, "release": 0.1}),
    "saw": AdditiveVoice(harmonic_series(30, 1.0), {"attack": 0.01, "release": 0.1}),
    "square": AdditiveVoice(harmonic_series(30, 1.0, odd_only=True),
                            {"attack": 0.01, "release": 0.1}),
    "organ": AdditiveVoice(
        [Partial(r, a) for r, a in
         [(0.5, 0.6), (1, 1.0), (2, 0.8), (3, 0.5), (4, 0.4), (6, 0.2), (8, 0.15)]],
        {"attack": 0.02, "decay": 0.05, "sustain": 0.9, "release": 0.08}),
    "bell": AdditiveVoice(  # inharmonic partials with faster-decaying highs
        [Partial(r, a, d) for r, a, d in
         [(0.56, 1.0, 1.2), (0.92, 0.6, 1.5), (1.19, 0.9, 2.0), (1.71, 0.5, 3.0),
          (2.0, 0.8, 2.5), (2.74, 0.4, 4.0), (3.0, 0.3, 5.0), (4.07, 0.2, 7.0)]],
        {"attack": 0.002, "decay": 0.0, "sustain": 1.0, "release": 0.3}),
}


# --------------------------------------------------------------------------
# FM synthesis
# --------------------------------------------------------------------------

@dataclass
class FMVoice:
    """Two-operator FM: y = sin(2*pi*fc*t + I(t) * sin(2*pi*fm*t)).

    fm = freq * mod_ratio. The modulation index I(t) decays from `index` to
    `index * index_end` with time constant `index_decay` (seconds), which gives
    the characteristic bright attack that mellows over time.
    """
    mod_ratio: float = 1.0
    index: float = 3.0
    index_end: float = 0.2
    index_decay: float = 0.4
    envelope: dict = field(default_factory=dict)

    def render(self, freq, duration, amp=0.8, sr=SAMPLE_RATE) -> np.ndarray:
        t = time_axis(duration, sr)
        index_env = self.index * (self.index_end +
                                  (1 - self.index_end) * np.exp(-t / self.index_decay))
        mod = index_env * np.sin(TWO_PI * freq * self.mod_ratio * t)
        out = np.sin(TWO_PI * freq * t + mod)
        return amp * out * adsr(duration, sr=sr, **self.envelope)


FM_PRESETS = {
    "epiano": FMVoice(mod_ratio=1.0, index=2.5, index_end=0.1, index_decay=0.5,
                      envelope={"attack": 0.003, "decay": 0.6, "sustain": 0.4, "release": 0.2}),
    "bell": FMVoice(mod_ratio=3.5, index=6.0, index_end=0.3, index_decay=0.8,
                    envelope={"attack": 0.001, "decay": 1.5, "sustain": 0.0, "release": 0.4}),
    "brass": FMVoice(mod_ratio=1.0, index=5.0, index_end=1.0, index_decay=0.15,
                     envelope={"attack": 0.06, "decay": 0.1, "sustain": 0.8, "release": 0.12}),
    "bass": FMVoice(mod_ratio=2.0, index=4.0, index_end=0.2, index_decay=0.2,
                    envelope={"attack": 0.003, "decay": 0.2, "sustain": 0.6, "release": 0.1}),
    "metallic": FMVoice(mod_ratio=1.414, index=8.0, index_end=2.0, index_decay=1.0,
                        envelope={"attack": 0.005, "decay": 0.5, "sustain": 0.3, "release": 0.3}),
}


# --------------------------------------------------------------------------
# Sequencing and output
# --------------------------------------------------------------------------

def sequence(voice, notes, bpm=110, amp=0.8, tail=0.5, sr=SAMPLE_RATE) -> np.ndarray:
    beat = 60.0 / bpm
    total = sum(b for _, b in notes) * beat + tail
    out = np.zeros(int(round(total * sr)))
    pos = 0.0
    for name, beats in notes:
        dur = beats * beat
        if name is not None:
            names = [name] if isinstance(name, str) else name
            for nm in names:
                # let each note ring slightly past its slot for natural overlap
                seg = voice.render(note_to_freq(nm), dur + tail * 0.5,
                                   amp=amp / len(names), sr=sr)
                start = int(round(pos * sr))
                end = min(start + len(seg), len(out))
                out[start:end] += seg[:end - start]
        pos += dur
    return out


def normalize(signal: np.ndarray, peak=0.9) -> np.ndarray:
    m = np.max(np.abs(signal))
    return signal * (peak / m) if m > 0 else signal


def write_wav(path, signal, sr=SAMPLE_RATE) -> None:
    """Write a mono 16-bit PCM WAV file."""
    pcm = (np.clip(signal, -1.0, 1.0) * 32767).astype("<i2")
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(pcm.tobytes())
