# /// script
# requires-python = ">=3.12,<3.14"
# dependencies = ["numpy>=2", "scipy", "soundfile", "praat-parselmouth"]
# ///
"""Align a published piano arrangement and measure the separate layers of the recording."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from urllib.request import urlopen

import numpy as np
import parselmouth
from scipy import fft, ndimage, signal
import soundfile as sf


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PUBLISHED = "https://pianoblox.com/generated/songs/this-is-what-winter-feels-like-jvke/hard.json"
SOURCE_SHA = "3ccf0103bbc11c83d971ced4d3f6b158cfc5136954b66a65cdfbaf9fc10c32b8"
FPS, RATE = 50, 22050
# Measured against the master. The chromatic grid is about 42 cents above A440.
A4 = 450.8
PITCHES = np.arange(35, 93)
# Intervals on the public player's clock. Elsewhere there is insufficient
# agreement with this recording to display the arrangement over it.
SCORE_WINDOWS = [(20.0, 80.0), (87.0, 145.0), (150.0, 155.0),
                 (165.0, 169.8), (175.0, 189.6)]


def read_pcm(path):
    raw = subprocess.check_output(["ffmpeg","-nostdin","-v","error","-i", str(path),
                                   "-ac","1","-ar",str(RATE),"-f","f32le","-"])
    return np.frombuffer(raw, "<f4")


def spectral(audio, count, window, kind):
    padded = np.pad(audio, (window//2, window//2+RATE//FPS))
    taper = np.hanning(window).astype("f4")
    hz = A4*2**((PITCHES-69)/12)
    rows = []
    for start in range(0, count, 96):
        centers = np.rint(np.arange(start, min(count, start+96))*RATE/FPS).astype(int)
        mag = abs(fft.rfft(padded[centers[:,None]+np.arange(window)]*taper)).astype("f4")
        if kind == "pitch":
            def pick(frequencies):
                at = frequencies*window/RATE
                lo = at.astype(int)
                u = at-lo
                return mag[:,lo]*(1-u)+mag[:,lo+1]*u
            fundamental = pick(hz)
            sides = .5*(pick(hz*2**(-.72/12))+pick(hz*2**(.72/12)))
            rows.append(np.maximum(0, fundamental-.82*sides))
        else:
            rows.append(mag)
    return np.concatenate(rows).astype("f4")


def chroma(strength, pitches):
    ref = np.maximum(np.percentile(strength,80,axis=0), strength.max()*.01)
    values = (strength/np.maximum(ref, 1.e-8)**.35)**.75
    pc = np.stack([values[:,pitches%12==i].sum(axis=1) for i in range(12)],axis=1)
    pc -= pc.mean(axis=1,keepdims=True)
    return pc/(np.linalg.norm(pc,axis=1,keepdims=True)+1e-6)


def public_score(path, mix, count):
    if not path.exists():
        with urlopen(PUBLISHED, timeout=60) as response:
            blob = response.read()
        if sha256(blob).hexdigest() != SOURCE_SHA:
            raise ValueError("Published arrangement has changed. Review its provenance and alignment.")
        path.write_bytes(blob)
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != SOURCE_SHA:
        raise ValueError("Unexpected PianoBlox edition")
    doc = json.loads(raw)
    seconds = 60/doc["summary"]["bpm"]
    notes = np.array([((e["startBeat"]+n["delayBeats"])*seconds, n["durationBeats"]*seconds,
                       n["midi"], n["velocity"]) for e in doc["playbackTimeline"]["events"] for n in e["keyTimings"]])
    notes = notes[np.argsort(notes[:,0], kind="stable")]
    if len(notes) != doc["summary"]["noteCount"]:
        raise ValueError("Incomplete public playback data")
    source = np.zeros((int(np.ceil(doc["summary"]["durationSeconds"]*FPS))+2, 128), "f4")
    for t,d,p,v in notes:
        a = round(t*FPS)
        b = max(a+1,round((t+d)*FPS))
        source[a:b,int(p)] += (.4+.6*v/127)*np.exp(-np.arange(b-a)/FPS*.55)
    score_pc = chroma(source,np.arange(128))
    audio_pc = chroma(spectral(mix,count,8192,"pitch"),PITCHES)
    results, verified, stats = [], [], []
    for lo,hi in SCORE_WINDOWS:
        centers = np.linspace(lo,hi,max(2,round((hi-lo)/5)+1))
        lags = np.arange(-76,-52)/FPS
        chosen, controls = [], []
        for t in centers:
            ix = np.arange(round(max(lo,t-3.5)*FPS),round(min(hi,t+3.5)*FPS))
            def similarity(lag):
                ia = np.clip(ix+round(lag*FPS),0,count-1)
                return np.mean(np.sum(audio_pc[ia]*score_pc[ix],axis=1))
            scores = np.array([similarity(lag) for lag in lags])
            # Stay on the take's common clock through repeated harmony.
            chosen.append(lags[np.argmax(scores-.16*abs(lags+1.27))])
            controls.append((scores.max(), np.median([similarity(lag) for lag in (-4.95,-4.11,-3.04,.35,1.12,2.27)])))
        lags = ndimage.median_filter(chosen,size=3,mode="nearest")
        if np.median(np.subtract(*np.array(controls).T)) <= .01:
            raise ValueError(f"Weak score-to-audio correspondence at {lo:.1f}s")
        def warp(t):
            return t+np.interp(t,centers,lags)
        verified.append((warp(lo),warp(hi)))
        for t,d,p,v in notes[(notes[:,0]>=lo)&(notes[:,0]<hi)]:
            results.append((warp(t),warp(min(hi,t+d)),p,v))
        stats.append([lo,hi,float(np.median(lags)),*np.median(controls,axis=0).tolist()])
    return np.asarray(results,"f4"), np.asarray(verified,"f4"), np.array(stats)


def voice_or_bass(audio, count, low, high, voice):
    track = parselmouth.Sound(audio.astype("f8"), sampling_frequency=RATE).to_pitch_ac(
        time_step=.01, pitch_floor=low, pitch_ceiling=high, voicing_threshold=.50 if voice else .48)
    t = np.arange(count)/FPS
    index = np.rint((t-track.x1)/track.dx).astype(int).clip(0,len(track.xs())-1)
    pitch = track.selected_array["frequency"][index]
    strength = track.selected_array["strength"][index]
    hop = RATE//FPS
    padded = np.pad(audio, (hop, hop*3))
    blocks = np.lib.stride_tricks.sliding_window_view(padded, hop*2)[::hop][:count]
    rms = np.sqrt(np.mean(blocks**2,axis=1))
    loud = np.clip((20*np.log10(np.maximum(rms,1e-8)/np.percentile(rms,96))+35)/35,0,1)
    level = np.sqrt(loud)*np.clip((strength-.42)/.37,0,1)
    valid = (pitch>0)&(rms>max(.0008,np.percentile(rms,96)*(.034 if voice else .024)))&(level>.15)
    if voice:
        with (ROOT/"src/v5.6/word_times.json").open(encoding="utf8") as file:
            cues = json.load(file)
        cue_mask = np.zeros(count,bool)
        for cue in cues:
            a,b = cue["spans_ms"][0][0]/1000, cue["spans_ms"][-1][1]/1000
            cue_mask[max(0,round((a-.06)*FPS)):round((b+.18)*FPS)] = True
        valid &= cue_mask
    midi = 69+12*np.log2(np.maximum(pitch,1)/A4)
    return np.stack((np.where(valid,midi,0),np.where(valid,level,0)),axis=1).astype("f4")


def drum_events(audio,count):
    mag = spectral(audio,count,1024,"bins")
    freq = fft.rfftfreq(1024,1/RATE)
    events=[]
    for row,(lo,hi,gap,level) in enumerate([(32,150,5,.10),(180,3650,5,.15),(5200,10500,3,.12)]):
        band = mag[:,(freq>=lo)&(freq<=hi)]
        energy = np.linalg.norm(band,axis=1)
        flux = np.maximum(0,np.diff(band,axis=0,prepend=band[:1])).sum(axis=1)
        flux /= max(np.percentile(flux,98),.001)
        flux = np.maximum(0,flux-.8*ndimage.median_filter(flux,size=11))
        peaks,_ = signal.find_peaks(flux, distance=gap, prominence=level*.7, height=level)
        weight = np.sqrt(np.clip(flux[peaks],0,1)*np.clip(energy[peaks]/max(.01,np.percentile(energy,98)),0,1))
        for i,w in zip(peaks,weight,strict=True):
            if w>level:
                events.append((i/FPS,row,w))
    return np.array(sorted(events),dtype="f4")


def register_peaks(energy,lo,hi):
    """Follow one prominent *partial* in this register of the accompaniment."""
    use=(PITCHES>=lo)&(PITCHES<=hi)
    pitches=PITCHES[use]
    bands=ndimage.gaussian_filter1d(energy[:,use],1.25,axis=0)
    scale=np.maximum(np.percentile(bands,89,axis=0),np.percentile(bands,98)*.16)
    evidence=bands/np.maximum(scale,.0001)**.28
    best=np.maximum(evidence.max(axis=1),.001)
    local=evidence/best[:,None]
    delta=np.abs(pitches[:,None]-pitches[None,:])
    move=np.where(delta==0,0.,.74+.12*np.minimum(delta,12))
    state=np.zeros(len(pitches))
    parents=np.zeros(local.shape,"u1")
    for i,v in enumerate(local):
        candidates=state[:,None]-move
        parents[i]=np.argmax(candidates,axis=0)
        state=candidates[parents[i],np.arange(len(pitches))]+v
        state-=state.max()
    route=np.empty(len(local),int)
    route[-1]=np.argmax(state)
    for i in range(len(local)-1,0,-1):
        route[i-1]=parents[i,route[i]]
    strength=evidence[np.arange(len(route)),route]/max(np.percentile(best,92),.001)
    strength=np.clip((strength-.075)/.90,0,1)*local[np.arange(len(route)),route]
    return np.column_stack((pitches[route],strength)).astype("f4")


def main(work):
    audio = ROOT/"music/winter.mp3"
    mix=read_pcm(audio)
    count = 1+int(len(mix)*FPS/RATE)
    piano,windows,stats=public_score(work/"hard.json",mix,count)
    def stem(name):
        path=work/"stems"/(name+".wav")
        if sf.info(path).samplerate!=44100:
            raise ValueError(f"Wrong sample rate in {name}")
        samples = read_pcm(path)
        if abs(len(samples)-len(mix))>1:
            raise ValueError(f"Misaligned stem {name}")
        return samples
    v=voice_or_bass(stem("vocals"),count,80,820,True)
    b=voice_or_bass(stem("bass"),count,35,290,False)
    other=spectral(stem("other"),count,8192,"pitch")
    ref=np.maximum(np.percentile(other,95,axis=0),np.percentile(other,99)*.11)
    gain=np.maximum(np.percentile(other,99.9),.01)**.36
    tex=np.clip((other/(ref**.64*gain)-.035)/1.45,0,1)**.75
    partials=np.column_stack((register_peaks(other,60,90),register_peaks(other,36,59)))
    percussion=drum_events(stem("drums"),count)
    kicks=percussion[(percussion[:,1]==0)&(percussion[:,2]>.32)]
    beat=60/115
    phase=np.angle(np.sum(kicks[:,2]*np.exp(2j*np.pi*kicks[:,0]/beat)))*beat/(2*np.pi)
    # Put the first strong pulse on the grid while keeping an upbeat visible.
    phase%=beat
    destination=HERE/"data"/"arrangement.npz"
    destination.parent.mkdir(exist_ok=True)
    staged=destination.with_suffix(".part.npz")
    np.savez_compressed(staged, sound_sha=sha256(audio.read_bytes()).hexdigest(), source_sha=SOURCE_SHA,
                        fps=FPS, duration=len(mix)/RATE,piano=piano, windows=windows, alignment=stats,
                        motion=np.column_stack((v,b)), partials=partials, resonance=np.rint(tex*255).astype("u1"),
                        drum=percussion, pitch_min=PITCHES[0], beat=beat, beat_phase=float(phase))
    staged.replace(destination)
    print(f"{destination} | {len(piano)} public notes | {len(percussion)} drum transients | beat phase {phase:.3f}")
    print("source intervals, median offsets, pitch concordance, displaced control:",stats.round(3), sep="\n")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    main(parser.parse_args().work)
