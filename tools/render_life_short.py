"""Original 22-second fictional cartoon. No borrowed video, music or sound."""
import argparse, hashlib, json, math, subprocess, tempfile, wave
from pathlib import Path
from functools import lru_cache
import numpy as np
from PIL import Image,ImageDraw,ImageFont
W,H,FPS,RATE=720,1280,30,48000
VID="LF004"
DURATION=22
SCENES=[
 (4,"NÓI RẤT HĂNG!","Nam họp trực tuyến, nói rất hăng."),
 (5,"SAO AI CŨNG IM?","Nam hỏi: Mọi người nghe rõ không? Cả phòng vẫn im."),
 (6,"MICRO VẪN ĐANG TẮT!","Bạn nhắn: Micro của ông vẫn đang tắt kìa!"),
 (7,"À! GIỜ MỚI NGHE!","Nam bật micro. Cả phòng: Giờ mới nghe! Kiểm tra micro trước khi nói nhé!")
]
assert sum(x[0] for x in SCENES)==DURATION
INK="#213149"; RED="#E44A44"; TEAL="#176E76"; SKIN="#F2BD96"
@lru_cache(maxsize=32)
def font(size,bold=False):
    return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans"+("-Bold" if bold else "")+".ttf",size)
def wrap(s,n,w,bold=True):
    d=ImageDraw.Draw(Image.new("RGB",(1,1)));f=font(n,bold);lines=[""]
    for word in s.split():
        v=(lines[-1]+" "+word).strip()
        if lines[-1] and d.textlength(v,font=f)>w:lines.append(word)
        else:lines[-1]=v
    assert all(d.textlength(x,font=f)<=w for x in lines)
    return lines
def center(d,s,y,n,c=INK,b=True,cx=340):
    d.text((cx-d.textlength(s,font=font(n,b))/2,y),s,font=font(n,b),fill=c)
def limb(d,p,q,c,w):
    d.line((p,q),fill=c,width=w)
    r=w/2
    for x,y in (p,q):d.ellipse((x-r,y-r,x+r,y+r),fill=c)
