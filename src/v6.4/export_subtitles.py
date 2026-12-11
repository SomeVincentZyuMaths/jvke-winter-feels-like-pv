# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["moderngl==5.12.0", "numpy>=2,<3", "Pillow>=11.2,<13"]
# ///
"""Export separate Chinese and English SubRip tracks from the PV vocal timings."""
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "src/v5.6"))
from typography import load_cues


def timestamp(ms):
    hours, ms = divmod(ms, 3_600_000)
    minutes, ms = divmod(ms, 60_000)
    seconds, ms = divmod(ms, 1000)
    return f"{hours:02}:{minutes:02}:{seconds:02},{ms:03}"


def main():
    with np.load(ROOT / "src/v6/data/arrangement.npz", allow_pickle=False) as score:
        duration = float(score["duration"])
    cues = load_cues(ROOT / "lyric", duration)
    tracks = {"zh-CN": [], "en": []}
    previous_end = 0
    for number, cue in enumerate(cues, 1):
        start = round(cue.spans[0][0] * 1000)
        end = round(cue.spans[-1][1] * 1000)
        if not previous_end <= start < end <= round(duration * 1000):
            raise ValueError(f"Invalid time range for cue {number}")
        previous_end = end
        timing = f"{timestamp(start)} --> {timestamp(end)}"
        for language, text in (("zh-CN", cue.zh), ("en", cue.en)):
            if not text.strip():
                raise ValueError(f"Missing {language} text for cue {number}")
            tracks[language].append(f"{number}\n{timing}\n{text}")

    folder = ROOT / "subtitles"
    folder.mkdir(exist_ok=True)
    for language, blocks in tracks.items():
        path = folder / f"winter.{language}.srt"
        path.write_text("\n\n".join(blocks) + "\n", encoding="utf-8", newline="\n")
        print(f"{path.name}: {len(blocks)} cues")


if __name__ == "__main__":
    main()
