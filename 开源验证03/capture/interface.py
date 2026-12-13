"""按上游约定手算接口反例，不加载模型或渲染器。"""
from pathlib import Path
import argparse, csv
import numpy as np

HERE = Path(__file__).resolve().parent
def checks():
    # 一个偏轴点的投影和反投影，已知相机没有畸变。
    p = np.array([.75,0.,1.])
    distance = np.linalg.norm(p)
    z = p[2]
    q = p / z * distance
    assert abs(q[2]-z-.25) < 1e-10 and np.allclose(q[:2]/q[2],p[:2]/p[2])
    yield ['射线长当光轴深度','深度误差','米',round(q[2]-z,6),'重投影像素不变']
    # 列向量约定。坐标原点处的物体相对相机中心平移，姿态有旋转。
    a = np.pi/6
    w2c=np.array([[np.cos(a),0,np.sin(a),.4],[0.,1.,0.,.2],[-np.sin(a),0,np.cos(a),.5],[0,0,0,1]])
    origin=np.array([0.,0.,0.,1.])
    c2w=np.linalg.inv(w2c)
    err=np.linalg.norm((w2c@w2c@origin)[:3])
    assert np.linalg.norm((w2c@c2w@origin)[:3]) < 1e-10 and err > 1.
    yield ['世界到相机矩阵未求逆','往返误差','米',round(err,6),'相机原点往返应归零']
    # 两个深度层按前到后透射率加权，后层不透明。
    weights=np.array([.5,(1-.5)*1.])
    ed=np.dot(weights,[1.,3.])/weights.sum()
    assert ed==2.
    yield ['前后两层加权','期望深度','米',ed,'两表面在1米和3米']
    # 透明度 204/255 与阈值相等。只模拟外接框取样支持及非零判别。
    alphas=np.array([0,1,128,204,205,255])
    nonzero=int((alphas!=0).sum())
    high=int((alphas>.8*255).sum())
    assert (nonzero,high)==(5,2)
    yield ['六级透明度样条','非零样点','个',nonzero,'零值排除']
    yield ['六级透明度样条','外接框支持点','个',high,'严格大于204']

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--out',default='interface.csv')
    out=(HERE/p.parse_args().out).resolve()
    assert out.parent == HERE
    with out.open('x',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f)
        w.writerow(['条件','观察量','单位','结果','备注'])
        for row in checks():
            w.writerow(row)
            print(row)
