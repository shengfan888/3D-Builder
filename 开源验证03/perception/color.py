"""线性 RGB 合成对照，固定校准样本、留出样本、物体拟合区与物体检查区。"""
from pathlib import Path
import argparse, hashlib, json, csv, sys
import cv2 as cv
import numpy as np

HERE=Path(__file__).resolve().parent
cv.setNumThreads(1)
C=cv.ccm
def fit(src, target):
    # 显式提供 RGB 和线性参考，避免依赖内置色卡资料。
    model=C.ColorCorrectionModel(src[:,None,:].copy(),target[:,None,:].copy(),C.COLOR_SPACE_SRGBL)
    model.setCcmType(C.CCM_LINEAR)
    model.setDistance(C.DISTANCE_RGBL)
    model.setLinearization(C.LINEARIZATION_IDENTITY)
    model.setSaturatedThreshold(.01,.99)
    model.setInitialMethod(C.INITIAL_METHOD_LEAST_SQUARE)
    model.compute()
    assert np.allclose(model.getSrcLinearRGB().reshape(-1,3),src)
    assert np.allclose(model.getRefLinearRGB().reshape(-1,3),target)
    return model

def encode(x):
    return np.where(x>.0031308,1.055*np.maximum(x,0)**(1/2.4)-.055,x*12.92)

def err(result,truth):
    return round(float(np.abs(result-truth).mean()),8)

def write(folder, name, data):
    with (folder/name).open('x',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,list(data[0]))
        w.writeheader()
        w.writerows(data)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--out',default='results')
    out=(HERE/parser.parse_args().out).resolve()
    assert out.parent==HERE
    out.mkdir(exist_ok=False)
    rng=np.random.default_rng(4172)
    reference,guard,train,check=[rng.uniform(.05,.64,(n,3)) for n in (36,12,36,12)]
    camera=np.array([[1.18,.01,.02],[.02,.78,.01],[.01,.04,.94]])
    tint=np.diag([.74,1.20,1.07])
    eye=np.eye(3)
    rows=[]
    for label, response, material, light in [
        ('同色同机',eye,eye,eye),('同色偏机',camera,eye,eye),
        ('改色偏机',camera,tint,eye),('同色偏机但图卡另受色光',camera,eye,tint)]:
        src=reference@light@response
        held=guard@light@response
        local=guard@response
        subject=train@material@response
        exam=check@material@response
        assert max(data.max() for data in [src,held,local,subject,exam])<.99
        model=fit(src,reference)
        bad=fit(subject,train)
        methods={'不拟合':eye, '独立色卡':model.getColorCorrectionMatrix(),
                 '物体自身':bad.getColorCorrectionMatrix(), '独立卡最小二乘':np.linalg.lstsq(src,reference,rcond=None)[0]}
        for method,matrix in methods.items():
            row=dict(条件=label,校准来源=method,同卡留出误差=err(held@matrix,guard),
                     物旁独立留出误差=err(local@matrix,guard),物体对原色误差=err(exam@matrix,check),
                     物体对当前真值误差=err(exam@matrix,check@material))
            rows.append(row)
            print(row)
    write(out,'cases.csv',rows)
    # 用相同矩阵和同组输入隔离 correctImage 输出的通道顺序及转移函数。
    m=fit(reference@camera,reference)
    q=(guard@camera).astype(np.float32)
    coeff=m.getColorCorrectionMatrix()
    reference_out=q@coeff
    routes=[]
    for rgb in (False,True):
        m.setRGB(rgb)
        for linear in (False,True):
            a=m.correctImage(q[:,None,:].copy(),islinear=linear).reshape(-1,3)
            swapped=(q[:,::-1]@coeff)[:,::-1]
            row=dict(setRGB=rgb,islinear=linear,与线性矩阵差=err(a,reference_out),
                     与编码矩阵差=err(a,encode(reference_out)),与红蓝互换后编码矩阵差=err(a,encode(swapped)))
            routes.append(row)
            print(row)
    write(out,'routes.csv',routes)
    info=dict(脚本摘要=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),种子=4172,
              Python=sys.version,OpenCV=cv.__version__,NumPy=np.__version__,
              响应矩阵=camera.tolist(),色偏矩阵=tint.tolist(),校准矩阵=coeff.tolist())
    (out/'meta.json').write_text(json.dumps(info,indent=2,ensure_ascii=False),encoding='utf-8')
    assert rows[5]['物体对原色误差']<rows[4]['物体对原色误差']
    assert rows[9]['物体对原色误差']>rows[10]['物体对原色误差']
    assert rows[13]['物旁独立留出误差']>rows[13]['同卡留出误差']
if __name__=='__main__':
    main()
