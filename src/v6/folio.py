"""The fixed music desk and its shared, recording-time playhead."""
from bisect import bisect_right
from functools import lru_cache
import os
from pathlib import Path

import moderngl as gl
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from cinema import sections
from typography import ink_center, smooth


HERE = Path(__file__).resolve().parent
FONT_DIR = Path(os.environ.get("WINDIR", "C:/Windows"))/"Fonts"
INK = (32,60,72,255)
SECOND = (58,83,91,255)
MUTED = (74,96,101,255)
BRASS = (151,94,47,255)
PARTS = [(0,"前奏"),(16.871,"第一遍副歌"),(41.91,"第一段主歌"),(56.71,"预副歌"),
         (83.74,"副歌"),(107.704,"快唱"),(125.49,"预副歌"),(135.97,"副歌"),
         (152.77,"桥段"),(169.36,"尾奏回声")]


@lru_cache(maxsize=48)
def face(size, chinese):
    f = ImageFont.truetype(str(FONT_DIR/("NotoSerifSC-VF.ttf" if chinese else "georgia.ttf")),size)
    if chinese:
        f.set_variation_by_axes([560 if size>26 else 640])
    return f


def lettering(draw, pos, value, size, color=INK, chinese=True, anchor="lm"):
    draw.text(pos,value,font=face(size,chinese),fill=color,anchor=anchor)


def imprint():
    img=Image.new("RGBA",(1920,1080))
    d=ImageDraw.Draw(img)
    lettering(d,(68,442),"冬日编曲谱",42)
    lettering(d,(319,445),"115 BPM",24,SECOND,False)
    d.line((431,433,431,457),fill=(97,118,118,180),width=1)
    lettering(d,(450,445),"4/4",23,SECOND,False)
    rows=[(515,"人声","实唱音高",(30,106,115)),(611,"高音区",None,(48,83,98)),
          (716,"低音区",None,(65,93,90)),(799,"贝斯",None,(58,83,109)),
          (861,"其余伴奏","谐波纹理",(86,99,121)),(915,"底鼓",None,(68,90,104)),
          (946,"军鼓",None,(115,85,103)),(977,"镲",None,(68,111,112))]
    for y,name,sub,pigment in rows:
        d.rounded_rectangle((69,y-7,73,y+7),radius=2,fill=(*pigment,255))
        lettering(d,(89,y-(8 if sub else 0)),name,27 if y<900 else 24)
        if sub:
            lettering(d,(90,y+18),sub,17,MUTED)
    for y,tag in [(497,"C5"),(511,"C4"),(587,"C6"),(623,"C5"),(659,"C4"),
                  (689,"C4"),(721,"C3"),(755,"C2"),(793,"C3"),(809,"C2")]:
        lettering(d,(1841,y),tag,15,MUTED,False)
    lettering(d,(69,1038),"公开钢琴谱",22)
    lettering(d,(206,1038),"PianoBlox · Hard",24,INK,False)
    d.line((440,1027,440,1050),fill=(82,108,111,190),width=1)
    lettering(d,(465,1038),"人声、贝斯、鼓与其余伴奏取自录音估分轨",21,SECOND)
    lettering(d,(1383,1041),"谱面琴键",18,MUTED,True,"rm")
    return img


def modality(is_piano):
    img=Image.new("RGBA",(187,173))
    d=ImageDraw.Draw(img)
    label="钢琴缩谱" if is_piano else "录音谐波"
    for y in (22,127):
        lettering(d,(1,y),label,18,SECOND if is_piano else (46,103,111,255))
    return img


def credits():
    img=Image.new("RGBA",(1450,294))
    d=ImageDraw.Draw(img)
    lettering(d,(725,33),"曲谱出处",37,INK,True,"mm")
    lettering(d,(725,92),"PianoBlox  ·  Hard",53,INK,False,"mm")
    lettering(d,(725,152),"pianoblox.com/sheets/this-is-what-winter-feels-like-jvke",28,SECOND,False,"mm")
    d.line((530,187,920,187),fill=(79,111,117,150),width=1)
    lettering(d,(725,222),"公开钢琴改编谱　　原曲演唱  JVKE　　中文译词  她曾踏月而去",25,INK,True,"mm")
    lettering(d,(725,267),"人声、低音、打击与伴奏纹理由本地原曲估计",22,SECOND,True,"mm")
    return img


