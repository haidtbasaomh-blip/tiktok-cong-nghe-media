"""Original animated Office examples. No simulated Office app controls or copied UI.

Creates real XLSX/DOCX/PPTX sample files, reads their content/geometry back,
then animates the same data with red annotations and licensed Anh Khôi narration.
The video is explicitly an example-data animation, not a native Office recording.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import subprocess
import tempfile
import wave
import numpy as np
from PIL import Image, ImageDraw
from openpyxl import Workbook,load_workbook
from docx import Document
from pptx import Presentation
from pptx.util import Inches
from render_red_tips import font,wrap,voice,stamp,arrow

W,H,FPS,RATE=720,1280,30,48000
RED='#FF3636';INK='#163451'

def examples(out):
    folder=out/'sample-files';folder.mkdir(exist_ok=True)
    wb=Workbook();s=wb.active;s.title='ViDu'
    for row in [('Khoản','Số (nghìn đồng)'),('Giấy',120),('Mực',180),('Cáp',100),('Tổng','=SUM(B2:B4)')]:s.append(row)
    wb.save(folder/'Excel_SUM_so.xlsx')
    s['B3']='180';wb.save(folder/'Excel_SUM_so_dang_chu.xlsx')
    clean=load_workbook(folder/'Excel_SUM_so.xlsx');text=load_workbook(folder/'Excel_SUM_so_dang_chu.xlsx')
    amounts=[clean.active[f'B{i}'].value for i in range(2,5)]
    assert sum(amounts)==400 and isinstance(text.active['B3'].value,str)
    assert clean.active['B5'].value=='=SUM(B2:B4)'
    before=['Báo cáo tháng 11','Lịch trực tháng 11 đã hoàn thành.','Tổng hợp tháng 11 để đối chiếu.','Mã hồ sơ: HS-1101.']
    paths=[]
    for stage in ('truoc','sau'):
        d=Document()
        for p in before:d.add_paragraph(p if stage=='truoc' else p.replace('tháng 11','tháng 12'))
        path=folder/f'Word_{stage}.docx';d.save(path);paths.append(path)
    read_before=[p.text for p in Document(paths[0]).paragraphs];read_after=[p.text for p in Document(paths[1]).paragraphs]
    assert sum(p.count('tháng 11') for p in read_before)==3
    assert sum(p.count('tháng 12') for p in read_after)==3 and read_after[-1]==before[-1]
    shape_info={}
    for stage,positions in [('truoc',[(.6,2.0),(4.2,2.8),(9.4,2.4)]),('sau',[(.6,2.0),(5.0,2.0),(9.4,2.0)])]:
        p=Presentation();p.slide_width=Inches(13.333);p.slide_height=Inches(7.5)
        slide=p.slides.add_slide(p.slide_layouts[6])
        for i,(x,y) in enumerate(positions):
            box=slide.shapes.add_shape(1,Inches(x),Inches(y),Inches(2.8),Inches(1.6));box.text=('Kế hoạch','Thực hiện','Kiểm tra')[i]
        path=folder/f'PowerPoint_{stage}.pptx';p.save(path)
        q=Presentation(path);shape_info[stage]=[{'text':v.text,'x':v.left/914400,'y':v.top/914400,'w':v.width/914400,'h':v.height/914400} for v in q.slides[0].shapes]
    final=shape_info['sau'];assert len(set(round(v['y'],5) for v in final))==1
    gaps=[final[i+1]['x']-(final[i]['x']+final[i]['w']) for i in (0,1)];assert abs(gaps[0]-gaps[1])<.0001
    proof={'workbook_formula':clean.active['B5'].value,'numeric_sum':400,'sum_when_B3_is_text':220,'excel_runtime':'Arithmetic and XLSX types checked; not a Microsoft Excel UI execution','word_before':read_before,'word_after':read_after,'ppt_shapes':shape_info,'ppt_equal_gaps_inches':gaps,'native_office_app_capture':False,'files':{f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in folder.iterdir()}}
    (out/'sample-files-proof.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    return proof

def marked(d,box,t,arrow_from=None):
    d.rounded_rectangle(box,radius=7,outline=RED,width=4+round(abs(math.sin(t*3))*2))
    tx,ty=(box[0]+box[2])/2,(box[1]+box[3])/2
    x,y=arrow_from or (min(627,box[2]+28),min(802,box[3]+60))
    arrow(d,x,y,tx,ty)

def frame(video,i,local,elapsed,caption,proof):
    color={'excel':'#126F50','word':'#205AAB','ppt':'#BD4B2B'}[video['kind']]
    im=Image.new('RGB',(W,H),'#F1F5FB');d=ImageDraw.Draw(im)
    d.rectangle((0,0,W,120),fill=INK);d.text((48,46),'GÓC CÔNG NGHỆ TIỆN ÍCH',font=font(25,True),fill='white')
    d.text((49,145),video['kind'].upper()+f'  •  MẸO VĂN PHÒNG  {i+1}/7',font=font(21,True),fill=color)
    for j,line in enumerate(wrap(video['scenes'][i][1],font(37,True),580)):
        d.text((48,190+j*49),line,font=font(37,True),fill=INK)
    d.rounded_rectangle((43,337,640,827),radius=19,fill='white',outline='#BDD0E6',width=2)
    if video['kind']=='excel':
        x0,y0,cw,rh=74,396,244,65
        d.text((78,347),'VÍ DỤ BẢNG .XLSX',font=font(18,True),fill=color)
        for col,txt in enumerate(('A','B')):d.text((x0+col*cw+115,y0-25),txt,font=font(18,True),fill='#5E758F')
        for row in range(5):
            for col in range(2):d.rectangle((x0+col*cw,y0+row*rh,x0+(col+1)*cw,y0+(row+1)*rh),outline='#B6CADD',width=2,fill='#E4F4EC' if row==0 else 'white')
            d.text((51,y0+row*rh+20),str(row+1),font=font(18),fill='#5E758F')
        vals=['Số (nghìn đồng)','120','180','100','']
        if i>=3:vals[4]='400'
        if i==4:vals[2]="'180";vals[4]='220'
        if i>=5:vals[2]='180';vals[4]='400'
        for row,label in enumerate(['Khoản','Giấy','Mực','Cáp','Tổng']):
            d.text((x0+18,y0+row*rh+18),label,font=font(25,True),fill=INK)
            d.text((x0+cw+15,y0+row*rh+18),vals[row],font=font(20 if row==0 else 29,True),fill=RED if i==4 and row in (2,4) else INK)
        formula='=SUM(B2:B4)' if i!=2 else '=SUM(B2:B4)'[:max(1,round(min(1,local/2.8)*11))]
        if i>=2:d.text((85,751),formula,font=font(30,True),fill=color)
        box=(x0+cw,y0+4*rh,x0+2*cw,y0+5*rh) if i in (0,1,2,3,6) else (x0+cw,y0+2*rh,x0+2*cw,y0+3*rh)
        marked(d,box,local,(615,771))
        if i==2:marked(d,(x0+cw,y0+rh,x0+2*cw,y0+4*rh),local,(614,500))
    elif video['kind']=='word':
        d.text((74,354),'VÍ DỤ NỘI DUNG .DOCX',font=font(21,True),fill=color)
        if i==1:
            d.rounded_rectangle((155,420,530,512),radius=14,fill='#E4EFFC',outline=RED,width=5)
            d.text((210,437),'Ctrl + H',font=font(43,True),fill=color)
        texts=proof['word_after'] if i>=4 else proof['word_before']
        if i==3 and local>3:texts=[proof['word_after'][0],*proof['word_before'][1:]]
        y=550 if i==1 else 420
        for row,text in enumerate(texts):
            lines=wrap(text,font(24,True),490)
            for line in lines:d.text((77,y),line,font=font(24,True),fill=INK);y+=33
            y+=30
        if i in (2,3,4,6):marked(d,(69,410,607,475),local,(613,511))
        if i==5:
            marked(d,(66,y-87,610,y-34),local,(613,770))
            d.text((79,751),'Tìm cụm: tháng 11',font=font(28,True),fill=RED)
        elif i in (2,3,4):
            d.text((77,741),'tháng 11  →  tháng 12',font=font(26,True),fill=color)
    else:
        d.text((74,354),'VÍ DỤ BỐ CỤC .PPTX',font=font(21,True),fill=color)
        # All geometry comes from the actual PPTX shape positions read back above.
        progress=min(1,local/2.4) if i in (2,3) else 1
        before=proof['ppt_shapes']['truoc'];after=proof['ppt_shapes']['sau']
        for k,(a,b) in enumerate(zip(before,after)):
            x=a['x'];y=a['y']
            if i==2:y=a['y']+(b['y']-a['y'])*progress
            if i==3:y=b['y'];x=a['x']+(b['x']-a['x'])*progress
            if i>=4:x=b['x'];y=b['y']
            sx,sy=42,47;left,top=70+x*sx,412+y*sy;right,bottom=left+a['w']*sx,top+a['h']*sy
            d.rounded_rectangle((left,top,right,bottom),radius=9,fill=['#D9ECFC','#DDF5E9','#FFF0D9'][k],outline=color,width=2)
            for j,line in enumerate(wrap(a['text'],font(21,True),100)):
                d.text((left+10,top+15+j*28),line,font=font(21,True),fill=INK)
            if i in (1,2,3,4,6):d.rounded_rectangle((left-4,top-4,right+4,bottom+4),radius=9,outline=RED,width=4)
        if i>=2:
            yy=412+2*47
            for x in range(76,617,18):d.line((x,yy-10,x+9,yy-10),fill=RED,width=3)
        label=['Trước khi căn','Chọn đủ 3 khối','Align Top','Distribute Horizontally','Sau khi căn','Align Selected Objects','Cùng hàng · đều khoảng cách'][i]
        lines=wrap(label,font(27,True),505)
        for j,line in enumerate(lines):d.text((78,716+j*35),line,font=font(27,True),fill=color)
        arrow(d,597,689,442,527)
    d.text((49,841),'MINH HOẠ DỮ LIỆU · KHÔNG PHẢI GIAO DIỆN',font=font(18,True),fill='#536E89')
    d.rounded_rectangle((45,883,638,1049),radius=19,fill=INK)
    lines=(caption or video['scenes'][i][2]).split('\n') if caption else wrap(video['scenes'][i][2],font(28,True),520)
    assert len(lines)<=3
    yy=912+(3-len(lines))*15
    for line in lines:
        tx=341-d.textlength(line,font=font(28,True))/2;d.text((tx,yy),line,font=font(28,True),fill='white');yy+=38
    d.text((49,1074),'Giọng AI Anh Khôi · Nguồn: Microsoft Support',font=font(18),fill='#536E89')
    d.rounded_rectangle((50,1122,632,1133),radius=5,fill='#CCDCEC')
    d.rounded_rectangle((50,1122,50+max(5,round(elapsed/58*582)),1133),radius=5,fill=RED)
    return im

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,required=True);ap.add_argument('--layouts-only',action='store_true');ap.add_argument('--only',choices=['MX101','MX102','MX103']);o=ap.parse_args()
    o.out.mkdir(parents=True,exist_ok=True);proof=examples(o.out)
    spec=json.loads(Path('series/office_anh_khoi_20261213.json').read_text(encoding='utf8'))
    if not o.layouts_only:
        from vieneu import Vieneu
        model=Vieneu(precision='int8')
    for v in spec['videos']:
        if o.only and v['id']!=o.only:continue
        if o.layouts_only:
            for i in range(7):frame(v,i,4,i*8,'',proof).save(o.out/f'{v["id"]}-{i}.jpg')
            continue
        sound=np.zeros(58*RATE,dtype=np.float32);active=np.zeros(sound.shape,dtype=bool);cues=[];pacing=[];elapsed=0
        for i,s in enumerate(v['scenes']):
            samples,tempo=voice(model,s[3],s[0]);offset=round((elapsed+.18)*RATE)
            sound[offset:offset+len(samples)]=samples;active[offset:offset+len(samples)]=True
            lines=wrap(s[3],font(28,True),520);blocks=['\n'.join(lines[k:k+2]) for k in range(0,len(lines),2)];weights=[len(x) for x in blocks]
            start=offset/RATE;end=(offset+len(samples))/RATE;at=start
            for k,b in enumerate(blocks):
                nxt=end if k==len(blocks)-1 else at+(end-start)*weights[k]/sum(weights);cues.append((at,nxt,b));at=nxt
            pacing.append({'scene':i,'voice_seconds':len(samples)/RATE,'tempo':tempo,'line':s[3]});elapsed+=s[0]
            print('VOICE_SCENE',v['id'],i,flush=True)
        t=np.arange(58*RATE)/RATE;music=(.003*np.sin(2*np.pi*164.81*t)+.001*np.sin(2*np.pi*220*t)).astype(np.float32);music*=np.minimum(1,np.minimum(t/.4,(58-t)/.8))
        snr=20*np.log10(np.sqrt(np.mean(sound[active]**2))/np.sqrt(np.mean(music[active]**2)));assert snr>=18
        final=o.out/f'{v["id"]}_ANHKHOI_DO.mp4'
        with tempfile.TemporaryDirectory() as td:
            wav=Path(td)/'mix.wav'
            with wave.open(str(wav),'wb') as audio:audio.setparams((1,2,RATE,0,'NONE',''));audio.writeframes((np.clip(sound+music,-.95,.95)*32767).astype('<i2').tobytes())
            proc=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','720x1280','-r','30','-i','pipe:0','-i',str(wav),'-map','0:v','-map','1:a','-c:v','libx264','-preset','veryfast','-crf','21','-threads','4','-pix_fmt','yuv420p','-c:a','aac','-b:a','128k','-movflags','+faststart',str(final)],stdin=subprocess.PIPE)
            try:
                elapsed=0
                for i,s in enumerate(v['scenes']):
                    for n in range(s[0]*FPS):
                        local=n/FPS;when=elapsed+local;caption=next((b for a,e,b in cues if a<=when<e),'')
                        proc.stdin.write(frame(v,i,local,when,caption,proof).tobytes())
                    elapsed+=s[0]
            finally:proc.stdin.close()
            assert proc.wait()==0
        subprocess.run(['ffmpeg','-v','error','-xerror','-i',str(final),'-f','null','-'],check=True)
        meta=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration,size:stream=codec_name,codec_type,width,height,avg_frame_rate','-of','json',str(final)]))
        assert abs(float(meta['format']['duration'])-58)<.1
        doc={'video_id':v['id'],'title':v['title'],'caption':v['caption'],'source_url':v['source'],'voice_preset':'Anh Khôi','voice_sdk':'vieneu==3.7.1','voice_rights_url':'https://huggingface.co/pnnbao-ump/VieNeu-TTS-v3-Turbo#-usage-rights--licensing-faq','visuals':'Original animated sample data read from owned XLSX/DOCX/PPTX. No synthetic Office controls. Not native Office capture.','native_office_capture':False,'sample_files_verified':True,'red_annotations':True,'captions_burned':True,'caption_count':len(cues),'voice_over_music_db':round(float(snr),2),'video_sha256':hashlib.sha256(final.read_bytes()).hexdigest(),'duration_seconds':58,'ffprobe':meta,'pacing':pacing,'original_script':True,'third_party_music_reused':False,'owner_delegation':spec['owner_delegation'],'human_watched':False,'agent_final_qa':False,'agent_approved':False,'approved_for_publication':False,'approved_for_buffer':False,'status':'RENDERED_REQUIRES_AGENT_FINAL_QA','PUBLISH_ENABLED':False,'DRY_RUN':True}
        (o.out/(v['id']+'.json')).write_text(json.dumps(doc,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
        (o.out/(v['id']+'.srt')).write_text('\n'.join(f'{i+1}\n{stamp(a)} --> {stamp(e)}\n{b}\n' for i,(a,e,b) in enumerate(cues)),encoding='utf8')
        print('OFFICE_MP4_DONE',v['id'],doc['video_sha256'],flush=True)

if __name__=='__main__':main()
