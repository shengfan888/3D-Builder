"""Windows x64. Start a suspended AppContainer process and check its token before releasing it.
Only new private directories get an ACE. Each launch has a disposable AppContainer profile.
"""
import ctypes as c
from ctypes import wintypes as w
from pathlib import Path
import os, subprocess, uuid

P, D, S, Z = c.c_void_p, w.DWORD, c.c_wchar_p, c.c_size_t
if os.name != 'nt' or c.sizeof(P) != 8:
    raise RuntimeError('Windows x64 required')
k, adv, userenv, kb = [c.WinDLL(x, use_last_error=True) for x in ('kernel32','advapi32','userenv','kernelbase')]
def bind(dll, name, ret, *params):
    f = getattr(dll, name)
    f.argtypes, f.restype = params,ret
    return f
class SidAttr(c.Structure):
    _fields_=[('sid',P),('attributes',D)]
class Caps(c.Structure):
    _fields_=[('sid',P),('caps',c.POINTER(SidAttr)),('count',D),('reserved',D)]
class Startup(c.Structure):
    _fields_=[('cb',D),('reserved',S),('desktop',S),('title',S),
              ('fields',D*8),('show',w.WORD),('n',w.WORD),('p',P),('io',P*3),('attrs',P)]
class Process(c.Structure):
    _fields_=[('proc',P),('thread',P),('pid',D),('tid',D)]
class Limits(c.Structure):
    _fields_=[('times',c.c_int64*2),('flags',D),('ws',Z*2),('active',D),('affinity',Z),
              ('priority',D),('sched',D),('io',c.c_uint64*6),('procMem',Z),('jobMem',Z),('peak',Z*2)]
create_profile=bind(userenv,'CreateAppContainerProfile',c.c_long,S,S,S,P,D,P)
delete_profile=bind(userenv,'DeleteAppContainerProfile',c.c_long,S)
makecap=bind(kb,'DeriveCapabilitySidsFromName',w.BOOL,S,P,P,P,P)
to_string=bind(adv,'ConvertSidToStringSidW',w.BOOL,P,P)
free_sid=bind(adv,'FreeSid',P,P)
localfree=bind(k,'LocalFree',P,P)
close=bind(k,'CloseHandle',w.BOOL,P)
init=bind(k,'InitializeProcThreadAttributeList',w.BOOL,P,D,D,P)
update=bind(k,'UpdateProcThreadAttribute',w.BOOL,P,D,Z,P,Z,P,P)
destroy=bind(k,'DeleteProcThreadAttributeList',None,P)
launch=bind(k,'CreateProcessW',w.BOOL,S,S,P,P,w.BOOL,D,P,S,P,P)
resume=bind(k,'ResumeThread',D,P)
wait=bind(k,'WaitForSingleObject',D,P,D)
exitcode=bind(k,'GetExitCodeProcess',w.BOOL,P,P)
open_token=bind(adv,'OpenProcessToken',w.BOOL,P,D,P)
info=bind(adv,'GetTokenInformation',w.BOOL,P,D,P,D,P)
new_job=bind(k,'CreateJobObjectW',P,P,S)
set_job=bind(k,'SetInformationJobObject',w.BOOL,P,D,P,D)
def must(result, label):
    if not result:
        raise OSError(f'{label}: {c.WinError(c.get_last_error())}')
    return result
def sid_str(ptr):
    s=S()
    must(to_string(ptr,c.byref(s)), 'SID')
    try: return s.value
    finally: localfree(s)
def runtime_cap():
    groups,cap = c.POINTER(P)(),c.POINTER(P)()
    ng,nc=D(),D()
    must(makecap('threeDBuilderOfflineRuntime06',c.byref(groups),c.byref(ng),c.byref(cap),c.byref(nc)), 'capability')
    try:
        if nc.value!=1: raise RuntimeError('unexpected capability count')
        return c.create_string_buffer(c.string_at(cap[0], 8+4*c.c_ubyte.from_address(cap[0]+1).value))
    finally:
        for a,n in ((groups,ng.value),(cap,nc.value)):
            for i in range(n): localfree(a[i])
            localfree(a)
CAP=runtime_cap()
def identity():
    sid=P()
    name='AssetRun.'+uuid.uuid4().hex
    hr=create_profile(name,name,'Temporary offline 3D job',None,0,c.byref(sid))
    if hr: raise RuntimeError('Cannot create AppContainer: '+str(hr))
    return sid,name
def release(sid,name):
    free_sid(sid)
    hr=delete_profile(name)
    if hr: raise RuntimeError(f'Cannot retire temporary profile {name}: {hr}')
