import csv,hashlib,json,datetime as dt
from pathlib import Path
D=Path(__file__).resolve().parent
out=[]
for f in sorted(D.glob('[0-9][0-9].txt')):
    for line in f.read_text('utf8').splitlines():
        if line.startswith('#'): code,kind=line[1:].split(' ',1);continue
        if not line.strip():continue
        id,n,ask,store,test=line.split('|')
        assert id[0]==code and len(id)==3 and id not in [r[0] for r in out],line
        out.append([id,kind,n,ask,store,test])
target=D/'features.csv'
with target.open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.writer(f);w.writerow(['id','domain','name','observe','represent','verify']);w.writerows(out)
s=json.dumps({'utc':dt.datetime.now(dt.timezone.utc).isoformat(),'n':len(out),'domains':len(set(row[1] for row in out)),'sha256':hashlib.sha256(target.read_bytes()).hexdigest()})
print(s)
with (D/'freeze.jsonl').open('a',encoding='utf8') as f:f.write(s+'\n')
