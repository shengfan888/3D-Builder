"""Reuse the measurement protocol without changing trial4. Run four actual files, with/without decoder."""
from pathlib import Path
import sys,subprocess,os,json,hashlib,shutil
H=Path(__file__).resolve().parent;D=H/sys.argv[1]
assert D.parent.resolve()==H and not D.exists();D.mkdir()
web=H.parents[1]/'web'
exe=Path(os.environ.get('LAB_BLENDER',H.parents[1]/'blenderlab/.runtime/blender-4.5.5-windows-x64/blender.exe'))
tool=H/'.vendor/inspect_asset.py'
assert hashlib.sha256(tool.read_bytes()).hexdigest()=='0bc7a5d85b5d5fdd4ddea66184242814a6785e25958c3ba7440e17d159fbbd17'
def run(cmd,key):
 with (D/(key+'.log')).open('wb') as f:
  r=subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT,cwd=web,env={**os.environ,'LAB_OUT':str(D)})
 with (D/'commands.jsonl').open('a',encoding='utf8') as f:f.write(json.dumps(dict(cmd=list(map(str,cmd)),exit=r.returncode))+'\n')
 return r.returncode
src='s1_apply0_morph1_anim1_zero'
for f in ['recheck.json','expected.json',src+'.glb']:shutil.copyfile(H/'trial4'/f,D/f)
m=(H/'measure.mjs').read_text('utf8').replace("../../web/browser.mjs","../../../web/browser.mjs")
m=m[:m.index('const rows=')]+"""const expected=load('expected'),rows=[],base=['-kn','-ke','-km','-vp','16','-af','24'];
for (const [name,tail] of [['plain',[]],['compressed',['-cc']],['normal',['-c']],['fallback',['-c','-cf']]]) {
 const args=[...base,...tail];
"""+m[m.index(' const source='):]
rows={}
for k in ['with','without','bundled','corrupt']:
 js=D/(k+'.mjs')
 script=m.replace("'browser.json'","'"+k+".json'")
 if k in ['bundled','corrupt']:
  script=script.replace('for(const [i,row]',"""const side=readFileSync(join(d,'fallback.fallback.bin'));
 console.log('sidecar',side.length,createHash('sha256').update(side).digest('hex'));
 await page.route('**/fallback.fallback.bin',route=>route.fulfill({body:"""+("side" if k=='bundled' else "side.subarray(0,20)")+""",contentType:'application/octet-stream'}));
 for(const [i,row]""")
 if k!='with':
  script=script.replace('const {MeshoptDecoder}=await import(\'/node_modules/three/examples/jsm/libs/meshopt_decoder.module.js\');','')
  script=script.replace('.setMeshoptDecoder(MeshoptDecoder)','')
  script=script.replace('Object.assign(row,await','try{Object.assign(row,await').replace('goal:expected.max_x}));','goal:expected.max_x}));}catch(ex){row.errorMessage=String(ex);row.pass=false}')
 js.write_text(script,'utf8')
 if run(['node',js],k):raise RuntimeError(k)
 for r in json.loads((D/(k+'.json')).read_text('utf8'))['rows']:
  n=r['name'];t=rows.setdefault(n,{'sha':r['sha'],'size':r['size']})
  assert t['sha']==r['sha']
  t[k]=r['pass']
for n,r in rows.items():
 data=D/(n+'.json')
 r['inspectExit']=run([exe,'-b','--factory-startup','--disable-autoexec','-t','2','--python-exit-code','17','--python',tool,'--','--input',D/(n+'.glb'),'--output',data],n)
 r['structure']=json.loads(data.read_text('utf8'))['hard_gate_pass'] if data.is_file() else None
print(rows);(D/'summary.json').write_text(json.dumps(rows,indent=2),'utf8')
