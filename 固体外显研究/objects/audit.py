"""Offline coverage check and two small counterexamples. No external dependencies."""
import csv,io,hashlib,itertools
from collections import Counter,defaultdict
from pathlib import Path
D=Path(__file__).resolve().parent
def load(p):
 with (D/p).open(encoding='utf-8-sig') as f:
  return list(csv.DictReader(f))
fam=load('objects.csv')
mp=load('mapping.csv')
if [r['id'] for r in fam]!=['O%02d'%i for i in range(1,76)]:raise ValueError('families')
if not all(len(r)==6 and all(r.values()) for r in fam):raise ValueError('incomplete family row')
if len(mp)!=1828:raise ValueError('source count')
types={r['id'] for r in fam}
counts={}
for k,n in [('L',1203),('G',601),('P',24)]:
 rr=[r for r in mp if r['dataset']==k]
 if [int(r['row']) for r in rr]!=list(range(1,n+1)):raise ValueError('missing or extra row')
 for r in rr:
  s=r['status']
  if s in {'主映射','条件归入'}:
   if r['family'] not in types:raise ValueError('bad mapping')
  elif s not in {'液体','分相待证','超范围','待消歧'} or r['family']:raise ValueError('scope')
  if s in {'待消歧','分相待证'} and not r['reason']:raise ValueError('missing reason')
  if s=='超范围' and r['reason']:raise ValueError('excluded detail')
 counts[k]=Counter(r['family'] for r in rr if r['family'])
 print(k,n,'families',len(counts[k]),'status',dict(Counter(r['status'] for r in rr)))
print('status total',dict(Counter(r['status'] for r in mp)))
print('not hit as primary',sorted(types-set.union(*(set(v) for v in counts.values()))))
with (D/'coverage.csv').open('w',encoding='utf8',newline='') as f:
 c=csv.writer(f)
 c.writerow(['id','name','LVIS','OpenImages','PartNet','total'])
 for r in fam:
  vals=[v[r['id']] for v in counts.values()]
  c.writerow([r['id'],r['name'],*vals,sum(vals)])
sc=load('challenge.csv')
if len({r['case'] for r in sc})!=len(sc) or not all(all(r.values()) for r in sc):raise ValueError('invalid challenge')
print('challenge',len(sc),'rows reporting gaps',sum(r['gap']!='无' for r in sc))
featfile=D/'../framework/features.csv'
if featfile.exists():
 ids={r['id'] for r in load(featfile)}
 for r in sc:
  if not set(r['ids'].split())<=ids:raise ValueError('unknown feature')
 print('features validated',len(ids))
# Each strip cell has two edge rails. Only the final cross-section equivalence differs.
def strip_graph(flipped,n=12):
 edges=Counter()
 for i in range(n):
  a,b=2*i,2*i+1
  d,c=(2*i+2,2*i+3) if i<n-1 else ((1,0) if flipped else (0,1))
  for tri in [(a,b,c),(a,c,d)]:
   for x,y in zip(tri,(*tri[1:],tri[0])):edges[tuple(sorted((x,y)))]+=1
 adj=defaultdict(set)
 for (x,y),v in edges.items():
  if v==1:adj[x].add(y);adj[y].add(x)
 if not all(len(v)==2 for v in adj.values()):raise ValueError('malformed boundary')
 todo=set(adj);lengths=[]
 while todo:
  stack=[next(iter(todo))];num=0
  while stack:
   x=stack.pop()
   if x not in todo:continue
   todo.remove(x);num+=1;stack+=list(adj[x])
  lengths.append(num)
 return dict(vertices=2*n,edges=len(edges),triangles=2*n,boundary_edges=sum(lengths),boundary_lengths=lengths)
a,b=strip_graph(False),strip_graph(True)
if a['boundary_lengths']!=[12,12] or b['boundary_lengths']!=[24]:raise ValueError('loop counts')
print('strip ordinary',a,'half twist',b)
# Synthetic near and far landmarks, already rectified. No photographs or stereo hardware used.
left=[104,200,295];right=[96,200,305]
for flip in (False,True):
 l,r=(right,left) if flip else (left,right)
 assert sorted([l,r])==sorted([left,right])
 disparity=[x-y for x,y in zip(l,r)]
 if (disparity==[8,0,-10])==flip:raise ValueError('disparity')
 print('stereo swapped',flip,'same unordered image pair',True,'signed disparity',disparity)
print('PASS')
