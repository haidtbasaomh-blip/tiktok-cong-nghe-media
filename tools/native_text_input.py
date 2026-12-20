"""Native Unicode key events for bounded tutorial queries on disposable CI only."""
import ctypes
import os

WORD=ctypes.c_uint16
DWORD=ctypes.c_uint32
ULONG_PTR=ctypes.c_size_t
class KEYBDINPUT(ctypes.Structure):
    _fields_=[('wVk',WORD),('wScan',WORD),('dwFlags',DWORD),('time',DWORD),('dwExtraInfo',ULONG_PTR)]
class MOUSEINPUT(ctypes.Structure):
    _fields_=[('dx',ctypes.c_int32),('dy',ctypes.c_int32),('mouseData',DWORD),('dwFlags',DWORD),('time',DWORD),('dwExtraInfo',ULONG_PTR)]
class HARDWAREINPUT(ctypes.Structure):
    _fields_=[('uMsg',DWORD),('wParamL',WORD),('wParamH',WORD)]
class INPUT_UNION(ctypes.Union):
    _fields_=[('ki',KEYBDINPUT),('mi',MOUSEINPUT),('hi',HARDWAREINPUT)]
class INPUT(ctypes.Structure):
    _fields_=[('type',DWORD),('data',INPUT_UNION)]

def unicode_events(text):
    if not isinstance(text,str) or not text or len(text)>40 or not text.isascii() or not text.isprintable():
        raise ValueError('INVALID_NATIVE_TUTORIAL_QUERY')
    events=(INPUT*(2*len(text)))()
    for i,ch in enumerate(text):
        for offset,flags in ((0,4),(1,6)):
            events[2*i+offset].type=1
            events[2*i+offset].data.ki=KEYBDINPUT(0,ord(ch),flags,0,0)
    return events

def replace_events(text):
    typed=unicode_events(text)
    events=(INPUT*(len(typed)+4))()
    for i,(vk,flags) in enumerate(((0x11,0),(0x41,0),(0x41,2),(0x11,2))):
        events[i].type=1;events[i].data.ki=KEYBDINPUT(vk,0,flags,0,0)
    for i,event in enumerate(typed):events[i+4]=event
    return events

def send_checked(text,send):
    events=replace_events(text)
    accepted=send(len(events),events,ctypes.sizeof(INPUT))
    if accepted!=len(events):raise RuntimeError('NATIVE_SENDINPUT_INCOMPLETE')
    return {'events_sent':accepted,'input_size':ctypes.sizeof(INPUT),'method':'Windows SendInput KEYEVENTF_UNICODE'}

def type_native_query(text):
    if os.name!='nt' or os.environ.get('GITHUB_ACTIONS')!='true':raise RuntimeError('DISPOSABLE_WINDOWS_RUNNER_REQUIRED')
    api=ctypes.WinDLL('user32',use_last_error=True)
    api.SendInput.argtypes=[ctypes.c_uint,ctypes.POINTER(INPUT),ctypes.c_int]
    api.SendInput.restype=ctypes.c_uint
    # Never reset modifiers or bypass security restrictions; stop on an unsafe key state.
    if any(api.GetAsyncKeyState(vk)&0x8000 for vk in (0x10,0x11,0x12,0x5B,0x5C)):
        raise RuntimeError('NATIVE_MODIFIER_STILL_PRESSED')
    return send_checked(text,api.SendInput)
