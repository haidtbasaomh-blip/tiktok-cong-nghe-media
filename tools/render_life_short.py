"""Original 22-second fictional cartoon. No borrowed video, music or sound."""
import argparse, hashlib, json, math, subprocess, tempfile, wave
from pathlib import Path
from functools import lru_cache
import numpy as np
from PIL import Image,ImageDraw,ImageFont
W,H,FPS,RATE=720,1280,30,48000
VID="LF003"
DURATION=22
SCENES=[
 (4,"MÀN HÌNH ĐEN THUI!","Nam tưởng máy hỏng. Màn hình đen thui!"),
 (5,"KHOAN GỌI THỢ ĐÃ!","Nam định gọi thợ. Bạn hỏi: Bật ổ cắm chưa?"),
 (6,"CÔNG TẮC VẪN TẮT!","Nam cúi xuống. À, công tắc vẫn đang tắt!"),
 (7,"À! MÀN HÌNH SÁNG RỒI!","Bật ổ cắm, màn hình sáng! Kiểm tra nguồn trước, đỡ mất công đoán bệnh!")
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
    im=Image.new("RGB",(W,H),"#F9F1E5");d=ImageDraw.Draw(im)
    d.rectangle((0,0,720,105),fill=INK)
    d.text((38,30),"GÓC CÔNG NGHỆ TIỆN ÍCH",font=font(27,True),fill="white")
    d.text((42,131),"CHUYỆN VUI  •  CÔNG NGHỆ & CUỘC SỐNG",font=font(20,True),fill=TEAL)
    for j,s in enumerate(wrap(SCENES[i][1],42,590)):d.text((42,177+j*49),s,font=font(42,True),fill=INK)
    d.rounded_rectangle((36,270,646,864),radius=24,fill="#FFECC8")
    d.rectangle((39,674,643,842),fill="#D7B88D")
    # Original cartoon living room, with moving character and drawer.
    d.rounded_rectangle((71,307,248,469),radius=12,fill="#D7F1F6",outline="#739DA8",width=5)
    d.ellipse((173,326,219,372),fill="#FFC85B")
    d.polygon([(77,454),(123,399),(164,432),(212,390),(241,436),(241,462),(77,462)],fill="#80B69F")
    d.line((159,311,159,465),fill="white",width=4)
    # First-party cartoon desk and screen: no real electrical work shown.
    d.rounded_rectangle((59,385,287,553),radius=13,fill=INK)
    d.rectangle((70,397,276,535),fill="#6ECAC1" if i==3 else "#172231")
    if i==3:
        d.line((127,463,156,494,219,430),fill="white",width=10)
    d.rectangle((162,554,183,579),fill=INK)
    d.rounded_rectangle((117,576,229,589),radius=5,fill=INK)
    d.rounded_rectangle((53,594,300,615),radius=8,fill="#BC8C64")
    d.rectangle((70,615,87,767),fill="#875A3C")
    d.rectangle((264,615,281,767),fill="#875A3C")
    x=[344,320,335,342][i]+int(8*math.sin(t*3))
    y=531+int(4*math.sin(t*4))
    limb(d,(x-25,y+187),(x-37,y+263),"#39556C",30)
    limb(d,(x+25,y+187),(x+39,y+263),"#39556C",30)
    d.rounded_rectangle((x-65,y+253,x-10,y+274),radius=8,fill=INK)
    d.rounded_rectangle((x+14,y+253,x+68,y+274),radius=8,fill=INK)
    d.rounded_rectangle((x-70,y+66,x+70,y+197),radius=25,fill=TEAL)
    d.rectangle((x-17,y+45,x+17,y+75),fill=SKIN)
    # The left arm searches; the right arm always holds the handset.
    reach=90 if i==1 else 70
    hand=(x-reach-20,y+143+int(22*math.sin(t*3.5)))
    limb(d,(x-55,y+88),(x-reach,y+129),TEAL,25)
    limb(d,(x-reach,y+129),hand,SKIN,19)
    d.ellipse((x-59,y-65,x+59,y+58),fill=SKIN,outline="#996348",width=3)
    d.pieslice((x-62,y-75,x+62,y+30),180,360,fill="#423239")
    d.ellipse((x-30,y-8,x-18,y+4),fill=INK);d.ellipse((x+19,y-8,x+31,y+4),fill=INK)
    if i==3:d.arc((x-23,y+9,x+26,y+46),0,180,fill="#9E4B3D",width=5)
    elif i==2:d.ellipse((x-9,y+18,x+11,y+39),fill="#9E4B3D")
    else:d.line((x-14,y+29,x+14,y+29),fill="#9E4B3D",width=4)
    limb(d,(x+54,y+88),(x+103,y+132),TEAL,24)
    limb(d,(x+103,y+132),(x+75,y+189),SKIN,19)
    # Original simplified power-strip illustration; never open a socket.
    d.line((279,754,472,754,472,774),fill=INK,width=5)
    d.rounded_rectangle((80,769,278,824),radius=14,fill="white",outline=INK,width=4)
    for px in (104,143,182):
        d.ellipse((px,788,px+7,795),fill=INK)
        d.ellipse((px+13,788,px+20,795),fill=INK)
    d.rounded_rectangle((224,781,266,813),radius=6,fill="#2A9D72" if i==3 else RED,outline=INK,width=2)
    center(d,"ON" if i==3 else "OFF",786,15,"white",cx=245)
    if i>=2:
        d.rounded_rectangle((216,774,273,820),radius=9,outline=RED,width=5)
        d.line((318,759,282,788),fill=RED,width=5)
    words=["Máy hỏng thật rồi sao?","Bật ổ cắm chưa ông?","À! Công tắc đang tắt!","Kiểm tra nguồn trước nhé!"][i]
    d.rounded_rectangle((270,330,613,432),radius=21,fill="white",outline=INK,width=3)
    d.polygon([(325,430),(346,455),(368,430)],fill="white")
    for j,s in enumerate(wrap(words,25,314)):center(d,s,345+j*32,25,cx=441)
    if i<2:center(d,"?",y-130,46,RED,cx=x-55)
    d.text((42,877),"CHUYỆN HƯ CẤU · HOẠT HÌNH TỰ SÁNG TÁC",font=font(18,True),fill="#5D6C78")
    d.rounded_rectangle((37,917,644,1080),radius=21,fill=INK)
    lines=caption.split("\n") if caption else []
    assert len(lines)<=2
    for j,s in enumerate(lines):center(d,s,951+(2-len(lines))*17+j*42,28,"white")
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
    m={"id":VID,"title":"Màn hình đen vì quên bật ổ cắm","caption":"Màn hình đen, khoan đoán máy hỏng! Chuyện vui hư cấu, hoạt hình tự vẽ, giọng AI Anh Khôi. #CongNghe #ChuyenVui","kind":"original_fiction_comedy","duration_seconds":22,"voice_preset":"Anh Khôi","voice_sdk":"vieneu==3.7.1","voice_license_reference":"https://huggingface.co/pnnbao-ump/VieNeu-TTS-v3-Turbo#-usage-rights--licensing-faq","sha256":hashlib.sha256(final.read_bytes()).hexdigest(),"original_script":True,"original_vector_art":True,"third_party_audio_or_video":False,"caption_count":len(cues),"pacing":pacing,"decode":"PASS","publication_status":"RENDERED_NEEDS_INDEPENDENT_AUTOMATED_QA","human_audition":False,"agent_audition":False,"approved_for_publication":False,"approved_for_buffer":False,"art_provenance":"First-party adaptation of own LF002 vector room/character renderer; original desk, monitor and switch illustration with new LF003 fiction script","source_renderer_commit":"d17f9c5c67cfc5b0d68e7a8735300a65667700ae"}
    (a.out/(VID+".json")).write_text(json.dumps(m,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    print("LIFE_SHORT_RENDER_PASS",json.dumps(m,ensure_ascii=False),flush=True)
if __name__=="__main__":main()
