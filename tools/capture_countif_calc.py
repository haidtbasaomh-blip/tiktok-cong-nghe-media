"""Evidence-only native COUNTIF capture on a disposable Linux runner.
Only the initial fictional workbook is prepared via UNO. All demonstrated
changes use native window keyboard events; UNO subsequently reads results.
Never publishes, approves or accesses account credentials.
"""
from __future__ import annotations
import hashlib
import json
import os
from pathlib import Path
import signal
import subprocess
import tempfile
import time

ROWS = (
    ("P-101", "Hoàn tất"), ("P-102", "Chờ duyệt"),
    ("P-103", "Đang làm"), ("P-104", "Hoàn tất"),
    ("P-105", "Chờ duyệt"),
)
FORMULA_DONE = '=COUNTIF(B2:B6;"Hoàn tất")'
FORMULA_WORK = '=COUNTIF(B2:B6;"Đang làm")'
TITLE = "PCGT_COUNTIF_FIXTURE"
OUT = Path("countif-native-capture").resolve()

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def cmd(*args, **kwargs):
    return subprocess.run(args, check=True, **kwargs)

def observed(*args):
    return subprocess.check_output(args, text=True).strip()

def check_result(expected_formula, expected_value, formula, value):
    if formula != expected_formula or value != expected_value:
        raise RuntimeError(f"CALC_RESULT_MISMATCH: {formula!r}, {value!r}")

