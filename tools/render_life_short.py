"""Original 18-second fictional cartoon. No borrowed video, music or sound."""
import argparse, hashlib, json, math, subprocess, tempfile, wave
from pathlib import Path
from functools import lru_cache
import numpy as np
from PIL import Image,ImageDraw,ImageFont
W,H,FPS,RATE=720,1280,30,48000
VID="LF005"
DURATION=18
SCENES=[
 (4,"MẬT KHẨU LẠI SAI?","Bình nhập mật khẩu. Máy cứ báo sai!"),
 (4,"KHOAN ĐỔ LỖI CHO MÁY!","Bình định gọi thợ. Bạn chỉ xuống bàn phím."),
 (5,"PHÍM VIẾT HOA ĐANG BẬT!","À, phím viết hoa đang bật! Đèn vẫn sáng."),
 (5,"KIỂM TRA BÀN PHÍM TRƯỚC!","Bình tắt phím viết hoa rồi nhập lại. Máy vẫn bình thường! Kiểm tra bàn phím trước khi nhờ thợ nhé!")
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
    im=Image.new("RGB",(W,H),"#F7F0E5");d=ImageDraw.Draw(im)
    d.rectangle((0,0,720,105),fill=INK)
    d.text((38,30),"GÓC CÔNG NGHỆ TIỆN ÍCH",font=font(27,True),fill="white")
    d.text((42,131),"CHUYỆN VUI · BÀN PHÍM",font=font(24,True),fill=TEAL)
    for j,line in enumerate(wrap(SCENES[i][1],38,590)):
        d.text((42,177+j*47),line,font=font(38,True),fill=INK)
    d.rounded_rectangle((36,280,646,855),radius=24,fill="#DCECF0")
    # Fictional login panel. Only vector dots, no real credentials or app UI.
    d.rounded_rectangle((83,311,601,557),radius=16,fill=INK)
    d.rounded_rectangle((97,325,587,542),radius=7,fill="#F7FCFD")
    center(d,"TÀI KHOẢN MẪU",344,23,TEAL)
    d.rounded_rectangle((144,391,542,441),radius=8,outline="#71909D",width=3)
    for x in range(184,505,40):d.ellipse((x,411,x+10,421),fill=INK)
    center(d,"HÃY KIỂM TRA LẠI" if i<3 else "VÍ DỤ HƯ CẤU",469,23,RED if i<3 else TEAL)
    d.rectangle((326,558,356,582),fill=INK)
    d.rounded_rectangle((263,580,420,592),radius=6,fill=INK)
    # Own animated keyboard, English key labels shown clearly.
    d.rounded_rectangle((73,620,610,768),radius=17,fill="#516576",outline=INK,width=4)
    for row in range(3):
        for col in range(8):
            px=181+col*49;py=638+row*36
            d.rounded_rectangle((px,py,px+40,py+28),radius=4,fill="#EFF5F7")
    d.rounded_rectangle((85,675,169,729),radius=7,fill="#E6A548" if i<3 else "#F5F7F8",outline=INK,width=2)
    center(d,"Caps",679,17,INK,cx=127);center(d,"Lock",700,17,INK,cx=127)
    d.ellipse((107,643,123,659),fill="#F8BA4D" if i<3 else "#78919B")
    if i>=2:
        d.rounded_rectangle((79,636,175,735),radius=9,outline=RED,width=5)
        d.line((276,795,185,730),fill=RED,width=5)
    # An original bouncing face reacts; no borrowed media or brand assets.
    x=554;y=806+int(3*math.sin(t*5))
    d.ellipse((x-34,y-34,x+34,y+34),fill=SKIN,outline=INK,width=2)
    for ex in (-13,13):d.ellipse((x+ex-3,y-8,x+ex+3,y-2),fill=INK)
    if i==3:d.arc((x-17,y-1,x+17,y+22),0,180,fill="#9E4B3D",width=4)
    else:d.ellipse((x-5,y+8,x+5,y+21),fill="#9E4B3D")
    center(d,["Sao lại sai?","Nhìn bàn phím kìa!","Đèn viết hoa đang sáng!","À! Đỡ phải gọi thợ!"][i],794,22,cx=282)
    d.text((42,877),"HƯ CẤU · GIAO DIỆN MÔ PHỎNG · DỮ LIỆU GIẢ",font=font(17,True),fill="#5D6C78")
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
    assert abs(float(probe["format"]["duration"])-18)<.08 and (v["width"],v["height"])==(720,1280)
    assert a_stream["codec_name"]=="aac"
    srt="\n".join(f"{i+1}\n{stamp(lo)} --> {stamp(hi)}\n{b}\n" for i,(lo,hi,b) in enumerate(cues))
    (a.out/(VID+".srt")).write_text(srt,encoding="utf8")
    m={"id":VID,"title":"Tưởng quên mật khẩu vì bật phím viết hoa","caption":"Tưởng quên mật khẩu, nhìn lại đèn Caps Lock! Chuyện vui hư cấu, hoạt hình tự vẽ, giọng AI Anh Khôi. #CongNghe #ChuyenVui","kind":"original_fiction_comedy","duration_seconds":18,"voice_preset":"Anh Khôi","voice_sdk":"vieneu==3.7.1","voice_license_reference":"https://huggingface.co/pnnbao-ump/VieNeu-TTS-v3-Turbo#-usage-rights--licensing-faq","sha256":hashlib.sha256(final.read_bytes()).hexdigest(),"original_script":True,"original_vector_art":True,"third_party_audio_or_video":False,"caption_count":len(cues),"pacing":pacing,"decode":"PASS","publication_status":"RENDERED_NEEDS_INDEPENDENT_AUTOMATED_QA","human_audition":False,"agent_audition":False,"approved_for_publication":False,"approved_for_buffer":False,"art_provenance":"First-party adaptation of own LF002 vector room/character renderer; new first-party fictional login panel, keyboard/Caps Lock light animation and LF005 script","source_renderer_commit":"0cd6a81d1d0e0890e07a40d07e1688134d4cf91a"}
    (a.out/(VID+".json")).write_text(json.dumps(m,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    print("LIFE_SHORT_RENDER_PASS",json.dumps(m,ensure_ascii=False),flush=True)
if __name__=="__main__":main()