def frame(i,t,elapsed,caption=""):
    im=Image.new("RGB",(W,H),"#F4F0E7");d=ImageDraw.Draw(im)
    d.rectangle((0,0,720,105),fill=INK)
    d.text((38,30),"GÓC CÔNG NGHỆ TIỆN ÍCH",font=font(27,True),fill="white")
    d.text((42,131),"CHUYỆN VUI · HỌP TRỰC TUYẾN",font=font(22,True),fill=TEAL)
    for j,line in enumerate(wrap(SCENES[i][1],40,590)):
        d.text((42,177+j*49),line,font=font(40,True),fill=INK)
    d.rounded_rectangle((36,280,646,855),radius=24,fill="#DDECF0")
    # Original fictional meeting interface, no real product logo or controls.
    d.rounded_rectangle((64,310,618,620),radius=15,fill=INK)
    d.rounded_rectangle((77,323,605,557),radius=8,fill="#FAE7D1")
    for j,c in enumerate(("#619AAA","#9581BB","#CC976B")):
        px=98+j*164
        d.rounded_rectangle((px,350,px+140,535),radius=8,fill=c)
        d.ellipse((px+42,375,px+98,431),fill=SKIN)
        d.rounded_rectangle((px+24,438,px+116,516),radius=15,fill="#EDF2F4")
        d.line((px+57,409,px+83,409),fill=INK,width=3)
    # Central microphone changes red muted to green unmuted in the final scene.
    mx,my=340,587
    d.ellipse((mx-24,my-24,mx+24,my+24),fill="#269A70" if i==3 else RED)
    d.rounded_rectangle((mx-5,my-14,mx+5,my+4),radius=5,outline="white",width=2)
    d.arc((mx-10,my-7,mx+10,my+12),0,180,fill="white",width=2)
    d.line((mx,my+12,mx,my+17),fill="white",width=2)
    if i<3:d.line((mx-15,my-17,mx+15,my+17),fill="white",width=4)
    if i>=2:
        d.rounded_rectangle((mx-34,my-33,mx+34,my+33),radius=12,outline=RED,width=4)
        d.line((433,633,mx+39,my+14),fill=RED,width=5)
    # Moving first-party character at desk.
    x=290+int(6*math.sin(t*3)); y=713
    d.rounded_rectangle((x-66,y+37,x+66,y+116),radius=19,fill=TEAL)
    d.ellipse((x-44,y-49,x+44,y+42),fill=SKIN,outline="#996348",width=3)
    d.pieslice((x-47,y-58,x+47,y+5),180,360,fill="#423239")
    for ex in (-18,18):d.ellipse((x+ex-4,y-14,x+ex+4,y-6),fill=INK)
    if i==3:d.arc((x-20,y+1,x+20,y+27),0,180,fill="#9E4B3D",width=4)
    else:
        mouth=8+int(5*abs(math.sin(t*7)))
        d.ellipse((x-9,y+4,x+9,y+4+mouth),fill="#9E4B3D")
    limb(d,(x-48,y+55),(x-101,y+27+int(13*math.sin(t*4))),TEAL,20)
    limb(d,(x+48,y+55),(x+115,y+52),TEAL,20)
    d.rounded_rectangle((90,823,595,843),radius=6,fill="#B28B6A")
    words=["Xin chào cả nhà!","Mọi người nghe rõ không?","Micro đang tắt kìa!","Giờ mới nghe!"][i]
    d.rounded_rectangle((388,671,624,776),radius=16,fill="white",outline=INK,width=3)
    for j,line in enumerate(wrap(words,23,218)):
        center(d,line,685+j*30,23,cx=505)
    d.text((42,877),"HƯ CẤU · HOẠT HÌNH & GIAO DIỆN MÔ PHỎNG",font=font(17,True),fill="#5D6C78")
    d.rounded_rectangle((37,917,644,1080),radius=21,fill=INK)
    lines=caption.split("\n") if caption else []
    assert len(lines)<=2
    for j,line in enumerate(lines):center(d,line,951+(2-len(lines))*17+j*42,28,"white")
    d.text((42,1104),"Giọng AI Anh Khôi",font=font(19),fill="#596B77")
    d.rounded_rectangle((42,1142,638,1156),radius=7,fill="#D9D6CC")
    d.rounded_rectangle((42,1142,42+max(5,596*elapsed/DURATION),1156),radius=7,fill=TEAL)
    return im
def voice(model,line,seconds):
    s=np.asarray(model.infer(line,voice="Anh Khôi",temperature=.65),dtype="<f4").reshape(-1)
    active=np.flatnonzero(np.abs(s)>.004)
    if len(active)<RATE/2:raise ValueError("inaudible")
    s=s[max(0,active[0]-960):min(len(s),active[-1]+3840)]
    lim=int((seconds-.35)*RATE);tempo=1.
    if len(s)>lim:
        tempo=1.01*len(s)/lim
        if tempo>1.3:raise ValueError("shorten narration")
        r=subprocess.run(["ffmpeg","-v","error","-f","f32le","-ar",str(RATE),"-ac","1","-i","pipe:0","-af",f"atempo={tempo:.6f}","-f","f32le","pipe:1"],input=s.tobytes(),stdout=subprocess.PIPE,check=True)
        s=np.frombuffer(r.stdout,dtype="<f4")
    assert len(s)<=lim
    return s*min(.13/np.sqrt(np.mean(s*s)),.77/np.max(np.abs(s))),tempo
