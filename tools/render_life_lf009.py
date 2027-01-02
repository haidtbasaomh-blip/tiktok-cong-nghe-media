"""LF009: original device animation, fictional missing-attachment mistake, no borrowed media."""
import argparse, hashlib, json, math, subprocess, tempfile, wave
from pathlib import Path
from functools import lru_cache
import numpy as np
from PIL import Image,ImageDraw,ImageFont
W,H,FPS,RATE=720,1280,30,48000
VID="LF009"
DURATION=20
SCENES=[
 (5,"GỬI THƯ XONG MỚI NHỚ","Gửi thư xong, mới nhớ quên đính kèm tài liệu."),
 (5,"TÀI LIỆU ĐÂU RỒI?","Bên kia hỏi: tài liệu đâu? Thế là phải gửi lại."),
 (5,"NHỚ KIỂM TRA TÀI LIỆU","Trước khi gửi, nhớ nhìn tên tài liệu đã đính kèm."),
 (5,"KIỂM TRA RỒI MỚI GỬI","Kiểm tra một lần, khỏi mất công gửi thêm lần nữa.")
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
    def envelope(cx,cy,w,h,filled):
        l=cx-w//2;r=cx+w//2;top=cy-h//2;b=cy+h//2
        d.rounded_rectangle((l,top,r,b),radius=19,fill=filled,outline=color,width=5)
        d.line((l+12,top+18,cx,cy+10,r-12,top+18),fill=color,width=5)
    if i==0:
        # Fictional compose panel, not a copy of a product.
        d.rounded_rectangle((79,339,603,775),radius=23,fill="#DCEAF9")
        center(d,"THƯ MẪU",367,27,color)
        for k,w in enumerate((380,295,340)):
            d.rounded_rectangle((122,430+k*49,122+w,447+k*49),radius=8,fill="#9CBBD7")
        d.rounded_rectangle((115,597,568,663),radius=12,fill="#FCE0E1",outline=RED,width=5)
        center(d,"Chưa đính kèm",610,26,RED)
        x=int(27*min(1,t/2))
        envelope(340+x,716,116,74,"#F8FBFF")
        d.line((420+x,716,481+x,716),fill=color,width=5)
        d.polygon([(492+x,716),(471+x,705),(471+x,727)],fill=color)
        center(d,"ĐÃ GỬI!",790,23,color)
    elif i==1:
        # Close-up reply bubble slides into view, separate composition.
        envelope(340,430,210,130,"#FCF2E4")
        y=540+int(25*max(0,1-t*2))
        d.rounded_rectangle((85,y,599,y+155),radius=28,fill="#F5DEBD")
        d.polygon([(145,y+150),(180,y+186),(204,y+150)],fill="#F5DEBD")
        center(d,"Tài liệu đâu rồi?",y+52,33,color)
        for k in range(3):
            yy=773+int(5*math.sin(t*6+k))
            d.ellipse((306+k*27,yy,318+k*27,yy+12),fill=color)
    elif i==2:
        # Fictional attachment card; explicit exact target marked red.
        center(d,"KIỂM TRA TRƯỚC KHI GỬI",355,25,color)
        d.rounded_rectangle((91,426,590,740),radius=22,fill="#DCEDE5")
        d.rounded_rectangle((126,485,556,630),radius=17,fill="white",outline=RED,width=5+int(2*(1+math.sin(t*5))))
        d.line((150,509,150,591,207,591,207,509,150,509),fill=color,width=4)
        for k in range(3):d.line((163,534+k*13,193,534+k*13),fill=color,width=3)
        d.text((225,521),"BaoCao_demo.pdf",font=font(25,True),fill=INK)
        d.text((225,568),"Đã đính kèm",font=font(21),fill=TEAL)
        d.line((480,650,520,650,520,680),fill=RED,width=6)
        d.polygon([(480,650),(499,639),(499,661)],fill=RED)
        center(d,"Nhìn đúng tên tài liệu",782,23,color)
    else:
        # Checklist and send animation on a new camera angle.
        center(d,"KIỂM TRA NHANH",351,29,color)
        for k,lab in enumerate(("Đúng người nhận","Đúng tài liệu","Đã đính kèm")):
            yy=418+k*105
            d.rounded_rectangle((97,yy,583,yy+84),radius=16,fill="#E1D9F1")
            d.text((160,yy+27),lab,font=font(27,True),fill=INK)
            if t>k*.45:
                d.line((115,yy+42,127,yy+55,144,yy+30),fill=TEAL,width=7,joint="curve")
        d.rounded_rectangle((220,751,464,816),radius=16,fill=TEAL)
        center(d,"GỬI",762,28,"white")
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
    critical=(("đính kèm","tài liệu"),("tài liệu","gửi lại"),("tài liệu","đính kèm"),("kiểm tra","gửi thêm"))[scene]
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
    m={"id":VID,"title":"Hài công sở: gửi thư quên đính kèm","caption":"Gửi thư xong mới nhớ quên tài liệu? Kiểm tra đính kèm trước khi gửi. Hư cấu, hoạt hình tự vẽ, giọng AI Anh Khôi. #CongNghe #ChuyenVui","kind":"original_fiction_comedy","duration_seconds":DURATION,"voice_preset":"Anh Khôi","voice_sdk":"vieneu==3.7.1","voice_license_reference":"https://huggingface.co/pnnbao-ump/VieNeu-TTS-v3-Turbo#-usage-rights--licensing-faq","sha256":hashlib.sha256(final.read_bytes()).hexdigest(),"original_script":True,"original_vector_art":True,"third_party_audio_or_video":False,"caption_count":len(cues),"pacing":pacing,"decode":"PASS","publication_status":"RENDERED_NEEDS_INDEPENDENT_AUTOMATED_QA","human_audition":False,"agent_audition":False,"approved_for_publication":False,"approved_for_buffer":False,"art_provenance":"New first-party vector compose panel, envelope, reply bubble, attachment card and checklist; original fictional script; no people or imported media","source_renderer_commit":"b1f310b246515a229297336bd2bdc4253eb2570a"}
    (a.out/(VID+".json")).write_text(json.dumps(m,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    print("LIFE_SHORT_RENDER_PASS",json.dumps(m,ensure_ascii=False),flush=True)
if __name__=="__main__":main()
