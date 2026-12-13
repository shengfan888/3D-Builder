"""Small deterministic counterexample. Synthetic grid units only."""
from collections import deque
from pathlib import Path
import json
def test(offset,size):
    side=size//2
    wall={(x,y) for x in range(21) for y in range(17) if x in (0,20) or y in (0,16) or (x==9 and y not in (7,8,9)) or (x==11 and y not in (7+offset,8+offset,9+offset))}
    valid={(x,y) for x in range(1,20) for y in range(1,16) if all((x+i,y+j) not in wall for i in range(-side,side+1) for j in range(-side,side+1))}
    queue=deque([(3,8)])
    visits=set(queue)
    while queue:
        x,y=queue.popleft()
        for step in ((x+1,y),(x-1,y),(x,y+1),(x,y-1)):
            if step in valid and step not in visits:
                queue.append(step)
                visits.add(step)
    return dict(offset=offset,square_width=size,blocked_cells=len(wall),opening_widths=[sum((x,y) not in wall for y in range(1,16)) for x in (9,11)],centers_middle_column=sorted(y for x,y in valid if x==10),reachable=(17,8) in visits)
if __name__=='__main__':
    rows=[test(offset,size) for offset in (0,1) for size in (1,3)]
    assert [s['reachable'] for s in rows]==[True,True,True,False]
    assert len(set(s['blocked_cells'] for s in rows))==1
    assert all(s['opening_widths']==[3,3] for s in rows)
    print(json.dumps(rows,ensure_ascii=False,indent=2))
    Path(__file__).with_name('path_test.json').write_text(json.dumps(rows,indent=2),encoding='utf8')
