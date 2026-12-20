"""Automatic speech evidence for the exact export; never an approval or audition."""
import os
os.environ['ORT_DISABLE_TELEMETRY']='1'
os.environ['HF_HUB_OFFLINE']='1'
os.environ['HF_HUB_DISABLE_TELEMETRY']='1'
from pathlib import Path
import argparse
import difflib
import hashlib
import json
import re
import subprocess
import unicodedata

def normalize(s):
    s=unicodedata.normalize('NFKD',s.lower()).replace('đ','d')
    s=''.join(x for x in s if not unicodedata.combining(x))
    for a,b in [('powerpoint','power point'),('control','ctrl'),('excel','ex cel')]:
        s=s.replace(a,b)
    return re.findall(r'[a-z0-9]+',s)

def number_words(n):
    """Diagnostic spelling for integer ASR output; never erase a numeric value."""
    words=['không','một','hai','ba','bốn','năm','sáu','bảy','tám','chín']
    if not 0 <= n <= 999:
        raise ValueError('NUMERAL_OUTSIDE_DIAGNOSTIC_SCOPE')
    if n < 10:
        return words[n]
    if n < 100:
        tens,unit=divmod(n,10)
        return ('mười' if tens==1 else words[tens]+' mươi')+(
            ' '+('mốt' if unit==1 and tens>1 else 'lăm' if unit==5 else words[unit]) if unit else '')
    hundreds,rest=divmod(n,100)
    return words[hundreds]+' trăm'+(' '+('linh '+number_words(rest) if rest<10 else number_words(rest)) if rest else '')

def numeric_surface(s):
    # Whisper can write "OB5" for "ô B năm", or digits for spoken numbers.
    s=re.sub(r'\b[oô](?=b\d|\d)','ô ',s.casefold())
    s=re.sub(r'\bb(?=\d)','b ',s)
    s=re.sub(r'\b\d{1,3}\b',lambda match:number_words(int(match[0])),s)
    return normalize(s)

def comparison(expected, actual):
    raw=difflib.SequenceMatcher(None,normalize(expected),normalize(actual),autojunk=False).ratio()
    before,after=numeric_surface(expected),numeric_surface(actual)
    surface=difflib.SequenceMatcher(None,before,after,autojunk=False).ratio()
    # Exact exemplar facts are separate from fuzzy similarity: a 400→500 or
    # B2→B3 change must remain visible even if the long script still scores high.
    def facts(tokens):
        text=' '.join(tokens)
        values=re.findall(r'\b(?:mot tram hai muoi|mot tram tam muoi|hai tram hai muoi|bon tram|mot tram)\b',text)
        cells=re.findall(r'\bb (?:mot|hai|ba|bon|nam|sau|bay|tam|chin)\b',text)
        return {'sample_numeric_facts':values,'b_cell_references':cells}
    return raw,{'similarity':round(surface,4),'expected_facts':facts(before),
                'recognized_facts':facts(after),'facts_match':facts(before)==facts(after),
                'diagnostic_only':True,'publication_approved':False}

def exact_input(directory, video_id):
    """Use narration beside the export, never a stale series script after repair."""
    if video_id not in ('MX101','MX102','MX103'):
        raise ValueError('UNSUPPORTED_OFFICE_ID')
    path=directory/(video_id+'_ANHKHOI_DO.mp4')
    meta=json.loads((directory/(video_id+'.json')).read_text(encoding='utf-8'))
    digest=hashlib.sha256(path.read_bytes()).hexdigest()
    if meta.get('video_id')!=video_id or meta.get('video_sha256')!=digest:
        raise ValueError('EXACT_EXPORT_METADATA_HASH_MISMATCH')
    scenes=meta.get('pacing')
    if (not isinstance(scenes,list) or not scenes
            or any(not isinstance(s,dict) or not isinstance(s.get('line'),str)
                   or not s['line'].strip() for s in scenes)):
        raise ValueError('EXACT_EXPORT_NARRATION_MISSING')
    expected=' '.join(s['line'] for s in scenes)
    return path,digest,expected

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--input',type=Path,required=True)
    parser.add_argument('--only',choices=['MX101','MX102','MX103'])
    parser.add_argument('--model-dir',default='small',help='Existing local model/cache; no model download in QA')
    args=parser.parse_args()
    ids=[args.only] if args.only else ['MX101','MX102','MX103']
    # Resolve every identity before model loading or transcription.
    inputs=[(vid,*exact_input(args.input,vid)) for vid in ids]
    import numpy as np
    from faster_whisper import WhisperModel
    model=WhisperModel(args.model_dir,device='cpu',compute_type='int8',cpu_threads=4,local_files_only=True)
    for vid,path,digest,expected in inputs:
        raw=subprocess.check_output(['ffmpeg','-v','error','-xerror','-i',str(path),'-vn','-ac','1','-ar','16000','-f','f32le','-'])
        audio=np.frombuffer(raw,dtype='<f4').copy()
        if audio.size<16000 or not np.isfinite(audio).all():
            raise ValueError('INVALID_EXACT_EXPORT_PCM')
        segments,_=model.transcribe(audio,language='vi',beam_size=5,vad_filter=False,condition_on_previous_text=False)
        rows=[{'start':s.start,'end':s.end,'text':s.text,'avg_logprob':s.avg_logprob,'no_speech_prob':s.no_speech_prob} for s in segments]
        actual=' '.join(s['text'] for s in rows)
        ratio,diagnostic=comparison(expected,actual)
        evidence={'video_id':vid,'video_sha256':digest,'method':'faster-whisper small CPU int8, Vietnamese, independent FFmpeg PCM of exact final MP4',
                  'expected_source':'Hash-matched export metadata pacing; not original series file',
                  'telemetry_disabled_before_import':True,'hf_offline':True,'onnx_vad_used':False,
                  'human_audition':False,'agent_audition':False,'approved':False,
                  'expected_narration':expected,'asr_transcript':actual,
                  'normalized_word_sequence_similarity':round(ratio,4),'segments':rows,
                  'numeric_surface_diagnostic':diagnostic}
        (args.input/(vid+'_asr.json')).write_text(json.dumps(evidence,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
        print(json.dumps({'id':vid,'sha256':digest,'similarity':round(ratio,4),'transcript':actual},ensure_ascii=False),flush=True)

if __name__=='__main__':
    main()
