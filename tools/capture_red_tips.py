from native_window_focus import minimize_verified_popups, locked_frame, controlled_light_frame
"""Record real keyboard actions on a disposable Windows desktop; no publisher."""
import ctypes
from ctypes import wintypes
import hashlib
import http.server
import json
import os
from pathlib import Path
import subprocess
import threading
import time
import urllib.request

import pyautogui as ui
from PIL import ImageGrab
import websocket
from native_text_input import type_native_query
from native_find_control import NativeFindControl, verify_find_edit, verify_edit_foreground, owned_find_popup, perform_find_key
import atexit
from native_window_focus import focus_verified, unique_window, on_verified_window, is_runner_wsl_popup, checked_frame, verified_find_query

if os.environ.get('GITHUB_ACTIONS')!='true':raise RuntimeError('DISPOSABLE_GITHUB_RUNNER_REQUIRED')

ROOT=Path('native-capture'); ROOT.mkdir(exist_ok=True)
user32=ctypes.windll.user32
user32.IsWindowVisible.argtypes=[wintypes.HWND]
user32.GetWindowTextW.argtypes=[wintypes.HWND,wintypes.LPWSTR,ctypes.c_int]
user32.GetClassNameW.argtypes=[wintypes.HWND,wintypes.LPWSTR,ctypes.c_int]
user32.GetForegroundWindow.restype=wintypes.HWND
user32.GetAncestor.argtypes=[wintypes.HWND,wintypes.UINT]
user32.GetAncestor.restype=wintypes.HWND
user32.GetWindowThreadProcessId.argtypes=[wintypes.HWND,ctypes.POINTER(wintypes.DWORD)]
user32.IsWindow.argtypes=[wintypes.HWND]
user32.IsIconic.argtypes=[wintypes.HWND]
user32.SetForegroundWindow.argtypes=[wintypes.HWND]
user32.ShowWindow.argtypes=[wintypes.HWND,ctypes.c_int]
user32.PostMessageW.argtypes=[wintypes.HWND,wintypes.UINT,wintypes.WPARAM,wintypes.LPARAM]
user32.GetClipboardData.argtypes=[wintypes.UINT]
user32.GetClipboardData.restype=wintypes.HANDLE
kernel32=ctypes.windll.kernel32
kernel32.GlobalLock.argtypes=[wintypes.HANDLE];kernel32.GlobalLock.restype=ctypes.c_void_p
kernel32.GlobalUnlock.argtypes=[wintypes.HANDLE]
kernel32.GlobalSize.argtypes=[wintypes.HANDLE];kernel32.GlobalSize.restype=ctypes.c_size_t
try: ctypes.windll.shcore.SetProcessDpiAwareness(2)
except Exception: pass
ui.FAILSAFE=True

def windows():
    found=[]
    callback=ctypes.WINFUNCTYPE(wintypes.BOOL,wintypes.HWND,wintypes.LPARAM)
    @callback
    def collect(hwnd,_):
        s=ctypes.create_unicode_buffer(512); user32.GetWindowTextW(hwnd,s,512)
        if user32.IsWindowVisible(hwnd): found.append((hwnd,s.value))
        return True
    user32.EnumWindows(collect,0)
    return found

def edge_window(fragment):
    for _ in range(50):
        rows=[]
        for h,t in windows():
            cl=ctypes.create_unicode_buffer(256)
            user32.GetClassNameW(wintypes.HWND(h),cl,256)
            rows.append((h,t,cl.value))
        h=unique_window(rows,fragment)
        if h is not None:return h
        time.sleep(.3)
    raise RuntimeError('Native browser target unavailable: '+fragment)

ACTIVE_HWND=None

def focus(h):
    global ACTIVE_HWND
    def diagnostic(data):
        (ROOT/'focus-diagnostic.json').write_text(json.dumps(data,indent=2),encoding='utf8')
        ImageGrab.grab().convert('RGB').save(ROOT/'focus-diagnostic.jpg')
    result=focus_verified(h,user32,lambda:ui.press('alt'),time.sleep,diagnostic)
    ACTIVE_HWND=h
    if result['attempts']:print('NATIVE_FOCUS_VERIFIED',json.dumps(result),flush=True)
    return result

def rect(h):
    b=wintypes.RECT(); user32.GetWindowRect(wintypes.HWND(h),ctypes.byref(b))
    return [b.left,b.top,b.right,b.bottom]

