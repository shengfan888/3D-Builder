"""Cross-read and package this order only. No Blender, proposal or embedded script is run here."""
from pathlib import Path
import json,hashlib,sys,base64,shutil,zipfile,struct
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from job import ORDER,ALL,check_environment,regular,real_directory,hashfile,read,require,GATE,copy
REVIEW=ORDER/'review/w03'
SITE=REVIEW/'web1'
BASELINE=HERE.parent/'figure07'
E=HERE/'evidence'
from qa.verify import review,baseline
def url(f,t):
    regular(f,30000000)
    return 'data:image/'+t+';base64,'+base64.b64encode(f.read_bytes()).decode('ascii')
def readjob(name):
    path=ORDER/name
    for n in (path,path/'sealed',path/'input'):real_directory(n)
    seal=read(path/'seal.json')
    tok=read(path/'token.json')
    require(seal['name']==name and tok['appcontainer'] and seal['identity']==tok['sid'] and tok['exit']==0,'worker provenance')
    dispatched=read(path/'dispatch.json')
    require(dispatched['gate']==hashfile(GATE),'gate')
    for sub,record in [('input',dispatched['expected']),('sealed',seal['files'])]:
        for key,digest in record.items():
            require(Path(key).name==key,'name')
            f=path/sub/key
            regular(f)
            require(hashfile(f)==digest,'hash mismatch: '+key)
    data=read(path/'sealed/measured.json')
    params=read(path/'input/params.json')
    require(data['config']==params and data['attempt']==name and data['completed'] and params['mode']==seal['mode'],'result does not match job')
    require(dispatched['expected']['order.json']==hashfile(HERE/'order.json'),'order')
    return data,seal,dispatched['expected']
