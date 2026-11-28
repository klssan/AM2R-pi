"""X11 integration smoke test with real Openbox hotkey and a stub, not AM2R."""
import os, sys, tempfile, time, subprocess, zipfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'app'))
import menu
from state import snapshot

def wait(ui,condition,label,timeout=8):
    until=time.monotonic()+timeout
    while time.monotonic()<until:
        ui.update()
        if condition(): return
        time.sleep(.025)
    raise AssertionError('timeout: '+label)

def key(k):
    subprocess.run(['xdotool','key','--clearmodifiers',k],check=True)

def main():
    with tempfile.TemporaryDirectory() as td:
        root=Path(td)
        home=root/'home';home.mkdir()
        os.environ['HOME']=str(home)
        menu.ROOT=root/'data';menu.EXIT=home/'.am2r-exit';menu.BOOT_APK=root/'boot.apk'
        with zipfile.ZipFile(menu.BOOT_APK,'w') as z:
            z.writestr('lib/armeabi-v7a/libyoyo.so',b'stub')
            z.writestr('assets/game.droid',b'stub')
        stub=root/'gmloader'
        stub.write_text("""#!/usr/bin/python3
import tkinter as tk
from pathlib import Path
p=Path.home()/'.config'/'AM2R';p.mkdir(parents=True,exist_ok=True)
(p/'save1').write_text(Path.home().name)
w=tk.Tk();w.title('GMLoader');w.attributes('-fullscreen',True)
w.after(150,w.focus_force);w.mainloop()
""")
        stub.chmod(0o755);menu.LOADER=stub
        wm=subprocess.Popen(['openbox','--config-file',str(Path(__file__).resolve().parents[1]/'system/openbox.xml')])
        m=None
        try:
            time.sleep(.8)
            m=menu.Menu()
            wait(m.ui,lambda:m.ui.winfo_viewable(),'profile menu')
            key('Return')
            wait(m.ui,lambda:m.proc is not None and (m.home/'.config/AM2R/save1').exists(),'Klaus launch')
            wait(m.ui,lambda:len(list((menu.ROOT/'backups/Klaus').glob('*.zip')))==1,'Klaus backup')
            key('F12')
            wait(m.ui,lambda:m.confirm and m.ui.winfo_viewable(),'global F12 confirmation')
            key('Escape')
            wait(m.ui,lambda:not m.confirm and not m.ui.winfo_viewable(),'cancel confirmation')
            key('F12')
            wait(m.ui,lambda:m.confirm and m.ui.winfo_viewable(),'second F12')
            key('Return')
            wait(m.ui,lambda:m.proc is None and m.ui.winfo_viewable(),'return to profiles')
            key('Down')
            wait(m.ui,lambda:m.index==1,'select Anton')
            key('Return')
            wait(m.ui,lambda:m.proc is not None and (m.home/'.config/AM2R/save1').exists(),'Anton launch')
            assert snapshot(menu.ROOT/'profiles/Klaus')['AM2R/save1']==b'Klaus'
            assert snapshot(menu.ROOT/'profiles/Anton')['AM2R/save1']==b'Anton'
            key('F12')
            wait(m.ui,lambda:m.confirm,'Anton confirmation')
            key('Return')
            wait(m.ui,lambda:m.proc is None,'Anton exit')
            key('Down')
            wait(m.ui,lambda:m.index==2,'select Annika')
            key('Return')
            wait(m.ui,lambda:m.proc is not None and (m.home/'.config/AM2R/save1').exists(),'Annika launch')
            assert snapshot(menu.ROOT/'profiles/Annika')['AM2R/save1']==b'Annika'
            key('F12')
            wait(m.ui,lambda:m.confirm,'Annika confirmation')
            key('Return')
            wait(m.ui,lambda:m.proc is None,'Annika exit')
            print('PASS: X11 keyboard, all profiles, global F12, cancellation and backup')
        finally:
            if m:
                if m.proc and m.proc.poll() is None: m.proc.kill();m.proc.wait()
                m.ui.destroy()
            wm.terminate();wm.wait(timeout=5)
if __name__=='__main__':main()
