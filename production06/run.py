"""Trusted local dispatcher. The model may provide source text on stdin, never host commands or paths."""
import sys, os
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
import json, hashlib, shutil, uuid, subprocess, struct, re, time, datetime, math
from isolate import BASE,HERE,PROJECT,Box,regular,real_directory,write,read,require,hashfile,home
from boundary import suite

SKILL=HERE/'.agents/skills/produce-3d-asset/SKILL.md'
INSPECT=PROJECT/'开源验证03/skill/inspect-3d-handoff'
CHECK=INSPECT/'scripts/check.py'
RULES=HERE/'ceramic.json'
def copy(src,dest,limit=16*1024**2):
    regular(src,limit)
    with src.open('rb') as i,dest.open('xb') as o:shutil.copyfileobj(i,o)
    require(hashfile(src)==hashfile(dest),'copy mismatch')
def stamp():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def fixed():
    paths=[RULES,SKILL,CHECK,INSPECT/'SKILL.md',*sorted(HERE.glob('*.py')),*sorted(HERE.glob('*.mjs')),HERE/'viewer.html']
    return {str(p.relative_to(PROJECT)):hashfile(p) for p in paths}
def readonly(parent,tag):
    path=parent/tag
    real_directory(path)
    return path
def publishable_glb(path):
    regular(path,4*1024**2)
    data=path.read_bytes()
    tag,ver,n,size,chunk=struct.unpack_from('<4sIII4s',data)
    require(tag==b'glTF' and ver==2 and n==len(data) and chunk==b'JSON' and 0<size<300000,'bad GLB')
    doc=json.loads(data[20:20+size])
    length,kind=struct.unpack_from('<I4s',data,20+size)
    require(kind==b'BIN\0' and 28+size+length==n,'GLB nonlocal binary')
    require(len(doc['buffers'])==1 and 'uri' not in doc['buffers'][0] and
            0<len(doc['nodes'])<=8 and 0<len(doc['meshes'])<=4,'buffer or node count')
    require(not any(k in doc for k in ('images','textures','animations','extensionsUsed','extensionsRequired','skins','cameras')),'static embedded PBR only')
    require({ob.get('name') for ob in doc['nodes']}=={'Handle','Vessel'},'unrecognized node')
    def clean(x):
        if isinstance(x,dict):
            require(not set(x).intersection({'uri','extras','extensions','__proto__','constructor','prototype'}),'nonlocal or custom data')
            for v in x.values():clean(v)
        elif isinstance(x,list):
            for v in x:clean(v)
        elif isinstance(x,float):require(math.isfinite(x),'invalid float')
    clean(doc)
    for item in doc['accessors']:require(0<item['count']<500000,'invalid accessor count')
def hashes(folder):
    real_directory(folder)
    result={}
    for f in folder.iterdir():
        regular(f)
        result[f.name]=hashfile(f)
    return result
def producer(job,src):
    # All model-generated instructions end here. Only the worker evaluates them.
    with Box(job/'producer') as b:
        for f in (RULES,SKILL,HERE/'entry.py'):copy(f,b.ro/f.name)
        (b.ro/'proposal.py').write_bytes(src)
        print('S2/S3 isolated Blender producer',flush=True)
        token=b.blender('entry.py')
    real_directory(b.work)
    sealed=job/'sealed'
    sealed.mkdir()
    for name in ('cup.glb','cup.blend'):copy(b.work/name,sealed/name)
    publishable_glb(sealed/'cup.glb')
    write(job/'sealed.json',dict(created=stamp(),files=hashes(sealed),producer=token['sid']))
    return sealed,token['sid']
def comparison(job,brief,obs,artifact,name):
    evidence=job/(name+'.json')
    write(evidence,obs)
    cmd=[sys.executable,'-I','-B',str(CHECK),str(brief),str(evidence),str(artifact)]
    call=subprocess.run(cmd,cwd=job,capture_output=True,timeout=15)
    result=json.loads(call.stdout)
    write(job/(name+'-decision.json'),result)
    require(result.get('status')=='PASS' and call.returncode==0,str(result))
