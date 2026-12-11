"""Draw the measured V6 score on a folding desk and project the bilingual lyrics."""
from bisect import bisect_right
import math
from pathlib import Path

import moderngl as gl
import numpy as np
from PIL import Image, ImageDraw

from arrangement import Arrangement, EDGES, HEIGHTS
from cinema import sections
from credits import source_card
from folio import BRASS, INK, MUTED, SECOND, Folio, imprint, lettering
from typography import PASS_DEPTH, aim_at, forward_travel, smooth


ROW_NAMES = ("人声", "高音区", "低音区", "贝斯", "其余伴奏", "底鼓", "军鼓", "镲")
ROW_COLORS = ((30,106,115), (48,83,98), (65,93,90), (58,83,109),
              (86,99,121), (68,90,104), (115,85,103), (68,111,112))
OCTAVES = ([(497,"C5"), (511,"C4")], [(587,"C6"), (623,"C5"), (659,"C4")],
           [(689,"C4"), (721,"C3"), (755,"C2")], [(793,"C3"), (809,"C2")])


def row_label(row, piano=False):
    image = Image.new("RGBA", (174, 66))
    d = ImageDraw.Draw(image)
    subtitle = ("实唱音高", "钢琴缩谱" if piano else "录音谐波",
                "钢琴缩谱" if piano else "录音谐波", "", "谐波纹理", "", "", "")[row]
    d.rounded_rectangle((1, 26, 5, 40), radius=2, fill=(*ROW_COLORS[row], 255))
    lettering(d, (21, 23 if subtitle else 33), ROW_NAMES[row], 27 if row < 5 else 24)
    if subtitle:
        lettering(d, (22, 51), subtitle, 17, SECOND)
    return image


def draw_lyrics(typeface, t, duration):
    i = bisect_right(typeface.starts, t) - 1
    if i < 0:
        typeface.render(t, duration)
        return
    cue = typeface.cues[i]
    if t >= cue.end:
        return
    lines, translation, center = typeface.layouts[i]
    age = t - cue.start
    reading = cue.pass_start - cue.start
    fast = reading < 1.72
    approach_length = min(.32 if fast else .78, reading * .58)
    fade_length = min(.19 if fast else .39, approach_length * .72)
    alpha = smooth(age / fade_length)
    entering = smooth(age / approach_length)
    held = smooth((age - approach_length) / (reading - approach_length))
    flight = max(0., (t - cue.pass_start) / (cue.end - cue.pass_start))
    depth = (PASS_DEPTH + .124 * (1. - held)
             + (.25 if fast else .47) * (1. - entering) - forward_travel(flight))
    if depth <= .008:
        return
    focus = aim_at(center, .82 + .18 * held)
    ink_time = min(t, math.nextafter(cue.spans[-1][1], -math.inf))
    for line in lines:
        typeface.draw(line, focus, depth, alpha, flight, cue.singing(ink_time))
    typeface.draw(translation, focus, depth, alpha, flight, cue.singing_zh(ink_time))


