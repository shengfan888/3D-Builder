from pathlib import Path
import shutil,json,hashlib
r=Path(__file__).resolve().parents[1]
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
for i,k in [(1,'ape'),(6,'cat'),(9,'duck')]:
 d=r/'source'/'test'/f'{i:06}'
 split=json.loads((d/'split.json').read_text())
 assert len(set(split['fit']+split['hold']))==38
 records={}
 for role,rows in split.items():
  b=r/role/k;b.mkdir(exist_ok=True,parents=True)
  (b/'rgb').mkdir(exist_ok=True)
  for n,j in enumerate(rows):
   f=d/'rgb'/f'{j:06}.png';to=b/'rgb'/f'{j:06}.png'
   if not to.exists():shutil.copyfile(f,to)
   assert sha(f)==sha(to);records[to.name]=[role,n,sha(to)]
 (d/'index.json').write_text(json.dumps(records,indent=2))
