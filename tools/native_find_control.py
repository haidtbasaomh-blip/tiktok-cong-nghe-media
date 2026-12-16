"""Read/focus one owned Edge Find edit via inbox Windows UI Automation.
Never assigns ValuePattern.Value or fabricates the query; typing remains native.
"""
import json
import os
import queue
import subprocess
import threading
import tempfile
from pathlib import Path

SCRIPT=r'''
$ErrorActionPreference='Stop'
[Console]::InputEncoding=New-Object System.Text.UTF8Encoding($false)
[Console]::OutputEncoding=New-Object System.Text.UTF8Encoding($false)
if([Threading.Thread]::CurrentThread.GetApartmentState() -ne 'MTA'){throw 'Native UIA requires MTA'}
Add-Type -AssemblyName UIAutomationTypes
Add-Type -AssemblyName UIAutomationClient
[Console]::Error.WriteLine('UIA_PHASE initialize-root-start')
$warmupRoot=[System.Windows.Automation.AutomationElement]::RootElement
if($null -eq $warmupRoot){throw 'UIA root initialization failed'}
[Console]::Error.WriteLine('UIA_PHASE initialize-root-complete')
[Console]::WriteLine('{"ready":true,"apartment":"MTA"}');[Console]::Out.Flush()
while($null -ne ($line=[Console]::ReadLine())){
  $q=$null
  try{
    [Console]::Error.WriteLine('UIA_PHASE request-read')
    $q=ConvertFrom-Json $line
    if($q.action -notin @('focus','read') -or [long]$q.window -le 0){throw 'Invalid native query'}
    [Console]::Error.WriteLine('UIA_PHASE from-handle-start')
    $root=[System.Windows.Automation.AutomationElement]::FromHandle([intptr][long]$q.window)
    [Console]::Error.WriteLine('UIA_PHASE from-handle-complete')
    $cond=New-Object -TypeName System.Windows.Automation.PropertyCondition -ArgumentList @([System.Windows.Automation.AutomationElement]::ControlTypeProperty,[System.Windows.Automation.ControlType]::Edit)
    [Console]::Error.WriteLine('UIA_PHASE find-start')
    $matches=@($root.FindAll([System.Windows.Automation.TreeScope]::Descendants,$cond) | Where-Object {$_.Current.Name -eq 'Find on page' -and -not $_.Current.IsOffscreen -and $_.Current.IsEnabled})
    if($matches.Count -ne 1){throw 'Unique visible Find edit not found'}
    $el=$matches[0]
    [Console]::Error.WriteLine('UIA_PHASE element-found')
    if($q.action -eq 'focus'){$el.SetFocus()}
    [Console]::Error.WriteLine('UIA_PHASE focus-complete')
    $vp=$null
    if(-not $el.TryGetCurrentPattern([System.Windows.Automation.ValuePattern]::Pattern,[ref]$vp)){throw 'Find edit ValuePattern unavailable'}
    $r=@{request_id=$q.request_id;window=[long]$q.window;name=$el.Current.Name;automation_id=$el.Current.AutomationId;focused=$el.Current.HasKeyboardFocus;value=$vp.Current.Value}
    [Console]::WriteLine((ConvertTo-Json -InputObject $r -Compress))
  }catch{
    [Console]::WriteLine((ConvertTo-Json -InputObject @{request_id=$q.request_id;error=$_.Exception.Message} -Compress))
  }
}
'''

def valid_ready(reply):
    return isinstance(reply,dict) and reply.get('ready') is True and reply.get('apartment')=='MTA'

