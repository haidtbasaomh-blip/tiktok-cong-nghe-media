"""Recheck one immutable raw capture for QA-only rendering; no approval or publisher."""
import hashlib,json,math,re
from pathlib import Path
from PIL import Image
from native_window_focus import controlled_light_frame

EXPECTED_METADATA="61ea25da23d76456c89bcd7cf5f6f8d65d291ffbbd2224d08e5cccb9a324f558"
EXPECTED_COUNTS={"TIP101":339,"TIP102":341,"TIP103":298}

def verify(root):
    root=Path(root)
    data=(root/"capture.json").read_bytes()
    if hashlib.sha256(data).hexdigest()!=EXPECTED_METADATA:
        raise RuntimeError("PINNED_CAPTURE_METADATA_MISMATCH")
    doc=json.loads(data)
    if doc.get("capture_complete") is not True or set(doc["videos"])!=set(EXPECTED_COUNTS):
        raise RuntimeError("PINNED_CAPTURE_INCOMPLETE")
    counts={}
    for vid,total in EXPECTED_COUNTS.items():
        video=doc["videos"][vid]
        if video.get("native_action_capture") is not True or len(video["scenes"])!=7 or sum(s["seconds"] for s in video["scenes"])!=58:
            raise RuntimeError("PINNED_NATIVE_SCENES_INVALID")
        names=set()
        for scene in video["scenes"]:
            previous=-1
            for row in scene["frames"]:
                name=row["file"]
                if not re.fullmatch(r"[0-9]{2}-[0-9]{4}\.jpg",name) or name in names:
                    raise RuntimeError("PINNED_FRAME_IDENTITY_INVALID")
                names.add(name)
                at=row["time"]
                if not isinstance(at,(float,int)) or not math.isfinite(at) or at<previous:
                    raise RuntimeError("PINNED_FRAME_TIME_INVALID")
                previous=at
                with Image.open(root/vid/name) as im:
                    im.load()
                    if im.size!=(1024,768) or controlled_light_frame(im) is not True:
                        raise RuntimeError("PINNED_FRAME_QUALITY_FAILED")
        if len(names)!=total:
            raise RuntimeError("PINNED_FRAME_COUNT_MISMATCH")
        counts[vid]=len(names)
    result={"status":"PINNED_RAW_RECHECK_PASS","source_run":49753638538,"source_artifact":16978176179,"metadata_sha256":EXPECTED_METADATA,"decoded_frames":counts,"raw_capture_reused":True,"new_capture":False,"approved_for_publication":False}
    print(json.dumps(result),flush=True)
    return result

if __name__=="__main__":
    import sys
    verify(sys.argv[1])
