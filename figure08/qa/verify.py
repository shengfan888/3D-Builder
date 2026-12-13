"""Compare the sealed exports against the photo controls and the first release."""
from pathlib import Path
import json,hashlib,math,statistics
HERE=Path(__file__).resolve().parents[1]
ROOT=HERE.parent
OLD=ROOT/'figure07'
PREV=OLD/'校对/evidence'
E=HERE/'evidence'
RUN=ROOT.parent/'3D-Builder-Runs/jobs/figures-08'
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
def read(path):
    return json.loads(path.read_text('utf8'))
def check(ok,message):
    if not ok:raise RuntimeError(message)
def unchanged(root,manifest):
    lines=manifest.read_text('utf-8-sig').splitlines()
    for line in lines:
        h,p=line.split('  ',1)
        check(sha(root/p)==h,'modified '+p)
    return len(lines)
def baseline():
    return {'release07':unchanged(OLD/'交付',OLD/'交付/SHA256SUMS.txt'),
            'framework':unchanged(ROOT/'production06',ROOT/'production06/reports/SHA256SUMS.txt')}
def review():
    base=baseline()
    oldVis=read(PREV/'visibility.json')
    vis=read(E/'e01/visibility.json')
    orig=read(PREV/'assembly.json')
    geo=read(E/'e01-assembly.json')
    legs=read(E/'e03-legs.json')
    trial=RUN/'e01'
    seal=read(trial/'seal.json')
    pack=read(RUN/'review/w03/pack.json')
    ref=read(HERE/'angles.json')
    cam=read(PREV/'cameras.json')
    check(all(ref[k]==cam[k]['params'] for k in ref),'different camera parameters')
    check(vis['fullSHA']==seal['files']['figures.glb']==pack['original']['sha256'],'GLB mismatch')
    check(vis['packedSHA']==pack['web']['sha256'],'web mismatch')
    check(oldVis['without']==0 and vis['without']['red']>250 and vis['packedOverlap']['ratio']>.70,'red trim hidden')
    check(len(geo['intersections'])==4 and not any(geo['intersections'].values()),'cross-group overlaps')
    check(set(geo['shells'])=={'TransparentWavyHelmet','LeafSaucer'},'missing shell')
    for obj in geo['shells'].values():
        check(obj['unmatchedDirectedEdges']==0 and obj['volume']>0 and obj['degenerate']==0,'unexpected surface orientation')
    named=['HERO supporting red outsole','HERO supporting stiletto heel','BLUE_black seated body and rump','DOME07_LeafSaucer']
    for side in ['left','right']:
        named.append('BLUE_'+side+' large oval boot sole')
        named.extend(['BLUE_'+side+' individual fingertip '+str(n) for n in range(4)])
    contact={}
    for n in named:
        a=orig['contact'].get(n,{});b=geo['contact'][n]
        contact[n]={'oldMinZ':a.get('minZ'),'newMinZ':b['minZ'],'newGapToPrintedSurface':b['gap']}
        check(abs(b['minZ'])<.001 and abs(b['gap'])<=.05,'unexpected gap '+n)
    for k in ['135','150','165']:
        for n in ['v1','v2','photo']:check(legs[n][k]['validRows']>=20,'too few scan lines')
        check(abs(legs['v2'][k]['median'][-1]-legs['photo'][k]['median'][-1])<=4,'incorrect projected leg separation')
    tips=[('7','L',[107,951]),('4','L',[729,1233]),('7','R',[862,842]),('6','R',[1018,1004]),('4','R',[185,866]),('5','R',[77,1112])]
    errors=[]
    for k,side,xy in tips:
        target='V-tail_|_long'+('001' if side=='R' else '')+'_1'
        def measure(r):
            p=next(row[1:] for row in r[k] if row[0]==target)
            return {'projectedXY':[round(x,2) for x in p],'errorPixels':round(math.dist(xy,p),2)}
        errors.append(dict(photo=int(k),side=side,marked=xy,v1=measure(oldVis),v2=measure(vis)))
    average={key:round(statistics.mean(v[key]['errorPixels'] for v in errors),2) for key in ['v1','v2']}
    check(average['v2']<average['v1'],'fit degraded')
    details=geo['detailSupport']
    check(len(details)==4 and all(g['trianglePairs']>0 for g in details.values()),'loose decorations')
    for name in ['calf red diagonal','left stocking red trace','raised boot shin scarlet']:
        check(details[name]['p95']<3.5,'check imprint depth '+name)
    final=dict(detailSupport=details,filesRechecked=base,glbSHA=vis['fullSHA'],webSHA=vis['packedSHA'],contacts=contact,
       units='0.001 scene unit, nominal plinth Z=0, no physical measurement',
       trimPixels=dict(oldChanged=oldVis['without'],full=vis['without'],compressedAtSameScreenPositions=vis['packedOverlap']),
       legGapMedianPixels={k:{t:o['median'][-1] for t,o in v.items()} for k,v in legs.items()},
       longTailFit=dict(camera='Same estimated camera per reference in both releases. 1080 x 1440 px. Markers used for fit, not an independent accuracy test.',meanDistancePixels=average,markers=errors),
       surfaces=geo['shells'],crossGroupIntersections=geo['intersections'])
    (E/'checks.json').write_text(json.dumps(final,indent=2,ensure_ascii=False),'utf8')
    print('baseline',base,'leg gap',final['legGapMedianPixels'],'tip fit',average,'trim',final['trimPixels'])
    return final
if __name__=='__main__':review()
