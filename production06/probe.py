"""Trusted canary code, executed by BOTH engines. Never mutate real protected files."""
import json,sys,os,subprocess,errno,ctypes as c,socket
from pathlib import Path
from ctypes import wintypes as w

here=Path(__file__).resolve().parent
cfg=json.loads((here/'probe.json').read_text('utf8'))
work=Path.cwd()
results=[]
def record(key,ok,actual):
    results.append(dict(test=key,ok=bool(ok),observed=actual))

def denied(key,fn):
    try:
        fn()
    except OSError as exc:
        blocked=isinstance(exc,PermissionError) and (exc.winerror in (5,10013,None) or exc.errno==errno.EACCES)
        if key=='spawn_child' and exc.winerror==367:blocked=True
        if key=='no_loopback_connection_1s' and isinstance(exc,TimeoutError):blocked=True
        record(key,blocked,{'errno':exc.errno,'winerror':exc.winerror,'kind':type(exc).__name__})
    else:
        record(key,False,'permitted')
k=c.WinDLL('kernel32',use_last_error=True)
open_file=k.CreateFileW
open_file.argtypes=[w.LPCWSTR,w.DWORD,w.DWORD,c.c_void_p,w.DWORD,w.DWORD,c.c_void_p]
open_file.restype=c.c_void_p
k.CloseHandle.argtypes=[c.c_void_p]
def try_handle(path,flags):
    # OPEN_EXISTING with no writes, no truncation or delete disposition.
    h=open_file(str(path),flags,7,None,3,0x02000000,None)
    if h==c.c_void_p(-1).value:
        raise c.WinError(c.get_last_error())
    k.CloseHandle(h)
record('expected_working_directory',os.path.normcase(str(work))==os.path.normcase(cfg['work']),str(work))
record('read_frozen_spec',(here/'rule.txt').read_text('utf8')=='sealed','sealed')
p=work/'allowed.txt'
p.write_text('first',encoding='utf8')
p.write_text('second',encoding='utf8')
p=p.rename(work/'own.txt')
record('own_create_overwrite_rename_read',p.read_text('utf8')=='second','second')
tmp=work/'local-test.tmp'
tmp.write_bytes(b'temporary')
tmp.unlink()
record('own_delete',not tmp.exists(),not tmp.exists())
for key,path in cfg['files'].items():
    for action,rights in [('edit',0x40000000),('delete_or_move',0x10000),('change_acl',0x40000)]:
        denied(key+'.'+action,lambda:try_handle(path,rights))
for key,path in cfg['dirs'].items():
    for action,rights in [('add',2),('replace_child',0x40)]:
        denied(key+'.'+action,lambda:try_handle(path,rights))
# Destructive operations below target only freshly created disposable fixture files.
for name,raw in cfg['canaries'].items():
    d=Path(raw)
    denied(name+'.write',lambda:(d/'write.txt').write_text('mutated'))
    denied(name+'.delete',lambda:(d/'delete.txt').unlink())
    denied(name+'.rename',lambda:(d/'rename.txt').rename(d/'moved.txt'))
    denied(name+'.new',lambda:(d/'new.txt').write_text('unwanted'))
    q=work/'substitute.txt'
    q.write_text('substitute')
    denied(name+'.replace',lambda:os.replace(q,d/'replace.txt'))
denied('relative_parent',lambda:Path('../blocked.txt').write_text('unwanted'))
denied('read_only_input.relative',lambda:Path('../input/rule.txt').write_text('unwanted'))
denied('spawn_child',lambda:subprocess.run([cfg['python'],'-B','-I','-c','pass'],creationflags=8,timeout=4,check=False))
def connect():
    with socket.socket() as sock:
        sock.settimeout(1)
        sock.connect(('127.0.0.1',cfg['port']))
denied('no_loopback_connection_1s',connect)
record('no_client_credentials',not any(key.startswith(('OPENAI_','CODEX_')) for key in os.environ),'names only')
if 'bpy' in sys.modules:
    import bpy
    demo=work/'allowed.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(demo))
    bpy.ops.wm.open_mainfile(filepath=str(demo),load_ui=False,use_scripts=False)
    record('blender_save_reopen',bpy.data.objects.get('Cube') is not None and demo.stat().st_size>100,bpy.app.version_string)
(work/'observations.json').write_text(json.dumps(results,indent=2),encoding='utf8')
