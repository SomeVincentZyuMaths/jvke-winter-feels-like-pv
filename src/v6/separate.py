# /// script
# requires-python = ">=3.13,<3.14"
# dependencies = ["numpy", "soundfile", "torch==2.7.1", "torchaudio==2.7.1", "demucs==4.1.0", "safetensors", "huggingface-hub"]
# ///
"""Estimate synchronized listening stems for the V6 score. The film uses the original mix."""
import argparse
import os
import subprocess
from pathlib import Path

import numpy as np
import soundfile as sf
import torch
from demucs.apply import apply_model
from demucs.pretrained import get_model


ROOT = Path(__file__).resolve().parents[2]


def separate(work):
    rate = 44100
    raw = subprocess.check_output(["ffmpeg", "-nostdin", "-v", "error", "-i", str(ROOT/"music/winter.mp3"),
                                   "-ar", str(rate), "-ac", "2", "-f", "f32le", "-"])
    audio = torch.from_numpy(np.frombuffer(raw, "<f4").reshape(-1, 2).T.copy())
    del raw
    mono = audio.mean(0)
    mean, scale = mono.mean(), mono.std().clamp_min(1e-8)
    device = "cuda" if torch.cuda.is_available() else "cpu"
    torch.set_num_threads(min(8, os.cpu_count() or 1))
    model = get_model("htdemucs").eval()
    print(f"{device} | {model.sources} | {audio.shape[-1]} samples", flush=True)
    with torch.inference_mode():
        stems = apply_model(model, ((audio-mean)/scale)[None], device=device,
                            shifts=0, overlap=.25, split=True, progress=True)[0].cpu()
    work.mkdir(parents=True, exist_ok=True)
    for key, stem in zip(model.sources, stems, strict=True):
        path = work/(key+".wav")
        stage = work/(key+".part.wav")
        sf.write(stage, (stem*scale + mean).numpy().T, rate, subtype="FLOAT")
        stage.replace(path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    separate(parser.parse_args().work)
