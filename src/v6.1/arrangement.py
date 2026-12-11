"""Compute the visible score rows from the same notes and stems used to draw them."""
from dataclasses import dataclass

import numpy as np


# The V6 score's y coordinates at the master resolution, from voice to cymbals.
EDGES = np.array([477., 554., 676., 768., 831., 898., 931., 962., 994.])
HEIGHTS = np.diff(EDGES)
GROWTH = np.array([.82, 1., 1., .82, .92, .19, .19, .19])


def smooth01(x):
    x = np.clip(x, 0., 1.)
    return x * x * (3. - 2. * x)


def include(mask, fps, start, stop):
    a = max(0, int(np.floor(start * fps)))
    b = min(len(mask), max(a + 1, int(np.ceil(stop * fps))))
    mask[a:b] = True


def phrases(mask, fps):
    edges = np.flatnonzero(np.diff(np.r_[False, mask, False]))
    joined = []
    for a, b in edges.reshape(-1, 2) / fps:
        # More than two bars of rest can make room for the other parts.
        if joined and a - joined[-1][1] < 5.2:
            joined[-1][1] = b
        else:
            joined.append([a, b])
    return joined


@dataclass
class Layout:
    tops: np.ndarray
    heights: np.ndarray
    visibility: np.ndarray

    def y(self, row, original):
        return self.tops[row] + (original - EDGES[row]) * self.heights[row] / HEIGHTS[row]

    @property
    def header_offset(self):
        return self.tops[0] - EDGES[0]


class Arrangement:
    def __init__(self, data, cues):
        motion = data["motion"]
        fps = float(data["fps"])
        seconds = np.arange(len(motion)) / fps
        active = np.zeros((8, len(seconds)), bool)
        active[0] = motion[:, 1] > .15
        for cue in cues:
            for start, stop in cue.spans:
                include(active[0], fps, start, stop)
        active[3] = motion[:, 3] > .15

        has_score = np.zeros(len(seconds), bool)
        for start, stop in data["windows"]:
            has_score |= (seconds >= start) & (seconds < stop)
        for start, stop, pitch, _ in data["piano"]:
            include(active[1 if pitch >= 60 else 2], fps, start, stop)

        resonance = data["resonance"].astype("f4") / 255.
        pitch = np.arange(resonance.shape[1]) + int(data["pitch_min"])
        for row, low, high, confidence in [(1, 60, 91, 1), (2, 35, 59, 3)]:
            register = resonance[:, (pitch >= low) & (pitch <= high)]
            audible = (register.max(axis=1) > .12) | (data["partials"][:, confidence] > .115)
            active[row] |= ~has_score & audible
        # The texture comes from the residual stem, including unpitched energy.
        active[4] = np.partition(resonance, -3, axis=1)[:, -3] > .055
        for start, family, _ in data["drum"]:
            include(active[5 + int(family)], fps, start, start + .10)

        self.intervals = [phrases(mask, fps) for mask in active]
        self.visibility = np.zeros((len(seconds), 8), "f4")
        for row, intervals in enumerate(self.intervals):
            for start, stop in intervals:
                # The first mark is visible ahead of the playhead. Its row
                # reaches full height before the sound and holds the decay.
                enter = smooth01((seconds - (start - 1.60)) / 1.26)
                leave = 1. - smooth01((seconds - (stop + 1.10)) / .92)
                self.visibility[:, row] = np.maximum(self.visibility[:, row], enter * leave)
        self.fps = fps

    def at(self, t):
        frame = np.clip(t * self.fps, 0., len(self.visibility) - 1.)
        i = int(frame)
        weight = self.visibility[i] + (frame - i) * (
            self.visibility[min(i + 1, len(self.visibility) - 1)] - self.visibility[i])
        natural = HEIGHTS * weight
        flex = natural * GROWTH
        free = HEIGHTS.sum() - natural.sum()
        # Reinvest some space in the sounding pitch ranges. The rest exposes
        # the underlying winter scene. Type is drawn separately at native size.
        extra = min(.68, free * .76 / max(flex.sum(), 1.))
        heights = natural + extra * flex
        tops = EDGES[-1] - np.cumsum(heights[::-1])[::-1]
        return Layout(tops, heights, weight)