POPUPS_DISMISSED=0
POPUP_HANDLES=set()
POPUP_LOCK=threading.RLock()
POPUP_ERRORS=[]
FIND_CHECKS=[]

def runner_popups():
    found=[]
    for h,title in windows():
        cls=ctypes.create_unicode_buffer(256);user32.GetClassNameW(wintypes.HWND(h),cls,256)
        if is_runner_wsl_popup(title,cls.value,os.environ.get('SystemRoot',r'C:\Windows')) and not user32.IsIconic(wintypes.HWND(h)):found.append(h)
    return found

def minimize_known_runner_popups():
    global POPUPS_DISMISSED
    with POPUP_LOCK:
        rows=[]
        for h,title in windows():
            cls=ctypes.create_unicode_buffer(256)
            user32.GetClassNameW(wintypes.HWND(h),cls,256)
            rows.append((h,title,cls.value))
        settling=any(is_runner_wsl_popup(title,cls,os.environ.get('SystemRoot',r'C:\Windows')) and not user32.IsIconic(wintypes.HWND(h)) for h,title,cls in rows)
        changed=minimize_verified_popups(rows,user32,os.environ.get('SystemRoot',r'C:\Windows'),POPUP_HANDLES)
        if settling:time.sleep(.35)
        POPUPS_DISMISSED=len(POPUP_HANDLES)
        for hwnd in changed:print('RUNNER_WSL_POPUP_MINIMIZED',hwnd,flush=True)

def ensure_foreground():
    if POPUP_ERRORS:raise RuntimeError(POPUP_ERRORS[0])
    minimize_known_runner_popups()
    on_verified_window(ACTIVE_HWND,user32,focus,lambda:None)

def watch_runner_popups():
    deadline=time.monotonic()+300
    while time.monotonic()<deadline:
        try:minimize_known_runner_popups()
        except Exception as ex:
            POPUP_ERRORS.append(str(ex));return
        time.sleep(.1)

