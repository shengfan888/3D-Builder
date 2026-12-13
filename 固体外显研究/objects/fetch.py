"""Recheck category metadata without writing or printing any label text."""
import hashlib,urllib.request as req,ast,csv,io,json,concurrent.futures as cf,sys,time,re
from pathlib import Path
BASE=Path(__file__).resolve().parent
urls={
'L':'https://raw.githubusercontent.com/facebookresearch/detectron2/main/detectron2/data/datasets/lvis_v1_categories.py',
'G':'https://storage.googleapis.com/openimages/v7/oidv7-class-descriptions-boxable.csv',
'P':'https://api.github.com/repos/daerduoCarey/partnet_dataset/contents/stats/after_merging_label_ids'
}
def read(k):
 for attempt in range(3):
  try:
   with req.urlopen(req.Request(urls[k],headers={'User-Agent':'python-category-audit/1.0'}),timeout=12) as f:
    data=f.read()
   if k=='L':
    raw=next(ast.literal_eval(q.value) for q in ast.parse(data).body if isinstance(q,ast.Assign) and isinstance(q.value,ast.List))
    assert [row['id'] for row in raw]==list(range(1,1204))
    names=[row['name'] for row in raw]
   if k=='G':
    raw=list(csv.reader(io.StringIO(data.decode('utf-8-sig'))))
    if raw[0][0].lower()=='labelname':raw=raw[1:]
    names=[r[1] for r in raw]
   if k=='P':
    names=sorted(r['name'][:-4] for r in json.loads(data) if r['name'].endswith('.txt'))
   clean='\n'.join(names).encode('utf-8')
   meta=dict(dataset=k,url=urls[k],rows=len(names),sha256=hashlib.sha256(data).hexdigest(),names_sha256=hashlib.sha256(clean).hexdigest())
   return k,names,meta
  except Exception as e:
   print(k,attempt+1,str(e),file=sys.stderr,flush=True);time.sleep(.2)
 return k,[],{}
if __name__=='__main__':
 with cf.ThreadPoolExecutor(3) as pool:
  for k,labels,meta in pool.map(read,sys.argv[1:] or urls):
   if not labels:raise RuntimeError('network unavailable '+k)
   original=json.loads((BASE/(k+'_source.json')).read_text('utf-8'))
   if meta['names_sha256']!=original['names_sha256']:raise ValueError('label list changed '+k)
   print(k,len(labels),'names match','raw_file_matches',meta['sha256']==original['sha256'])
   if k=='P':
    p=sorted(set(x.split('-')[0] for x in labels))
    if len(p)!=24 or p!=[x for x in labels if '-' not in x]:raise ValueError('PartNet grouping')
    print('PartNet grouping',len(p))
