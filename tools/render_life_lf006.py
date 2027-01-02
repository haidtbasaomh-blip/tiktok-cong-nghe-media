"""LF006: original device animation, fictional meeting, no borrowed media."""
import argparse, hashlib, json, math, subprocess, tempfile, wave
from pathlib import Path
from functools import lru_cache
import numpy as np
from PIL import Image,ImageDraw,ImageFont
W,H,FPS,RATE=720,1280,30,48000
VID="LF006"
DURATION=20
SCENES=[
 (5,"CẢ PHÒNG IM LẶNG?","Minh họp trực tuyến, thuyết trình hăng hái mà chẳng ai phản hồi."),
 (5,"TIN NHẮN GIẢI CỨU","Đồng nghiệp nhắn: anh ơi, hình thì chạy mà tiếng không có!"),
 (5,"HÓA RA ĐANG TẮT TIẾNG!","Minh nhìn xuống, hóa ra vẫn bật chế độ tắt tiếng."),
 (5,"HỌP VỚI CHÍNH MÌNH!","Minh bật lại âm thanh. Nãy giờ mình họp với chính mình!")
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
    im=Image.new("RGB",(W,H),["#E7F1FB","#F3EFEA","#E8F1ED","#F0EAF9"][i])
    d=ImageDraw.Draw(im)
    color=["#0C4D80","#914E27","#21614E","#68448B"][i]
    d.rectangle((0,0,W,105),fill=INK)
    d.text((42,33),"PC GIÁ TỐT · GÓC CÔNG NGHỆ",font=font(26,True),fill="white")
    d.text((42,132),"CHUYỆN VUI CÔNG SỞ",font=font(25,True),fill=color)
    for j,line in enumerate(wrap(SCENES[i][1],38,590)):
        d.text((42,182+j*48),line,font=font(38,True),fill=INK)
    # Visual sequences use changing camera compositions, no repeated avatar or real app.
    d.rounded_rectangle((36,290,646,846),radius=26,fill="white")
    def mic(cx,cy,scale,off):
        r=int(25*scale);x=int(20*scale);top=int(66*scale);b=int(54*scale)
        c=RED if off else TEAL
        d.rounded_rectangle((cx-x,cy-top,cx+x,cy+int(15*scale)),radius=r,fill=c)
        d.arc((cx-int(41*scale),cy-int(39*scale),cx+int(41*scale),cy+int(50*scale)),0,180,fill=c,width=max(3,int(6*scale)))
        d.line((cx,cy+int(50*scale),cx,cy+b+int(14*scale)),fill=c,width=max(3,int(6*scale)))
        d.line((cx-r,cy+b+int(14*scale),cx+r,cy+b+int(14*scale)),fill=c,width=max(3,int(6*scale)))
        if off:d.line((cx-int(50*scale),cy-top,cx+int(50*scale),cy+b),fill=RED,width=max(5,int(8*scale)))
    if i==0:
        # Wide laptop and moving presentation bars; sound indicator stays muted.
        d.rounded_rectangle((76,344,606,694),radius=20,fill=INK)
        d.rounded_rectangle((92,361,590,676),radius=11,fill="#DCE9F6")
        d.rounded_rectangle((118,391,398,615),radius=12,fill="white")
        d.text((138,411),"BÀI THUYẾT TRÌNH",font=font(17,True),fill=color)
        for k,v in enumerate((68,106,146)):
            h=int(v*(.9+.07*math.sin(t*3+k)))
            d.rounded_rectangle((148+k*75,566-h,196+k*75,566),radius=5,fill=["#6CA7CF","#3B85B8","#0C4D80"][k])
        for k in range(3):
            d.rounded_rectangle((415,391+k*75,565,449+k*75),radius=8,fill="#F3F7FA")
            center(d,"···",407+k*75,25,cx=490,c=color)
        d.polygon([(76,695),(606,695),(639,733),(44,733)],fill="#8899A6")
        mic(340,773,.42,True)
        d.text((42,820),"ÂM THANH KHÔNG PHÁT",font=font(19,True),fill=RED)
    elif i==1:
        # Close-up notification on abstract phone; animated message slide-in.
        d.rounded_rectangle((171,326,511,813),radius=36,fill=INK)
        d.rounded_rectangle((185,350,497,789),radius=25,fill="#F9F7F2")
        d.rounded_rectangle((285,335,397,344),radius=4,fill="#8998A5")
        center(d,"TIN NHẮN MỚI",398,23,color,cx=341)
        dy=int(38*max(0,1-t*2))
        d.rounded_rectangle((210,465+dy,472,637+dy),radius=18,fill="#FBE7C8")
        for j,line in enumerate(wrap("Anh ơi, không nghe thấy tiếng!",29,233,True)):
            center(d,line,495+dy+j*38,29,INK,cx=341)
        for k in range(3):
            y=713+int(5*math.sin(t*7+k))
            d.ellipse((307+k*27,y,319+k*27,y+12),fill=color)
    elif i==2:
        # Extreme close-up: highlight exact fictional mute control.
        d.rounded_rectangle((85,347,596,764),radius=26,fill="#DCEBE3")
        center(d,"ĐANG TẮT TIẾNG",391,30,RED)
        width=6+int(3*(1+math.sin(t*5)))
        d.rounded_rectangle((209,469,474,734),radius=36,fill="white",outline=RED,width=width)
        mic(341,591,1.4,True)
        d.line((500,456,461,493),fill=RED,width=7)
        d.polygon([(449,504),(478,500),(456,480)],fill=RED)
        center(d,"Kiểm tra nút micro",785,24,color)
    else:
        # Active audio meter and bouncing sound waves, no character loop.
        center(d,"ĐÃ BẬT ÂM THANH",344,31,color)
        d.rounded_rectangle((105,423,577,759),radius=26,fill="#E8DFF6")
        mic(199,575,.85,False)
        for k in range(11):
            v=25+int(110*(.5+.5*math.sin(t*7+k*.82)))
            d.rounded_rectangle((290+k*23,583-v//2,302+k*23,583+v//2),radius=6,fill=TEAL)
        center(d,"BÂY GIỜ MỚI NGHE RÕ!",785,24,color)
    d.text((42,871),"HƯ CẤU · HÌNH MINH HỌA TỰ VẼ",font=font(19,True),fill="#4D5F70")
    d.rounded_rectangle((37,917,644,1080),radius=21,fill=INK)
    lines=caption.split("\n") if caption else []
    assert len(lines)<=2
    for j,line in enumerate(lines):center(d,line,951+(2-len(lines))*17+j*42,28,"white")
    d.text((42,1104),"Giọng AI Anh Khôi",font=font(19),fill="#4D5F70")
    d.rounded_rectangle((42,1142,638,1156),radius=7,fill="#C8CED6")
    d.rounded_rectangle((42,1142,42+max(5,596*elapsed/DURATION),1156),radius=7,fill=color)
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
    assert abs(float(probe["format"]["duration"])-DURATION)<.08 and (v["width"],v["height"])==(720,1280)
    assert a_stream["codec_name"]=="aac"
    srt="\n".join(f"{i+1}\n{stamp(lo)} --> {stamp(hi)}\n{b}\n" for i,(lo,hi,b) in enumerate(cues))
    (a.out/(VID+".srt")).write_text(srt,encoding="utf8")
    m={"id":VID,"title":"Khi họp trực tuyến quên bật tiếng","caption":"Họp trực tuyến mà cả phòng im lặng? Chuyện vui hư cấu, hoạt hình tự vẽ, giọng AI Anh Khôi. #CongNghe #ChuyenVui","kind":"original_fiction_comedy","duration_seconds":DURATION,"voice_preset":"Anh Khôi","voice_sdk":"vieneu==3.7.1","voice_license_reference":"https://huggingface.co/pnnbao-ump/VieNeu-TTS-v3-Turbo#-usage-rights--licensing-faq","sha256":hashlib.sha256(final.read_bytes()).hexdigest(),"original_script":True,"original_vector_art":True,"third_party_audio_or_video":False,"caption_count":len(cues),"pacing":pacing,"decode":"PASS","publication_status":"RENDERED_NEEDS_INDEPENDENT_AUTOMATED_QA","human_audition":False,"agent_audition":False,"approved_for_publication":False,"approved_for_buffer":False,"art_provenance":"New first-party vector laptop, phone message, mute control and sound meter; original fictional script; no people or imported media","source_renderer_commit":"b1f310b246515a229297336bd2bdc4253eb2570a"}
    (a.out/(VID+".json")).write_text(json.dumps(m,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    print("LIFE_SHORT_RENDER_PASS",json.dumps(m,ensure_ascii=False),flush=True)
if __name__=="__main__":main()