class Folio:
    def __init__(self, garden, data):
        self.ctx=garden.ctx
        self.width,self.height=garden.width,garden.height
        self.type=garden.type
        self.brush=garden.brush
        self.duration=float(data["duration"])
        self.windows=data["windows"].copy()
        self.starts=[t for t,_ in PARTS]
        self.score=data["piano"].copy()
        self.shader=sections(HERE/"score.glsl")
        legacy=sections(HERE.parent/"v5.6"/"type.glsl")
        self.shader.update({"lyric.frag":legacy["type.frag"]})
        self.type.program=self.program("lyric.vert","lyric.frag")
        self.type.vao=self.ctx.vertex_array(self.type.program,[])
        self.type.credits=[]
        self.type.opening[0].y=401.
        self.type.opening_center=ink_center(self.type.opening)
        for i,(lines,sub,_) in enumerate(self.type.layouts):
            sub.y=692. if self.type.cues[i].en.casefold().endswith("cold") else 648.
            self.type.layouts[i]=(lines,sub,ink_center([*lines,sub]))
        self.paper=self.program("screen.vert","score.frag")
        self.paper_vao=self.ctx.vertex_array(self.paper,[])
        self.motion_data=motion=data["motion"].astype("f4")
        self.partial_data=data["partials"].copy()
        self.fps=float(data["fps"])
        bands=data["resonance"].T.copy()
        self.motion=self.ctx.texture((len(motion),1),4,motion.tobytes(),dtype="f4")
        self.partials=self.ctx.texture((len(motion),1),4,self.partial_data.tobytes(),dtype="f4")
        self.bands=self.ctx.texture((bands.shape[1],bands.shape[0]),1,bands.tobytes(),alignment=1)
        self.keys=self.ctx.texture((128,1),1,alignment=1)
        for tex in (self.motion,self.partials,self.bands,self.keys):
            tex.repeat_x=tex.repeat_y=False
            tex.filter=(gl.LINEAR,gl.LINEAR)
        for name,value in dict(brush=1,motion=5,resonance=6,keys=7,partials=8, duration=self.duration,
                               frameRate=float(data["fps"]),nframes=float(len(motion)),
                               pitchCount=float(bands.shape[0]),pitchFirst=float(data["pitch_min"]),
                               beat=float(data["beat"]),phase=float(data["beat_phase"])).items():
            self.paper[name].value=value
        self.paper["regions"].write(self.windows.astype("f4").tobytes())
        marks=[]
        for a,b,p,v in self.score:
            high=p>=60
            y=663.-(p-59.)*97./32 if high else 757.-(p-35.)*70./25
            marks.append((a,b,y,v/127,0 if high else 1))
        for t,row,v in data["drum"]:
            marks.append((t,t+.10,915.+31.*row,v,2+row))
        words=[]
        for c in self.type.cues:
            tokens=c.en.split()
            for i,(word,(a,b)) in enumerate(zip(tokens,c.spans,strict=True)):
                marks.append((a,a+.08,550.,.55,5))
                words.append((a,b,word, i==0 or i==len(tokens)-1))
        marks=np.asarray(marks,"f4")
        self.note_buffer=self.ctx.buffer(marks.tobytes())
        self.event=self.program("event.vert","event.frag")
        self.event["renderWidth"].value=float(self.width)
        self.event_vao=self.ctx.vertex_array(self.event,[(self.note_buffer,"4f 1f /i","note","family")])
        self.note_count=len(marks)
        self.label=self.program("label.vert","label.frag")
        self.label["label"].value=3
        self.label_vao=self.ctx.vertex_array(self.label,[])
        self.fixed=self.upload(imprint())
        self.sources=[self.upload(modality(False)),self.upload(modality(True))]
        self.end=self.upload(credits())
        self.word_labels=self.set_words(words)
        self.word_starts=[s for s,_,_ in self.word_labels]
        self.note_names={}
        self.position={}
        self.active_keys=np.zeros(128,"u1")
        self.key_start=self.score[:,0]
        self.max_note=float((self.score[:,1]-self.score[:,0]).max())

    def program(self,vertex,fragment):
        return self.ctx.program(vertex_shader="#version 330 core\n"+self.shader[vertex],
                                fragment_shader="#version 330 core\n"+self.shader[fragment])

    def upload(self,image):
        tex=self.ctx.texture(image.size,4,image.tobytes(),alignment=1)
        tex.filter=(gl.LINEAR,gl.LINEAR); tex.repeat_x=tex.repeat_y=False
        return tex

    def print(self,texture,x,y,alpha=1.):
        self.label["rect"].value=(x,y,*texture.size)
        self.label["opacity"].value=alpha
        texture.use(3)
        self.label_vao.render(gl.TRIANGLE_STRIP,vertices=4)

    def stamp(self,value,size,ink):
        font=face(size,False)
        bounds=font.getbbox(value,anchor="lt")
        image=Image.new("RGBA",(bounds[2]-bounds[0]+4,bounds[3]-bounds[1]+4))
        ImageDraw.Draw(image).text((2-bounds[0],2-bounds[1]),value,font=font,fill=ink,anchor="lt")
        return self.upload(image)

    def set_words(self,words):
        chosen=[]
        cache={}
        # Reserve readable space for long vowels and the two ends of a line.
        for a,b,word,edge in sorted(words,key=lambda w:-(w[1]-w[0]+(.28 if w[3] else 0.))):
            if word not in cache: cache[word]=self.stamp(word,18,INK)
            tex=cache[word]
            end=a+(tex.width+7)/174.
            if all(end<=start or a>=stop for start,stop,_ in chosen):
                chosen.append((a,end,tex))
        return sorted(chosen,key=lambda item:item[0])

    def pitch(self,midi,y):
        note=int(round(float(midi)))
        if not 23<=note<=96: return
        if note not in self.note_names:
            names=("C","C#","D","D#","E","F","F#","G","G#","A","A#","B")
            self.note_names[note]=self.stamp(f"{names[note%12]}{note//12-1}",21,BRASS)
        tex=self.note_names[note]
        self.print(tex,252-tex.width,y-tex.height/2)

    def time_stamp(self,t):
        sec=int(t)
        name=PARTS[bisect_right(self.starts,t)-1][1]
        key=(sec,name)
        if key not in self.position:
            img=Image.new("RGBA",(535,55))
            d=ImageDraw.Draw(img)
            lettering(d,(385,28),name,26,INK,True,"rm")
            d.line((405,17,405,39),fill=(80,105,109,200),width=1)
            lettering(d,(530,28),f"{sec//60:02d}:{sec%60:02d}",26,SECOND,False,"rm")
            self.position[key]=self.upload(img)
        return self.position[key]

    def render(self,t,length):
        a,b=np.searchsorted(self.key_start,[t-self.max_note-.02,t],side="right")
        recent=self.score[a:b]
        self.active_keys.fill(0)
        sounding=recent[recent[:,1]>t,2].astype(int)
        self.active_keys[sounding]=255
        self.keys.write(self.active_keys.tobytes())
        self.brush.use(1); self.motion.use(5); self.bands.use(6); self.keys.use(7); self.partials.use(8)
        self.paper["moment"].value=t
        self.paper_vao.render(vertices=3)
        self.event["moment"].value=t
        self.event_vao.render(gl.TRIANGLE_STRIP,vertices=4,instances=self.note_count)
        self.print(self.fixed,0,0)
        active=any(a<=t<b for a,b in self.windows)
        self.print(self.sources[int(active)],89,616)
        self.print(self.time_stamp(t),1315,417)
        frame=min(len(self.motion_data)-1,round(t*self.fps))
        v,vg,b,bg=self.motion_data[frame]
        if vg>.18: self.pitch(v,512)
        if bg>.18: self.pitch(b,799)
        if active:
            high=sounding[sounding>=60]
            low=sounding[sounding<60]
            if len(high): self.pitch(high.max(),615)
            if len(low): self.pitch(low.min(),719)
        else:
            high,hg,low,lg=self.partial_data[frame]
            if hg>.20: self.pitch(high,615)
            if lg>.20: self.pitch(low,719)
        scale=self.width/1920.
        self.ctx.scissor=(round(272*scale),round((1080-552)*scale),round(1552*scale),round(26*scale))
        begin,end=np.searchsorted(self.word_starts,[t-3.15,t],side="right")
        for onset,_,tex in self.word_labels[begin:end]:
            x=704+(onset-t)*174
            opacity=(1. if abs(x-704)<80 else .80)*smooth((t-onset)/.065)
            self.print(tex,x+3,529,opacity)
        self.ctx.scissor=None
        # The pass-through and its near plane belong to the lyric area alone.
        top=int(round(self.height*393/1080))
        self.ctx.scissor=(0,self.height-top,self.width,top)
        self.type.render(t,length)
        self.ctx.scissor=None
        if t>=190.78:
            self.print(self.end,235,69,smooth((t-190.78)/.28))
