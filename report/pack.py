"""Export the local experiment, without runtimes, raw photographs and sparse models."""
from pathlib import Path
import csv,sys,zipfile,os,re,hashlib,io
from urllib.parse import unquote
R=Path(__file__).resolve().parent.parent
dirs='blenderlab cad geometry projection qa replay report sparse texture trials vision web'.split()
ignore={'.runtime','.venv','.deps','node_modules','vendor','__pycache__','.git','venv','.cache'}
files=['实验结果.html','实验计划.md','README.md','.gitignore']
def sha(d):return hashlib.sha256(d).hexdigest()
for folder in dirs:
    for parent,children,names in os.walk(R/folder):
        children[:]=[c for c in children if c not in ignore and not c.startswith('.replay-')]
        for name in names:
            p=(Path(parent)/name)
            if p.suffix.lower() in ('.bin','.db','.db-journal','.blend1','.pyc','.zip','.exe','.dll','.pyd'):continue
            if p.is_symlink() or not p.resolve().is_relative_to(R):raise ValueError(p)
            files.append(p.relative_to(R).as_posix())
files.sort()
photos=list(csv.DictReader((R/'vision/results/inputs.csv').read_text('utf-8-sig').splitlines()))
forbidden={row['sha256'] for row in photos}
def verify(z):
    if z.testzip():raise ValueError("CRC failure")
    names=set(z.namelist())
    manifest=z.read('SHA256SUMS.txt').decode('utf-8').splitlines()
    if len(set(z.namelist()))!=len(z.namelist()):raise ValueError('duplicate name')
    if {entry[66:] for entry in manifest} | {'SHA256SUMS.txt'} != names:raise ValueError('file list mismatch')
    for entry in manifest:
        data=z.read(entry[66:])
        if sha(data)!=entry[:64] or entry[:64] in forbidden:raise ValueError(entry[66:])
    print(len(manifest),'files rehashed; ZIP CRC verified; no original photo digest in contents')
def main():
    archive=R/'三维资产实验-批次01.zip'
    if '--verify' in sys.argv:
        with zipfile.ZipFile(archive) as z:verify(z)
        return
    print('Checking markdown targets')
    links=0
    for path in files:
        if not path.endswith('.md'):continue
        p=R/path
        for link in re.findall(r'\]\(([^)]+)\)',p.read_text(encoding='utf8')):
            if '://' in link or link.startswith('#'):continue
            target=(p.parent/unquote(link.split('#')[0])).resolve().relative_to(R).as_posix()
            if target not in files and not any(f.startswith(target+'/') for f in files):
                raise FileNotFoundError((path,link))
            links+=1
    print(links,'link targets passed')
    manifest=[]
    with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for name in files:
            b=(R/name).read_bytes()
            if sha(b) in forbidden:raise ValueError(name)
            manifest.append(sha(b)+'  '+name)
            z.writestr(name,b)
        z.writestr('SHA256SUMS.txt','\n'.join(manifest)+'\n')
    with zipfile.ZipFile(archive) as z:verify(z)
    digest=sha(archive.read_bytes())
    archive.with_suffix('.sha256').write_text(digest+'  '+archive.name+'\n',encoding='utf-8')
    print(archive.name,archive.stat().st_size,'bytes',digest)
if __name__=='__main__':main()