def second(job,sealed,sid,brief):
    print('S4 separate read-back, GLB import and studio render',flush=True)
    with Box(job/'inspection') as v:
        for n in ['cup.blend','cup.glb']:copy(sealed/n,v.ro/n)
        copy(HERE/'studio.py',v.ro/'studio.py')
        copy(INSPECT/'SKILL.md',v.ro/'inspect.md')
        token=v.blender('studio.py')
    require(token['sid']!=sid,'not independent')
    real_directory(v.work)
    for n in ['done.txt','measured.json']:regular(v.work/n,15000)
    require((v.work/'done.txt').read_text()=='completed','no receipt')
    image=v.work/'product.png'
    regular(image,8*1024**2)
    h=image.read_bytes()[:24]
    require(h[:8]==b'\x89PNG\r\n\x1a\n' and h[12:16]==b'IHDR','invalid image')
    x,y=struct.unpack('>II',h[16:])
    copy(image,job/'product.png')
    artifact=sealed/'cup.glb'
    data=read(v.work/'measured.json')['read']
    data.update(image_px=f'{x}x{y}',byte_size=artifact.stat().st_size)
    obs=dict(target=read(brief)['target'],brief_sha256=hashfile(brief),artifact_sha256=hashfile(artifact),
             exit=token['exit'],finished=True,read=data)
    comparison(job,brief,obs,artifact,'inspection-read')
    require(read(job/'sealed.json')['files']==hashes(sealed),'sealed data changed')
    return data
def joint_check(job,sealed):
    # A separate application identity loads only the static GLB.
    with Box(job/'joint-check') as b:
        copy(sealed/'cup.glb',b.ro/'cup.glb')
        copy(HERE/'join_check.py',b.ro/'join_check.py')
        b.blender('join_check.py')
    regular(b.work/'joint.json',2048)
    data=read(b.work/'joint.json')
    write(job/'joint.json',dict(glb=hashfile(sealed/'cup.glb'),**data))
    require(data['passed'] is True and data['inside_count']==0 and data['sample_count']>0 and
            min(data['bottom_top_in_wall'])>0,'handle intrudes into cavity, or attachments missing')
    return data

def job_path(job_id):
    require(re.fullmatch('cup-[0-9a-f]{16}',job_id),'invalid order id')
    return readonly(BASE/'jobs',job_id)
def run(src,parent=None):
    require(5<len(src)<256000,'expected a short proposal on standard input')
    src.decode('utf8')
    tests=suite()
    manifest=fixed()
    spec=read(RULES)
    tag='cup-'+uuid.uuid4().hex[:16]
    job=BASE/'jobs'/tag
    job.mkdir()
    print('ORDER',job,flush=True)
    attempt=1
    causes=[]
    if parent:
        older=job_path(parent)
        original=read(older/'order.json')
        prev=read(older/'visual-return.json') if (older/'visual-return.json').exists() else read(older/'inspection-read-decision.json')
        require(prev['status']=='FAIL' and (older/'stopped.json').is_file() and original['spec']==spec,'invalid previous failure')
        require(original['code'][str(Path('production06/studio.py'))]==manifest[str(Path('production06/studio.py'))],'independent measurement changed')
        attempt=original['attempt']+1
        prior=set(original.get('causes',[]))
        extra=set(prev['detail']['failed'])
        require(attempt<=3 and extra and not prior.intersection(extra),'repair budget exhausted')
        require(hashlib.sha256(src).hexdigest()!=original['proposal'],'identical proposal')
        causes=sorted(prior|extra)
        write(older/'repair-reserved.json',dict(next=tag,causes=causes))
    brief=job/'brief.json'
    write(brief,dict(target='cup/web/'+tag+'/attempt-'+str(attempt),tests=spec['tests']))
    start=dict(id=tag,attempt=attempt,parent=parent,causes=causes,time=stamp(),spec=spec,brief=hashfile(brief),proposal=hashlib.sha256(src).hexdigest(),
               code=manifest,isolation=str(tests),boundary=hashfile(tests))
    write(job/'order.json',start)
    try:
        sealed,sid=producer(job,src)
        data=second(job,sealed,sid,brief)
        print('S4',data,flush=True)
        require(fixed()==manifest and hashfile(brief)==start['brief'],'baseline drift')
        joints=joint_check(job,sealed)
        print('S4 joints',joints,flush=True)
        web=browser_check(job,sealed,data)
        write(job/'ready.json',dict(state='awaiting_visual_review',id=tag,order=hashfile(job/'order.json'),
            parts=hashes(sealed),review=spec['review'],metrics=data,web=web,time=stamp(),
            proof={n:hashfile(job/n) for n in RECEIPTS}))
        print('S5 awaiting visual review',tag)
    except BaseException as exc:
        if (job/'joint.json').exists() and not read(job/'joint.json')['passed']:
            write(job/'visual-return.json',dict(status='FAIL',detail=dict(failed=['handle_attachment'])))
        write(job/'stopped.json',dict(state='blocked',time=stamp(),reason=str(exc)[:2000]))
        raise
