"""Original portrait edit of verified native Windows actions, licensed Anh Khôi TTS."""
import argparse
import bisect
from functools import lru_cache
import hashlib
import json
import math
from pathlib import Path
import subprocess
import tempfile
import wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W,H,FPS,RATE=720,1280,30,48000
RED='#FF3636'

PINNED_FIND_CAPTURE_SHA="61ea25da23d76456c89bcd7cf5f6f8d65d291ffbbd2224d08e5cccb9a324f558"

def target_for_frame(capture_sha,kind,scene_id,original):
    # Exact 1024x768 immutable capture only: measured Find edit/arrow geometry.
    # Native pixels are untouched; this selects the editorial red annotation.
    if capture_sha==PINNED_FIND_CAPTURE_SHA and kind=='find':
        return {1:(500,78,814,120),2:(500,78,622,120),
                3:(700,78,734,120),4:(664,78,698,120),
                5:(500,78,655,120)}.get(scene_id,original)
    return original

@lru_cache(maxsize=64)
def font(size,bold=False):
    return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans'+('-Bold' if bold else '')+'.ttf',size)

def wrap(text,face,width):
    d=ImageDraw.Draw(Image.new('RGB',(1,1)));lines=['']
    for word in text.split():
        v=(lines[-1]+' '+word).strip()
        if d.textlength(v,font=face)>width and lines[-1]:lines.append(word)
        else:lines[-1]=v
    assert all(d.textlength(v,font=face)<=width for v in lines)
    return lines

def stamp(s):
    ms=round(s*1000);h,ms=divmod(ms,3600000);m,ms=divmod(ms,60000);sec,ms=divmod(ms,1000)
    return f'{h:02d}:{m:02d}:{sec:02d},{ms:03d}'

def voice(model,line,seconds):
    samples=np.asarray(model.infer(line,voice='Anh Khôi',temperature=.65),dtype='<f4').reshape(-1)
    active=np.flatnonzero(np.abs(samples)>.004)
    if len(active)<RATE/2:raise ValueError('Voice inaudible')
    samples=samples[max(0,active[0]-960):min(len(samples),active[-1]+3840)]
    maximum=round((seconds-.4)*RATE)
    tempo=1.0
    if len(samples)>maximum:
        tempo=len(samples)/maximum*1.01
        if tempo>1.3:raise ValueError('Voice requires excessive acceleration; shorten narration')
        r=subprocess.run(['ffmpeg','-v','error','-f','f32le','-ar',str(RATE),'-ac','1','-i','pipe:0','-af',f'atempo={tempo:.6f}','-f','f32le','pipe:1'],input=samples.tobytes(),stdout=subprocess.PIPE,check=True)
        samples=np.frombuffer(r.stdout,dtype='<f4')
    if len(samples)>maximum:raise ValueError('Voice exceeds scene')
    gain=min(.13/np.sqrt(np.mean(samples**2)),.77/np.max(np.abs(samples)))
    return samples*gain,tempo

def arrow(d,x,y,tx,ty):
    d.line((x,y,tx,ty),fill=RED,width=7)
    a=math.atan2(ty-y,tx-x)
    d.polygon([(tx,ty),(tx-26*math.cos(a)+13*math.sin(a),ty-26*math.sin(a)-13*math.cos(a)),(tx-26*math.cos(a)-13*math.sin(a),ty-26*math.sin(a)+13*math.cos(a))],fill=RED)

