"""Map sung English phrases onto the existing Chinese translation and word clock."""

import json
from itertools import accumulate
from pathlib import Path


def words(text):
    return text.replace("’", "'").casefold().split()


def read_phrases():
    source = Path(__file__).with_name("zh_phrases.json")
    rows = json.loads(source.read_text(encoding="utf-8"))
    alignments = {}
    for marked, chunks in rows.items():
        pieces = marked.split("|")
        if not all(pieces):
            raise ValueError(f"Empty Chinese phrase in {marked}")
        english, groups = [], []
        for phrase, number in chunks:
            tokens = words(phrase)
            if not tokens or (number is not None and not 1 <= number <= len(pieces)):
                raise ValueError(f"Invalid phrase mapping in {marked}: {phrase}")
            english.extend(tokens)
            groups.extend([None if number is None else number - 1] * len(tokens))
        key = (tuple(english), "".join(pieces))
        if key in alignments:
            raise ValueError(f"Duplicate translation mapping for {marked}")
        alignments[key] = (tuple(accumulate(map(len, pieces[:-1]))), groups)
    return alignments


def align_line(alignments, english, chinese, highlights):
    visible = [i for i, char in enumerate(chinese) if not char.isspace()]
    key = (tuple(words(english)), "".join(chinese[i] for i in visible))
    if key not in alignments:
        raise ValueError(f"Missing Chinese alignment: {english} / {chinese}")
    boundaries, groups = alignments[key]
    # Texture cuts use offsets in the original LRC, including its printed spaces.
    cuts = tuple(visible[i] for i in boundaries)
    windows = []
    previous = None
    for group, (start, end) in zip(groups, highlights, strict=True):
        if group is not None:
            # Let a phrase stay lit across tiny gaps between its English words,
            # but release the ink during an actual rest or an untranslated ad-lib.
            if group == previous and start - windows[-1][1] <= 0.12:
                windows[-1] = (windows[-1][0], end, group)
            else:
                windows.append((start, end, group))
        previous = group
    return cuts, tuple(windows)
