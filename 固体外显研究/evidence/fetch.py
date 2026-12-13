"""Read only public metadata and labels. Never execute downloaded content."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from urllib.request import urlopen,Request
import time,hashlib,sys,json,datetime as dt
D=Path(__file__).resolve().parent
L=D/'raw'; L.mkdir(exist_ok=True)
targets={'paco':'https://raw.githubusercontent.com/facebookresearch/paco/main/docs/PACO_DATASET.md',
'dtd':'https://www.robots.ox.ac.uk/~vgg/data/dtd/',
'vaw':'https://raw.githubusercontent.com/adobe-research/vaw_dataset/main/data/attribute_index.json',
'vaw2':'https://raw.githubusercontent.com/adobe-research/vaw_dataset/main/data/attribute_types.json',
'vawread':'https://raw.githubusercontent.com/adobe-research/vaw_dataset/main/README.md'}
def fetch(item):
    name,url=item
    result={'name':name,'url':url,'utc':dt.datetime.now(dt.timezone.utc).isoformat()}
    try:
        req=Request(url,headers={'User-Agent':'Mozilla/5.0 (metadata research)'})
        with urlopen(req,timeout=14) as resp:
            blob=resp.read(2500000)
            if len(blob)==2500000:raise ValueError("limit")
            blob.decode('utf8')
            result.update(status=resp.status,n=len(blob),sha256=hashlib.sha256(blob).hexdigest())
            (L/name).write_bytes(blob)
    except Exception as e: result['failure']=str(e)
    return result
if __name__=='__main__':
    if len(sys.argv)>1:targets=dict(a.split('=',1) for a in sys.argv[1:])
    with ThreadPoolExecutor(6) as pool:
        for r in pool.map(fetch,targets.items()):
            line=json.dumps(r,ensure_ascii=False)
            with (D/'sources.jsonl').open('a',encoding='utf8') as f:f.write(line+'\n')
            print(line,flush=True)
