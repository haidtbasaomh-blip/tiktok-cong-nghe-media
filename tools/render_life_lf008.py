"""LF008: original device animation, fictional version-naming mistake, no borrowed media."""
import argparse, hashlib, json, math, subprocess, tempfile, wave
from pathlib import Path
from functools import lru_cache
import numpy as np
from PIL import Image,ImageDraw,ImageFont
W,H,FPS,RATE=720,1280,30,48000
VID="LF008"
DURATION=20
SCENES=[
 (5,"BẢN CUỐI NÀO MỚI ĐÚNG?","Huy lưu ba bản báo cáo, bản nào cũng đặt tên bản cuối."),
 (5,"ĐẾN LÚC PHẢI GỬI","Huy mở từng bản mà vẫn không biết đâu là bản mới."),
 (5,"ĐẶT TÊN CÓ PHIÊN BẢN","Bạn nhắc: thêm ngày và số phiên bản ngay trong tên tệp."),
 (5,"BẢN MỚI NHÌN LÀ BIẾT","Từ đó Huy biết bản nào cần gửi, không còn nhầm nữa!")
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
    im=Image.new("RGB",(W,H),["#E8EFF8","#F6E5D9","#E7F3EE","#EEE7F7"][i]);d=ImageDraw.Draw(im)
    color=["#1C5788","#8D5D24","#23694F","#624A92"][i]
    d.rectangle((0,0,W,105),fill=INK)
    d.text((42,33),"PC GIÁ TỐT · GÓC CÔNG NGHỆ",font=font(26,True),fill="white")
    d.text((42,132),"CHUYỆN VUI VĂN PHÒNG",font=font(25,True),fill=color)
    for j,line in enumerate(wrap(SCENES[i][1],37,590)):
        d.text((42,182+j*48),line,font=font(37,True),fill=INK)
    d.rounded_rectangle((36,290,646,846),radius=26,fill="white")
    def sheet(x,y,w,h,c):
        d.polygon([(x,y),(x+w-34,y),(x+w,y+34),(x+w,y+h),(x,y+h)],fill="#FAFCFF",outline=c,width=4)
        d.polygon([(x+w-34,y),(x+w-34,y+34),(x+w,y+34)],fill="#CEE0E8")
        for k in range(3):d.line((x+15,y+55+k*21,x+w-15,y+55+k*21),fill=c,width=3)
    if i==0:
        # Separate staggered file cards, visibly different filenames.
        for k,label in enumerate(("Bản cuối","Bản cuối (2)","Bản cuối mới")):
            y=362+k*150+int(4*math.sin(t*4+k))
            d.rounded_rectangle((86,y,598,y+125),radius=18,fill="#DFEBF7")
            sheet(113,y+14,72,94,color)
            d.text((211,y+43),label,font=font(30,True),fill=INK)
        center(d,"Tất cả đều là báo cáo",814,20,color)
    elif i==1:
        # A magnification lens follows three identical-looking document previews.
        for k in range(3):
            x=94+k*178
            sheet(x,428,135,198,color)
            center(d,["Ngày nào?","Bản nào?","Bản mới?"][k],652,20,color,cx=x+67)
        cx=162+int(178*min(2,t*.55));cy=526
        d.ellipse((cx-56,cy-56,cx+56,cy+56),outline=RED,width=8)
        d.line((cx+42,cy+42,cx+86,cy+92),fill=RED,width=10)
        center(d,"MỞ TỪNG BẢN THẬT MẤT CÔNG",756,22,color)
    elif i==2:
        center(d,"TÊN TỆP MẪU",357,27,color)
        d.rounded_rectangle((80,429,600,686),radius=20,fill="#DDEFE6")
        center(d,"BaoCao_",452,35,INK)
        d.rounded_rectangle((105,507,575,574),radius=12,fill="white",outline=RED,width=5+int(2*(1+math.sin(t*4))))
        center(d,"2027-01-02",514,39,RED)
        center(d,"_v03.pdf",605,39,INK)
        center(d,"Ngày + phiên bản",758,25,color)
    else:
        # Stack of distinct versions; only selected most recent icon is highlighted.
        for k,label in enumerate(("01-01 · v01","02-01 · v02","02-01 · v03")):
            y=344+k*151
            d.rounded_rectangle((83,y,598,y+126),radius=15,fill="#E0D9EE" if k<2 else "#D1EBDD",outline=TEAL if k==2 else None,width=4)
            sheet(111,y+14,72,95,color)
            d.text((209,y+43),label,font=font(28,True),fill=INK)
            if k==2:
                h=int(3*math.sin(t*5))
                d.line((511, y+59+h,529,y+77+h,560,y+39+h),fill=TEAL,width=9,joint="curve")
        center(d,"CHỌN ĐÚNG BẢN ĐÃ KIỂM TRA",813,20,color)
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
    m={"id":VID,"title":"Hài công sở: bản cuối nào mới đúng?","caption":"Bản cuối nào mới đúng? Đặt tên tệp có ngày, phiên bản. Hư cấu, hoạt hình tự vẽ, giọng AI Anh Khôi. #MeoMayTinh #ChuyenVui","kind":"original_fiction_comedy","duration_seconds":DURATION,"voice_preset":"Anh Khôi","voice_sdk":"vieneu==3.7.1","voice_license_reference":"https://huggingface.co/pnnbao-ump/VieNeu-TTS-v3-Turbo#-usage-rights--licensing-faq","sha256":hashlib.sha256(final.read_bytes()).hexdigest(),"original_script":True,"original_vector_art":True,"third_party_audio_or_video":False,"caption_count":len(cues),"pacing":pacing,"decode":"PASS","publication_status":"RENDERED_NEEDS_INDEPENDENT_AUTOMATED_QA","human_audition":False,"agent_audition":False,"approved_for_publication":False,"approved_for_buffer":False,"art_provenance":"New first-party vector file cards, moving search lens, filename decomposition and version list; original fictional script; no people or imported media","source_renderer_commit":"b1f310b246515a229297336bd2bdc4253eb2570a"}
    (a.out/(VID+".json")).write_text(json.dumps(m,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    print("LIFE_SHORT_RENDER_PASS",json.dumps(m,ensure_ascii=False),flush=True)
if __name__=="__main__":main()
