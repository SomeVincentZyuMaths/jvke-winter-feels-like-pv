"""Make a twenty-second listening excerpt from the completed master."""
from pathlib import Path
import os
import subprocess
from tempfile import TemporaryDirectory


ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/"output/v6"
MASTER=OUT/"JVKE - this is what winter feels like (V6).mp4"
EXCERPTS=[(6.,4.),(20.8,4.5),(107.7,5.6),(148.8,5.9)]


def main():
    work=Path("D:/temp/codex")/ROOT.name/"v6-score-research"
    work.mkdir(exist_ok=True,parents=True)
    with TemporaryDirectory(dir=work,prefix="preview-") as temp:
        stage=Path(temp)/"preview.mp4"
        cmd=["ffmpeg","-nostdin","-v","error","-y"]
        graph=[]
        for i,(start,duration) in enumerate(EXCERPTS):
            cmd+=["-ss",str(start),"-t",str(duration),"-i",str(MASTER)]
            graph.append(f"[{i}:v]trim=end_frame={round(duration*30)},setpts=PTS-STARTPTS[v{i}]")
            graph.append(f"[{i}:a]atrim=duration={duration},asetpts=PTS-STARTPTS,"
                         f"afade=in:st=0:d=0.060,afade=out:st={duration-.07:.3f}:d=0.070[a{i}]")
        inputs="".join(f"[v{i}][a{i}]" for i in range(len(EXCERPTS)))
        graph.append(inputs+f"concat=n={len(EXCERPTS)}:v=1:a=1[v][a]")
        subprocess.run(cmd+["-filter_complex",";".join(graph),"-map","[v]","-map","[a]",
                            "-c:v","libx264","-preset","fast","-crf","17","-pix_fmt","yuv420p",
                            "-c:a","aac","-b:a","320k","-t","20","-movflags","+faststart",str(stage)],check=True)
        os.replace(stage,OUT/"V6 - 20秒看样.mp4")


if __name__=="__main__":
    main()
