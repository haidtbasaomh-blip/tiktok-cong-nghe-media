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
