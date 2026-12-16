"""Read/focus one owned Edge Find edit via inbox Windows UI Automation.
Never assigns ValuePattern.Value or fabricates the query; typing remains native.
"""
import json
import os
import queue
import subprocess
import threading

SCRIPT=r'''
Add-Type -AssemblyName UIAutomationTypes
Add-Type -AssemblyName UIAutomationClient
[Console]::WriteLine('{"ready":true}')
while($null -ne ($line=[Console]::ReadLine())){
  $q=$null
  try{
    $q=ConvertFrom-Json $line
    if($q.action -notin @('focus','read') -or [long]$q.window -le 0){throw 'Invalid native query'}
    $root=[System.Windows.Automation.AutomationElement]::FromHandle([intptr][long]$q.window)
    $cond=New-Object -TypeName System.Windows.Automation.PropertyCondition -ArgumentList @([System.Windows.Automation.AutomationElement]::ControlTypeProperty,[System.Windows.Automation.ControlType]::Edit)
    $matches=@($root.FindAll([System.Windows.Automation.TreeScope]::Descendants,$cond) | Where-Object {$_.Current.Name -eq 'Find on page' -and -not $_.Current.IsOffscreen -and $_.Current.IsEnabled})
    if($matches.Count -ne 1){throw 'Unique visible Find edit not found'}
    $el=$matches[0]
    if($q.action -eq 'focus'){$el.SetFocus()}
    $vp=$null
    if(-not $el.TryGetCurrentPattern([System.Windows.Automation.ValuePattern]::Pattern,[ref]$vp)){throw 'Find edit ValuePattern unavailable'}
    $r=@{request_id=$q.request_id;window=[long]$q.window;name=$el.Current.Name;automation_id=$el.Current.AutomationId;focused=$el.Current.HasKeyboardFocus;value=$vp.Current.Value}
    [Console]::WriteLine((ConvertTo-Json -InputObject $r -Compress))
  }catch{
    [Console]::WriteLine((ConvertTo-Json -InputObject @{request_id=$q.request_id;error=$_.Exception.Message} -Compress))
  }
}
'''

class NativeFindControl:
    def __init__(self):
        if os.name!='nt' or os.environ.get('GITHUB_ACTIONS')!='true':
            raise RuntimeError('DISPOSABLE_WINDOWS_RUNNER_REQUIRED')
        self.messages=queue.Queue();self.seq=0
        self.process=subprocess.Popen(['powershell','-NoProfile','-NoLogo','-NonInteractive','-Command',SCRIPT],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,bufsize=1,creationflags=subprocess.CREATE_NO_WINDOW)
        def reader():
            for line in self.process.stdout:self.messages.put(line)
        threading.Thread(target=reader,daemon=True).start()
        if self._receive(15)!={'ready':True}:raise RuntimeError('NATIVE_FIND_UIA_NOT_READY')

    def _receive(self,timeout=5):
        try:return json.loads(self.messages.get(timeout=timeout))
        except queue.Empty:
            self.close();raise RuntimeError('NATIVE_FIND_UIA_TIMEOUT')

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
        if self.process.poll() is None:self.process.terminate()

def verify_find_edit(text,key,type_text,focus_edit,read_edit,wait,attempts=2):
    if not isinstance(text,str) or not text or len(text)>40 or not text.isprintable():raise ValueError('INVALID_NATIVE_FIND_QUERY')
    for attempt in range(attempts):
        key(('ctrl','f'))
        if focus_edit() is not True:raise RuntimeError('NATIVE_FIND_EDIT_FOCUS_NOT_VERIFIED')
        key(('ctrl','a'));type_text(text);wait(.15)
        if read_edit()==text:
            return {'query':text,'native_edit_value_verified':True,'attempts':attempt+1,'method':'UIAutomation ValuePattern read after native keyboard input'}
    raise RuntimeError('Native Find edit value not verified')
