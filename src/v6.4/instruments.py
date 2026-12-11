"""Lay out the folding score, full-range spectrum and beat indicator on the same sheet."""
from bisect import bisect_right
import math
from pathlib import Path

import moderngl as gl
import numpy as np
from PIL import Image, ImageDraw

from arrangement import HEIGHTS, Layout
from cinema import sections
from desk import FoldingDesk, ROW_NAMES, ROW_COLORS, smooth
from typography import PASS_DEPTH, aim_at, forward_travel
from folio import INK, MUTED, SECOND, lettering
from spectrum import BeatClock, COUNT, Spectrum, frequency_position


SCORE_BOTTOM = 798.
FULL_HEIGHTS = np.array([117., 83., 62., 44., 47., 24., 24., 24.])
PLOT = (272., 1824., 982., 178.)
SHADERS = Path(__file__).resolve().parents[1] / "v6.3"
LINE_LEAD = .25
WORD_PREVIEW = .48


def draw_lyrics(typeface, t, duration):
    if t < typeface.starts[0] - LINE_LEAD:
        typeface.render(t, duration)
        return
    newest = bisect_right(typeface.starts, t + LINE_LEAD) - 1
    # Draw the approaching line behind any previous line still crossing the lens.
    for i in range(newest, -1, -1):
        cue = typeface.cues[i]
        if t >= cue.end:
            break
        age = t - cue.start + LINE_LEAD
        reading = cue.pass_start - cue.start
        fast = reading < 1.72
        approach = min(.32 if fast else .78, reading * .58)
        fade = min(.19 if fast else .39, approach * .72)
        entering = smooth(age / (approach + LINE_LEAD))
        opacity = smooth(age / (fade + LINE_LEAD))
        held = smooth((t - cue.start - approach) / (reading - approach))
        flight = max(0., (t - cue.pass_start) / (cue.end - cue.pass_start))
        depth = (PASS_DEPTH + .124 * (1. - held) + (.25 if fast else .47)
                 * (1. - entering) - forward_travel(flight))
        if depth <= .008:
            continue
        lines, translation, center = typeface.layouts[i]
        focus = aim_at(center, .82 + .18 * held)
        ink_time = min(t, math.nextafter(cue.spans[-1][1], -math.inf))
        for line in lines:
            typeface.draw(line, focus, depth, opacity, flight, cue.singing(ink_time))
        typeface.draw(translation, focus, depth, opacity, flight, cue.singing_zh(ink_time))


class ScoreRows:
    def __init__(self, original):
        self.original = original

    def at(self, seconds):
        layout = self.original.at(seconds)
        heights = layout.heights * FULL_HEIGHTS / HEIGHTS
        tops = SCORE_BOTTOM - np.cumsum(heights[::-1])[::-1]
        return Layout(tops, heights, layout.visibility)


def header(bpm):
    image = Image.new("RGBA", (630, 68))
    d = ImageDraw.Draw(image)
    lettering(d, (8, 37), "冬日编曲谱", 42)
    lettering(d, (259, 40), f"{bpm:.0f} BPM", 24, SECOND, False)
    lettering(d, (526, 40), "4/4", 23, SECOND, False)
    return image


def spectrum_axis():
    image = Image.new("RGBA", (1920, 208))
    d = ImageDraw.Draw(image)
    d.rounded_rectangle((69, 69, 73, 85), radius=2, fill=(61, 100, 111, 255))
    lettering(d, (89, 76), "混音频谱", 29, INK)
    lettering(d, (90, 109), f"{COUNT} 个频带", 19, MUTED)
    left, right, base, _ = PLOT
    y = base - SCORE_BOTTOM
    for hz, title in [(20, "20 Hz"), (60, "60"), (125, "125"), (250, "250"),
                      (500, "500"), (1000, "1k"), (2000, "2k"), (5000, "5k"),
                      (10000, "10k"), (20000, "20 kHz")]:
        x = left + (right - left) * frequency_position(hz)
        d.line((x, y + 1, x, y + 4), fill=(69, 101, 106, 218), width=1)
        anchor = "lm" if hz == 20 else "rm" if hz == 20000 else "mm"
        lettering(d, (x, y + 12), title, 17, SECOND, False, anchor)
    return image


