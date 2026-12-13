"""Local order folders and read-only Blender runtime cache. No persistent service."""
from pathlib import Path
import contextlib, hashlib, json, os, shutil, stat, uuid
import winbox as w

HERE=Path(__file__).resolve().parent
PROJECT=HERE.parent
BASE=PROJECT.parent/'3D-Builder-Runs'
VER='blender-4.5.5-windows-x64'
SRC=PROJECT/'blenderlab'/'.runtime'/VER
ENGINE=BASE/'runtime'/VER
PY=ENGINE/'4.5/python/bin/python.exe'
BLENDER=ENGINE/'blender.exe'

def require(cond,msg):
    if not cond: raise RuntimeError(msg)
def hashfile(path):
    with path.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
def write(p,value):
    with p.open('x',encoding='utf8',newline='\n') as f:
        json.dump(value,f,indent=2,ensure_ascii=False,allow_nan=False)
        f.write('\n')
def read(p):
    return json.loads(p.read_text('utf-8-sig'))
def real_directory(p):
    s=p.lstat()
    require(stat.S_ISDIR(s.st_mode) and not s.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT,f'Unexpected directory {p}')
def regular(p,maxlen=1024**3):
    s=p.lstat()
    require(stat.S_ISREG(s.st_mode) and not (s.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT)
            and s.st_nlink==1 and 0<s.st_size<=maxlen,f'Unexpected regular file {p}')
def home():
    if not BASE.exists():
        BASE.mkdir()
        write(BASE/'origin.json',dict(project=str(PROJECT),format=1))
    real_directory(BASE)
    require(read(BASE/'origin.json')==dict(project=str(PROJECT),format=1),'Run root belongs to another project')
    for name in ['runtime','jobs','tests','accepted']:
        d=BASE/name
        d.mkdir(exist_ok=True)
        real_directory(d)
def prepare():
    home()
    ready=BASE/'runtime'/'version.json'
    if not ready.exists():
        real_directory(SRC)
        temp=ENGINE.with_name('install-'+uuid.uuid4().hex)
        w.grant_new(temp,w.CAP)
        count=0; size=0
        for path in SRC.rglob('*'):
            if '__pycache__' in path.parts or path.suffix=='.pyc':continue
            dst=temp/path.relative_to(SRC)
            require(not path.lstat().st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT,'runtime must not contain links')
            if path.is_dir():dst.mkdir(exist_ok=True)
            else:
                shutil.copyfile(path,dst)
                count+=1
                size+=dst.stat().st_size
        temp.rename(ENGINE)
        write(ready,dict(version=VER,files=count,bytes=size,blender=hashfile(SRC/'blender.exe'),
                         python=hashfile(SRC/PY.relative_to(ENGINE)),cap=w.sid_str(w.CAP)))
    real_directory(ENGINE)
    r=read(ready)
    require(r['version']==VER and r['cap']==w.sid_str(w.CAP) and r['blender']==hashfile(BLENDER)
            and r['python']==hashfile(PY),'runtime mismatch')
    return r

class Box:
    def __init__(self,path):
        self.path=path
        self.ro=path/'input'
        self.work=path/'work'
        self.used=False
    def __enter__(self):
        require(self.path.is_relative_to(BASE) and self.path.resolve()==self.path,'outside local runs')
        self.path.mkdir()
        self.sid,self.profile=w.identity()
        try:
            w.grant_new(self.ro,self.sid)
            w.grant_new(self.work,self.sid,True)
            return self
        except BaseException:
            w.release(self.sid,self.profile)
            raise
    def __exit__(self,*args):
        w.release(self.sid,self.profile)
    def go(self,exe,argv,timeout=90):
        require(not self.used and exe in (PY,BLENDER),'only one allowed launch per attempt')
        self.used=True
        result=w.run(exe,argv,self.work,self.sid,timeout)
        write(self.path/'token.json',result)
        require(not result['exit'],f"worker exit 0x{result['exit']:08X} under {self.path}")
        return result
    def python(self,script,*args):
        return self.go(PY,['-I','-B','-X','utf8',self.ro/script,*args])
    def blender(self,script,*args):
        return self.go(BLENDER,['--background','--factory-startup','--disable-autoexec','--threads','4',
            '--python-exit-code','19','--python',self.ro/script,'--',*args],220)

if __name__=='__main__':
    print(prepare(),flush=True)
    with Box(BASE/'tests'/('startup-'+uuid.uuid4().hex[:8])) as b:
        print(b.path,flush=True)
        (b.ro/'ping.py').write_text("from pathlib import Path\nPath('hello').write_text('READY')\n",encoding='utf8')
        print(b.python('ping.py'))
        print((b.work/'hello').read_text())
