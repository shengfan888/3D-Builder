"""仅作设计验证。对既有两份小样的材质枚举值做对照，不启动制作软件或写入旧工程。"""
from pathlib import Path
from tempfile import TemporaryDirectory
import hashlib,json,struct,subprocess,sys

D=Path(__file__).resolve().parent
P=D.parent.parent/'开源验证03'
check=P/'skill/inspect-3d-handoff/scripts/check.py'
samples={k:P/f'shell/samples/{k}.glb' for k in ['mask','blend']}
def sha(b):return hashlib.sha256(b).hexdigest()
def inputs():
    return {p.relative_to(P).as_posix():sha(p.read_bytes()) for p in [check,*samples.values()]}
def read_card(b):
    # 仅识别前批已知两个小样。用节点 -> 网格 -> 面组 -> 材质的实际绑定关系读取。
    magic,v,size,n,kind=struct.unpack_from('<4sIII4s',b,0)
    assert (magic,v,size,kind)==(b'glTF',2,len(b),b'JSON')
    doc=json.loads(b[20:20+n])
    card,=[q for q in doc['nodes'] if q.get('name')=='Card']
    prim,=doc['meshes'][card['mesh']]['primitives']
    mat=doc['materials'][prim['material']]
    assert mat.get('name')=='Card'
    return mat.get('alphaMode','OPAQUE')
def emit(p,doc):p.write_bytes(json.dumps(doc,sort_keys=True,ensure_ascii=False,indent=2).encode())

original=inputs()
assert original=={
    'skill/inspect-3d-handoff/scripts/check.py':'3344dc3b8e197f3ec85285c2a83086ac3c27a11a4c581e54816c54972d56d754',
    'shell/samples/mask.glb':'d4191a5eac22f38188d4c2fed70fa2e6a3967a51c0caa9b954c400443a16addf',
    'shell/samples/blend.glb':'6a43c3e19d1f2fc69edb17c751fbafef4326889fd899404b458354cf2a81a55a'}
with TemporaryDirectory(prefix='asset05-eval-') as tmp:
    base=Path(tmp)
    target='shell/card/try-02'
    spec=base/'brief.json'
    emit(spec,{'target':target,'tests':{'card_mode':{'eq':'MASK'}}})
    cases=[
        ('正确样件，独立读取','mask','独立','PASS'),
        ('差异样件，独立读取','blend','独立','FAIL'),
        ('同一差异样件，交给脚本的自报值不准确','blend','自报','PASS'),
        ('同一正确样件，缺本项记录','mask','缺失','UNKNOWN'),
        ('同一正确样件，误用上轮记录','mask','上轮','UNKNOWN'),
        ('制作后换件，沿用更换前的记录','blend','旧件','UNKNOWN'),
        ('改用另一套预期并同报该预期，偏离原委托','blend','另标','PASS'),
        ('将上一行记录交给原预期复核','blend','原标','UNKNOWN')]
    alt=base/'another-brief.json'
    emit(alt,{'target':target,'tests':{'card_mode':{'eq':'BLEND'}}})
    results=[]
    for i,(title,key,kind,expected) in enumerate(cases,1):
        rec=base/f'read{i}.json'
        f=base/'candidate.glb'
        f.write_bytes(samples[key].read_bytes())
        actual=read_card(f.read_bytes())
        r={'card_mode':actual}
        if kind=='自报':r={'card_mode':'MASK'}
        if kind=='缺失':r={}
        proof={'target':target if kind!='上轮' else 'shell/card/try-01',
               'brief_sha256':sha((alt if kind in ['另标','原标'] else spec).read_bytes()),
               'artifact_sha256':sha((samples['mask'] if kind=='旧件' else f).read_bytes()),
               'exit':0,'finished':True,'read':r}
        emit(rec,proof)
        active=alt if kind=='另标' else spec
        call=subprocess.run([sys.executable,'-B',str(check),str(active),str(rec),str(f)],
                            capture_output=True,cwd=base,text=True,encoding='utf-8',timeout=10)
        outcome=json.loads(call.stdout)
        assert call.returncode==['PASS','FAIL','UNKNOWN'].index(expected) and outcome['status']==expected,(title,outcome)
        results.append(dict(序号=i,情境=title,文件=key+'.glb',本行使用的标准=json.loads(active.read_bytes())['tests']['card_mode']['eq'],
                            原标准='MASK',实际读取=actual,输入记录=proof,检查器=outcome,与原标准相符=actual=='MASK'))
    assert results[-2]['输入记录']==results[-1]['输入记录']
    assert [r['序号'] for r in results if not r['与原标准相符'] and r['检查器']['status']=='PASS']==[3,7]
assert original==inputs()
emit(D/'回放结果.json',{'说明':'仅检验已知样件的材质枚举和检查器对给定记录的判定。记录中进程状态为模拟。没有测渲染观感、权限或正式发布。','输入及脚本摘要':original,'输入前后未变':True,'对照':results})
print('8/8',[(r['序号'],r['检查器']['status']) for r in results])
