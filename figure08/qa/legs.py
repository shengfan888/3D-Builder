"""Compare only input images and sealed renders. No pixel data are changed."""
from pathlib import Path
import json,sys,re
from PIL import Image
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
RUN=ROOT.parents[1]/'3D-Builder-Runs'/'jobs'
OLD=ROOT.parent/'figure07'
ID=sys.argv[1]
assert re.fullmatch('[a-z0-9-]{1,35}',ID)
OLDREF=RUN/'figures-07'/'refs/7.jpg'
OLDPNG=OLD/'交付/成图/01-正面.png'
NEWPNG=RUN/'figures-08'/ID/'sealed/preview.png'
def measure():
    out={}
    for img,fname,start,end in [('photo',OLDREF,122,1066),('v1',OLDPNG,119,1110),('v2',NEWPNG,119,1110)]:
        with Image.open(fname) as f:
            imgx=np.asarray(f)
        assert imgx.shape[:2]==(1440,1080)
        vals=imgx[:,:,:3].astype(float).mean(axis=2)
        results={}
        for threshold in (135,150,165):
            trace=[]
            for row in range(round(start+.533*(end-start)),round(start+.56*(end-start))+1):
                line=vals[row,452:637]
                indices=np.flatnonzero(np.diff(np.r_[0,(line<threshold).astype(int),0])).reshape(-1,2)+452
                runs=[(int(l),int(r-1)) for l,r in indices if r-l>=14]
                if len(runs)>=2 and runs[0][0]<500 and runs[0][1]>510 and runs[1][0]<590:
                    trace.append([row,*runs[0],*runs[1],runs[1][0]-runs[0][1]-1])
            if trace:
                v=np.array(trace)
                results[threshold]={'validRows':len(trace),'rowRange':[trace[0][0],trace[-1][0]],'median':np.median(v,axis=0).tolist(),'gapRange':[int(min(v[:,-1])),int(max(v[:,-1]))]}
        out[img]=results
    return out

if __name__=='__main__':
    out=measure()
    (ROOT/'evidence'/(ID+'-legs.json')).write_text(json.dumps(out,indent=2),'utf8')
    print({k:{t:(v['validRows'],v['median']) for t,v in d.items()} for k,d in out.items()})
