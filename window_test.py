"""Check only windows owned by this build of RepoCheck."""
import ctypes as c
from ctypes import wintypes as w
from pathlib import Path
import subprocess,time
exe=Path('dist/RepoCheck.exe').resolve()
u=c.windll.user32
k=c.windll.kernel32
k.OpenProcess.argtypes=[w.DWORD,w.BOOL,w.DWORD]
k.OpenProcess.restype=w.HANDLE
k.QueryFullProcessImageNameW.argtypes=[w.HANDLE,w.DWORD,w.LPWSTR,c.POINTER(w.DWORD)]
k.CloseHandle.argtypes=[w.HANDLE]
handles=[]
seen=set()
@c.WINFUNCTYPE(w.BOOL,w.HWND,w.LPARAM)
def match(hwnd,_):
    pid=w.DWORD()
    u.GetWindowThreadProcessId(hwnd,c.byref(pid))
    if pid.value != proc.pid:
        return True
    h=k.OpenProcess(0x1000,0,pid.value)
    if not h:
        return True
    try:
        path=c.create_unicode_buffer(2048)
        n=w.DWORD(2048)
        if k.QueryFullProcessImageNameW(h,0,path,c.byref(n)) and Path(path.value).resolve()==exe:
            title=c.create_unicode_buffer(256)
            u.GetWindowTextW(hwnd,title,256)
            info=(pid.value,title.value,u.IsWindowVisible(hwnd))
            if info not in seen:
                print(info,flush=True)
                seen.add(info)
            if title.value=='RepoCheck 1.0.0' and u.GetWindowLongW(hwnd,-16) & 0x10000000:
                if u.IsWindowVisible(u.GetDesktopWindow()) and not u.IsWindowVisible(hwnd):
                    return True
                handles.append(hwnd)
    finally:
        k.CloseHandle(h)
    return True
proc=subprocess.Popen([str(exe)])
try:
    for _ in range(240):
        u.EnumWindows(match,0)
        if handles or proc.poll() is not None:break
        time.sleep(.2)
    assert handles,'No visible packaged window'
    hwnd=handles[0]
    time.sleep(.4)
    print('Desktop visible:', bool(u.IsWindowVisible(u.GetDesktopWindow())), 'window visible:',bool(u.IsWindowVisible(hwnd)))
    box=w.RECT()
    assert u.GetClientRect(hwnd,c.byref(box)) and box.right>=650 and box.bottom>=480
    assert not u.IsHungAppWindow(hwnd)
    print('Verified packaged window',exe,box.right,box.bottom,flush=True)
    owner=w.DWORD()
    u.GetWindowThreadProcessId(hwnd,c.byref(owner))
    if proc.poll() is not None or owner.value != proc.pid:
        raise RuntimeError('Test window ownership changed')
    assert u.PostMessageW(hwnd,0x10,0,0)
    assert proc.wait(timeout=15)==0
    print('PASS native window style, size, responsiveness and close')
finally:
    if proc.poll() is None:
        proc.terminate()
        proc.wait(timeout=10)
