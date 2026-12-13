from pathlib import Path
import json, zipfile, hashlib, subprocess, sys, secrets
H=Path(__file__).resolve().parents[1]
Q=H/'检查'
out=H/'交付'
out.mkdir(exist_ok=True)
def sha(b): return hashlib.sha256(b).hexdigest()
def data(stem): return json.loads((Q/(stem+'.json')).read_text('utf8'))
assert not data('随拍实测')['errors'] and not data('画面核验')['errors']
assert not data('取景复验')['bad'] and not data('选片复验')['errors']
assert data('页面')['errors']==data('源文件')['errors']==0
for k in ['随拍实测','画面核验','选片复验']: assert not data(k)['http']
expected={}
for case in ['single','same','bulk','retry']:
    meta=data(case)
    expected[case]=[(f['suffix'],f['sha']) for f in meta['list']]
old=H.parent/'通用取景15'/'画面'/'近物'
for case,names,suff in [('本机组','arch0 arch2 arch2 arch1',['.JPG']*3+['.HEIC']),('示例组','arch0 arch1 arch2 near0',['.jpg']*4)]:
    expected[case]=[(s,sha((old/(n+'.jpg')).read_bytes())) for s,n in zip(suff,names.split())]
audits={}
for k,items in expected.items():
    with zipfile.ZipFile(Q/(k+'.zip')) as z:
        assert z.testzip() is None
        rows=z.namelist()
        assert len(set(rows))==len(rows)==len(items)
        base=rows[0].split('/')[0]
        assert base not in ['.','..','']
        for i,(row,(suffix,h)) in enumerate(zip(rows,items),1):
            assert row==f"{base}/{base}_{i:03}{suffix}"
            assert sha(z.read(row))==h,(row,k)
        audits[k]=dict(files=len(rows),names=True,crc=True,sha256=True)
print('verified exports',sum(v['files'] for v in audits.values()))
(Q/'文件复核.json').write_text(json.dumps(audits,indent=2,ensure_ascii=False),encoding='utf8')
page=H/'取景与随拍归档.html'
bundle=out/'随拍归档17-试用与源码.zip'
files=[page,*H.glob('*.md'),*sorted(x for x in (H/'源码').iterdir() if x.is_file() and x.name!='预看.mjs')]
files.extend(Q/(s+'.json') for s in ['随拍实测','画面核验','流程截图核验','取景复验','选片复验','文件复核','页面','源文件'])
files.extend(Q/(s+'.png') for s in ['三步流程','中断'])
with zipfile.ZipFile(bundle,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
    for f in files:z.write(f,f.relative_to(H).as_posix())
    z.write(H.parent/'照片归档16'/'取景与照片归档.html','源码/基准页.html')
target=Q/('解压复核-'+secrets.token_hex(3))
with zipfile.ZipFile(bundle) as z:
    assert len(z.namelist())==len(files)+1
    assert z.testzip() is None
    for f in files: assert z.read(f.relative_to(H).as_posix())==f.read_bytes()
    z.extractall(target)
subprocess.run([sys.executable,'-B',str(target/'源码/合成.py')],check=True)
assert (target/page.name).read_bytes()==page.read_bytes()
bundle.with_suffix('.sha256').write_text(sha(bundle.read_bytes())+'  '+bundle.name+'\n',encoding='utf8')
print('zip',bundle.stat().st_size,'bytes',len(files)+1,'files; standalone rebuild identical',target)

