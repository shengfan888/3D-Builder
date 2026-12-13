"""仅用前批数据库的临时副本，按关键点中心筛选后重新匹配并建图。"""
from pathlib import Path
from itertools import product, combinations
import argparse, sys, tempfile, shutil, csv, json, hashlib

HERE = Path(__file__).resolve().parent
SRC = HERE.parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SRC / 'vision'))
from run import inside, NAMES, SEED, pc, np, cv

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def rows(path, data):
    with path.open('w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, list(data[0]))
        w.writeheader()
        w.writerows(data)

def keep(path, mode):
    db = pc.Database.open(path)
    try:
        images = sorted(db.read_all_images(), key=lambda im: im.image_id)
        assert {im.name for im in images} == set(NAMES[3:])
        numbers = {im.image_id: NAMES.index(im.name)+1 for im in images}
        keypoints, descriptors = {}, {}
        for idx, no in numbers.items():
            k, d = db.read_keypoints(idx), db.read_descriptors(idx)
            roi = inside(no, k[:,:2])
            subset = dict(全图=np.ones(len(k), dtype=bool), 框内=roi, 框外=~roi)[mode]
            assert len(d.data) == len(k) == len(roi)
            keypoints[idx] = k[subset].copy()
            descriptors[idx] = pc.FeatureDescriptors(d.type, d.data[subset].copy())
        db.clear_matches()
        db.clear_two_view_geometries()
        db.clear_keypoints()
        db.clear_descriptors()
        for idx in keypoints:
            db.write_keypoints(idx, keypoints[idx])
            db.write_descriptors(idx, descriptors[idx])
        return numbers
    finally:
        db.close()

def register(path, out):
    cfg = pc.IncrementalPipelineOptions()
    cfg.num_threads = 1
    cfg.random_seed = SEED
    cfg.extract_colors = False
    cfg.min_model_size = 2
    cfg.min_num_matches = 8
    cfg.mapper.init_min_num_inliers = 8
    cfg.mapper.init_min_tri_angle = 1.
    cfg.mapper.abs_pose_min_num_inliers = 8
    cfg.mapper.filter_min_tri_angle = .3
    cfg.triangulation.ignore_two_view_tracks = False
    cfg.triangulation.min_angle = .3
    return pc.incremental_mapping(path, out, out, cfg)

def graph(path, numbers, base, pairs):
    db = pc.Database.open(path)
    try:
        xy = {i: db.read_keypoints(i)[:,:2] for i in numbers}
        region = {i: inside(numbers[i], xy[i]) for i in numbers}
        # 节点按图像号和局部特征索引区分，不用相邻坐标替代同一特征。
        adj = {}
        for a,b in combinations(numbers, 2):
            raw = db.read_matches(a,b)
            tv = db.read_two_view_geometry(a,b)
            hits = tv.inlier_matches
            for u,v in hits:
                p = (a,int(u))
                q = (b,int(v))
                adj.setdefault(p,set()).add(q)
                adj.setdefault(q,set()).add(p)
            pairs.append(dict(**base, a=numbers[a], b=numbers[b], raw=len(raw),
                              verified=len(hits), in_both=sum(int(region[a][u] and region[b][v]) for u,v in hits),
                              kind=pc.TwoViewGeometryConfiguration(tv.config).name))
        tri = [(p,q,r) for p in adj for q in adj[p] if p<q for r in adj[p]&adj[q] if q<r]
        return dict(keys=sum(map(len,xy.values())), raw=sum(p['raw'] for p in pairs[-6:]),
                    verified=sum(p['verified'] for p in pairs[-6:]),
                    in_both=sum(p['in_both'] for p in pairs[-6:]), cycles=len(tri),
                    cycles_in=sum(all(region[i][u] for i,u in t) for t in tri))
    finally:
        db.close()

def review(models, numbers):
    ids, errs = set(), []
    n3 = in3 = n_in = corner = 0
    for m in models.values():
        ids.update(numbers[i] for i in m.reg_image_ids())
        for point in m.points3D.values():
            checks, bg = [], []
            for e in point.track.elements:
                no = numbers[e.image_id]
                x,y = m.image(e.image_id).point2D(e.point2D_idx).xy
                checks.append(inside(no, [(x,y)])[0])
                bg.append((no==5 and x>900 and y>1180) or (no==6 and x>800 and y>1120))
            errs.append(point.error)
            is3 = len({e.image_id for e in point.track.elements}) >= 3
            n3 += is3
            in3 += int(is3 and all(checks))
            n_in += all(checks)
            corner += all(bg)
    return dict(models=len(models), frames=' '.join(map(str,sorted(ids))), points=len(errs),
                roi_points=n_in, corner_points=corner, three=n3, roi_three=in3,
                px=round(float(np.mean(errs)),8) if errs else None)

def main():
    p = argparse.ArgumentParser()
    p.add_argument('--out', default='results')
    folder = (HERE / p.parse_args().out).resolve()
    assert folder.is_relative_to(HERE)
    folder.mkdir(exist_ok=False)
    paths = [SRC/'sparse'/'trial'/s for s in ['real.db','control.db']] + [SRC/'vision'/'run.py']
    before = {f.name: sha(f) for f in paths}
    summary, pairs = [], []
    try:
        with tempfile.TemporaryDirectory(dir=folder) as tmp:
            temp = Path(tmp)
            cp = temp/'control.db'
            shutil.copyfile(paths[1], cp)
            models = register(cp, temp)
            control = [(m.num_reg_images(), m.num_points3D(),
                        sum(pt.track.length()>=3 for pt in m.points3D.values())) for m in models.values()]
            print('合成正控', control)
            assert control == [(4,300,300)]
        for region, ratio, n in product(('全图','框内','框外'), (.8,.9), (15,8)):
            with tempfile.TemporaryDirectory(dir=folder) as tmp:
                temp = Path(tmp)
                path = temp/'copy.db'
                shutil.copyfile(paths[0], path)
                nums = keep(path, region)
                opts = pc.FeatureMatchingOptions()
                opts.num_threads = 1
                opts.sift.max_ratio = ratio
                tv = pc.TwoViewGeometryOptions()
                tv.ransac.random_seed, tv.ransac.num_threads = SEED, 1
                tv.min_num_inliers = n
                pc.match_exhaustive(path, matching_options=opts, verification_options=tv, device=pc.Device.cpu)
                base = dict(region=region, ratio=ratio, minimum=n)
                stat = graph(path, nums, base, pairs)
                check = review(register(path, temp), nums)
                summary.append(dict(**base, **stat, **check))
                print(summary[-1],flush=True)
        assert len(pairs) == 72
        rows(folder/'matrix.csv',summary)
        rows(folder/'pairs.csv',pairs)
    finally:
        unchanged = before == {f.name: sha(f) for f in paths}
        info = dict(输入摘要=before, 前批未改=unchanged, 脚本=sha(Path(__file__)),
                    python=sys.version, numpy=np.__version__, pycolmap=pc.__version__,
                    opencv=cv.__version__, 种子=SEED, 合成正控=locals().get('control'), 已跑条件=len(summary))
        (folder/'meta.json').write_text(json.dumps(info,indent=2,ensure_ascii=False),encoding='utf-8')
        assert unchanged

if __name__ == '__main__':
    main()
