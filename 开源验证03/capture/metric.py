"""三台虚拟相机，已知对应点。第三台只用控制架求位姿，不用被测物求形。"""
from pathlib import Path
import argparse, csv, json
import cv2 as cv
import numpy as np

cv.setNumThreads(1)
HERE = Path(__file__).resolve().parent
K = np.array([[1350.,0.,600.],[0.,1350.,800.],[0.,0.,1.]])
SCAFFOLD = np.array([[x,y,z] for z in [0.,60.] for y in [-90.,90.] for x in [-115.,115.]])
OBJECT = np.array([[x,y,z] for z in [5.,50.] for y in [-60.,60.] for x in [-48.,48.]])
POSES = [(np.array([.05,a,.06]),np.array([tx,8.,630.])) for a,tx in
         [(-.2,-55.),(.3,45.),(.95,4.)]]

def pixels(points, pose):
    return cv.projectPoints(points, *pose, K, None)[0].reshape(-1,2)

def estimate(board, uv):
    ok, rv, tv = cv.solvePnP(board, uv, K, None, flags=cv.SOLVEPNP_ITERATIVE)
    assert ok
    return rv, tv

def matrix(pose):
    return K @ np.hstack([cv.Rodrigues(pose[0])[0], pose[1].reshape(3,1)])

def series(sigma):
    rng=np.random.default_rng(4172)
    ctrl, test = [],[]
    for pose in POSES:
        ctrl.append(pixels(SCAFFOLD,pose) + rng.normal(0,sigma,(8,2)))
        test.append(pixels(OBJECT,pose) + rng.normal(0,sigma,(8,2)))
    for label, factor, distort in [('正确控制架',1.,1.),('控制架全轴误标',1.25,1.),('仅物体深度拉长',1.,1.25)]:
        poses=[estimate(SCAFFOLD*factor,uv) for uv in ctrl]
        homogeneous=cv.triangulatePoints(matrix(poses[0]),matrix(poses[1]),test[0].T,test[1].T)
        obj=(homogeneous[:3]/homogeneous[3]).T.copy()
        obj[:,2]=(obj[:,2]-27.5)*distort+27.5
        dist=np.linalg.norm(obj[0]-obj[1])
        deviations=np.array([np.linalg.norm(pixels(obj,pose)-uv,axis=1) for pose,uv in zip(poses,test)])
        yield dict(condition=label,noise_px=sigma,declared_control_mm=60*factor,
                   reference_width_mm=96, recovered_width_mm=round(float(dist),6),
                   width_error_mm=round(float(abs(dist-96)),6),
                   fitted_mean_px=round(float(deviations[:2].mean()),7),
                   heldout_mean_px=round(float(deviations[2].mean()),7))

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--out',default='metric.csv')
    out=(HERE / parser.parse_args().out).resolve()
    assert out.parent == HERE
    runs=[r for sigma in [0.,.3] for r in series(sigma)]
    assert runs[0]['heldout_mean_px'] < .001 and runs[1]['heldout_mean_px'] < .001
    assert abs(runs[1]['width_error_mm'] - 24) < .001 and runs[2]['heldout_mean_px'] > 1
    print(json.dumps(runs,ensure_ascii=False,indent=2))
    with out.open('x',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,list(runs[0]))
        w.writeheader()
        w.writerows(runs)

if __name__=='__main__':
    main()
