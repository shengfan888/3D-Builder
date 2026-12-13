"""Batch 01, read-only evidence checks. Python standard library only."""
from pathlib import Path
from collections import defaultdict, Counter
import csv, json, hashlib, sys, struct, math, os, traceback
from datetime import datetime, timezone
ROOT = Path(__file__).resolve().parent.parent
def need(value, key):
    if not value: raise ValueError(key)
def rows(file, n):
    with (ROOT/file).open(encoding='utf-8-sig', newline='') as f:
        data=list(csv.DictReader(f))
    need(n>0 and len(data)==n,(file,n,len(data)))
    return data
def uniq(items,field,n):
    table={r[field]:r for r in items}
    need(len(items)==len(table)==n>0 and '' not in table, ('coverage',field,n,len(items),len(table)))
    return table
def obj(file): return json.loads((ROOT/file).read_text(encoding='utf-8-sig'))
def digest(file): return hashlib.sha256((ROOT/file).read_bytes()).hexdigest()
def flag(v):
    need(v.lower() in ('true','false'),('bad bool',v))
    return v.lower()=='true'
def binary(p,sha):
    b=(ROOT/p).read_bytes()
    need(sha==hashlib.sha256(b).hexdigest() and struct.unpack_from('<4sII',b)==(b'glTF',2,len(b)),p)
    return json.loads(b[20:20+struct.unpack_from('<I',b,12)[0]])
def vision():
    p='vision/results/'
    for f in ['inputs.csv','keypoints.csv','pairs-detail.json','pairs.csv','registration.csv','source-check.csv','synthetic.csv']:
        need(digest(p+f)==digest('vision/replay/'+f),f)
    src=Path(os.environ.get('LAB_IMAGES','private-input'))
    source=rows(p+'inputs.csv',7)
    if src.is_dir():
        for x in source:
            need(Path(x['name']).name==x['name'] and digest(src/x['name'])==x['sha256'],x['number'])
        print('PASS 7 photo hashes')
    else: raise FileNotFoundError('Set LAB_IMAGES to the source image directory')
    r=[x for x in rows(p+'registration.csv',12) if x['reference']=='7' and x['model']=='independent_xy']
    need([round((float(x['source_height'])/float(x['source_width'])-1)*100,2) for x in r]==[5.10,54.27,33.34],'stretch')
    rows(p+'pairs.csv',72);rows(p+'synthetic.csv',16)
    a=uniq(rows('projection/cases.csv',9),'case',9);b=rows('projection/noise.csv',80)
    need(round(float(a['stretch_free']['width_mm']))==320 and round(float(a['stretch_fixed_K']['width_mm']))==240,'projection')
    need(list(Counter(z['case'] for z in b).values())==[20]*4,'noise')
    print('PASS vision 12 + 72 + 16, 7 replay digests, projection 9 + 4 x 20')
def sparse():
    r=uniq(rows('sparse/trial/runs.csv',6),'label',6)
    need(r['control']['points']=='300' and r['default']['registered']=='0','controls')
    factors=rows('sparse/trial/factorial.csv',4)
    need({(flag(x['allow_two']),float(x['min_angle'])) for x in factors}=={(a,b) for a in (True,False) for b in (.3,1.5)},'factorial')
    for f in factors:
        if not flag(f['allow_two']):need(f['points']=='0',f);continue
        obs=[x for x in rows('sparse/trial/observations.csv',144) if x['label']==f['label']]
        groups=defaultdict(list)
        for q in obs:groups[q['id3d']].append(q)
        need(len(groups)==36 and all(sorted(z['image'] for z in g)==['5','6'] for g in groups.values()),f)
        need(sum(flag(x['roi']) for x in obs)==3 and sum(all(flag(v['right_corner']) for v in g) for g in groups.values())==34,f)
    print('PASS sparse controls and 2 x 2, 36 tracks / 72 observations, 34 right-corner tracks, 3 in ROI')
