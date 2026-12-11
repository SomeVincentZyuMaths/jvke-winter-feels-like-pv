"""Centred stereo analysis for the snowfield spectrum and falling snow."""

import subprocess

import numpy as np


class Audio:
    RATE = 36000
    FPS = 60
    BANDS = 112

    def __init__(self, path):
        pcm = subprocess.check_output([
            "ffmpeg", "-nostdin", "-v", "error", "-i", str(path), "-map", "0:a:0",
            "-ac", "2", "-ar", str(self.RATE), "-f", "f32le", "pipe:1",
        ])
        samples = np.frombuffer(pcm, dtype="<f4").reshape(-1, 2)
        self.duration = len(samples) / self.RATE
        hop = self.RATE // self.FPS
        edges = np.geomspace(38.0, 15500.0, self.BANDS + 1)
        centres = np.sqrt(edges[1:] * edges[:-1])
        count = len(samples) // hop + 1
        energy = np.empty((count, self.BANDS), dtype="f4")
        # A longer window separates bass notes. Short treble windows follow the
        # attack of consonants, percussion and the picked strings.
        for low, high, size in [(0, 115, 16384), (115, 420, 8192),
                                (420, 1650, 4096), (1650, np.inf, 1024)]:
            bands = np.flatnonzero((centres >= low) & (centres < high))
            edge = edges[bands[0] : bands[-1] + 2] * size / self.RATE + 0.5
            bins = edge.astype(int)
            fractions = edge - bins
            padded = np.pad(samples, ((size // 2, size // 2), (0, 0)))
            frames = np.lib.stride_tricks.sliding_window_view(padded, size, axis=0)[::hop]
            window = np.hanning(size).astype("f4")
            for start in range(0, count, 64):
                block = frames[start:start + 64]
                fft = np.fft.rfft(block * window, axis=-1)
                # Average channel power so instruments panned out of phase still register.
                power = (fft.real**2 + fft.imag**2).mean(axis=1)
                cumulative = np.pad(np.cumsum(power, axis=1, dtype="f8"), ((0, 0), (1, 0)))
                at_edges = cumulative[:, bins] + fractions * power[:, bins]
                energy[start:start + len(block), bands[0]:bands[-1]+1] = (
                    np.diff(at_edges, axis=1) / (0.375 * size**2)
                )

        db = 10.0 * np.log10(np.maximum(energy, 1e-13))
        # One calibration for the entire song preserves its intro, drops and rests.
        ceiling = np.clip(np.percentile(db, 96, axis=0), -38.0, -12.0)
        target = np.clip((db - ceiling + 34.0) / 36.0, 0.0, 1.0)**1.48
        shoulders = np.pad(target, ((0, 0), (1, 1)), mode="edge")
        target = 0.82*target + 0.09*(shoulders[:, :-2] + shoulders[:, 2:])
        self.bars = np.empty_like(energy)
        level = np.zeros(self.BANDS, dtype="f4")
        for i, frame in enumerate(target):
            level += np.where(frame > level, 0.76, 0.22) * (frame - level)
            self.bars[i] = level
        rise = np.maximum(0, np.diff(self.bars, axis=0, prepend=self.bars[:1]))
        bass_end = np.searchsorted(centres, 315.0)
        attacks = 0.72 * rise[:, :bass_end].mean(axis=1) + 0.28 * rise[:, bass_end:].mean(axis=1)
        attacks = np.clip(attacks / max(0.01, np.percentile(attacks, 94)), 0.0, 1.0)
        self.pulses = np.empty(count, dtype="f4")
        pulse = 0.0
        for i, attack in enumerate(attacks):
            pulse = max(attack, pulse * 0.84)
            self.pulses[i] = pulse

    def sample(self, t):
        position = min(len(self.bars) - 1, max(0.0, t * self.FPS))
        i = int(position)
        j = min(i + 1, len(self.bars) - 1)
        mix = position - i
        bars = self.bars[i] + mix * (self.bars[j] - self.bars[i])
        pulse = self.pulses[i] + mix * (self.pulses[j] - self.pulses[i])
        return bars, float(pulse)
