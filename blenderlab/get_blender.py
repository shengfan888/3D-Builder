"""Portable Blender for this lab only. SHA-256 cross-checked at the mirror endpoints in logs/archive_probe.txt."""
import hashlib, pathlib, zipfile, urllib.request, sys, time
D=pathlib.Path(__file__).resolve().parent/'.runtime'
D.mkdir(exist_ok=True)
name = 'blender-4.5.5-windows-x64'
sha = '0674f9ce87d65d35015645a24dd0a3221f93b95d81a5b2be72c49991f32f23af'
archive=D/(name+'.zip')
def valid():
    return archive.exists() and hashlib.file_digest(archive.open('rb'),'sha256').hexdigest()==sha
for origin in ['https://mirrors.aliyun.com/blender/release/Blender4.5/', 'https://mirrors.tuna.tsinghua.edu.cn/blender/release/Blender4.5/','https://mirrors.dotsrc.org/blender/blender-release/Blender4.5/']:
    if valid(): break
    try:
        print('Download',origin+archive.name,flush=True)
        t=time.monotonic()
        with urllib.request.urlopen(origin+archive.name,timeout=32) as f, archive.open('wb') as dest:
            print(f.status,f.headers['Content-Length'],flush=True)
            while buf:=f.read(1024*1024):
                dest.write(buf)
                if dest.tell()%(50*1024*1024)==0:print(dest.tell(),round(time.monotonic()-t,2),flush=True)
        print('verified?',valid(),flush=True)
    except Exception as e: print(repr(e),flush=True)
if not valid(): sys.exit('Checksum mismatch or download failed')
print('Verified',sha,flush=True)
if not (D/(name+'.ready')).is_file():
    with zipfile.ZipFile(archive) as z: z.extractall(D)
    (D/(name+'.ready')).write_text(sha)
print(D/name/'blender.exe',flush=True)