def stamp(t):
    ms=round(t*1000);h,ms=divmod(ms,3600000);m,ms=divmod(ms,60000);s,ms=divmod(ms,1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"
def main():
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);p.add_argument("--preview-only",action="store_true");a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    for i in range(len(SCENES)):frame(i,1.5,1.5).save(a.out/f"scene-{i+1}.jpg",quality=88)
    if a.preview_only:return
    from vieneu import Vieneu
    model=Vieneu(precision="int8")
    sound=np.zeros(DURATION*RATE,dtype=np.float32);cues=[];pacing=[];elapsed=0
    for i,(seconds,_,text) in enumerate(SCENES):
        s,tempo=voice(model,text,seconds)
        offset=int((elapsed+.12)*RATE);sound[offset:offset+len(s)]=s
        lines=wrap(text,28,550);blocks=["\n".join(lines[j:j+2]) for j in range(0,len(lines),2)]
        weights=[len(b) for b in blocks];start=offset/RATE;end=(offset+len(s))/RATE;at=start
        for j,b in enumerate(blocks):
            nxt=end if j==len(blocks)-1 else at+(end-start)*weights[j]/sum(weights);cues.append((at,nxt,b));at=nxt
        pacing.append({"scene":i,"start":elapsed,"duration":seconds,"line":text,"voice_seconds":len(s)/RATE,"tempo":tempo});elapsed+=seconds
        print("VOICE_SCENE",VID,i,flush=True)
    final=a.out/(VID+".mp4")
    with tempfile.TemporaryDirectory() as td:
        wav=Path(td)/"voice.wav"
        with wave.open(str(wav),"wb") as f:
            f.setparams((1,2,RATE,0,"NONE",""));f.writeframes((np.clip(sound,-.95,.95)*32767).astype("<i2").tobytes())
        proc=subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s","720x1280","-r","30","-i","pipe:0","-i",str(wav),"-c:v","libx264","-preset","veryfast","-crf","21","-threads","4","-pix_fmt","yuv420p","-c:a","aac","-b:a","128k","-movflags","+faststart",str(final)],stdin=subprocess.PIPE)
        try:
            elapsed=0
            for i,(seconds,_,_) in enumerate(SCENES):
                for j in range(seconds*FPS):
                    when=elapsed+j/FPS;cap=next((b for lo,hi,b in cues if lo<=when<hi),"")
                    proc.stdin.write(frame(i,j/FPS,when,cap).tobytes())
                elapsed+=seconds
        finally:proc.stdin.close()
        assert proc.wait()==0
    subprocess.run(["ffmpeg","-v","error","-xerror","-i",str(final),"-f","null","-"],check=True)
    probe=json.loads(subprocess.check_output(["ffprobe","-v","error","-show_streams","-show_format","-of","json",str(final)]))
    v=next(x for x in probe["streams"] if x["codec_type"]=="video");a_stream=next(x for x in probe["streams"] if x["codec_type"]=="audio")
    assert abs(float(probe["format"]["duration"])-22)<.08 and (v["width"],v["height"])==(720,1280)
    assert a_stream["codec_name"]=="aac"
    srt="\n".join(f"{i+1}\n{stamp(lo)} --> {stamp(hi)}\n{b}\n" for i,(lo,hi,b) in enumerate(cues))
    (a.out/(VID+".srt")).write_text(srt,encoding="utf8")
    m={"id":VID,"title":"Họp rất hăng nhưng quên bật micro","caption":"Nói rất hăng mà cả phòng vẫn im? Chuyện vui hư cấu, hoạt hình tự vẽ, giọng AI Anh Khôi. #CongNghe #ChuyenVui","kind":"original_fiction_comedy","duration_seconds":22,"voice_preset":"Anh Khôi","voice_sdk":"vieneu==3.7.1","voice_license_reference":"https://huggingface.co/pnnbao-ump/VieNeu-TTS-v3-Turbo#-usage-rights--licensing-faq","sha256":hashlib.sha256(final.read_bytes()).hexdigest(),"original_script":True,"original_vector_art":True,"third_party_audio_or_video":False,"caption_count":len(cues),"pacing":pacing,"decode":"PASS","publication_status":"RENDERED_NEEDS_INDEPENDENT_AUTOMATED_QA","human_audition":False,"agent_audition":False,"approved_for_publication":False,"approved_for_buffer":False,"art_provenance":"First-party adaptation of own LF002 vector room/character renderer; new original fictional meeting, microphone-state animation and LF004 script","source_renderer_commit":"fb30d04fb0391385ed1c74f83b4be39e2649b190"}
    (a.out/(VID+".json")).write_text(json.dumps(m,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    print("LIFE_SHORT_RENDER_PASS",json.dumps(m,ensure_ascii=False),flush=True)
if __name__=="__main__":main()
