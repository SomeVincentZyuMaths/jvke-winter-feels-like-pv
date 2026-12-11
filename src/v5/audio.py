import subprocess

import numpy as np


class Audio:
    def __init__(self, path):
        rate, hop, window = 16000, 256, 1024
        samples = np.frombuffer(
            subprocess.check_output(
                [
                    "ffmpeg",
                    "-nostdin",
                    "-v",
                    "error",
                    "-i",
                    str(path),
                    "-map",
                    "0:a:0",
                    "-ac",
                    "1",
                    "-ar",
                    str(rate),
                    "-f",
                    "f32le",
                    "pipe:1",
                ]
            ),
            dtype="<f4",
        )
        self.duration = len(samples) / rate
        self.hop = hop / rate
        frames = np.lib.stride_tricks.sliding_window_view(
            np.pad(samples, (window // 2, window // 2)), window
        )[::hop]
        taper = np.hanning(window).astype("f4")
        measures = []
        for j in range(0, len(frames), 512):
            spec = np.abs(np.fft.rfft(frames[j : j + 512] * taper, axis=1))
            measures.append(
                np.stack(
                    [
                        np.linalg.norm(spec[:, 2:12], axis=1),
                        np.linalg.norm(spec[:, 14:145], axis=1),
                    ],
                    axis=1,
                )
            )
        signal = np.log1p(np.concatenate(measures))
        delta = np.maximum(0, np.diff(signal, axis=0, prepend=signal[:1]))
        attacks = delta[:, 0] * 0.74 + delta[:, 1] * 0.26
        attacks = np.clip(attacks / max(0.01, np.percentile(attacks, 94)), 0.0, 1.0)
        self.pulses = np.empty(len(attacks), dtype="f4")
        hold = 0.0
        for i, a in enumerate(attacks):
            hold = max(float(a), hold * 0.84)
            self.pulses[i] = hold

    def value(self, t):
        at = max(0.0, min(len(self.pulses) - 1.0, t / self.hop))
        i = int(at)
        return float(
            self.pulses[i]
            + (self.pulses[min(i + 1, len(self.pulses) - 1)] - self.pulses[i])
            * (at - i)
        )
