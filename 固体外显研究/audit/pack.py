"""Package the authored material, excluding third-party label caches."""
from pathlib import Path
import hashlib,re,zipfile,subprocess,sys,datetime as dt
from urllib.parse import unquote
from tempfile import TemporaryDirectory
R=Path(__file__).resolve().parents[1]
archive=R.parent/'固体外显研究-资料包.zip'
def digest(b):return hashlib.sha256(b).hexdigest()
def check(z):
    assert z.testzip() is None
    names=z.namelist()
    lines=z.read('SHA256SUMS.txt').decode('utf8').splitlines()
    assert len(names)==len(lines)+1==len(set(names))
    for row in lines:
        key=row[66:]
        assert digest(z.read(key))==row[:64] and not Path(key).is_absolute() and '..' not in Path(key).parts
    print('PASS CRC and SHA-256',len(lines))
def main():
    if '--verify' in sys.argv:
        with zipfile.ZipFile(archive) as z:check(z)
        return
    include=[]
    for file in R.rglob('*'):
        if file.is_file() and not file.is_symlink() and not {'__pycache__','raw','.git','node_modules','.venv'} & set(file.relative_to(R).parts):
            if file.suffix.lower() in ('.md','.html','.mjs','.py','.json','.jsonl','.csv','.png','.txt','.log','.css'):
                key=file.relative_to(R).as_posix()
                assert not (key.endswith('.png') and not key.startswith('audit/'))
                include.append(key)
    nlinks=0
    for key in include:
        if key.endswith('.md'):
            for link in re.findall(r'\]\(([^)]+)\)',(R/key).read_text('utf-8-sig')):
                if '://' in link or link.startswith('#'):continue
                target=((R/key).parent/unquote(link.split('#')[0])).resolve().relative_to(R).as_posix()
                if target not in include:raise FileNotFoundError((key,link))
                nlinks+=1
    print('PASS local markdown links',nlinks)
    checks=[]
    with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for key in sorted(include):
            b=(R/key).read_bytes()
            checks.append(digest(b)+'  '+key)
            z.writestr(key,b)
        z.writestr('SHA256SUMS.txt','\n'.join(checks)+'\n')
    with zipfile.ZipFile(archive) as z:
        check(z)
        with TemporaryDirectory(prefix='solid-report-') as p:
            z.extractall(p)
            subprocess.run([sys.executable,'-B','-S','audit/verify.py'],cwd=p,check=True)
            subprocess.run([sys.executable,'-B','build.py'],cwd=p,check=True)
            for name in ('固体外显特征手册.html','framework/routes.csv','framework/special.csv','framework/examples.csv'):
                assert digest((Path(p)/name).read_bytes())==digest((R/name).read_bytes())
    print('PASS offline extracted verification and rebuild on this machine')
    sha=digest(archive.read_bytes())
    archive.with_suffix('.sha256').write_text(sha+'  '+archive.name+'\n','utf8')
    print(archive.name,archive.stat().st_size,sha)
if __name__=='__main__':main()
