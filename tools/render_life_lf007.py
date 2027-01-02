"""LF007: original device animation, fictional print job, no borrowed media."""
import argparse, hashlib, json, math, subprocess, tempfile, wave
from pathlib import Path
from functools import lru_cache
import numpy as np
from PIL import Image,ImageDraw,ImageFont
W,H,FPS,RATE=720,1280,30,48000
VID="LF007"
DURATION=20
SCENES=[
 (5,"HAI BẢN HAY HAI MƯƠI?","Lan cần hai bản báo cáo, nhưng lại nhập nhầm hai mươi bản."),
 (5,"MÁY IN ĐANG CHẠY!","Vừa thấy giấy ra liên tục, Lan vội mở hàng đợi máy in."),
 (5,"DỪNG LỆNH IN NHẦM","Lan hủy lệnh in nhầm. May quá, không phải in cả chồng giấy!"),
 (5,"NHỚ KIỂM TRA SỐ BẢN","Từ hôm đó, Lan luôn nhìn số bản trước khi bấm in.")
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
    im=Image.new("RGB",(W,H),["#E8F1F9","#F8EDD8","#F7E3DE","#E7F2E9"][i]);d=ImageDraw.Draw(im)
    color=["#1C5788","#8D5D24","#9C3935","#23694F"][i]
    d.rectangle((0,0,W,105),fill=INK)
    d.text((42,33),"PC GIÁ TỐT · GÓC CÔNG NGHỆ",font=font(26,True),fill="white")
    d.text((42,132),"CHUYỆN VUI VĂN PHÒNG",font=font(25,True),fill=color)
    for j,line in enumerate(wrap(SCENES[i][1],37,590)):
        d.text((42,182+j*48),line,font=font(37,True),fill=INK)
    d.rounded_rectangle((36,290,646,846),radius=26,fill="white")
    if i==0:
        # Fictional print settings; no proprietary UI copy.
        d.rounded_rectangle((76,337,606,773),radius=23,fill="#D8EAF7")
        center(d,"LỆNH IN MẪU",373,29,color)
        d.rounded_rectangle((119,440,563,630),radius=18,fill="white")
        d.text((151,467),"Số bản",font=font(29,True),fill=INK)
        d.rounded_rectangle((326,497,519,578),radius=12,fill="#FCE1E0",outline=RED,width=5)
        center(d,"20",502,52,RED,cx=422)
        for j in range(4):
            d.line((129,664+j*14,311,664+j*14),fill="#88A1B5",width=4)
        d.rounded_rectangle((366,662,545,723),radius=10,fill=color)
        center(d,"IN",673,27,"white",cx=455)
        x=522+int(6*math.sin(t*5))
        d.polygon([(x,590),(x-22,628),(x-40,590)],fill=RED)
        center(d,"Dự định chỉ 2 bản",793,23,color)
    elif i==1:
        # Animated printer with several sheet illustrations, not recorded hardware.
        d.rounded_rectangle((88,450,598,713),radius=35,fill="#465D70")
        d.rounded_rectangle((138,494,548,641),radius=19,fill="#24384A")
        for j in range(5):
            shift=int(18*min(1,max(0,(t-j*.7)/.7)))
            y=418+11*j+shift
            d.rounded_rectangle((209+j*5,y,476+j*5,y+118),radius=5,fill="#FFFCF4",outline="#C5C7C2",width=2)
            for k in range(3):d.line((228+j*5,y+25+k*14,402+j*5,y+25+k*14),fill="#78909F",width=3)
        d.ellipse((503,659,526,682),fill="#68D4A0" if int(t*4)%2 else "#2C9B7B")
        d.rounded_rectangle((86,754,598,815),radius=16,fill="#F8EDD8")
        center(d,"MÁY IN ĐANG XỬ LÝ",767,25,color)
    elif i==2:
        # Different close-up of abstract job list and cancel action.
        center(d,"HÀNG ĐỢI IN MẪU",356,29,color)
        d.rounded_rectangle((83,419,598,707),radius=20,fill="#F9E9E8")
        d.rounded_rectangle((108,449,572,574),radius=10,fill="white")
        d.text((129,473),"Báo cáo_demo.pdf",font=font(24,True),fill=INK)
        d.text((129,518),"20 bản · Đang xử lý",font=font(21),fill=RED)
        x=int(3*math.sin(t*8))
        d.rounded_rectangle((199-x,601-x,482+x,674+x),radius=14,fill="white",outline=RED,width=6)
        center(d,"HỦY LỆNH IN",620,29,RED)
        center(d,"Chỉ hủy tác vụ đã chọn",767,22,color)
    else:
        # New final shot: two sheet icons, count corrected, animated green tick.
        center(d,"KIỂM TRA TRƯỚC KHI IN",347,28,color)
        for k in range(2):
            x=140+k*215;y=421+int(4*math.sin(t*3+k))
            d.rounded_rectangle((x,y,x+177,y+239),radius=10,fill="#F8FCF9",outline="#95B5A6",width=4)
            for j in range(5):d.line((x+26,y+49+j*26,x+149,y+49+j*26),fill="#7EAB9A",width=4)
        d.rounded_rectangle((210,715,472,805),radius=17,fill="#D0E9DA")
        center(d,"2 BẢN",730,39,color)
        d.line((495,751,513,771,546,728),fill=TEAL,width=10,joint="curve")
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
    m={"id":VID,"title":"Hài công sở: in hai bản thành hai mươi","caption":"Hai bản hay hai mươi bản? Kiểm tra số bản in! Hư cấu, hoạt hình tự vẽ, giọng AI Anh Khôi. #MayIn #ChuyenVui","kind":"original_fiction_comedy","duration_seconds":DURATION,"voice_preset":"Anh Khôi","voice_sdk":"vieneu==3.7.1","voice_license_reference":"https://huggingface.co/pnnbao-ump/VieNeu-TTS-v3-Turbo#-usage-rights--licensing-faq","sha256":hashlib.sha256(final.read_bytes()).hexdigest(),"original_script":True,"original_vector_art":True,"third_party_audio_or_video":False,"caption_count":len(cues),"pacing":pacing,"decode":"PASS","publication_status":"RENDERED_NEEDS_INDEPENDENT_AUTOMATED_QA","human_audition":False,"agent_audition":False,"approved_for_publication":False,"approved_for_buffer":False,"art_provenance":"New first-party vector print settings, animated printer, job list and count correction; original fictional script; no people or imported media","source_renderer_commit":"b1f310b246515a229297336bd2bdc4253eb2570a"}
    (a.out/(VID+".json")).write_text(json.dumps(m,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    print("LIFE_SHORT_RENDER_PASS",json.dumps(m,ensure_ascii=False),flush=True)
if __name__=="__main__":main()