def geometry():
    v=obj('geometry/verification.json')
    for f,h in v['files'].items():need(digest('geometry/'+f)==h,f)
    results=uniq(rows('geometry/results.csv',56)+rows('geometry/followup.csv',46),'name',102)
    cross=uniq(rows('blenderlab/out/geometry_cross.csv',102),'name',102)
    ps=defaultdict(list)
    for name,n in [('probes',56),('followup_probes',46)]:
        for p in rows('geometry/'+name+'.csv',n*398):ps[p['name']].append(p)
    need(results.keys()==cross.keys()==ps.keys(),'join')
    features=['coarse','mid','fine','rib','bore_big','bore_small']
    template=None
    for name,r in results.items():
        binary('geometry/artifacts/'+name+'.glb',r['sha256'])
        b=cross[name];q=ps[name]
        need(b['source_sha']==r['sha256'] and b['triangles']==r['faces'] and b['flips']=='0' and b['n']=='398',name)
        loc={(x['feature'],x['x_mm'],x['y_mm'],x['expected_z_mm']) for x in q}
        if template is None:template=loc
        need(len(loc)==len(q)==398 and loc==template,name)
        misses=Counter()
        for x in q:
            target,actual=x['expected_z_mm'],x['readback_z_mm']
            if actual!='clear':need(math.isfinite(float(actual)),name)
            passed=(target==actual) if 'clear' in [target,actual] else abs(float(target)-float(actual))<=.02
            need(flag(x['passed'])==passed,(name,x))
            if not passed:misses[x['feature']]+=1
        need(all(int(b[k])==misses[k]==int(r[k+'_misses']) for k in features),name)
        need(sum(misses.values())==int(r['misses'])==int(b['misses'])==int(b['ref_misses']),name)
        need(flag(r['combined_pass'])==(flag(r['global_pass']) and r['euler']=='-2' and not misses),name)
    items=results.values();distinct={v['sha256']:v for v in items}
    need((sum(flag(x['global_pass']) for x in distinct.values()),sum(flag(x['combined_pass']) for x in distinct.values()))==(32,9),'dedupe')
    need((len(distinct),sum(flag(x['global_pass']) for x in items),sum(flag(x['combined_pass']) for x in items))==(40,93,16),'counts')
    for file,n in [('repair',2),('sphere',4)]:
        for r in rows('geometry/'+file+'.csv',n):binary('geometry/artifacts/'+r['name']+'.glb',r['sha256'])
    rows('blenderlab/out/blender_decimation.csv',14)
    print('PASS 102 plates (40 unique hashes) x 398 = 40596 point decisions and Blender per-feature counts, 0 flips reported. 2 shells, 4 spheres, 14 Blender variants.')
def joined():
    b=uniq(rows('blenderlab/out/roundtrip.csv',8),'tag',8)
    w=uniq(rows('web/reports/blender.csv',8),'tag',8)
    switches=set()
    for tag,r in b.items():
        a=w[tag]
        for k in ['export_apply','use_selection','export_extras','n_bytes','central_open','grooves','dots','hotspot','extras','accepted']:
            need(r[k].lower()==a[k].lower(),(tag,k))
        need(a['errors']==a['warnings']=='0' and flag(a['loaded']),tag)
        root=binary('blenderlab/out/'+tag+'.glb',a['hash'])
        nodes={v.get('name'):v for v in root['nodes']}
        sw=tuple(flag(a[v]) for v in ('export_apply','use_selection','export_extras'));switches.add(sw)
        need(('Hotspot' in nodes)==flag(a['hotspot']) and (nodes['Sole'].get('extras',{}).get('part_id')=='sole-A')==flag(a['extras']),tag)
        need(flag(a['accepted'])==(tag=='applied')==(sw==(True,False,True)),tag)
    need(len(switches)==8,'switch combinations')
    rows('blenderlab/out/controls.csv',7)
    m=obj('blenderlab/out/materials/chrome.json')['runs']
    need(len(m)==6 and [v['matches'] for v in m[:3]]==[16,0,16],'material labels')
    print('PASS 8/8 paired GLBs, only applied accepted, 7 execution controls and 6 materials')
def web():
    w=uniq(rows('web/reports/browser.csv',21),'key',21)
    repeat=rows('web/reports/repeat.csv',42)
    need({(r['browser'],r['key']) for r in repeat}=={(b,k) for b in ('Chrome','Edge') for k in w},'repeat')
    checked=0
    for r in repeat:
        a=w[r['key']]
        need(r['functionDiff']=='' and r['pass']==a['pass'],r)
        if flag(a['loaded']):
            need(r['sameScreen']=='true' and r['originalScreenSHA256']==r['observedSHA256']==digest('web/screens/'+r['key']+'.png'),r['key'])
            checked+=1
        else:need(r['key']=='compressed_clone_no_decoder' and not r['originalScreenSHA256'] and not r['observedSHA256'] and r['sameScreen']=='',r)
    names=['source_clone','offset_clone','prune_clone']
    need(checked==40 and len({digest('web/screens/'+k+'.png') for k in names})==1 and [flag(w[k]['pass']) for k in names]==[True,False,False],'screenshots')
    print('INFO identical PNG',names,digest('web/screens/source_clone.png'))
    need(sum(flag(v['pass']) for v in w.values())==7,'interaction')
    post=rows('web/reports/post.csv',18)
    need(sum(flag(v['strict']) for v in post)==5 and sum(flag(v['scenario1mm']) for v in post)==10,'post')
    for sub in ['','cross/']:
        base='web/visibility/'+sub
        rr=obj(base+'results.json')
        need(len(rr['frames'])==24 and len(rr['pairs'])==24 and not rr['failures'],'visibility')
        for frame in rr['frames']:need(digest(base+frame['file'])==frame['sha256'],frame['file'])
    print('PASS web 21 + 42 repeat (40 screenshot pairs), same image for 3 states, 18 post, 48 visibility frame hashes')