def grant_new(path, sid, write=False):
    """Only ever grant rights while creating a NEW empty directory in our runs tree."""
    path.mkdir(exist_ok=False)
    rule='*'+sid_str(sid)+':(OI)(CI)('+('M' if write else 'RX')+')'
    subprocess.run([os.environ['SystemRoot']+r'\System32\icacls.exe',str(path),'/grant',rule],
                   stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,check=True,timeout=12)
def token_field(t,kind):
    buf=c.create_string_buffer(4096)
    length=D()
    must(info(t,kind,buf,c.sizeof(buf),c.byref(length)),f'token {kind}')
    return buf
def attest(h,expected):
    t=P()
    must(open_token(h,8,c.byref(t)), 'open token')
    try:
        ac=D.from_buffer(token_field(t,29)).value
        pkg=token_field(t,31)
        name=sid_str(P.from_buffer(pkg)) if ac else None
        groups=token_field(t,30)
        count=D.from_buffer(groups).value
        if ac!=1 or name!=expected or count!=1 or sid_str(SidAttr.from_buffer(groups,8).sid)!=sid_str(CAP):
            raise RuntimeError('process did not receive the expected AppContainer identity and capability')
        return dict(appcontainer=True,sid=name,runtime_capability=sid_str(CAP),capability_count=count)
    finally: close(t)
def run(exe,args,cwd,sid,seconds=90):
    """Job assignment is atomic with process creation. No handles, shell or host credentials inherited."""
    if c.sizeof(Startup)!=112 or c.sizeof(Limits)!=144:
        raise RuntimeError('unsupported ABI')
    cmd=c.create_unicode_buffer(subprocess.list2cmdline([str(exe),*map(str,args)]))
    env={n:os.environ[n] for n in ('SystemRoot','WINDIR','SystemDrive')}
    env.update({k:str(cwd) for k in ('USERPROFILE','HOME','TEMP','TMP','APPDATA','LOCALAPPDATA')})
    env.update(PATH=str(exe.parent)+';'+env['SystemRoot']+r'\System32',PYTHONUTF8='1',PYTHONDONTWRITEBYTECODE='1',
               BLENDER_USER_RESOURCES=str(cwd/'prefs'),BLENDER_USER_CONFIG=str(cwd/'prefs'),BLENDER_USER_SCRIPTS=str(cwd/'scripts'),
               BLENDER_USER_EXTENSIONS=str(cwd/'extensions'),BLENDER_USER_DATAFILES=str(cwd/'userdata'),OMP_NUM_THREADS='4')
    block=c.create_unicode_buffer('\0'.join(a+'='+b for a,b in sorted(env.items()))+'\0')
    job=P(must(new_job(None,None),'create job'))
    attrs=None; pi=Process()
    try:
        limits=Limits()
        limits.flags=0x2000|0x8|0x200  # KILL_ON_JOB_CLOSE, ACTIVE_PROCESS, JOB_MEMORY
        limits.active=1
        limits.jobMem=4*1024**3
        must(set_job(job,9,c.byref(limits),c.sizeof(limits)),'job limits')
        cap=SidAttr(c.cast(CAP,P),4)
        caps=Caps(sid,c.pointer(cap),1,0)
        fields=[(0x20009,caps),(0x2000d,job),(0x2000e,D(1))]
        size=Z()
        init(None,len(fields),0,c.byref(size))
        tmp=c.create_string_buffer(size.value)
        must(init(tmp,len(fields),0,c.byref(size)),'initialize attributes')
        attrs=tmp
        for num,what in fields:
            must(update(attrs,0,num,c.byref(what),c.sizeof(what),None,None),f'attribute {num:x}')
        si=Startup()
        si.cb=c.sizeof(si)
        si.attrs=c.cast(attrs,P)
        si.fields[7]=1  # STARTF_USESHOWWINDOW, SW_HIDE
        flags=0x80000|0x400|0x8|0x4  # EXTENDED_STARTUPINFO, UNICODE_ENV, DETACHED_PROCESS, SUSPENDED
        must(launch(str(exe),cmd,None,None,False,flags,block,str(cwd),c.byref(si),c.byref(pi)), 'AppContainer launch')
        record=attest(pi.proc,sid_str(sid))
        if resume(pi.thread)!=1: raise RuntimeError('unexpected resume result')
        result=wait(pi.proc,seconds*1000)
        if result!=0: raise TimeoutError(f'worker not finished: {result}')
        code=D()
        must(exitcode(pi.proc,c.byref(code)),'exit code')
        return dict(record,pid=pi.pid,exit=code.value,lpac_requested=False,child_limit=0,memory_limit=limits.jobMem)
    finally:
        close(job)
        if pi.thread: close(pi.thread)
        if pi.proc: close(pi.proc)
        if attrs is not None: destroy(attrs)
