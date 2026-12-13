import tarfile,io,urllib.request as u,datetime as dt,json,hashlib
from fetch import D,L
src='https://www.robots.ox.ac.uk/~vgg/data/dtd/download/dtd-r1.0.1-labels.tar.gz'
rec={'name':'dtd-labels','utc':dt.datetime.now(dt.timezone.utc).isoformat(),'url':src}
try:
    with u.urlopen(src,timeout=18) as r:
        b=r.read(3_000_000)
        if len(b)>=3_000_000:raise ValueError('limit')
        rec.update(status=r.status,n=len(b),sha256=hashlib.sha256(b).hexdigest())
    with tarfile.open(fileobj=io.BytesIO(b),mode='r:gz') as t:
        ix=next(m for m in t if m.isfile() and m.name.endswith('labels/labels_joint_anno.txt') and m.size<2000000)
        a=sorted(set(x.split('/')[0] for x in t.extractfile(ix).read().decode('utf8').splitlines()))
    rec['classes']=len(a)
    assert len(a)==47
    (L/'dtd_names').write_text('\n'.join(a),'utf8')
    print(list(enumerate(a)))
except Exception as e:rec['failure']=repr(e)
with (D/'sources.jsonl').open('a',encoding='utf8') as f:f.write(json.dumps(rec)+'\n')
print(rec)
