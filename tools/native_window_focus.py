"""Bounded foreground verification, injectable for tests; never sends tutorial keys."""
def focus_verified(hwnd, api, press_alt, sleep, diagnostic, attempts=3):
    if not isinstance(hwnd,int) or hwnd<=0 or attempts not in (1,2,3):
        raise ValueError('INVALID_NATIVE_FOCUS_REQUEST')
    observed=[]
    for attempt in range(attempts):
        if not api.IsWindow(hwnd) or not api.IsWindowVisible(hwnd):
            diagnostic({'expected':hwnd,'observed':observed,'reason':'missing_or_hidden'})
            raise RuntimeError('Native focus target missing or hidden')
        # Restoring every time also alters maximized/snap layouts. Only restore
        # a genuinely minimized window; otherwise retain its geometry.
        if api.IsIconic(hwnd):api.ShowWindow(hwnd,9)
        if api.GetForegroundWindow()==hwnd and api.IsWindow(hwnd):
            return {'hwnd':hwnd,'attempts':attempt,'foreground_verified':True}
        if attempt:press_alt()
        api.SetForegroundWindow(hwnd)
        sleep(.25*(attempt+1))
        actual=api.GetForegroundWindow()
        observed.append(actual)
        if actual==hwnd and api.IsWindow(hwnd):
            return {'hwnd':hwnd,'attempts':attempt+1,'foreground_verified':True}
    diagnostic({'expected':hwnd,'observed':observed,'reason':'foreground_mismatch'})
    raise RuntimeError('Native focus not verified after bounded retries')

def on_verified_window(hwnd, api, refocus, action):
    if not hwnd or not api.IsWindow(hwnd):
        raise RuntimeError('Native action target missing')
    if api.GetForegroundWindow()!=hwnd:refocus(hwnd)
    # Check again immediately before input/capture. Never type into a popup
    # that stole foreground after the CDP window was initially selected.
    if api.GetForegroundWindow()!=hwnd:
        raise RuntimeError('Native action foreground not verified')
    return action()

def unique_window(rows, token):
    if not isinstance(token,str) or not token.strip():
        raise ValueError('NATIVE_WINDOW_TOKEN_REQUIRED')
    matches=[h for h,title,cls in rows if token in title and cls=='Chrome_WidgetWin_1']
    if len(matches)>1:raise RuntimeError('Native target window ambiguous')
    return matches[0] if matches else None

def is_runner_wsl_popup(title, cls, system_root):
    expected=system_root.rstrip('\\/').replace('/','\\').casefold()+'\\system32\\wsl.exe'
    return cls in ('ConsoleWindowClass','CASCADIA_HOSTING_WINDOW_CLASS') and title.casefold().strip() in (expected,'administrator: '+expected)

def checked_frame(ensure, grab, contaminated, attempts=2,frame_valid=None,diagnostic=None,settle=None):
    if type(attempts) is not int or not 1<=attempts<=2:
        raise ValueError('INVALID_NATIVE_FRAME_ATTEMPTS')
    for attempt in range(attempts):
        ensure();frame=grab()
        dirty=bool(contaminated())
        visual=None if dirty else (True if frame_valid is None else frame_valid(frame) is True)
        if not dirty and visual is True:return frame
        if diagnostic is not None:
            diagnostic({'attempt':attempt+1,'attempt_limit':attempts,
                        'reason':'popup_or_focus' if dirty else 'visual_guard',
                        'frame_accepted':False})
        # Rejected bytes are never returned. Allow asynchronous desktop repaint
        # to settle before a fresh ensure/grab/check, within the original bound.
        if attempt+1<attempts and settle is not None:settle(.15)
    raise RuntimeError('Native frame contaminated by popup or focus change')

def verified_find_query(text, key, type_text, clear_clipboard, read_clipboard, wait, attempts=2):
    if not isinstance(text,str) or not text or len(text)>40 or not text.isprintable():
        raise ValueError('INVALID_NATIVE_FIND_QUERY')
    for attempt in range(attempts):
        key(('ctrl','f'));key(('ctrl','a'));type_text(text);wait(.15)
        key(('ctrl','a'));clear_clipboard();key(('ctrl','c'));wait(.1)
        if read_clipboard()==text:
            return {'query':text,'native_edit_value_verified':True,'attempts':attempt+1}
    raise RuntimeError('Native Find query value not verified')



def minimize_verified_popups(rows,api,system_root,seen,limit=5):
    changed=[]
    for hwnd,title,cls in rows:
        if not is_runner_wsl_popup(title,cls,system_root) or api.IsIconic(hwnd):continue
        if hwnd not in seen and len(seen)>=limit:raise RuntimeError('Runner WSL popup identity limit reached')
        api.ShowWindow(hwnd,6)
        if not api.IsIconic(hwnd):raise RuntimeError('Runner WSL popup minimize not verified')
        if hwnd not in seen:seen.add(hwnd);changed.append(hwnd)
    return changed


def locked_frame(lock,ensure,grab,contaminated,attempts=2,frame_valid=None,diagnostic=None,settle=None):
    # A popup must not be minimized by the watcher between grab and its check.
    with lock:
        return checked_frame(ensure,grab,contaminated,attempts=attempts,frame_valid=frame_valid,diagnostic=diagnostic,settle=settle)


def controlled_light_frame(frame):
    """Fail closed on large dark overlays in these owned light-page recordings only."""
    small=frame.convert('RGB').resize((128,96))
    pixels=list(small.get_flattened_data() if hasattr(small,'get_flattened_data') else small.getdata())
    return bool(pixels) and sum(max(p)<45 for p in pixels)/len(pixels)<=.10
