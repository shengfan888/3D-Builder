"""Local operator console. It cannot be reached from the production subprocess."""
from pathlib import Path
import sys, json
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from run import BASE,job_path,hashfile,hashes,read,regular,require,accept,reject,preaccept

def review(job_id,decision=None):
    job=job_path(job_id)
    dest=BASE/'accepted'/job_id
    if dest.exists():
        release=read(dest/'local-release.json')
        seen=hashes(dest)
        seen.pop('local-release.json')
        require(release['id']==job_id and seen==release['files'] and release['state']=='local-accepted','交付版本与入库记录不符')
        print('已本地收件，文件校验通过。没有执行线上发布。',dest/'viewer.html')
        return
    if (job/'stopped.json').is_file():
        print('已拦截。',read(job/'stopped.json')['reason'])
        return
    if not (job/'ready.json').is_file():
        print('没有最终回执，先查本轮进度。不要重复发起写入。')
        return
    ready=preaccept(job)
    print('请核对输出与原始任务。')
    print(read(job/'order.json')['spec']['request'])
    for name in ('product.png','viewer.html','rotated.png'):print(job/name)
    if decision is None:
        print('待外观复核。',*ready['review'],sep='\n')
        return
    if decision=='reject':
        issue=input('为问题填一个简短英文标识，例如 handle_attachment\n').strip()
        reason=input('记录观察到的具体偏差\n').strip()
        if reason and input('输入 RETURN 确认退回这一版\n').strip()=='RETURN':
            reject(job_id,dict(id=job_id,issue=issue,observation=reason))
        return
    require(decision=='accept','use a job ID and optionally accept or reject')
    checks=[]
    for requirement in ready['review']:
        if input(requirement+'  确认后输入 y，直接回车取消\n').strip().lower()!='y':
            print('未收件。')
            return
        checks.append(requirement)
    who=input('本地复核人或角色\n').strip()
    note=input('记录实际看到的结果和限制\n').strip()
    if who and note and input('输入 LOCAL 确认以新版本本地收件，不上线\n').strip()=='LOCAL':
        accept(job_id,dict(id=job_id,reviewer=who,observations=note,checks=checks))
    else:print('未收件。')

if __name__=='__main__':
    if len(sys.argv) not in (2,3):raise SystemExit('review.py ORDER [accept|reject]')
    review(*sys.argv[1:])
