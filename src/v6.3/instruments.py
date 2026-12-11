"""Lay out the folding score, full-range spectrum and beat indicator on the same sheet."""
from pathlib import Path

import moderngl as gl
import numpy as np
from PIL import Image, ImageDraw

from arrangement import HEIGHTS, Layout
from cinema import sections
from desk import FoldingDesk, ROW_NAMES, ROW_COLORS, draw_lyrics, smooth
from folio import INK, MUTED, SECOND, lettering
from spectrum import BeatClock, COUNT, Spectrum, frequency_position


SCORE_BOTTOM = 798.
FULL_HEIGHTS = np.array([62., 83., 62., 44., 47., 24., 24., 24.])
PLOT = (272., 1824., 982., 178.)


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
        self.shader["lyric.frag"] = sections(Path(__file__).with_name("lyrics.glsl"))["type.frag"]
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
        self.shader.update(sections(Path(__file__).with_name("instruments.glsl")))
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
