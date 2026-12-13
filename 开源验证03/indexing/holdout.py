"""Check residual motion on stored verified matches. No COLMAP installation needed."""
from pathlib import Path
import csv,struct,math,hashlib,sqlite3,json,itertools
I=Path(__file__).resolve().parent
D=I.parent
p=I.parents[1]/'sparse/trial/real.db'
sha=lambda x:hashlib.sha256(x.read_bytes()).hexdigest()
before=sha(p)
con=sqlite3.connect(p.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
pts={i:list(struct.iter_unpack('<'+'f'*cols,data)) for i,cols,data in con.execute('select image_id,cols,data from keypoints')}
table=[]
for pair,n,blob in con.execute('select pair_id,rows,data from two_view_geometries where rows>0 order by pair_id'):
 i,j=divmod(pair,2147483647)
 delta=[math.dist(pts[i][u][:2],pts[j][v][:2]) for u,v in struct.iter_unpack('<II',blob)]
 table.append({'pair':[i,j],'n':n,'min':min(delta),'below2':sum(d<2 for d in delta)})
con.close();assert before==sha(p)
arc={}
for count,span in itertools.product([21,201,2001],[5,45]):
 err=[abs(20*math.cos(math.radians(-span+2*span*i/(count-1))/2)-20) for i in range(count)]
 arc[str((count,span))]=[max(err),sum(x>.02 for x in err)]
uv=list(csv.DictReader((D/'transfer/out/uv.csv').open(encoding='utf-8-sig')))
data={'db':before,'pairs':table,'arcs':arc,'uv_side_by_side':{u['case']+u['side']:int(u['wrong_island']) for u in uv}}
print(data);(I/'holdout.json').write_text(json.dumps(data,indent=1),'utf8')
