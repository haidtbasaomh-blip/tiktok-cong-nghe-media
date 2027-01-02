"""Review-only native Calc MIN/MAX video. No publisher or credentials."""
import hashlib,json,subprocess,wave,math
from pathlib import Path
from difflib import SequenceMatcher
from PIL import Image,ImageDraw,ImageFont
from faster_whisper import WhisperModel
from vieneu import Vieneu
import render_axibo_narration as tts
from verify_axibo_narration import decode_for_asr,tokens

SRC=Path("min-max-price-native-capture")
OUT=Path("min-max-price-review")
CUES=[
 ("Tìm giá thấp nhất và cao nhất","Bảng giá 5 sản phẩm","Cần tìm giá thấp nhất và cao nhất trong bảng? Hãy thử trên dữ liệu mẫu.",[(36,143,300,205)]),
 ("Chọn vùng giá","B2:B6","Chọn vùng chứa các mức giá, bỏ dòng tiêu đề.",[(164,176,171,172)]),
 ("Tìm giá thấp nhất","=MIN(B2:B6)  •  50","Nhập công thức tìm giá thấp nhất như trên màn hình, rồi nhấn Enter.",[(230,97,410,22),(522,176,116,34)]),
 ("Tìm giá cao nhất","=MAX(B2:B6)  •  150","Tiếp theo nhập công thức tìm giá cao nhất cho cùng vùng dữ liệu.",[(230,97,410,22),(522,211,116,34)]),
 ("Tính mức chênh lệch","=E3-E2  •  100","Lấy giá cao nhất trừ giá thấp nhất để biết mức chênh lệch.",[(230,97,410,22),(522,245,116,34)]),
 ("Thay đổi giá","B6: 50 → 200","Thay một mức giá trong bảng, rồi nhấn Enter để xác nhận.",[(164,310,171,38)]),
 ("Kết quả tự cập nhật","Thấp 80  •  Cao 200  •  Chênh 120","Quan sát ba kết quả tự cập nhật. Bạn không cần nhập lại công thức.",[(522,176,116,104)]),
]
STAGES=["01_fixture","02_select_range","03_min","04_max","05_gap","06_edit","07_recalculated"]
D=8
FONT="/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
BOLD="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
def cmd(*a,**kw): return subprocess.run(a,check=True,**kw)
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def dur(p): return float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","default=nw=1:nk=1",str(p)],text=True))
def score(recognizer, audio, line):
    segments,_=recognizer.transcribe(str(audio) if isinstance(audio,Path) else audio,language="vi",beam_size=5,condition_on_previous_text=False)
    got=" ".join(s.text.strip() for s in segments)
    return got,round(SequenceMatcher(None,tokens(line),tokens(got),autojunk=False).ratio(),4)
def wrap(d,s,f,maxw):
    lines=[];l=""
    for x in s.split():
        nxt=(l+" "+x).strip()
        if d.textlength(nxt,font=f)>maxw and l: lines.append(l);l=x
        else:l=nxt
    return lines+[l]
def background(i, cue):
    title,pill,line,_=cue
    im=Image.new("RGB",(720,1280),"#10233a");d=ImageDraw.Draw(im)
    d.rectangle((0,0,720,120),fill="#0d1b2b")
    d.text((30,22),"PC GIÁ TỐT",font=ImageFont.truetype(BOLD,36),fill="#b7f2da")
    d.text((30,75),"THỦ THUẬT BẢNG TÍNH",font=ImageFont.truetype(FONT,22),fill="#d5e8e6")
    f=ImageFont.truetype(BOLD,36)
    for k,l in enumerate(wrap(d,title,f,660)):d.text((30,140+k*44),l,font=f,fill="#ffffff")
    d.rounded_rectangle((14,246,706,681),radius=14,fill="#ffffff")
    d.text((30,700),"QUAY MÀN HÌNH THẬT · LIBREOFFICE CALC",font=ImageFont.truetype(BOLD,20),fill="#b7f2da")
    d.rounded_rectangle((24,752,696,845),radius=16,fill="#234765")
    f=ImageFont.truetype(BOLD,29)
    for k,l in enumerate(wrap(d,pill,f,642)): d.text((42,769+k*34),l,font=f,fill="#f7fbff")
    f=ImageFont.truetype(FONT,30)
    for k,l in enumerate(wrap(d,line,f,660)): d.text((30,900+k*39),l,font=f,fill="#ffffff")
    d.text((30,1152),"Giọng AI Anh Khôi · Dữ liệu mẫu",font=ImageFont.truetype(FONT,23),fill="#c2d8e4")
    d.rounded_rectangle((30,1215,690,1227),radius=5,fill="#3f5869")
    d.rounded_rectangle((30,1215,30+int(660*(i+1)/len(CUES)),1227),radius=5,fill="#78e0ad")
    p=OUT/f"bg-{i+1}.png";im.save(p);return p