def image_frame(native,scene,scene_id,local,elapsed,duration,caption,kind,target,cursor):
    im=Image.new('RGB',(W,H),'#ECF3FB');d=ImageDraw.Draw(im)
    d.rectangle((0,0,W,122),fill='#14335D')
    d.text((49,48),'GÓC CÔNG NGHỆ TIỆN ÍCH',font=font(25,True),fill='white')
    d.text((51,143),f'MẸO {kind.upper()}  •  {scene_id+1}/7',font=font(20,True),fill='#315E8D')
    title_lines=wrap(scene[1],font(40,True),560)
    assert len(title_lines)<=2
    for i,line in enumerate(title_lines):d.text((49,185+i*52),line,font=font(40,True),fill='#123158')
    # Real pixels only in this panel; no interface controls are redrawn.
    width,height=native.size
    crop=(0,0,width,min(height,720))
    if kind=='find' and scene_id in (1,2,3,4,5):crop=(int(width*.38),35,width,min(height,620))
    panel=native.crop(crop);panel.thumbnail((586,455),Image.Resampling.LANCZOS)
    x,y=49,350+(455-panel.height)//2
    d.rounded_rectangle((42,338,642,815),radius=20,fill='white',outline='#A6BDD8',width=2)
    im.paste(panel,(x,y));d=ImageDraw.Draw(im)
    sx=panel.width/(crop[2]-crop[0]);sy=panel.height/(crop[3]-crop[1])
    px=x+(cursor[0]-crop[0])*sx;py=y+(cursor[1]-crop[1])*sy
    if x<=px<x+panel.width and y<=py<y+panel.height:
        d.ellipse((px-5,py-5,px+5,py+5),outline=RED,width=2)
    # Target covers actual recorded UI region. Final visual QA must validate placement.
    bx=max(x,min(x+panel.width-8,x+(target[0]-crop[0])*sx));by=max(y,min(y+panel.height-8,y+(target[1]-crop[1])*sy))
    br=max(bx+6,min(x+panel.width,x+(target[2]-crop[0])*sx));bb=max(by+6,min(y+panel.height,y+(target[3]-crop[1])*sy))
    pulse=4+round(2*abs(math.sin(local*3)))
    d.rounded_rectangle((bx,by,br,bb),radius=5,outline=RED,width=pulse)
    ty=min(792,max(380,(by+bb)/2));arrow(d,633,825,min(617,(bx+br)/2),ty)
    d.text((51,829),'QUAY THAO TÁC THẬT · DỮ LIỆU MẪU',font=font(18,True),fill='#315E8D')
    d.rounded_rectangle((46,872,637,1038),radius=18,fill='#14335D')
    text=caption or scene[2]
    lines=text.split('\n') if '\n' in text else wrap(text,font(28,True),520)
    if len(lines)>3:raise ValueError('Caption exceeds safe height')
    yy=902+(3-len(lines))*15
    for line in lines:
        tx=342-d.textlength(line,font=font(28,True))/2
        d.text((tx,yy),line,font=font(28,True),fill='white');yy+=38
    d.text((51,1064),'Giọng đọc AI · Anh Khôi',font=font(20),fill='#315E8D')
    d.rounded_rectangle((51,1110,632,1120),radius=4,fill='#CFDDEE')
    d.rounded_rectangle((51,1110,51+max(5,round(581*elapsed/duration)),1120),radius=4,fill=RED)
    return im

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--native',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);ap.add_argument('--layouts-only',action='store_true');args=ap.parse_args()
    spec=json.loads(Path('series/anh_khoi_red_tips_20261213.json').read_text(encoding='utf8'))
    captures=json.loads((args.native/'capture.json').read_text(encoding='utf8'))
    capture_sha=hashlib.sha256((args.native/'capture.json').read_bytes()).hexdigest()
    args.out.mkdir(parents=True,exist_ok=True)
    if not args.layouts_only:
        from vieneu import Vieneu
        model=Vieneu(precision='int8')
    for item in spec['videos']:
        vid=item['id'];native=captures['videos'][vid];assert native['native_action_capture']
        duration=sum(s[0] for s in item['scenes']);assert duration==58
        speech=np.zeros(duration*RATE,dtype=np.float32);active=np.zeros(speech.shape,dtype=bool)
        cues=[];pacing=[];elapsed=0
        for i,scene in enumerate(item['scenes']):
            seconds,title,prompt,line=scene
            if args.layouts_only:
                frame=Image.open(args.native/vid/native['scenes'][i]['frames'][0]['file']).convert('RGB')
                image_frame(frame,scene,i,2,elapsed,duration,prompt,item['kind'],target_for_frame(capture_sha,item['kind'],i,native['scenes'][i]['target']),native['scenes'][i]['frames'][0]['cursor']).save(args.out/f'{vid}-scene-{i}.jpg')
                elapsed+=seconds;continue
            samples,tempo=voice(model,line,seconds);offset=round((elapsed+.18)*RATE)
            speech[offset:offset+len(samples)]=samples;active[offset:offset+len(samples)]=True
            lines=wrap(line,font(28,True),520);blocks=['\n'.join(lines[j:j+2]) for j in range(0,len(lines),2)]
            lengths=[len(b) for b in blocks];start=offset/RATE;end=(offset+len(samples))/RATE;at=start
            for j,b in enumerate(blocks):
                following=end if j==len(blocks)-1 else at+(end-start)*lengths[j]/sum(lengths)
                cues.append((at,following,b));at=following
            pacing.append({'scene':i,'narration_seconds':len(samples)/RATE,'tempo':tempo,'text':line})
            elapsed+=seconds
        if args.layouts_only:continue
        t=np.arange(duration*RATE)/RATE
        music=(.0035*np.sin(2*np.pi*130.81*t)+.0015*np.sin(2*np.pi*196*t)).astype(np.float32)
        music*=np.minimum(1,np.minimum(t/.4,(duration-t)/.9))
        snr=20*np.log10(np.sqrt(np.mean(speech[active]**2))/np.sqrt(np.mean(music[active]**2)))
        assert snr>=18
        out=args.out/(vid+'_ANHKHOI_DO.mp4')
        with tempfile.TemporaryDirectory() as td:
            wav=Path(td)/'mixed.wav'
            with wave.open(str(wav),'wb') as f:
                f.setparams((1,2,RATE,0,'NONE',''));f.writeframes((np.clip(speech+music,-.95,.95)*32767).astype('<i2').tobytes())
            cmd=['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','pipe:0','-i',str(wav),'-map','0:v','-map','1:a','-c:v','libx264','-preset','veryfast','-crf','21','-threads','4','-pix_fmt','yuv420p','-c:a','aac','-b:a','128k','-movflags','+faststart',str(out)]
            proc=subprocess.Popen(cmd,stdin=subprocess.PIPE);elapsed=0
            try:
                for i,scene in enumerate(item['scenes']):
                    cap=native['scenes'][i];times=[r['time'] for r in cap['frames']];last_path=None;picture=None
                    for fno in range(scene[0]*FPS):
                        local=fno/FPS;row=cap['frames'][max(0,bisect.bisect_right(times,local)-1)];path=args.native/vid/row['file']
                        if path!=last_path:picture=Image.open(path).convert('RGB');last_path=path
                        when=elapsed+local;caption=next((s for a,b,s in cues if a<=when<b),'')
                        frame=image_frame(picture,scene,i,local,when,duration,caption,item['kind'],target_for_frame(capture_sha,item['kind'],i,cap['target']),row['cursor'])
                        proc.stdin.write(frame.tobytes())
                    elapsed+=scene[0]
            finally:proc.stdin.close()
            if proc.wait()!=0:raise RuntimeError('Final encode failed')
        subprocess.run(['ffmpeg','-v','error','-xerror','-i',str(out),'-f','null','-'],check=True)
        meta=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_entries','stream=codec_name,codec_type,width,height,avg_frame_rate:format=duration,size','-of','json',str(out)]))
        assert abs(float(meta['format']['duration'])-duration)<.1
        assert any(x.get('codec_name')=='aac' for x in meta['streams'])
        digest=hashlib.sha256(out.read_bytes()).hexdigest()
        proof={'id':vid,'title':item['title'],'source':item['source'],'voice_preset':'Anh Khôi','voice_sdk':'vieneu==3.7.1','voice_rights':'https://huggingface.co/pnnbao-ump/VieNeu-TTS-v3-Turbo#-usage-rights--licensing-faq','source_capture_sha256':hashlib.sha256((args.native/'capture.json').read_bytes()).hexdigest(),'native_device_capture':True,'original_example_data':True,'red_highlight_and_arrow':True,'final_target_visual_qa':False,'agent_audio_visual_qa':False,'owner_delegation':spec['owner_delegation'],'human_watched':False,'agent_approved':False,'approved_for_publication':False,'approved_for_buffer':False,'status':'RENDERED_AWAITING_AGENT_QA','sha256':digest,'duration_seconds':duration,'captions_burned':True,'caption_count':len(cues),'voice_over_music_db':round(float(snr),2),'pacing':pacing,'ffprobe':meta,'caption':item['caption'],'PUBLISH_ENABLED':False,'DRY_RUN':True}
        (args.out/(vid+'.json')).write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
        (args.out/(vid+'.srt')).write_text('\n'.join(f'{i+1}\n{stamp(a)} --> {stamp(b)}\n{s}\n' for i,(a,b,s) in enumerate(cues)),encoding='utf8')
        print('VIDEO_RENDERED',vid,digest,flush=True)

if __name__=='__main__':main()