class FoldingDesk(Folio):
    def __init__(self, garden, data):
        super().__init__(garden, data)
        self.target = garden.art_fbo
        self.arrangement = Arrangement(data, self.type.cues)
        self.credit_start = self.type.cues[-1].end
        self.shader.update(sections(Path(__file__).with_name("reflow.glsl")))
        self.type.vao.release()
        self.type.program.release()
        self.type.program = self.program("approach.vert", "lyric.frag")
        self.type.vao = self.ctx.vertex_array(self.type.program, [])
        self.engraved = self.ctx.texture((self.width, self.height), 4)
        self.engraved.repeat_x = self.engraved.repeat_y = False
        self.engraved.filter = (gl.LINEAR, gl.LINEAR)
        self.desk_fbo = self.ctx.framebuffer(self.engraved)
        self.reflow = self.program("screen.vert", "reflow.frag")
        self.reflow["engraved"].value = 9
        self.reflow_vao = self.ctx.vertex_array(self.reflow, [])
        base_type = imprint()
        self.heading = self.upload(base_type.crop((60, 405, 680, 473)))
        self.footer = self.upload(base_type.crop((60, 1013, 1399, 1070)))
        self.names = [self.upload(row_label(i)) for i in range(8)]
        self.piano_names = {i: self.upload(row_label(i, True)) for i in (1, 2)}
        self.octave_names = {s: self.stamp(s, 15, MUTED) for row in OCTAVES for _, s in row}
        self.card = self.upload(source_card())

    def engrave(self, t, layout, opacity):
        a, b = np.searchsorted(self.key_start, [t - self.max_note - .02, t], side="right")
        recent = self.score[a:b]
        sounding = recent[recent[:, 1] > t, 2].astype(int)
        self.active_keys.fill(0)
        self.active_keys[sounding] = 255
        self.keys.write(self.active_keys.tobytes())
        self.desk_fbo.use()
        self.ctx.disable(gl.BLEND)
        for texture, unit in [(self.brush, 1), (self.motion, 5), (self.bands, 6),
                              (self.keys, 7), (self.partials, 8)]:
            texture.use(unit)
        self.paper["moment"].value = t
        self.paper_vao.render(vertices=3)
        self.ctx.enable(gl.BLEND)
        self.ctx.blend_func = (gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA, gl.ONE, gl.ONE_MINUS_SRC_ALPHA)
        self.event["moment"].value = t
        self.event_vao.render(gl.TRIANGLE_STRIP, vertices=4, instances=self.note_count)
        self.target.use()
        self.ctx.blend_func = (gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA)
        rows = np.column_stack((layout.tops, layout.heights, EDGES[:-1], HEIGHTS))
        self.reflow["rows"].write(rows.astype("f4").tobytes())
        self.reflow["scoreOpacity"].value = opacity
        self.engraved.use(9)
        self.reflow_vao.render(vertices=3)
        return sounding

    def named_pitch(self, pitch, row, layout, alpha):
        n = int(round(float(pitch)))
        if not 23 <= n <= 96:
            return
        if n not in self.note_names:
            names = ("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B")
            self.note_names[n] = self.stamp(f"{names[n % 12]}{n // 12 - 1}", 21, BRASS)
        texture = self.note_names[n]
        mid = layout.tops[row] + layout.heights[row] * .5
        self.print(texture, 252 - texture.width, mid - texture.height * .5, alpha)

    def labels(self, t, layout, sounding, opacity):
        shift = layout.header_offset
        self.print(self.heading, 60, 405 + shift, opacity)
        self.print(self.time_stamp(t), 1315, 417 + shift, opacity)
        self.print(self.footer, 60, 1013, opacity)
        piano = any(a <= t < b for a, b in self.windows)
        # Fixed-size glyphs fade before the space becomes too narrow for them.
        ink = np.array([smooth((v - .44) / .48) for v in layout.visibility]) * opacity
        for i, alpha in enumerate(ink):
            if alpha <= .002:
                continue
            mid = layout.tops[i] + layout.heights[i] * .5
            name = self.piano_names[i] if piano and i in self.piano_names else self.names[i]
            self.print(name, 68, mid - 33, alpha)
            if i < len(OCTAVES):
                for cy, tag in OCTAVES[i]:
                    stamp = self.octave_names[tag]
                    self.print(stamp, 1841, layout.y(i, cy) - stamp.height / 2, alpha)

        frame = min(len(self.motion_data) - 1, round(t * self.fps))
        voice, vs, bass, bs = self.motion_data[frame]
        if vs > .18:
            self.named_pitch(voice, 0, layout, ink[0])
        if bs > .18:
            self.named_pitch(bass, 3, layout, ink[3])
        if piano:
            for row, notes in [(1, sounding[sounding >= 60]), (2, sounding[sounding < 60])]:
                if len(notes):
                    self.named_pitch(notes.max() if row == 1 else notes.min(), row, layout, ink[row])
        else:
            high, hg, low, lg = self.partial_data[frame]
            if hg > .20:
                self.named_pitch(high, 1, layout, ink[1])
            if lg > .20:
                self.named_pitch(low, 2, layout, ink[2])
        self.vocal_words(t, layout, ink[0])

    def vocal_words(self, t, layout, alpha):
        if alpha > .002:
            scale = self.width / 1920.
            y = layout.y(0, 529)
            bottom = layout.tops[0] + layout.heights[0] - 1
            self.ctx.scissor = (round(272 * scale), round((1080 - bottom) * scale),
                                round(1552 * scale), max(1, round((bottom - y) * scale)))
            begin, end = np.searchsorted(self.word_starts, [t - 3.15, t], side="right")
            for onset, _, texture in self.word_labels[begin:end]:
                x = 704 + (onset - t) * 174
                fade = (1. if abs(x - 704) < 80 else .80) * smooth((t - onset) / .065)
                self.print(texture, x + 3, y, fade * alpha)
            self.ctx.scissor = None

    def render(self, t, length):
        end_card = smooth((t - self.credit_start) / .52)
        if end_card < 1.:
            layout = self.arrangement.at(t)
            sounding = self.engrave(t, layout, 1. - end_card)
            self.labels(t, layout, sounding, 1. - end_card)
            if t < self.credit_start:
                offset = layout.header_offset
                top = round(self.height * (393. + offset) / 1080.)
                self.ctx.scissor = (0, self.height - top, self.width, top)
                self.type.program["verticalOffset"].value = min(56., offset * .32)
                draw_lyrics(self.type, t, self.duration)
                self.ctx.scissor = None
        if end_card > 0.:
            self.print(self.card, 0, 0, end_card)