def main():
    OUT.mkdir(exist_ok=True)
    ev=json.loads((SRC/"evidence.json").read_text())
    raw=SRC/"actual-min-max-price-screen.mp4"
    assert ev["capture"]=="PASS" and ev["video_sha256"]==sha(raw)
    steps=ev["steps"];assert [s["stage"] for s in steps]==STAGES
    assert [steps[i]["result"] for i in (2,3,4)]==[50,150,100]
    assert [steps[6][k] for k in ("minimum","maximum","gap")]==[80,200,120]
    tts.WINDOW=int(5.9*tts.RATE)
    voice=Vieneu(precision="int8");assert voice.sample_rate==48000 and tts.PRESET=="Anh Khôi"
    model=WhisperModel("Systran/faster-whisper-medium",device="cpu",compute_type="int8",cpu_threads=4)
    record={"status":"REVIEW_ONLY","approved_for_publication":False,"human_audition":False,"no_music":True,"source_capture_sha256":sha(raw),"source":"native disposable LibreOffice Calc with fictional data; authentic keyboard capture","voice_preset":tts.PRESET,"voice_rights_url":tts.LICENSE,"scenes":[]}
    proof=OUT/"qa.json"
    total=dur(raw)
    times=[s["elapsed_seconds"] for s in steps]
    # Keep real screen capture chronological and include changes and their results.
    bounds=[0.0]+[min(total, t+2.4) for t in times[:-1]]+[total]
    assert all(b>a for a,b in zip(bounds,bounds[1:]))
    for i,c in enumerate(CUES):
        line=c[2];cue={"cue":i+1,"stage":STAGES[i],"expected":line,"attempts":[]}
        record["scenes"].append(cue)
        approved=False
        for attempt,temp in enumerate((.35,.25),1):
            p=OUT/f"raw-voice-{i+1}-{attempt}.wav"
            pcm,_=tts.fit_narration(voice.infer(line,voice=tts.PRESET,temperature=temp))
            with wave.open(str(p),"wb") as writer:
                writer.setparams((1,2,48000,0,"NONE","not compressed"));writer.writeframes(pcm.tobytes())
            slowed=OUT/f"voice-{i+1}-{attempt}.wav"
            cmd("ffmpeg","-v","error","-y","-i",str(p),"-af","atempo=0.86","-ar","48000","-ac","1",str(slowed))
            transcript,similarity=score(model,decode_for_asr(slowed),line)
            att={"attempt":attempt,"asr":transcript,"similarity":similarity,"duration":dur(slowed),"sha256":sha(slowed)}
            cue["attempts"].append(att)
            print("MINMAX_VOICE_PREFLIGHT",json.dumps({"cue":i+1,**att},ensure_ascii=False),flush=True)
            proof.write_text(json.dumps(record,ensure_ascii=False,indent=2))
            if similarity>=.95 and dur(slowed)<7.2: approved=True;break
        if not approved:
            record["status"]=f"HOLD_VOICE_CUE_{i+1}";proof.write_text(json.dumps(record,ensure_ascii=False,indent=2));raise ValueError(record["status"])
        bg=background(i,c)
        a,b=bounds[i:i+2];span=b-a
        box="".join(f",drawbox=x={x}:y={y}:w={w}:h={h}:color=red@0.95:t=4:enable='gte(t,4)'" for x,y,w,h in c[3])
        filters=f"[0:v]crop=710:440:0:0,setpts={D/span:.10f}*PTS{box},scale=688:426,fps=30[screen];[1:v][screen]overlay=16:250:shortest=0[v];[2:a]adelay=350,apad,atrim=duration={D}[a]"
        p=OUT/f"segment-{i+1}.mp4"
        cmd("ffmpeg","-v","error","-y","-ss",str(a),"-t",str(span),"-i",str(raw),"-loop","1","-framerate","30","-i",str(bg),"-i",str(slowed),"-filter_complex_threads","1","-filter_complex",filters,"-map","[v]","-map","[a]","-t",str(D),"-c:v","libx264","-preset","veryfast","-crf","23","-pix_fmt","yuv420p","-c:a","aac","-ar","48000","-b:a","128k",str(p))
        cue["capture_segment"]=[a,b];cue["audio_sha256"]=sha(slowed)
    ff=OUT/"concat.txt";ff.write_text("".join(f"file 'segment-{i}.mp4'\n" for i in range(1,8)))
    final=OUT/"PCGT_Calc_MIN_MAX_Review.mp4"
    cmd("ffmpeg","-v","error","-y","-f","concat","-safe","0","-i",str(ff),"-c","copy","-movflags","+faststart",str(final))
    cmd("ffmpeg","-v","error","-i",str(final),"-f","null","-")
    record["duration_seconds"]=dur(final);record["video_sha256"]=sha(final);record["decode"]="PASS"
    assert 55<=dur(final)<=59
    results=[]
    for i,c in enumerate(CUES):
        wav=OUT/f"final-cue-{i+1}.wav";pic=OUT/f"actual-frame-{i+1}.jpg"
        cmd("ffmpeg","-v","error","-y","-ss",str(i*D),"-t",str(D),"-i",str(final),"-vn","-ar","16000","-ac","1",str(wav))
        transcript,similarity=score(model,wav,c[2]);results.append(similarity)
        cmd("ffmpeg","-v","error","-y","-ss",str(i*D+6.6),"-i",str(final),"-frames:v","1",str(pic))
        record["scenes"][i]["final_asr"]={"transcript":transcript,"similarity":similarity,"frame_sha256":sha(pic)}
        print("MINMAX_FINAL_CUE",json.dumps(record["scenes"][i]["final_asr"],ensure_ascii=False),flush=True)
    record["status"]="PENDING_VISUAL_AND_RIGHTS_GATE_NOT_APPROVED" if min(results)>=.95 else "HOLD_FINAL_ASR"
    proof.write_text(json.dumps(record,ensure_ascii=False,indent=2))
    print("MINMAX_FINAL",json.dumps({"status":record["status"],"sha256":sha(final),"duration":dur(final),"min_final_asr":min(results)},ensure_ascii=False))
    if min(results)<.95: raise ValueError("HOLD_FINAL_ASR")
if __name__=="__main__":main()
