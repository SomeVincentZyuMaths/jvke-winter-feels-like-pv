"""Measure a stereo mix on 192 contiguous frequency bands and recover its beat phase."""
import subprocess

import numpy as np


COUNT = 192
FPS = 60
LOW, HIGH = 20., 20000.
# A small offset gives the sub-bass enough width for meaningful FFT integration.
OFFSET = 65.
EDGES = np.geomspace(LOW + OFFSET, HIGH + OFFSET, COUNT + 1) - OFFSET
CENTERS = np.sqrt(EDGES[:-1] * EDGES[1:])


def frequency_position(hz):
    return np.log((hz + OFFSET) / (LOW + OFFSET)) / np.log((HIGH + OFFSET) / (LOW + OFFSET))


def stereo_pcm(path, rate):
    pcm = subprocess.check_output([
        "ffmpeg", "-nostdin", "-v", "error", "-i", str(path), "-map", "0:a:0",
        "-ac", "2", "-ar", str(rate), "-f", "f32le", "pipe:1",
    ])
    return np.frombuffer(pcm, "<f4").reshape(-1, 2)


def band_power(samples, rate, window_size, boundaries, frames):
    hop = rate // FPS
    # Centre every window on the same recording timestamp at all sample rates.
    half = window_size // 2
    padded = np.pad(samples, ((half, half + hop), (0, 0)))
    windows = np.lib.stride_tricks.sliding_window_view(padded, window_size, axis=0)[::hop]
    window = np.hanning(window_size).astype("f4")
    edges = boundaries * window_size / rate + .5
    bins = edges.astype(int)
    fractions = edges - bins
    power = np.empty((frames, len(boundaries) - 1), "f4")
    norm = 2. / (window_size * np.dot(window, window))
    for start in range(0, frames, 96):
        end = min(frames, start + 96)
        fft = np.fft.rfft(windows[start:end] * window, axis=-1)
        density = (fft.real**2 + fft.imag**2).mean(axis=1)
        integral = np.pad(np.cumsum(density, axis=1, dtype="f8"), ((0, 0), (1, 0)))
        at_edge = integral[:, bins] + fractions * density[:, bins]
        power[start:end] = np.diff(at_edge, axis=1) * norm
    return power


class Spectrum:
    def __init__(self, source, duration):
        frames = int(np.floor(duration * FPS)) + 1
        energy = np.empty((frames, COUNT), "f4")
        # FFmpeg low-passes before decimation. Long bass windows resolve pitch,
        # while the 23 ms treble window can follow cymbals and consonants.
        banks = {6000: [(0., 145., 4096)], 12000: [(145., 550., 3072)],
                 44100: [(550., 2800., 4096), (2800., np.inf, 1024)]}
        for rate, ranges in banks.items():
            pcm = stereo_pcm(source, rate)
            for low, high, size in ranges:
                indices = np.flatnonzero((CENTERS >= low) & (CENTERS < high))
                lo, hi = indices[0], indices[-1] + 1
                energy[:, lo:hi] = band_power(pcm, rate, size, EDGES[lo:hi + 1], frames)
        db = 10. * np.log10(np.maximum(energy, 1.e-14))
        reference = np.clip(np.percentile(db, 97, axis=0), -53., -14.)
        contrast = np.clip((db - reference + 35.) / 37., 0., 1.)**1.40
        # Preserve actual silence and the recording's treble roll-off.
        target = contrast * np.clip((db + 78.) / 18., 0., 1.)
        attack = 1. - np.exp(-1. / (FPS * .014))
        release = 1. - np.exp(-1. / (FPS * .090))
        level = np.zeros(COUNT, "f4")
        self.values = np.empty_like(energy)
        for i, row in enumerate(target):
            level += np.where(row > level, attack, release) * (row - level)
            self.values[i] = level

    def at(self, seconds):
        index = np.clip(seconds * FPS, 0., len(self.values) - 1.)
        i = int(index)
        fraction = np.float32(index - i)
        return self.values[i] + fraction * (self.values[min(i + 1, len(self.values) - 1)] - self.values[i])


class BeatClock:
    def __init__(self, data):
        self.period = float(data["beat"])
        hits = data["drum"]
        snare = hits[(hits[:, 1] == 1) & (hits[:, 2] >= .39), 0].astype("f8")
        # The first snare at the first sung "cold" is also the bass downbeat.
        origin = snare[0]
        elapsed = (snare - origin) / self.period
        later = elapsed > 32.
        # The denser choruses have backbeats and eighth notes. Taking their
        # circularly unwrapped median rejects occasional sixteenth-note fills.
        eighths = np.rint(elapsed[later] * 2.) * .5
        settled_offset = np.median(snare[later] - (origin + eighths * self.period))
        beats, times = [0.], [origin]
        for number in np.unique(np.rint(elapsed[(elapsed > .5) & (elapsed < 23.5)])):
            onsets = snare[np.abs(elapsed - number) < .22]
            if len(onsets):
                beats.append(number)
                times.append(float(np.median(onsets)))
        beats.append(24.)
        times.append(origin + 24. * self.period + settled_offset)
        self.beats, self.times = np.asarray(beats), np.asarray(times)

    def at(self, seconds):
        if seconds <= self.times[0]:
            return (seconds - self.times[0]) / self.period
        if seconds >= self.times[-1]:
            return self.beats[-1] + (seconds - self.times[-1]) / self.period
        return float(np.interp(seconds, self.times, self.beats))
