from pathlib import Path,PurePosixPath
import json,zipfile,hashlib
H=Path(__file__).resolve().parents[1]/'检查'
report={}
for name in ['single','same','bulk','retry']:
    spec=json.loads((H/(name+'.json')).read_text(encoding='utf8'))
    root=spec['zip'][:-4]
    with zipfile.ZipFile(H/(name+'.zip')) as z:
        names=z.namelist()
        assert z.testzip() is None
        assert len(spec['list'])==len(names)==len(set(names))
        for i,(meta,f) in enumerate(zip(spec['list'],names),1):
            assert f==f"{root}/{root}_{i:03}{meta['suffix']}",(meta,f)
            assert '..' not in PurePosixPath(f).parts and not f.startswith('/')
            b=z.read(f)
            assert len(b)==meta['bytes'] and hashlib.sha256(b).hexdigest()==meta['sha']
        report[name]=dict(count=len(names),first=names[0],last=names[-1],sha256Match=True)
print(sum(q['count'] for q in report.values()),'names / bytes / CRC / SHA ok')
(H/'内容校对.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf8')

