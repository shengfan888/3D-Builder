"""用离散正投影验证轮廓能否分开盲槽、通孔和完整实体。无透视或遮挡噪声。"""
from pathlib import Path
import numpy as np
import csv, argparse

HERE=Path(__file__).resolve().parent

def project(grid):
    # 同轴正反两向占据完全相同，已知坐标统一回物体坐标。
    return [grid.any(axis=i) for i in range(3)]

def reconstruct(masks):
    return np.logical_and.reduce(np.broadcast_arrays(
        *[np.expand_dims(mask,axis=i) for i,mask in enumerate(masks)]))

def experiment():
    # 坐标为 z、y、x，顶面 z=0。每个体素的边长设为 1 毫米。
    intact=np.ones((64,64,64),dtype=bool)
    recess=intact.copy()
    recess[:16,24:40,24:40]=False
    through=intact.copy()
    through[:,24:40,24:40]=False
    for name, truth in [('完整',intact),('盲槽',recess),('通孔',through),('完整但顶图误删一格',intact)]:
        masks=project(truth)
        if name.endswith('误删一格'):
            masks[0][30,30]=False
        recovered=reconstruct(masks)
        line=truth[:,32,32]
        front=str(int(line.argmax())) if line.any() else '无交点'
        yield dict(object=name,mask_diff_from_solid=sum(int((~m).sum()) for m in masks),
                   front_mm=front,truth_count=int(truth.sum()),recovered_count=int(recovered.sum()),
                   extra=int((~truth & recovered).sum()),lost=int((truth & ~recovered).sum()),
                   mask_disagreement=sum(int((a!=b).sum()) for a,b in zip(project(recovered),masks)))

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--out',default='silhouette.csv')
    out=(HERE/p.parse_args().out).resolve()
    assert out.parent==HERE
    result=list(experiment())
    print(result)
    assert [r['extra'] for r in result]==[0,4096,0,0]
    assert [r['lost'] for r in result]==[0,0,0,64]
    assert not any(r['mask_disagreement'] for r in result)
    with out.open('x',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,list(result[0]))
        w.writeheader()
        w.writerows(result)
