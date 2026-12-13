"""Automated speech comparison; makes no claim of human or agent audition."""
import os
os.environ["ORT_DISABLE_TELEMETRY"] = "1"
os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"
from pathlib import Path
import argparse
import hashlib
import difflib
import json
import re
import unicodedata
# Tested dependencies: faster-whisper==1.2.1 av==16.1.0
from faster_whisper import WhisperModel

def normalize(s):
    s=unicodedata.normalize('NFKD',s.lower()).replace('đ','d')
    s=''.join(x for x in s if not unicodedata.combining(x))
    for a,b in [('powerpoint','power point'),('control','ctrl'),('excel','ex cel')]:s=s.replace(a,b)
    return re.findall(r'[a-z0-9]+',s)

p=argparse.ArgumentParser();p.add_argument('--input',type=Path,required=True);p.add_argument('--only',choices=['MX101','MX102','MX103']);o=p.parse_args()
spec=json.loads(Path('series/office_anh_khoi_20261213.json').read_text())
model=WhisperModel('small',device='cpu',compute_type='int8',cpu_threads=4,local_files_only=True)
for v in spec['videos']:
    if o.only and v['id']!=o.only:continue
    path=o.input/(v['id']+'_ANHKHOI_DO.mp4')
    segments,info=model.transcribe(str(path),language='vi',beam_size=5,vad_filter=False,condition_on_previous_text=False)
    rows=[{'start':s.start,'end':s.end,'text':s.text,'avg_logprob':s.avg_logprob,'no_speech_prob':s.no_speech_prob} for s in segments]
    actual=' '.join(s['text'] for s in rows);expected=' '.join(s[3] for s in v['scenes'])
    a,b=normalize(expected),normalize(actual);ratio=difflib.SequenceMatcher(None,a,b,autojunk=False).ratio()
    d={'video_id':v['id'],'video_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'method':'faster-whisper small CPU int8, Vietnamese, automated transcription of final MP4',
       'telemetry_disabled_before_import':True,'hf_offline':True,'onnx_vad_used':False,'human_audition':False,'agent_audition':False,'expected_narration':expected,'asr_transcript':actual,
       'normalized_word_sequence_similarity':round(ratio,4),'segments':rows}
    (o.input/(v['id']+'_asr.json')).write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({'id':v['id'],'similarity':round(ratio,4),'transcript':actual},ensure_ascii=False),flush=True)