def cad():
    r=uniq(rows('cad/out/cad.csv',27)+rows('cad/out/cache_repeat.csv',4),'name',31)
    need(sum(k.startswith('direct_') for k in r)==12,'CAD pairs')
    for name,x in r.items():
        binary('cad/out/'+name+'.glb',x['sha256'])
        if name.startswith('direct_'):
            alt=r[name.replace('direct_','step_')]
            need(x['misses']==alt['misses'] and x['faces']==alt['faces'],name)
    need(r['coarse_initial']['sha256']==r['coarse_clean']['sha256']!=r['coarse_after_fine']['sha256']==r['fresh_fine']['sha256'],'cache')
    print('PASS CAD 27 + 4, 12 direct/STEP pairs and order-dependent cache effect')
def trials():
    ws=uniq(obj('trials/web.json')['runs'],'group',2)
    hashes=set()
    for r in rows('trials/independent.csv',4):
        group=r['group'];fmt=r['format'];where='trials/'+group+'/'
        need(group in ('A','B') and fmt in ('blend','glb'),'unexpected trial')
        hashes.add((group,fmt)); f=where+'result.'+fmt
        need(digest(where+'input.blend')==digest('blenderlab/out/source.blend'),'input')
        need(flag(r['pass']) and ws[group]['ok'] is True and digest(f)==r['sha256'],group)
        if fmt=='glb':
            data=binary(f,r['sha256'])
            seen=[]
            for node in data['nodes']:
                pid=node.get('extras',{}).get('part_id')
                if pid not in ('dot0','dot1'):continue
                seen.append(pid)
                mat=data['meshes'][node['mesh']]['primitives'][0]['material']
                rgb=data['materials'][mat]['pbrMetallicRoughness']['baseColorFactor'][:3]
                need(all(abs(a-b)<1e-5 for a,b in zip(rgb,ws[group]['colors'][pid],strict=True)),pid)
                need(all(abs(a-b)<1e-5 for a,b in zip(rgb,json.loads(r['rgb'+pid[-1]]),strict=True)),pid)
            need(sorted(seen)==['dot0','dot1'],group)
    need(len(hashes)==4,'four files')
    print('PASS 2 Agent inputs match, 4 output hashes and two GLB colors match web')
def texture():
    import gzip
    area=rows("texture/fix.csv",512)
    gl=rows("texture/webgl.csv",448)
    for subset in (area,gl,rows("texture/phase.csv",64),rows("texture/results.csv",60)):
        for r in subset:
            need((min(float(r[k]) for k in ('dot_l','dot_r','extra_line'))>=36)==flag(r['all_visible']),r)
    def groups(records):
        found=defaultdict(dict)
        for r in records:
            key=int(r['start_width']),r['style'],int(r['width'])
            p=int(r['dx']),int(r['dy'])
            need(p not in found[key],('duplicate phase',key,p))
            found[key][p]=flag(r['all_visible'])
        need(all(set(d)=={(x,y) for x in range(-4,4) for y in range(-4,4)} for d in found.values()),'phase coverage')
        return {k:sum(d.values()) for k,d in found.items()}
    base={(32,'reference',32):0,(32,'line6',32):0,(64,'line6dot7',64):64}
    need(groups(area)=={**base,(32,'line6dot7',32):64,(64,'reference',64):56,(64,'line6',64):64,(32,'zoom128',128):64,(64,'zoom128',128):64},'area results')
    need(groups(gl)=={**base,(32,'line6dot7',32):48,(64,'reference',64):2,(64,'line6',64):2,(128,'reference',128):64},'webgl results')
    raw=json.loads(gzip.decompress((ROOT/'texture/webgl.json.gz').read_bytes()))['data']
    for r,d in zip(gl,raw,strict=True):
        need(all(r[k]==str(d[k]) for k in ('style','width','dx','dy')) and len(d['rgb'])==d['width']**2*3,'frame')
    print('PASS texture 60 + 64 + 512 + 448 decisions, unique positions within treatments, 448 raw frame dimensions')
def negatives():
    for call in (lambda:uniq([], 'name',0),lambda:uniq([{'name':'a'}]*2,'name',2),lambda:flag(''),lambda:flag('unknown'),lambda:uniq([{'name':'a'}],'name',2)):
        try:call()
        except ValueError:continue
        raise RuntimeError('negative control falsely passed')
    print('PASS 5 negative controls: empty set, duplicate, blank, unknown, incomplete')
if __name__=='__main__':
    print(datetime.now(timezone.utc).isoformat(),sys.version)
    failures=[]
    for validation in [vision,sparse,geometry,joined,web,cad,trials,texture,negatives]:
        try:validation()
        except Exception:
            failures.append(validation.__name__);traceback.print_exc(file=sys.stdout)
    print('Failures',failures,'exit',int(bool(failures)))
    raise SystemExit(int(bool(failures)))
