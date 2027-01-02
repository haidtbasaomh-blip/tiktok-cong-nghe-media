"""LF012: original device animation, fictional zoom mistake, no borrowed media."""
import argparse, hashlib, json, math, subprocess, tempfile, wave
from pathlib import Path
from functools import lru_cache
import numpy as np
from PIL import Image,ImageDraw,ImageFont
W,H,FPS,RATE=720,1280,30,48000
VID="LF012"
DURATION=20
SCENES=[
    (5,"SAO CHỮ TO THẾ?","Chữ trên trang này bỗng to quá."),
    (5,"HÓA RA ĐÃ PHÓNG TO","Hóa ra mình đã phóng to."),
    (5,"KIỂM TRA MỨC THU PHÓNG","Kiểm tra mức thu phóng."),
    (5,"ĐỌC DỄ HƠN RỒI","Chữ vừa mắt, đọc dễ hơn.")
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
    im=Image.new("RGB",(W,H),["#E6EFF9","#F9EEE1","#E3F1ED","#EEE8F6"][i]);d=ImageDraw.Draw(im)
    color=["#155D91","#9A602B","#266A53","#5A4385"][i]
    d.rectangle((0,0,W,105),fill=INK)
    d.text((42,33),"PC GIÁ TỐT · GÓC CÔNG NGHỆ",font=font(26,True),fill="white")
    d.text((42,132),"CHUYỆN VUI VĂN PHÒNG",font=font(25,True),fill=color)
    for j,line in enumerate(wrap(SCENES[i][1],37,590)):
        d.text((42,182+j*48),line,font=font(37,True),fill=INK)
    d.rounded_rectangle((36,290,646,846),radius=26,fill="white")
    def page(x,y,w,h):
        d.rounded_rectangle((x,y,x+w,y+h),radius=24,fill="#F0F5F8",outline=color,width=5)
        d.rounded_rectangle((x+16,y+16,x+w-16,y+55),radius=10,fill="#BCD1DA")
        for k in range(3):d.ellipse((x+30+k*27,y+29,x+43+k*27,y+42),fill=color)
    if i==0:
        page(76,335,527,452)
        d.rounded_rectangle((98,421,581,560),radius=10,fill="#F7DFDF")
        center(d,"CHỮ TO",459,65,RED)
        for k in range(3):
            ww=425-k*40
            d.rounded_rectangle((109,600+k*49,109+ww,627+k*49),radius=10,fill="#9FBAC7")
        d.rounded_rectangle((548,411,570,748),radius=9,fill="#B8C5CC")
        d.rounded_rectangle((548,423+int(90*min(t/3,1)),570,500+int(90*min(t/3,1))),radius=9,fill=color)
        center(d,"Nội dung mẫu",792,23,color)
    elif i==1:
        cx=335+int(18*math.sin(t*2));cy=530
        d.ellipse((cx-153,cy-153,cx+153,cy+153),fill="#E9D9F4",outline=color,width=12)
        d.line((cx+110,cy+110,cx+226,cy+226),fill=color,width=24)
        center(d,"A",435,130,color,cx=cx)
        d.rounded_rectangle((95,750,585,810),radius=18,fill="#FCE0DF",outline=RED,width=5)
        center(d,"MỨC PHÓNG LỚN",762,26,RED)
    elif i==2:
        center(d,"MỨC THU PHÓNG MẪU",357,26,color)
        d.rounded_rectangle((96,455,585,690),radius=24,fill="#DCEDE5")
        d.rounded_rectangle((123,514,226,620),radius=20,fill="white",outline=RED,width=7)
        d.rounded_rectangle((455,514,558,620),radius=20,fill="white")
        d.line((150,567,200,567),fill=RED,width=8)
        d.line((480,567,531,567),fill=color,width=8);d.line((505,542,505,593),fill=color,width=8)
        percent=150-int(50*min(t/2.2,1))
        center(d,str(percent)+"%",540,48,INK)
        center(d,"Giảm nếu chữ quá lớn",772,26,color)
    else:
        page(85,343,511,448)
        center(d,"BẢNG TIN MẪU",425,30,color)
        for k in range(5):
            d.rounded_rectangle((122,488+k*44,540-(k%2)*55,509+k*44),radius=7,fill="#A5C7B8")
        d.line((469,735,491,756,532,704),fill=TEAL,width=10,joint="curve")
        center(d,"DỄ ĐỌC HƠN",798,24,TEAL)
    d.text((42,871),"HƯ CẤU · HÌNH MINH HỌA TỰ VẼ",font=font(19,True),fill="#4D5F70")
    d.rounded_rectangle((37,917,644,1080),radius=21,fill=INK)
    lines=caption.split("\n") if caption else []
    assert len(lines)<=2
    for j,line in enumerate(lines):center(d,line,951+(2-len(lines))*17+j*42,28,"white")
    d.text((42,1104),"Giọng AI Anh Khôi",font=font(19),fill="#4D5F70")
    d.rounded_rectangle((42,1142,638,1156),radius=7,fill="#C8CED6")
    d.rounded_rectangle((42,1142,42+max(5,596*elapsed/DURATION),1156),radius=7,fill=color)
    return im
def voice(model,line,seconds,temperature=.65):
    s=np.asarray(model.infer(line,voice="Anh Khôi",temperature=temperature),dtype="<f4").reshape(-1)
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
def select_voice(model,asr,seconds,text,scene,out):
    """One retake per rejected cue; archive exact PCM chosen, never regenerate a passed cue."""
    import re,difflib
    evidence=[]
    words=lambda x:re.findall(r"\w+",x.casefold())
    critical=(("chữ","to quá"),("phóng to",),("thu phóng",),("đọc dễ hơn",))[scene]
    for attempt,temperature in enumerate((.65,.45),1):
        try:
            sample,tempo=voice(model,text,seconds,temperature=temperature)
            # Encode same quantized mono and exact silence layout used in final export.
            padded=np.zeros(seconds*RATE,dtype=np.float32)
            offset=int(.12*RATE);padded[offset:offset+len(sample)]=sample
            pcm=(np.clip(padded,-.95,.95)*32767).astype("<i2")
            raw=pcm.tobytes()
            wav=out/f"cue-{scene+1}-{attempt}.wav"
            with wave.open(str(wav),"wb") as f:
                f.setparams((1,2,RATE,0,"NONE",""));f.writeframes(raw)
            aac=out/f"cue-{scene+1}-{attempt}.m4a"
            subprocess.run(["ffmpeg","-v","error","-y","-i",str(wav),"-c:a","aac","-b:a","128k",str(aac)],check=True)
            pcm16=np.frombuffer(subprocess.check_output(["ffmpeg","-v","error","-i",str(aac),"-ac","1","-ar","16000","-f","f32le","-"]),dtype="<f4").copy()
            seg,_=asr.transcribe(pcm16,language="vi",beam_size=5,vad_filter=False,condition_on_previous_text=False)
            transcript=" ".join(x.text for x in seg).strip()
            score=difflib.SequenceMatcher(None,words(text),words(transcript),autojunk=False).ratio()
            passed=score>=.95 and all(k in transcript.casefold() for k in critical)
            row={"scene":scene,"attempt":attempt,"expected":text,"transcript":transcript,"similarity":round(score,4),"critical_words":list(critical),"pass":passed,"wave_sha256":hashlib.sha256(wav.read_bytes()).hexdigest(),"pcm_sha256":hashlib.sha256(raw).hexdigest(),"voice_seconds":len(sample)/RATE}
            evidence.append(row)
            print("VOICE_PREFLIGHT",json.dumps(row,ensure_ascii=False),flush=True)
            (out/f"cue-{scene+1}-evidence.json").write_text(json.dumps(evidence,ensure_ascii=False,indent=2)+"\n")
            if passed:
                return sample,tempo,evidence
        except Exception as e:
            row={"scene":scene,"attempt":attempt,"pass":False,"error":type(e).__name__+": "+str(e)[:250]}
            evidence.append(row)
            print("VOICE_PREFLIGHT_ERROR",json.dumps(row,ensure_ascii=False),flush=True)
            (out/f"cue-{scene+1}-evidence.json").write_text(json.dumps(evidence,ensure_ascii=False,indent=2)+"\n")
    raise ValueError("VOICE_PREFLIGHT_HOLD_CUE_"+str(scene+1))
def stamp(t):
    ms=round(t*1000);h,ms=divmod(ms,3600000);m,ms=divmod(ms,60000);s,ms=divmod(ms,1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"
def main():
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);p.add_argument("--preview-only",action="store_true");a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    for i in range(len(SCENES)):frame(i,1.5,1.5).save(a.out/f"scene-{i+1}.jpg",quality=88)
    if a.preview_only:return
    from vieneu import Vieneu
    model=Vieneu(precision="int8")
    from faster_whisper import WhisperModel
    asr=WhisperModel("medium",device="cpu",compute_type="int8",cpu_threads=2)
    voice_evidence=[]
    sound=np.zeros(DURATION*RATE,dtype=np.float32);cues=[];pacing=[];elapsed=0
    for i,(seconds,_,text) in enumerate(SCENES):
        s,tempo,proof=select_voice(model,asr,seconds,text,i,a.out)
        voice_evidence.extend(proof)
        offset=int((elapsed+.12)*RATE);sound[offset:offset+len(s)]=s
        lines=wrap(text,28,550);blocks=["\n".join(lines[j:j+2]) for j in range(0,len(lines),2)]
        weights=[len(b) for b in blocks];start=offset/RATE;end=(offset+len(s))/RATE;at=start
        for j,b in enumerate(blocks):
            nxt=end if j==len(blocks)-1 else at+(end-start)*weights[j]/sum(weights);cues.append((at,nxt,b));at=nxt
        pacing.append({"scene":i,"start":elapsed,"duration":seconds,"line":text,"voice_seconds":len(s)/RATE,"tempo":tempo});elapsed+=seconds
        print("VOICE_SCENE",VID,i,flush=True)
    (a.out/"voice-preflight.json").write_text(json.dumps({"all_cues_pass":True,"attempts":voice_evidence,"method":"before-render cue AAC PCM ASR, preserve passed original waveform; no human audition"},ensure_ascii=False,indent=2)+"\n")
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
    m={"id":VID,"title":"Hài văn phòng: chữ trên web bỗng quá to","caption":"Chữ trên web bỗng to quá? Kiểm tra mức thu phóng của trang. Hư cấu, hoạt hình tự vẽ, giọng AI Anh Khôi. #CongNghe #ChuyenVui","kind":"original_fiction_comedy","duration_seconds":DURATION,"voice_preset":"Anh Khôi","voice_sdk":"vieneu==3.7.1","voice_license_reference":"https://huggingface.co/pnnbao-ump/VieNeu-TTS-v3-Turbo#-usage-rights--licensing-faq","sha256":hashlib.sha256(final.read_bytes()).hexdigest(),"original_script":True,"original_vector_art":True,"third_party_audio_or_video":False,"caption_count":len(cues),"pacing":pacing,"decode":"PASS","publication_status":"RENDERED_NEEDS_INDEPENDENT_AUTOMATED_QA","human_audition":False,"agent_audition":False,"approved_for_publication":False,"approved_for_buffer":False,"art_provenance":"Original fictional web page, magnifier, abstract zoom controls, readable page; no proprietary browser UI","source_renderer_commit":"44f3372f37f47d07b85d4e52430a6cbe5beb04dc"}
    (a.out/(VID+".json")).write_text(json.dumps(m,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    print("LIFE_SHORT_RENDER_PASS",json.dumps(m,ensure_ascii=False),flush=True)
if __name__=="__main__":main()