def main():
    check_environment()
    check=review()
    dest=HERE/'交付'
    src=ORDER/'e01/sealed'
    spec=[('e03',7,'front','glb','01-正面','看膝盖上方的间隙、左侧小像的眼睑和右侧小像的罩沿。'),
          ('e06',6,'low','blend','02-侧前','比较主角弯膝的位置、抬脚与透明罩的遮挡，以及袖面红纹。'),
          ('e04',4,'reverse','blend','03-左后','看飘带的分叉和末端位置，再看后跟红色包边与篮子的距离。'),
          ('e05',5,'back','blend','04-右后','原片右侧未清楚显示另一组飘带。模型依据其余角度保留了这组结构。')]
    full,seal,dispatch=readjob('e01')
    groups=full['groups']
    require(set(groups)==set(ALL),'all five groups are required')
    seen={seal['identity']}
    for g in ['blue','dome','hero']:
        require(abs(groups[g]['min'][2])<.00001,g+' misses plinth plane')
    require(groups['blue']['max'][0]<0<groups['dome']['min'][0] and groups['blue']['max'][2]<groups['dome']['max'][2]<groups['hero']['max'][2],'layout')
    require(groups['regalia']['min'][0]<groups['plinth']['min'][0] and groups['regalia']['max'][0]>groups['plinth']['max'][0],'ribbons')
    require({'DOME07_ClearGlass','DOME07_GlassRolledEdge','BLUE_matte softly blended face paint','HERO garnet iris'} <=set(full['materials']),'material missing')
    shots=[]; roundtrips=[]
    for name,ref,view,kind,label,note in spec:
        d,s,inputs=readjob(name)
        require(s['identity'] not in seen,'worker identity reused')
        seen.add(s['identity'])
        require(d['config']['source']=='e01' and d['config']['view']==view and d['config']['mode']==kind,'wrong shot')
        f='figures.'+kind
        require(inputs[f]==seal['files'][f] and inputs['stage.py']==dispatch['stage.py'],'source binding')
        require(set(d['groups'])==set(groups),'missing group')
        peak=0
        for key,expect in groups.items():
            actual=d['groups'][key]
            require(actual['objects']==expect['objects'] and actual['triangles']==expect['triangles'],key+' mesh drift')
            for field in ['min','max']:
                peak=max(peak,max(abs(x-y) for x,y in zip(expect[field],actual[field])))
        require(peak<=.00001,'readback dimensions changed')
        png=ORDER/name/'sealed/preview.png'
        with png.open('rb') as file:
            header=file.read(24)
        require(header[:8]==b'\x89PNG\r\n\x1a\n','png')
        w,h=struct.unpack('>II',header[16:24])
        require(w==d['config']['width'] and h>=w,'render dimensions')
        original=ORDER.parent/'figures-07'/'refs'/(str(ref)+'.jpg')
        roundtrips.append(dict(id=name,source=kind,view=view,sourceHash=inputs[f],previewHash=hashfile(png),width=w,height=h,maxBoundsDifference=peak,photoDigest=hashfile(original)))
        shots.append(dict(old=url(BASELINE/'交付/成图'/(label+'.png'),'png'),oldFit=url(BASELINE/'校对/evidence'/('fit-'+str(ref)+'.png'),'png'),fit=url(E/'e01'/('fit-'+str(ref)+'.png'),'png'),ref=ref,source=kind.upper(),note=note,photo=url(original,'jpeg'),render=url(png,'png')))
    report=read(REVIEW/'pack.json')
    browser=read(SITE/'web.json')
    require(report['source']=='e01' and report['original']['sha256']==seal['files']['figures.glb'],'original GLB')
    require(report['web']['sha256']==hashfile(REVIEW/'web.glb')==browser['glb'],'web GLB')
    require(browser['html']==hashfile(SITE/'viewer.html'),'viewer')
    require(len(browser['views'])==2,'browser coverage')
    require(report['original']['triangles']==sum(x['triangles'] for x in groups.values()),'triangle count')
    for key in ('original','web'):
        require(report[key]['errors']==0 and report[key]['warnings']==0,'glTF validation')
    for v in browser['views']:
        require(len(v['macro'])==(8 if v['width']>1000 else 4) and all(s['covered']>.015 for s in v['macro']),'macro views')
        require(not v['errors'] and v['first']['triangles']==report['web']['triangles'] and v['first']['covered']>.025 and len(v['parts'])==5,'preview')
    summary=dict(software=full['version'],order='figures-08',build='e01',groups=groups,isolatedWorkers=len(seen),inputs=dispatch,roundtrips=roundtrips,pack=report,browser=browser['browser'],browserViewports=[[v['width'],v['height']] for v in browser['views']],frameworkDigestsMatched=True,modelChecks=check)
    dest.mkdir()
    (dest/'成图').mkdir()
    (dest/'核验').mkdir()
    for p,out in [(src/'figures.glb','Figures08.glb'),(src/'figures.blend','Figures08.blend'),(REVIEW/'web.glb','Figures08-web.glb'),(SITE/'viewer.html','打开三维预览.html'),(src/'preview.png','成图/00-组像.png'),(HERE/'使用说明.md','使用说明.md'),(SITE/'web.json','核验/浏览器.json'),(REVIEW/'validation.json','核验/GLB校验.json'),(REVIEW/'web-validation.json','核验/网页GLB校验.json')]:
        copy(p,dest/out)
    for name,ref,view,kind,label,note in spec:
        copy(ORDER/name/'sealed/preview.png',dest/'成图'/(label+'.png'))
    extra=[(E/'checks.json','改版核对.json'),(E/'e01-assembly.json','接地与闭合.json'),(E/'e03-legs.json','膝上间隙.json'),
           (E/'e01/visibility.json','饰线投影.json'),(HERE/'angles.json','估算机位.json'),
           (E/'e01/trim-normal.png','靴面-完整版.png'),(E/'e01/trim-web.png','靴面-轻量版.png'),(E/'e01/trim-without.png','靴面-隐藏红线.png')]
    for f,label in extra:copy(f,dest/'核验'/label)
    copy(HERE/'复核说明.md',dest/'复核说明.md')
    (dest/'核验/读回记录.json').write_text(json.dumps(summary,indent=2,ensure_ascii=False),'utf-8')
    template=(HERE/'compare.html').read_text(encoding='utf-8')
    with (HERE/'四向对照.html').open('x',encoding='utf-8') as f:
        f.write(template.replace('@@SHOTS@@',json.dumps(shots,ensure_ascii=False)))
    files=sorted(f for f in dest.rglob('*') if f.is_file())
    manifest=dest/'SHA256SUMS.txt'
    manifest.write_text(''.join(hashfile(f)+'  '+f.relative_to(dest).as_posix()+'\n' for f in files),'utf-8')
    archive=HERE/'Figures08.zip'
    with zipfile.ZipFile(archive,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=5) as z:
        for f in files+[manifest]:z.write(f,Path('Figures08')/f.relative_to(dest))
    with zipfile.ZipFile(archive) as z:
        require(z.testzip() is None,'archive damaged')
        require(len(z.namelist())==len(files)+1,'archive structure')
        for f in files:require(hashlib.sha256(z.read('Figures08/'+f.relative_to(dest).as_posix())).hexdigest()==hashfile(f),'archive data')
    baseline()
    check_environment()
    print('Files',len(files)+1,'zip',archive.stat().st_size,'SHA256',hashfile(archive))
    print('Readbacks',[(r['view'],r['maxBoundsDifference']) for r in roundtrips])
if __name__=='__main__':main()