def clipboard_query(clear=False):
    for _ in range(5):
        if user32.OpenClipboard(None):break
        time.sleep(.05)
    else:raise RuntimeError('Runner clipboard unavailable')
    try:
        if clear:
            if not user32.EmptyClipboard():raise RuntimeError('Runner clipboard clear failed')
            return None
        handle=user32.GetClipboardData(13)
        if not handle:return None
        size=kernel32.GlobalSize(handle)
        if not 0<size<=8192:return None
        ptr=kernel32.GlobalLock(handle)
        if not ptr:return None
        try:return ctypes.wstring_at(ptr,size//2).split('\0',1)[0]
        finally:kernel32.GlobalUnlock(handle)
    finally:user32.CloseClipboard()

def cdp(method,params=None,target_id=None):
    if target_id is None:
        meta=json.load(urllib.request.urlopen('http://127.0.0.1:9222/json/version',timeout=10))
    else:
        listed=json.load(urllib.request.urlopen('http://127.0.0.1:9222/json/list',timeout=10))
        matches=[t for t in listed if t['id']==target_id and t['type']=='page' and t['url'].startswith(BASE)]
        if len(matches)!=1:raise RuntimeError('Owned local CDP target not verified')
        meta=matches[0]
    ws=websocket.create_connection(meta['webSocketDebuggerUrl'],timeout=10,suppress_origin=True)
    try:
        ws.send(json.dumps({'id':1,'method':method,'params':params or {}}))
        while True:
            response=json.loads(ws.recv())
            if response.get('id')==1:
                if 'error' in response:raise RuntimeError(response['error'])
                return response.get('result',{})
    finally:ws.close()

def targets():
    return [x for x in cdp('Target.getTargets')['targetInfos'] if x['type']=='page']

def activate(target):
    token='VIGLACERA-TARGET-'+target
    result=cdp('Runtime.evaluate',{'expression':'document.title='+json.dumps(token),'returnByValue':True},target_id=target)
    if 'exceptionDetails' in result:raise RuntimeError('Native target title binding failed')
    cdp('Target.activateTarget',{'targetId':target}); time.sleep(.4)
    h=edge_window(token); focus(h); return h

def open_page(name,new_window=False):
    r=cdp('Target.createTarget',{'url':BASE+name,'newWindow':new_window})
    time.sleep(1); activate(r['targetId']); return r['targetId']

def assert_page(name,present=True):
    actual=any(x['url']==BASE+name for x in targets())
    if actual!=present:raise RuntimeError('Native keyboard result wrong for '+name)

def perform(keys):
    ensure_foreground()
    on_verified_window(ACTIVE_HWND,user32,focus,lambda:ui.hotkey(*keys))
    time.sleep(.35)

def find_diagnostics(text):
    expected=text
    try:value=clipboard_query()
    except Exception as ex:value=type(ex).__name__
    summary={'expected':expected,'clipboard_type':type(value).__name__,'clipboard_length':len(value) if isinstance(value,str) else None,'clipboard_exact':value==expected,'clipboard_repr':repr(value) if value is None or isinstance(value,str) and len(value)<=40 else 'non-query content omitted'}
    script=r'''
Add-Type -AssemblyName UIAutomationClient
Add-Type -AssemblyName UIAutomationTypes
$root=[System.Windows.Automation.AutomationElement]::FromHandle([intptr]HWND_VALUE)
$cond=New-Object System.Windows.Automation.PropertyCondition([System.Windows.Automation.AutomationElement]::ControlTypeProperty,[System.Windows.Automation.ControlType]::Edit)
$values=@()
foreach($el in $root.FindAll([System.Windows.Automation.TreeScope]::Descendants,$cond)){
  $vp=$null
  if($el.TryGetCurrentPattern([System.Windows.Automation.ValuePattern]::Pattern,[ref]$vp)){
    $r=$el.Current.BoundingRectangle
    $values+=@{name=$el.Current.Name;id=$el.Current.AutomationId;value=$vp.Current.Value;x=$r.X;y=$r.Y;width=$r.Width;height=$r.Height}
  }
}
ConvertTo-Json -InputObject @($values) -Compress
'''
    try:
        result=subprocess.run(['powershell','-NoProfile','-NonInteractive','-Command',script.replace('HWND_VALUE',str(ACTIVE_HWND))],capture_output=True,text=True,timeout=15)
        summary['uia_exit']=result.returncode
        summary['uia_values']=json.loads(result.stdout.strip().lstrip('\ufeff')) if result.returncode==0 else []
        if result.returncode:summary['uia_error']=result.stderr[-800:]
    except Exception as ex:summary['uia_error']=str(ex)[:300]
    ImageGrab.grab().convert('RGB').save(ROOT/'find-diagnostic.jpg')
    (ROOT/'find-diagnostic.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf8')
    print('NATIVE_FIND_DIAGNOSTIC',json.dumps(summary,ensure_ascii=False),flush=True)

def find_popup_owned(actual,expected):
    def pid(hwnd):
        value=wintypes.DWORD();user32.GetWindowThreadProcessId(wintypes.HWND(hwnd),ctypes.byref(value));return value.value
    def cls(hwnd):
        value=ctypes.create_unicode_buffer(256);user32.GetClassNameW(wintypes.HWND(hwnd),value,256);return value.value
    owner=lambda hwnd:user32.GetAncestor(wintypes.HWND(hwnd),3)
    valid=owned_find_popup(actual,expected,owner,pid,cls)
    print('NATIVE_FIND_POPUP_OWNERSHIP',json.dumps({'actual':actual,'expected':expected,'root_owner':owner(actual),'actual_pid':pid(actual),'expected_pid':pid(expected),'actual_class':cls(actual),'expected_class':cls(expected),'verified':valid}),flush=True)
    return valid

def search_unwrapped(text):
    def type_text(value):
        ensure_foreground()
        if FIND_CONTROL.query(ACTIVE_HWND,'focus')['focused'] is not True:raise RuntimeError('NATIVE_FIND_FOCUS_LOST_BEFORE_TYPE')
        def focused_input():
            if FIND_CONTROL.query(ACTIVE_HWND,'focus')['focused'] is not True:raise RuntimeError('NATIVE_FIND_FOCUS_LOST_BEFORE_TYPE')
            focus_evidence=verify_edit_foreground(ACTIVE_HWND,user32.GetForegroundWindow,lambda:FIND_CONTROL.query(ACTIVE_HWND,'read')['focused'],time.sleep,owned_foreground=find_popup_owned)
            print('NATIVE_EDIT_FOCUS_STABLE',json.dumps(focus_evidence),flush=True)
            return type_native_query(value)
        evidence=on_verified_window(ACTIVE_HWND,user32,focus,focused_input)
        print('NATIVE_TEXT_EVENTS',json.dumps(evidence),flush=True)
    result=verify_find_edit(text,perform,type_text,lambda:FIND_CONTROL.query(ACTIVE_HWND,'focus')['focused'],lambda:FIND_CONTROL.query(ACTIVE_HWND,'read')['value'],time.sleep)
    FIND_CHECKS.append(result)
    print('NATIVE_FIND_VALUE_VERIFIED',json.dumps(result),flush=True)

def navigate_find(keys):
    ensure_foreground()
    evidence=perform_find_key(keys,lambda:FIND_CONTROL.query(ACTIVE_HWND,'focus')['focused'],lambda:verify_edit_foreground(ACTIVE_HWND,user32.GetForegroundWindow,lambda:FIND_CONTROL.query(ACTIVE_HWND,'read')['focused'],time.sleep,owned_foreground=find_popup_owned),lambda value:ui.hotkey(*value),time.sleep)
    print('NATIVE_FIND_NAVIGATION_KEYS',json.dumps(evidence),flush=True)

def search(text):
    try:return search_unwrapped(text)
    finally:find_diagnostics(text)

def desktop_setup():
    if ui.size().width<800:raise RuntimeError('Desktop too small')
    initial=ImageGrab.grab().convert('RGB')
    initial.save(ROOT/'desktop-before.jpg')
    # Existing verified ARM Windows runner initial privacy page, only on this throwaway runner.
    if initial.size==(1024,768) and all(initial.getpixel(p)[2]>120 and initial.getpixel(p)[0]<40
            for p in ((560,375),(560,598),(829,657))):
        ui.click(570,375);ui.click(570,598);ui.click(865,653);time.sleep(2)
        more=ImageGrab.grab().convert('RGB')
        if all(more.getpixel(p)[2]>110 for p in ((560,326),(560,499),(829,657))):
            for p in ((560,326),(560,499)):
                if more.getpixel(p)[0]<40:ui.click(*p)
            ui.click(867,657);time.sleep(12)
    ui.press('escape')
    subprocess.run(['taskkill','/F','/IM','wsl.exe'],capture_output=True)
    ui.hotkey('win','d');time.sleep(1)

desktop_setup()
pages=ROOT/'pages';pages.mkdir(exist_ok=True)
STYLE='body{font:38px Segoe UI,sans-serif;padding:38px;background:#edf5ff;color:#122b46}h1{font-size:46px;color:#153f71}section{margin:50px 0;padding:25px;border-left:8px solid #1a66aa;background:white}small{font-size:23px}'
for name,title,text in [('a','TAI LIEU A','HUONG DAN CONG VIEC'),('b','GHI CHU B','CAC VIEC CAN LAM'),('c','TRANG CAN TIM','DA MO LAI DUNG TRANG')]:
    (pages/(name+'.html')).write_text(f'<html><head><title>{title}</title><style>{STYLE}</style></head><body><small>VI DU MINH HOA - KHONG CO DU LIEU CA NHAN</small><h1>{title}</h1><section>{text}</section><section>Doc va doi chieu noi dung.</section></body></html>',encoding='utf8')
sections=''.join(f'<section><h2>{t}</h2><p>{p}</p></section>' for t,p in [
 ('1. KIEM TRA','Xem lai tai lieu truoc khi sua.'),('2. SAO LUU','Tao ban sao truoc khi doi du lieu.'),
 ('3. DOI CHIEU','Kiem tra ten tep va noi luu.'),('4. SAO LUU','Thu mo ban sao de kiem tra.'),
 ('5. HOAN TAT','Ghi lai ket qua cong viec.'),('6. SAO LUU','Giu ban sao o noi phu hop.')])
(pages/'find.html').write_text(f'<html><head><title>CHECKLIST BAO TRI</title><style>{STYLE}</style></head><body><h1>CHECKLIST BAO TRI</h1><small>DU LIEU VI DU TU TAO</small>{sections}</body></html>',encoding='utf8')
handler=lambda *args,**kw:http.server.SimpleHTTPRequestHandler(*args,directory=str(pages),**kw)
server=http.server.ThreadingHTTPServer(('127.0.0.1',0),handler)
threading.Thread(target=server.serve_forever,daemon=True).start()
BASE=f'http://127.0.0.1:{server.server_port}/'
exe=next((Path(p)/'Microsoft/Edge/Application/msedge.exe' for p in [os.environ.get('ProgramFiles(x86)',''),os.environ.get('ProgramFiles','')] if (Path(p)/'Microsoft/Edge/Application/msedge.exe').exists()),None)
if exe is None:raise RuntimeError('Microsoft Edge missing')
profile=(ROOT/'edge-profile').resolve()
subprocess.Popen([str(exe),'--no-first-run','--no-default-browser-check','--remote-debugging-port=9222',
 '--remote-allow-origins=*','--user-data-dir='+str(profile),'--window-position=0,0','--window-size=1024,720',
 '--disable-features=msEdgeSidebarV2,msEdgeShowFeatureRecommendations',BASE+'a.html'])
for _ in range(60):
    try:cdp('Browser.getVersion');break
    except Exception:time.sleep(.5)
else:raise RuntimeError('Native browser failed to start')
h=edge_window('TAI LIEU A');focus(h);user32.ShowWindow(wintypes.HWND(h),3);time.sleep(1)

if os.environ.get('NATIVE_FOCUS_SMOKE_ONLY')=='true':
    a=open_page('a.html',True);ha=activate(a)
    b=open_page('b.html',True);hb=activate(b)
    if ha==hb:raise RuntimeError('Smoke requires two distinct native windows')
    results=[]
    for handle,direction in ((ha,'left'),(hb,'right'),(ha,None),(hb,None)):
        results.append(focus(handle))
        if direction:perform(('win',direction));ui.press('escape')
    ImageGrab.grab().convert('RGB').save(ROOT/'focus-smoke.jpg')
    (ROOT/'capture.json').write_text(json.dumps({'mode':'focus_smoke_only','results':results,'distinct_windows':[ha,hb],'native_capture_completed':False,'publish_enabled':False},indent=2),encoding='utf8')
    print('NATIVE_FOCUS_SMOKE_PASS',flush=True)
    raise SystemExit(0)

threading.Thread(target=watch_runner_popups,daemon=True).start()
FIND_CONTROL=None
def initialize_find_control():
    global FIND_CONTROL
    if FIND_CONTROL is None:
        FIND_CONTROL=NativeFindControl()
        atexit.register(FIND_CONTROL.close)
    return FIND_CONTROL

if os.environ.get('NATIVE_FIND_SMOKE_ONLY')=='true':
    initialize_find_control()
    target=open_page('find.html',True);focus(activate(target))
    search('SAO LUU')
    (ROOT/'capture.json').write_text(json.dumps({'mode':'native_find_smoke','find_checks':FIND_CHECKS,'publish_enabled':False},indent=2),encoding='utf8')
    print('NATIVE_FIND_SMOKE_PASS',flush=True)
    raise SystemExit(0)

spec=json.loads(Path('series/anh_khoi_red_tips_20261213.json').read_text(encoding='utf8'))
metadata={'platform':subprocess.check_output(['cmd','/c','ver'],text=True).strip(),'desktop':list(ui.size()),'browser':cdp('Browser.getVersion'),'fps':6,'videos':{},'capture_complete':False}

FRAME_REJECTIONS=[]
def frame_rejection(vid,scene,data):
    event={'video':vid,'scene':scene,**data}
    FRAME_REJECTIONS.append(event)
    # Only bounded technical reasons; no screenshot, page text, profile or input.
    (ROOT/'frame-diagnostic.json').write_text(json.dumps({'rejections':FRAME_REJECTIONS[-20:],'total':len(FRAME_REJECTIONS),'publish_enabled':False},indent=2),encoding='utf8')
    print('NATIVE_FRAME_REJECTED',json.dumps(event),flush=True)

def record(vid,scene,seconds,actions,target):
    folder=ROOT/vid;folder.mkdir(exist_ok=True)
    rows=[];start=time.monotonic();done=set();n=0
    while time.monotonic()-start<seconds:
        elapsed=time.monotonic()-start
        for i,(when,fn) in enumerate(actions):
            if i not in done and elapsed>=when:fn();done.add(i)
        image=locked_frame(POPUP_LOCK,ensure_foreground,lambda:ImageGrab.grab().convert('RGB'),lambda:bool(runner_popups()) or user32.GetForegroundWindow()!=ACTIVE_HWND,frame_valid=controlled_light_frame,diagnostic=lambda data:frame_rejection(vid,scene,data),settle=time.sleep)
        x,y=ui.position();name=f'{scene:02d}-{n:04d}.jpg'
        image.save(folder/name,quality=85)
        rows.append({'time':round(time.monotonic()-start,3),'file':name,'cursor':[x,y]})
        n+=1;time.sleep(max(0,1/6-(time.monotonic()-start-elapsed)))
    if len(done)!=len(actions):raise RuntimeError('Native action missed')
    return {'seconds':seconds,'frames':rows,'target':target,'actions_executed':len(done)}

# Browser and OS keyboard actions, backed by CDP target identity / Win32 geometry.
for video in spec['videos']:
    kind=video['kind'];vid=video['id'];sc=[]
    if kind=='restore':
        a=next(x['targetId'] for x in targets() if x['url']==BASE+'a.html');b=open_page('b.html');c=open_page('c.html');perform(('ctrl','w'));assert_page('c.html',False)
        plans=[([], [0,0,1000,70]),([], [0,0,1000,70]),
          ([(2,lambda:perform(('ctrl','shift','t'))),(4,lambda:assert_page('c.html'))],[0,0,1000,70]),
          ([(1,lambda:perform(('ctrl','w'))),(3,lambda:activate(b)),(4,lambda:perform(('ctrl','w')))], [0,0,1000,70]),
          ([(2,lambda:perform(('ctrl','shift','t'))),(4,lambda:assert_page('b.html'))],[0,0,1000,70]),
          ([(2,lambda:perform(('ctrl','shift','t'))),(4,lambda:assert_page('c.html'))],[0,0,1000,70]),
          ([],[45,160,960,410])]
    elif kind=='snap':
        a=open_page('a.html',True);h_a=activate(a);b=open_page('b.html',True);h_b=activate(b)
        if h_a==h_b:raise RuntimeError('Two native windows required for Snap')
        def snap_left():focus(h_a);perform(('win','left'));on_verified_window(ACTIVE_HWND,user32,focus,lambda:ui.press('escape'))
        def snap_right():focus(h_b);perform(('win','right'));on_verified_window(ACTIVE_HWND,user32,focus,lambda:ui.press('escape'))
        def verify_split():
            ra,rb=rect(h_a),rect(h_b);w=ui.size().width
            if not(ra[0]<w*.1 and w*.35<ra[2]<w*.75 and rb[0]>w*.3 and rb[2]>w*.85):raise RuntimeError('Native Snap geometry not verified')
            metadata['snap_bounds']={'left':ra,'right':rb}
        plans=[([],[0,60,1020,690]), ([(2,lambda:focus(h_a))],[0,60,510,690]),
          ([(2,snap_left)],[0,60,510,690]), ([(2,lambda:focus(h_b))],[510,60,1020,690]),
          ([(2,snap_right),(5,verify_split)],[510,60,1020,690]),
          ([(2,lambda:focus(h_a))],[0,60,510,690]),([],[0,60,1020,690])]
    else:
        initialize_find_control()
        # Restore a full-size single native browser for the Find-on-page demonstration.
        t=open_page('find.html',True);h=activate(t);focus(h);user32.ShowWindow(wintypes.HWND(h),3);time.sleep(.5)
        # Search helper is shared with the short native diagnostic.

        plans=[([],[0,100,1020,690]), ([(2,lambda:perform(('ctrl','f')))],[550,55,1020,155]),
          ([(2,lambda:search('SAO LUU'))],[550,55,1020,155]),
          ([(2,lambda:navigate_find(('enter',)))],[550,55,1020,155]),
          ([(2,lambda:navigate_find(('shift','enter')))],[550,55,1020,155]),
          ([(2,lambda:search('SAO LUUU')),(5,lambda:search('SAO LUU'))],[550,55,1020,155]),
          ([(2,lambda:navigate_find(('escape',)))],[0,100,1020,690])]
    for i,((seconds,*_), (actions,target)) in enumerate(zip(video['scenes'],plans)):
        sc.append(record(vid,i,seconds,actions,target))
    metadata['videos'][vid]={'kind':kind,'scenes':sc,'native_action_capture':True}
    (ROOT/'capture.json').write_text(json.dumps(metadata,ensure_ascii=False,indent=2),encoding='utf8')
    print('NATIVE_CAPTURE_COMPLETE',vid,flush=True)
metadata['runner_wsl_popups_dismissed']=POPUPS_DISMISSED
if [x['query'] for x in FIND_CHECKS]!=['SAO LUU','SAO LUUU','SAO LUU']:raise RuntimeError('Native Find result checks incomplete')
metadata['native_find_checks']=FIND_CHECKS
metadata['capture_complete']=True
(ROOT/'capture.json').write_text(json.dumps(metadata,ensure_ascii=False,indent=2),encoding='utf8')
# No profile/cookies/history are exported. Only original example pages and recorded frames.
print('REAL_WINDOWS_CAPTURE_COMPLETE',flush=True)


