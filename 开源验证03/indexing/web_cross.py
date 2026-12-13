from pathlib import Path
import json,struct,hashlib
I=Path(__file__).resolve().parent;D=I.parent
def run(folder):
 root=D/'handoff'/folder
 cases=json.loads((root/'summary.json').read_text())
 out={}
 for n,r in cases.items():
  b=(root/(n+'.glb')).read_bytes()
  assert hashlib.sha256(b).hexdigest()==r['sha']
  gltf=json.loads(b[20:20+struct.unpack_from('<I',b,12)[0]])
  linked=[(buf['uri'],(root/buf['uri']).stat().st_size) for buf in gltf['buffers'] if 'uri' in buf]
  out[n]={'required':'EXT_meshopt_compression' in gltf.get('extensionsRequired',[]),'linked':linked,'stored':sum(v for _,v in linked)+len(b),'browserNoDecoder':r['bundled']}
  assert (not out[n]['required'])==r['bundled']
 return out
a=run('fallback4');assert a==run('fallback5')
data=json.loads((D/'picking/results.json').read_text())
rows=data['mask']['rows']
cutoffs={t:sum(('Card' if r['alpha']/255>=t else 'Back')==r['expected'] for r in rows) for t in [.1,.5,.9]}
e=json.loads((D/'handoff/trial4/browser.json').read_text())
cases={r['name']:[sum(abs(x-y)>t for x,y in zip(r['max_x'],e['expected']['max_x'])) for t in [.0009,.001,.0011]] for r in e['rows'][-5:]}
result=dict(buffers=a,cutoffs=cutoffs,frameErrors=cases)
(I/'web_cross.json').write_text(json.dumps(result,indent=1),'utf8')
print(result)