class NativeFindControl:
    def __init__(self):
        if os.name!='nt' or os.environ.get('GITHUB_ACTIONS')!='true':
            raise RuntimeError('DISPOSABLE_WINDOWS_RUNNER_REQUIRED')
        self.messages=queue.Queue();self.seq=0
        self.errors=[]
        self.script_dir=tempfile.TemporaryDirectory(prefix='viglacera-uia-')
        script=Path(self.script_dir.name)/'native-find-control.ps1'
        script.write_text(SCRIPT,encoding='utf-8-sig')
        try:
            self.process=subprocess.Popen(['powershell','-NoProfile','-NoLogo','-NonInteractive','-Mta','-File',str(script)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,encoding='utf-8',bufsize=1,creationflags=subprocess.CREATE_NO_WINDOW)
            def reader():
                try:
                    for line in self.process.stdout:self.messages.put(line)
                finally:self.messages.put(None)
            def errors():
                for line in self.process.stderr:
                    self.errors.append(line.strip()[:300]);self.errors[:]=self.errors[-4:]
            threading.Thread(target=reader,daemon=True).start()
            threading.Thread(target=errors,daemon=True).start()
            if not valid_ready(self._receive(15)):raise RuntimeError('NATIVE_FIND_UIA_NOT_READY')
        except Exception:
            self.close();raise

    def _receive(self,timeout=5):
        try:line=self.messages.get(timeout=timeout)
        except queue.Empty:
            code=self.process.poll()
            detail='; '.join(self.errors)
            self.close();raise RuntimeError('NATIVE_FIND_UIA_TIMEOUT exit='+str(code)+' stderr='+detail)
        if line is None:
            code=self.process.poll();self.close()
            raise RuntimeError('NATIVE_FIND_UIA_EOF exit='+str(code)+' stderr='+'; '.join(self.errors))
        try:result=json.loads(line)
        except (ValueError,TypeError):
            self.close();raise RuntimeError('NATIVE_FIND_UIA_INVALID_JSON')
        if not isinstance(result,dict):
            self.close();raise RuntimeError('NATIVE_FIND_UIA_INVALID_REPLY')
        return result

    def query(self,window,action):
        if type(window) is not int or window<=0 or action not in ('focus','read'):
            raise ValueError('INVALID_NATIVE_FIND_CONTROL_REQUEST')
        self.seq+=1
        self.process.stdin.write(json.dumps({'request_id':self.seq,'window':window,'action':action})+'\n');self.process.stdin.flush()
        result=self._receive()
        if result.get('request_id')!=self.seq or result.get('error'):
            raise RuntimeError('NATIVE_FIND_UIA_ERROR: '+str(result.get('error','reply identity')))
        if result.get('window')!=window or result.get('name')!='Find on page' or not isinstance(result.get('value'),str):
            raise RuntimeError('NATIVE_FIND_UIA_WRONG_CONTROL')
        return result

    def close(self):
        process=getattr(self,'process',None)
        if process is not None and process.poll() is None:
            process.terminate()
            try:process.wait(timeout=2)
            except subprocess.TimeoutExpired:process.kill();process.wait(timeout=2)
        directory=getattr(self,'script_dir',None)
        if directory is not None:directory.cleanup()

def verify_find_edit(text,key,type_text,focus_edit,read_edit,wait,attempts=2):
    if not isinstance(text,str) or not text or len(text)>40 or not text.isprintable():raise ValueError('INVALID_NATIVE_FIND_QUERY')
    for attempt in range(attempts):
        key(('ctrl','f'))
        if focus_edit() is not True:raise RuntimeError('NATIVE_FIND_EDIT_FOCUS_NOT_VERIFIED')
        type_text(text);wait(.15)
        if read_edit()==text:
            return {'query':text,'native_edit_value_verified':True,'attempts':attempt+1,'method':'UIAutomation ValuePattern read after native keyboard input'}
    raise RuntimeError('Native Find edit value not verified')

def verify_edit_foreground(window,foreground,edit_focused,wait,attempts=4,owned_foreground=lambda actual,expected:False):
    observed=[]
    for attempt in range(attempts):
        actual=foreground();observed.append(actual)
        if (actual==window or owned_foreground(actual,window) is True) and edit_focused() is True and foreground()==actual:
            return {'foreground_verified':True,'edit_focus_verified':True,'attempts':attempt+1}
        if attempt+1<attempts:wait(.1)
    raise RuntimeError('NATIVE_FIND_FOREGROUND_LOST_BEFORE_TYPE expected='+str(window)+' observed='+str(observed))

def owned_find_popup(actual,expected,root_owner,pid,window_class):
    return (type(actual) is int and actual>0 and actual!=expected and root_owner(actual)==expected
            and pid(actual)>0 and pid(actual)==pid(expected)
            and window_class(actual)=='Chrome_WidgetWin_1' and window_class(expected)=='Chrome_WidgetWin_1')


def perform_find_key(keys,focus_edit,verify_focus,send_key,wait):
    if keys not in (('enter',),('shift','enter'),('escape',)):
        raise ValueError('INVALID_NATIVE_FIND_NAVIGATION_KEY')
    if focus_edit() is not True:raise RuntimeError('NATIVE_FIND_NAVIGATION_EDIT_FOCUS_NOT_VERIFIED')
    evidence=verify_focus()
    if evidence.get('foreground_verified') is not True or evidence.get('edit_focus_verified') is not True:
        raise RuntimeError('NATIVE_FIND_NAVIGATION_FOREGROUND_NOT_VERIFIED')
    send_key(keys);wait(.35)
    return {'keys':list(keys),'foreground_verified':True,'edit_focus_verified':True}
