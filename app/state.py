"""Profile separation and durable, versioned backups of regular saves."""
import os, shutil, hashlib, zipfile, time, uuid
from pathlib import Path
PROFILES = ('Klaus', 'Anton', 'Annika')
KEEP = 10

def fsync_dir(path):
    fd=os.open(path,os.O_RDONLY|os.O_DIRECTORY)
    try: os.fsync(fd)
    finally: os.close(fd)

def profile(root,name):
    if name not in PROFILES: raise ValueError('Unknown profile')
    p=Path(root)/'profiles'/name
    p.mkdir(parents=True,exist_ok=True)
    (p/'.config').mkdir(exist_ok=True)
    return p

def valid_apk(path):
    try:
        with zipfile.ZipFile(path) as z:
            names=set(z.namelist())
            return ('lib/armeabi-v7a/libyoyo.so' in names and
                    any(n.endswith('/game.droid') or n=='assets/game.droid' for n in names) and
                    z.testzip() is None)
    except (OSError,ValueError,zipfile.BadZipFile,RuntimeError): return False

def install_apk(root,source):
    dest=Path(root)/'game'/'AM2R.apk'
    if dest.exists() and valid_apk(dest): return dest
    if not valid_apk(source): raise ValueError('ARMv7 AM2R APK fehlt oder ist inkompatibel')
    dest.parent.mkdir(parents=True,exist_ok=True)
    tmp=dest.with_suffix('.tmp')
    try:
        with open(source,'rb') as src, open(tmp,'wb') as out:
            shutil.copyfileobj(src,out);out.flush();os.fsync(out.fileno())
        if not valid_apk(tmp): raise ValueError('APK kopieren fehlgeschlagen')
        os.replace(tmp,dest);fsync_dir(dest.parent)
    finally: tmp.unlink(missing_ok=True)
    return dest

def snapshot(home):
    # GMLoader writes into HOME/.config/<game>. Back up normal save/config files.
    out={}
    base=home/'.config'
    for p in base.rglob('*'):
        if p.is_symlink() or not p.is_file(): continue
        if p.stat().st_size>8*1024*1024: continue
        if any(q.is_symlink() for q in p.parents if q!=base): continue
        data=p.read_bytes()
        if data: out[str(p.relative_to(base))]=data
    return out

def backup(root,name,data):
    if not data: return None
    folder=Path(root)/'backups'/name;folder.mkdir(parents=True,exist_ok=True)
    key=hashlib.sha256()
    for k,v in sorted(data.items()):
        key.update(k.encode()+b'\0'+hashlib.sha256(v).digest())
    digest=key.hexdigest()
    existing=sorted(folder.glob('*.zip'),key=lambda p:p.stat().st_mtime_ns,reverse=True)
    if existing and existing[0].stem.endswith(digest): return None
    dest=folder/(str(time.time_ns())+'-'+uuid.uuid4().hex[:6]+'-'+digest+'.zip')
    tmp=dest.with_suffix('.tmp')
    try:
        with open(tmp,'wb') as f:
            with zipfile.ZipFile(f,'w',zipfile.ZIP_DEFLATED) as z:
                for k,v in sorted(data.items()):
                    if Path(k).is_absolute() or '..' in Path(k).parts: raise ValueError('invalid path')
                    z.writestr(k,v)
            f.flush();os.fsync(f.fileno())
        os.replace(tmp,dest);fsync_dir(folder)
    finally: tmp.unlink(missing_ok=True)
    for p in sorted(folder.glob('*.zip'),key=lambda p:p.stat().st_mtime_ns,reverse=True)[KEEP:]: p.unlink()
    fsync_dir(folder)
    return dest