RECEIPTS=['joint.json','order.json','brief.json','sealed.json','inspection-read.json','inspection-read-decision.json','web.json',
          'validation.json','desktop.png','phone.png','rotated.png','viewer.html','product.png']
def browser_check(job,sealed,data):
    print('S5 offline desktop + mobile viewport',flush=True)
    node=shutil.which('node.exe')
    require(node and Path(node).is_absolute(),'Node required')
    env={n:os.environ[n] for n in ('SystemRoot','WINDIR','TEMP','TMP','SystemDrive','LOCALAPPDATA','USERPROFILE','PATH')}
    subprocess.run([node,str(HERE/'verify-web.mjs'),str(job)],cwd=HERE,env=env,timeout=150,check=True)
    receipt=read(job/'web.json')
    require(receipt['glb']==hashfile(sealed/'cup.glb') and receipt['html']==hashfile(job/'viewer.html')
            and receipt['errors']==0 and len(receipt['views'])==2 and all(
                r['first']['triangles']==data['triangles'] and not r['errors'] for r in receipt['views']),'web mismatch')
    return dict(browser=receipt['browser'],warnings=receipt['warnings'],viewports=2)

def preaccept(job):
    require(not (job/'stopped.json').exists() and not (job/'visual-return.json').exists(),'rejected or incomplete job')
    ready=read(job/'ready.json')
    start=read(job/'order.json')
    require(ready['id']==start['id']==job.name and start['brief']==hashfile(job/'brief.json') and
            ready['state']=='awaiting_visual_review' and ready['parts']==hashes(job/'sealed'),'changed order or candidate')
    require(fixed()==start['code'] and read(RULES)==start['spec'],'framework or spec changed')
    require(all(ready['proof'][n]==hashfile(job/n) for n in RECEIPTS),'reviewed file replaced')
    require(read(job/'inspection-read-decision.json')['status']=='PASS' and start['boundary']==hashfile(Path(start['isolation'])),
            'nonmatching decision or isolation result')
    return ready

def reject(job_id,reason):
    home()
    job=job_path(job_id)
    require((job/'ready.json').is_file() and not (BASE/'accepted'/job_id).exists(),'no open review')
    require(set(reason)=={'id','issue','observation'} and reason['id']==job_id and
            re.fullmatch('[a-z_]{2,48}',reason['issue']) and reason['observation'].strip(),'invalid observation')
    write(job/'visual-return.json',dict(status='FAIL',detail=dict(failed=[reason['issue']]),evidence=reason))
    write(job/'stopped.json',dict(state='blocked',time=stamp(),reason=reason['observation']))

def accept(job_id,review):
    # Separate operator action. No publish credentials and no replace-existing option.
    home()
    job=job_path(job_id)
    ready=preaccept(job)
    require(set(review)=={'id','reviewer','checks','observations'} and review['id']==job_id and
        review['reviewer'].strip() and review['observations'].strip() and
        review['checks']==ready['review'],'explicit visual review required')
    vault=BASE/'accepted'
    dest=vault/job_id
    require(not dest.exists(),'version already exists')
    inbox=vault/('staging-'+uuid.uuid4().hex)
    inbox.mkdir()
    for n,digest in {**ready['parts'],**ready['proof']}.items():
        require(n in RECEIPTS or n in ('cup.glb','cup.blend'),'unexpected file')
        path=(job/'sealed'/n if n in ('cup.glb','cup.blend') else job/n)
        copy(path,inbox/n)
        require(hashfile(inbox/n)==digest,'copy changed')
    copy(job/'ready.json',inbox/'ready.json')
    write(inbox/'review.json',review)
    preaccept(job)
    write(inbox/'local-release.json',dict(state='local-accepted',published=False,id=job_id,time=stamp(),files=hashes(inbox)))
    inbox.rename(dest)
    print(dest)

if __name__=='__main__':
    if sys.argv[1:]==['demo']:run((HERE/'ceramic.py').read_bytes())
    elif sys.argv[1:]==['proposal']:run(sys.stdin.buffer.read(256000))
    elif len(sys.argv)==3 and sys.argv[1]=='repair':run(sys.stdin.buffer.read(256000),sys.argv[2])
    elif len(sys.argv)==3 and sys.argv[1]=='reject':reject(sys.argv[2],json.loads(sys.stdin.buffer.read(8000).decode('utf-8-sig')))
    elif len(sys.argv)==3 and sys.argv[1]=='accept':accept(sys.argv[2],json.loads(sys.stdin.buffer.read(8000).decode('utf-8-sig')))
    elif sys.argv[1:]==['test']:suite()
    else:raise SystemExit('Use demo, proposal, repair ORDER, reject ORDER, accept ORDER, or test')
