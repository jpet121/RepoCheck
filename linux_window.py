"""Exercise just the packaged application's X11 window."""
import os, signal, subprocess,time
from pathlib import Path
exe=Path('dist/RepoCheck').resolve()
name='RepoCheck 1.0.0'
def window():
 p=subprocess.run(['xwininfo','-name',name],capture_output=True,timeout=4)
 return p.stdout.decode(errors='replace') if p.returncode==0 else ''
assert not window(),'Close previous RepoCheck instance before testing.'
proc=subprocess.Popen([exe],start_new_session=True)
try:
 for _ in range(60):
  time.sleep(.2)
  text=window()
  if 'IsViewable' in text or proc.poll() is not None:break
 assert 'IsViewable' in text,text
 print(text)
 print('PASS packaged Linux X11 launch and visibility')
finally:
 if proc.poll() is None:
  os.killpg(proc.pid,signal.SIGTERM)
 proc.wait(timeout=10)
