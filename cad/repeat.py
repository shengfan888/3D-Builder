from cad_test import *
import cad_test
from collections import defaultdict
with (out/'cad.csv').open(encoding='utf-8-sig') as f:
    baseline={row['name']:row for row in csv.DictReader(f)}
cad_test.base=g.tri(g.shape())
reader=STEPControl_Reader()
assert reader.ReadFile(str(out/'master.step'))==IFSelect_RetDone and reader.TransferRoots()
p=reader.OneShape()
cases=[('coarse_initial',.2,2.5,False),('fine_after_coarse',.005,.25,False),('coarse_after_fine',.2,2.5,False),('coarse_clean',.2,2.5,True)]
rows=[]
for name,lin,ang,clean in cases:
    row=test(p,name,lin,ang,clean)
    row['matches_fine_bytes']=row['sha256']==baseline['fresh_fine']['sha256']
    row['matches_coarse_bytes']=row['sha256']==baseline['fresh_coarse']['sha256']
    rows.append(row)
with (out/'cache_repeat.csv').open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
print(rows)
