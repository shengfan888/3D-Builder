"""Re-run the main sweep, then study 8x8 pixel phase with PNG at 64."""
from test import *
phases=[]
for dx in range(-4,4):
    for dy in range(-4,4):
        # Move the positions in the analytic master, preserving mirror symmetry.
        offset = np.pad(master,((4,4),(4,4),(0,0)),mode='edge')
        shifted = np.concatenate((offset[4-dy:516-dy,4-dx:260-dx],
                                  offset[4-dy:516-dy,260+dx:516+dx]),axis=1)
        a,b,c = probes(resize(shifted,64))
        phases.append(dict(mirrored_dx=dx, dy=dy, dot_l=a, dot_r=b, extra_line=c,
                           all_visible=min(a,b,c)>=limit))
with (root/'phase.csv').open('w',encoding='utf-8',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(phases[0]))
    w.writeheader()
    w.writerows(phases)
print('phases',len(phases),'pass',sum(r['all_visible'] for r in phases))
for k in ('dot_l','extra_line'):
    print(k,min(r[k] for r in phases),max(r[k] for r in phases))
