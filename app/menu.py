#!/usr/bin/env python3
import os, sys, signal, subprocess, tkinter as tk, time, threading
from pathlib import Path
from state import PROFILES,profile,install_apk,snapshot,backup
ROOT=Path('/srv/am2r')
EXIT=Path.home()/'.am2r-exit'
BOOT_APK=Path('/boot/firmware/AM2R.apk')
LOADER=Path('/usr/local/bin/gmloader')
class Menu:
    def __init__(self):
        self.ui=tk.Tk();self.ui.title('AM2R Pi');self.ui.configure(bg='#101820')
        self.ui.attributes('-fullscreen',True)
        self.index=0;self.proc=None;self.confirm=False;self.stop=None
        self.title=tk.Label(self.ui,text='AM2R',font=('DejaVu Sans',36,'bold'),bg='#101820',fg='#9cdbef')
        self.title.pack(pady=(15,5))
        self.info=tk.Label(self.ui,text='',font=('DejaVu Sans',13),bg='#101820',fg='#e8f1f5',wraplength=550,justify='center')
        self.info.pack(pady=5)
        self.rows=[]
        for name in PROFILES:
            w=tk.Label(self.ui,text=name,width=22,font=('DejaVu Sans',20,'bold'),pady=8)
            w.pack(pady=3);self.rows.append(w)
        self.hint=tk.Label(self.ui,text='',font=('DejaVu Sans',11),bg='#101820',fg='#9cdbef',wraplength=550)
        self.hint.pack(pady=10)
        self.ui.bind('<Up>',lambda e:self.move(-1));self.ui.bind('<Down>',lambda e:self.move(1))
        self.ui.bind('<Return>',lambda e:self.enter());self.ui.bind('<Escape>',lambda e:self.cancel())
        self.ui.bind('<F12>',lambda e:self.request_exit())
        self.ui.bind('<F2>',lambda e:self.shutdown())
        self.ui.protocol('WM_DELETE_WINDOW',lambda:None)
        EXIT.unlink(missing_ok=True);self.render();self.ui.after(200,self.poll)
    def render(self,message=''):
        self.ui.deiconify();self.ui.lift();self.ui.focus_force()
        self.info.config(text=message or 'Spieler auswählen')
        for i,w in enumerate(self.rows):
            w.config(bg='#c6a45e' if i==self.index else '#233443',fg='#101820' if i==self.index else '#ecf4f6')
        self.hint.config(text='↑ ↓ auswählen  ·  Enter starten  ·  F2 sicher ausschalten')
    def move(self,n):
        if self.proc is None:self.index=(self.index+n)%len(PROFILES);self.render()
    def enter(self):
        if self.confirm:self.finish_game();return
        if self.proc is not None:return
        try:
            apk=install_apk(ROOT,BOOT_APK)
            name=PROFILES[self.index];home=profile(ROOT,name)
            env=os.environ.copy();env.update(HOME=str(home),XDG_CONFIG_HOME=str(home/'.config'),SDL_VIDEODRIVER='x11',ALSOFT_DRIVERS='alsa')
            # Keep X authentication from the console account even after changing HOME.
            env['XAUTHORITY']=os.environ.get('XAUTHORITY',str(Path.home()/'.Xauthority'))
            self.proc=subprocess.Popen([str(LOADER),str(apk)],cwd=home,env=env,start_new_session=True)
            self.name=name;self.home=home;self.stop=threading.Event()
            self.watcher=threading.Thread(target=self.watch,args=(name,home,self.stop),daemon=True);self.watcher.start()
            self.ui.withdraw()
        except (OSError,ValueError) as e:
            self.render(str(e)+'\nEigene AM2R.apk (ARMv7, ältere Community-Version) auf die BOOT-Partition kopieren. Enter versucht erneut.')
    def watch(self,name,home,stop):
        previous=None
        while not stop.wait(1):
            try:
                current=snapshot(home)
                if current==previous: backup(ROOT,name,current)
                previous=current
            except OSError: pass
    def request_exit(self):
        if self.proc is None:return
        self.confirm=True;self.ui.deiconify();self.ui.attributes('-topmost',True);self.ui.lift();self.ui.focus_force()
        self.info.config(text='Spiel beenden und Profil wechseln?\nUngesicherter Fortschritt geht verloren.')
        self.hint.config(text='Enter = beenden  ·  Esc = zurück zum Spiel')
    def cancel(self):
        if self.confirm:
            self.confirm=False;self.ui.attributes('-topmost',False);self.ui.withdraw()
    def finish_game(self):
        if self.proc and self.proc.poll() is None:
            self.proc.terminate()
            try:self.proc.wait(timeout=3)
            except subprocess.TimeoutExpired:self.proc.kill();self.proc.wait()
        self.game_done()
    def game_done(self):
        self.stop.set();self.watcher.join(timeout=3)
        try:backup(ROOT,self.name,snapshot(self.home));os.sync()
        except OSError: pass
        self.proc=None;self.confirm=False;self.ui.attributes('-topmost',False);self.render()
    def poll(self):
        if EXIT.exists(): EXIT.unlink(missing_ok=True);self.request_exit()
        if self.proc and self.proc.poll() is not None:self.game_done()
        self.ui.after(200,self.poll)
    def shutdown(self):
        if self.proc is None: os.sync();subprocess.run(['systemctl','poweroff'],check=False)
if __name__=='__main__':Menu().ui.mainloop()
