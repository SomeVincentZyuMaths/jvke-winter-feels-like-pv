# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["moderngl==5.12.0", "numpy>=2,<3", "Pillow>=11.2,<13"]
# ///
"""Render the winter arrangement film, with the locally aligned public score."""
import argparse
from hashlib import sha256
import importlib.util
import json
import math
import os
from pathlib import Path
import subprocess
import sys

sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
LEGACY=HERE.parent/"v5.6"
sys.path.insert(1,str(LEGACY))

import numpy as np
from PIL import Image
from cinema import Renderer
from typography import load_cues
from folio import Folio

encoder_spec=importlib.util.spec_from_file_location("winter_video_encoder",LEGACY/"render.py")
encoder=importlib.util.module_from_spec(encoder_spec)
encoder_spec.loader.exec_module(encoder)
TITLE="JVKE - this is what winter feels like (V6)"
SOURCE=ROOT/"music/winter.mp3"
MASTER=ROOT/"output"/"v6"/(TITLE+".mp4")
WORK=Path("D:/temp/codex")/ROOT.name/"v6-score-research"


class Clock:
    """V5.6's garden receives a silent spectrum bed behind the score."""
    BANDS=112

    def __init__(self,duration):
        self.duration=duration
        self.blank=np.zeros(self.BANDS,"f4")

    def sample(self,t):
        return self.blank,0.


def verify(path,duration,fps):
    raw=subprocess.check_output(["ffprobe","-v","error","-show_streams","-of","json",str(path)])
    streams=json.loads(raw)["streams"]
    video=next(s for s in streams if s["codec_type"]=="video")
    audio=next(s for s in streams if s["codec_type"]=="audio")
    if abs(float(video["duration"])-duration)>1.01/fps or abs(float(audio["duration"])-duration)>.05:
        raise ValueError("Encoded streams differ from the requested recording interval")


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--output",type=Path)
    ap.add_argument("--size",choices=["1920x1080","1280x720","960x540"],default="1920x1080")
    ap.add_argument("--fps",type=int,default=30)
    ap.add_argument("--encoder",choices=["auto","nvenc","x264"],default="auto")
    ap.add_argument("--stills",type=Path)
    ap.add_argument("--at",nargs="+",type=float,default=[6.,23.,109.,166.,192.])
    ap.add_argument("--start",type=float,default=0.)
    ap.add_argument("--end",type=float)
    ap.add_argument("--scratch",type=Path,default=WORK)
    args=ap.parse_args()
    w,h=map(int,args.size.split("x"))
    with np.load(HERE/"data/arrangement.npz",allow_pickle=False) as analysis:
        if str(analysis["sound_sha"])!=sha256(SOURCE.read_bytes()).hexdigest():
            ap.error("The score was aligned to another recording")
        length=float(analysis["duration"])
        end=length if args.end is None else args.end
        if not (0<=args.start<end<=length) or not (1<=args.fps<=120):
            ap.error("Invalid time range or frame rate")
        if args.stills and not all(0<=t<length for t in args.at):
            ap.error("Still outside the song")
        clock=Clock(length)
        garden=Renderer(w,h,clock,load_cues(ROOT/"lyric",length),"a")
        garden.type=Folio(garden,analysis)
    if args.stills:
        args.stills.mkdir(parents=True,exist_ok=True)
        for t in args.at:
            Image.frombytes("RGB",(w,h),garden.render(t)).save(args.stills/f"winter-v6-{t:07.3f}.png")
        return
    full=args.start==0 and math.isclose(end,length,abs_tol=.01)
    standard=full and (w,h,args.fps)==(1920,1080,30)
    alternate=args.scratch/f"winter-v6-{w}x{h}-{args.fps}fps-{args.start:.2f}-{end:.2f}.mp4"
    output=(args.output or (MASTER if standard else alternate)).resolve()
    encoder.encode(garden,SOURCE,output,args.scratch.resolve(),args.start,end,args.fps,args.encoder,TITLE)
    verify(output,end-args.start,args.fps)
    if os.name=="nt" and full:
        subprocess.Popen(f'explorer.exe /select,"{output}"')


if __name__=="__main__":
    main()