class InstrumentDesk(FoldingDesk):
    def __init__(self, garden, data, source):
        super().__init__(garden, data)
        self.shader["lyric.frag"] = sections(SHADERS / "lyrics.glsl")["type.frag"]
        self.type.vao.release()
        self.type.program.release()
        self.type.program = self.program("approach.vert", "lyric.frag")
        self.type.vao = self.ctx.vertex_array(self.type.program, [])
        self.type.program["viewportHeight"].value = self.height
        self.arrangement = ScoreRows(self.arrangement)
        self.clock = BeatClock(data)
        self.spectrum = Spectrum(source, self.duration)
        self.live_bands = self.ctx.texture((COUNT, 1), 1, dtype="f4")
        self.live_bands.repeat_x = self.live_bands.repeat_y = False
        self.live_bands.filter = (gl.NEAREST, gl.NEAREST)
        self.heading.release()
        self.heading = self.upload(header(60. / self.clock.period))
        self.scale_labels = self.upload(spectrum_axis())
        for row in (4, 5, 6, 7):
            image = Image.new("RGBA", (174, 66))
            d = ImageDraw.Draw(image)
            d.rounded_rectangle((1, 28, 5, 38), radius=2, fill=(*ROW_COLORS[row], 255))
            if row == 4:
                lettering(d, (21, 24), ROW_NAMES[row], 25, INK)
                lettering(d, (22, 46), "谐波纹理", 15, SECOND)
            else:
                lettering(d, (21, 33), ROW_NAMES[row], 21, INK)
            self.names[row].release()
            self.names[row] = self.upload(image)
        self.shader.update(sections(SHADERS / "instruments.glsl"))
        self.reflow_vao.release()
        self.reflow.release()
        self.reflow = self.program("screen.vert", "instruments.frag")
        self.reflow_vao = self.ctx.vertex_array(self.reflow, [])
        for name, value in dict(engraved=9, bandLevels=10, paperGrain=1,
                                plot=PLOT, scoreBottom=SCORE_BOTTOM).items():
            self.reflow[name].value = value

    def engrave(self, t, layout, opacity):
        beats = self.clock.at(t)
        self.reflow["beatCount"].value = self.clock.at(t + 1. / 30.) + .00002
        self.paper["phase"].value = t - beats * self.clock.period
        self.live_bands.write(self.spectrum.at(t).astype("f4", copy=False).tobytes())
        self.live_bands.use(10)
        return super().engrave(t, layout, opacity)

    def set_words(self, words):
        # Prefer the upper baseline. A second baseline handles close attacks.
        cache = {}
        free = [-math.inf, -math.inf]
        labels = []
        for start, stop, word, _ in words:
            if word not in cache:
                cache[word] = self.stamp(word, 16, INK)
            texture = cache[word]
            x = start * 174.
            lane = 0 if free[0] <= x else int(free[1] < free[0])
            free[lane] = x + texture.width + 4.
            labels.append((start, stop, texture, lane))
        next_x = [math.inf, math.inf]
        self.word_metrics = {}
        for start, _, texture, lane in reversed(labels):
            width = min(texture.width, next_x[lane] - start * 174. - 3.)
            self.word_metrics[start] = (lane, width)
            next_x[lane] = start * 174.
        return [(a, b, tex) for a, b, tex, _ in labels]

    def vocal_words(self, t, layout, alpha):
        if alpha <= .002:
            return
        scale = self.width / 1920.
        bottom = layout.tops[0] + layout.heights[0] - 1.
        top = layout.y(0, 529)
        self.ctx.scissor = (round(272 * scale), round((1080 - bottom) * scale),
                            round(1552 * scale), max(1, round((bottom - top) * scale)))
        first, last = np.searchsorted(self.word_starts, [t - 3.15, t + WORD_PREVIEW], side="right")
        for start, _, texture in self.word_labels[first:last]:
            lane, width = self.word_metrics[start]
            x = 704. + (start - t) * 174.
            y = top + lane * 19.
            opacity = smooth((t - start + WORD_PREVIEW) / .26)
            self.label["rect"].value = (x + 3., y, width, texture.height)
            self.label["opacity"].value = alpha * opacity
            texture.use(3)
            self.label_vao.render(gl.TRIANGLE_STRIP, vertices=4)
        self.ctx.scissor = None

    def labels(self, t, layout, sounding, opacity):
        super().labels(t, layout, sounding, opacity)
        self.print(self.scale_labels, 0., SCORE_BOTTOM, opacity)

    def render(self, t, length):
        end_card = smooth((t - self.credit_start) / .52)
        if end_card < 1.:
            layout = self.arrangement.at(t)
            sounding = self.engrave(t, layout, 1. - end_card)
            if t < self.credit_start:
                self.type.program["headerY"].value = layout.tops[0] - 40.
                self.type.program["verticalOffset"].value = min(56., layout.header_offset * .32)
                draw_lyrics(self.type, t, self.duration)
            self.labels(t, layout, sounding, 1. - end_card)
        if end_card > 0.:
            self.print(self.card, 0, 0, end_card)