def run():
    if os.environ.get("GITHUB_ACTIONS") != "true" or not os.environ.get("DISPLAY"):
        raise RuntimeError("DISPOSABLE_GUI_RUNNER_REQUIRED")
    import uno
    from com.sun.star.beans import PropertyValue
    OUT.mkdir(exist_ok=True)
    proof = {"application": "LibreOffice Calc", "data": "fictional PCGT sample",
             "native_keyboard": True, "approved_for_publication": False,
             "narration_review": "NOT_RENDERED", "steps": [], "capture": "FAIL"}
    recorder = None
    office = None
    wm = None
    xlog = None
    temp = tempfile.TemporaryDirectory(prefix="pcgt-countif-")
    try:
        profile = Path(temp.name, "profile").as_uri()
        wm = subprocess.Popen(["openbox"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        office = subprocess.Popen(["soffice", "-env:UserInstallation="+profile,
            "--norestore", "--nofirststartwizard", "--nologo", "--nodefault",
            "--accept=socket,host=127.0.0.1,port=2002;urp;StarOffice.ServiceManager"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        local = uno.getComponentContext()
        resolver = local.ServiceManager.createInstanceWithContext("com.sun.star.bridge.UnoUrlResolver", local)
        context = None
        for _ in range(50):
            try:
                context = resolver.resolve("uno:socket,host=127.0.0.1,port=2002;urp;StarOffice.ComponentContext")
                break
            except Exception:
                time.sleep(.4)
        if context is None:
            raise RuntimeError("CALC_UNO_CONNECTION_TIMEOUT")
        desktop = context.ServiceManager.createInstanceWithContext("com.sun.star.frame.Desktop", context)
        doc = desktop.loadComponentFromURL("private:factory/scalc", "_blank", 0, ())
        sheet = doc.getSheets().getByIndex(0)
        for col, name in enumerate(("Phiếu", "Trạng thái", "", "Kết quả")):
            sheet.getCellByPosition(col,0).String = name
        for row, values in enumerate(ROWS, 1):
            for col, v in enumerate(values):
                sheet.getCellByPosition(col,row).String = v
        for col, width in enumerate((3200, 4600, 800, 4400)):
            sheet.Columns.getByIndex(col).Width = width
        for row in range(6):
            sheet.Rows.getByIndex(row).Height = 800
        sheet.getCellRangeByName("A1:D6").CharHeight = 14
        sheet.getCellRangeByName("A1:D1").CharWeight = 150.0
        sheet.getCellRangeByName("A1:D1").CellBackColor = 0xD8E7F4
        doc.CurrentController.ZoomValue = 125
        f = PropertyValue(); f.Name="FilterName"; f.Value="calc8"
        fixture = OUT / (TITLE+".ods")
        doc.storeAsURL(fixture.as_uri(), (f,))
        proof["fixture_sha256"] = sha(fixture)
        window = None
        for _ in range(30):
            p = subprocess.run(["xdotool","search","--onlyvisible","--name",TITLE],
                               stdout=subprocess.PIPE, text=True)
            ids = p.stdout.split()
            if len(ids)==1:
                window=ids[0]; break
            time.sleep(.5)
        if window is None:
            raise RuntimeError("CALC_NATIVE_WINDOW_NOT_UNIQUE")
        cmd("xdotool","windowactivate","--sync",window)
        cmd("wmctrl","-ir",hex(int(window)),"-b","add,maximized_vert,maximized_horz")
        time.sleep(1)
        def focus():
            active = observed("xdotool","getactivewindow")
            name = observed("xdotool","getwindowname",active)
            if active != window or TITLE not in name or "Calc" not in name:
                raise RuntimeError("CALC_NATIVE_FOCUS_NOT_VERIFIED")
            return name
        def keys(*key):
            focus()
            cmd("xdotool","key","--clearmodifiers",*key)
            time.sleep(.3)
            focus()
        def target(col,row):
            keys("ctrl+Home", *["Right"]*col, *["Down"]*row)
            selected=doc.CurrentController.getSelection()
            if hasattr(selected,"getRangeAddress"):
                a=selected.getRangeAddress(); actual=(a.StartColumn,a.StartRow,a.EndColumn,a.EndRow)
            else:
                a=selected.getCellAddress(); actual=(a.Column,a.Row,a.Column,a.Row)
            if actual!=(col,row,col,row):
                raise RuntimeError("CALC_SELECTION_MISMATCH")
        def replace(value):
            keys("F2","Home","shift+End")
            cmd("xclip","-selection","clipboard",input=value.encode("utf-8"))
            keys("ctrl+v")
            time.sleep(.7)
            keys("Return")
            time.sleep(.6)
        display = os.environ["DISPLAY"]
        def snap(stage, **data):
            winname = focus()
            frame = OUT / (stage+".png")
            cmd("ffmpeg","-nostdin","-loglevel","error","-y","-f","x11grab",
                "-video_size","1280x900","-i",display,"-frames:v","1",str(frame))
            focus()
            proof["steps"].append({"stage":stage,"window":winname,
                                   "frame_sha256":sha(frame),**data})
            dump()
        def dump():
            (OUT/"evidence.json").write_text(json.dumps(proof,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
        target(0,0)
        video = OUT/"actual-calc-screen.mp4"
        xlog = (OUT/"capture-ffmpeg.log").open("wb")
        recorder = subprocess.Popen(["ffmpeg","-nostdin","-loglevel","warning","-y","-f","x11grab",
            "-framerate","15","-video_size","1280x900","-i",display,
            "-an","-c:v","libx264","-preset","veryfast","-crf","21","-pix_fmt","yuv420p",str(video)],
            stdout=subprocess.DEVNULL,stderr=xlog)
        time.sleep(1)
        snap("01_fixture")
        time.sleep(3)
        target(1,1)
        keys(*["shift+Down"]*4)
        sel=doc.CurrentController.getSelection().getRangeAddress()
        if (sel.StartColumn,sel.StartRow,sel.EndColumn,sel.EndRow)!=(1,1,1,5):
            raise RuntimeError("CALC_COUNTIF_RANGE_NOT_VERIFIED")
        snap("02_select_range", selected_range="B2:B6")
        time.sleep(3)
        target(3,1)
        replace(FORMULA_DONE)
        target(3,1)
        result=sheet.getCellRangeByName("D2")
        check_result(FORMULA_DONE,2,result.Formula,result.Value)
        snap("03_formula_two",formula=result.Formula,result=result.Value)
        time.sleep(4)
        target(1,2)
        replace("Hoàn tất")
        if sheet.getCellRangeByName("B3").String!="Hoàn tất":
            raise RuntimeError("CALC_EDIT_NOT_VERIFIED")
        check_result(FORMULA_DONE,3,result.Formula,result.Value)
        target(3,1)
        snap("04_change_to_three",edited_cell="B3",formula=result.Formula,result=result.Value)
        time.sleep(4)
        replace(FORMULA_WORK)
        target(3,1)
        check_result(FORMULA_WORK,1,result.Formula,result.Value)
        snap("05_other_condition_one",formula=result.Formula,result=result.Value)
        time.sleep(4)
        recorder.send_signal(signal.SIGINT)
        recorder.wait(timeout=20)
        recorder=None
        cmd("ffmpeg","-v","error","-i",str(video),"-f","null","-")
        proof["video_sha256"]=sha(video)
        proof["capture"]="PASS"
    except Exception as e:
        proof["error"]=str(e)
        raise
    finally:
        if recorder is not None:
            recorder.send_signal(signal.SIGINT)
            try: recorder.wait(timeout=10)
            except subprocess.TimeoutExpired: recorder.kill()
        if xlog is not None: xlog.close()
        (OUT/"evidence.json").write_text(json.dumps(proof,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
        for p in (office, wm):
            if p and p.poll() is None:
                p.terminate()
                try: p.wait(timeout=8)
                except subprocess.TimeoutExpired: p.kill()
        # Abandon fictional runner profile; no external state changed.
        temp.cleanup()

if __name__ == "__main__":
    run()
