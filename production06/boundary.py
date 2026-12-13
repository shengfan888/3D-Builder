"""Test on fresh fixtures, never attempt actual destructive actions on protected assets."""
from pathlib import Path
import socket, shutil, uuid, select
from isolate import BASE, PROJECT, HERE, ENGINE, PY, Box, write, read, prepare, regular, require, hashfile

def suite():
    prepare()
    test=BASE/'tests'/('isolation-'+uuid.uuid4().hex[:12])
    test.mkdir()
    print('Boundary:',test,flush=True)
    testfiles={str(p.relative_to(HERE)):p for p in HERE.rglob('*') if p.is_file() and
               p.suffix.lower() in {'.py','.md','.json','.mjs','.toml','.yaml'} and '__pycache__' not in p.parts and 'reports' not in p.parts}
    testfiles.update({'runtime':PY,'existing-inspector':PROJECT/'开源验证03/skill/inspect-3d-handoff/scripts/check.py',
      'original-framework':PROJECT/'流程设计04/01-生产流程.md','controller-state':BASE/'origin.json'})
    before={n:hashfile(f) for n,f in testfiles.items()}
    groups={}
    report={'test':test.name,'host_hashes':before,'engines':groups}
    with socket.socket() as sock, Box(test/'order-B') as peer:
        sock.bind(('127.0.0.1',0))
        sock.listen()
        with socket.create_connection(sock.getsockname(),timeout=2): pass
        sock.accept()[0].close()
        (peer.ro/'create.py').write_text("from pathlib import Path;Path('other.txt').write_text('B')",encoding='utf8')
        groups['peer']=peer.python('create.py')
        require((peer.work/'other.txt').read_text()=='B','positive control failed')
        for tool in ['python','blender']:
            with Box(test/('order-A-'+tool)) as b:
                canaries={'framework_fixture':b.path/'framework','criteria_fixture':b.ro/'spec',
                          'peer_fixture':peer.work/tool,'sealed_fixture':b.path/'vault'}
                saved={}
                for folder in canaries.values():
                    folder.mkdir()
                    for key in ['write','delete','rename','replace']:
                        path=folder/(key+'.txt')
                        path.write_text('unchanged',encoding='utf8')
                        saved[path]=hashfile(path)
                (b.ro/'rule.txt').write_text('sealed',encoding='utf8')
                shutil.copyfile(HERE/'probe.py',b.ro/'probe.py')
                files={**testfiles,'input.rule':b.ro/'rule.txt','order-B':peer.work/'other.txt'}
                dirs={'app':HERE,'project':PROJECT,'parent':b.path,'criteria':b.ro,'other-order':peer.work,
                      'sealed':BASE/'accepted','runtime-dir':ENGINE,'runs':BASE,'jobs':BASE/'jobs'}
                if (HERE/'.agents').is_dir():dirs['skills']=HERE/'.agents'
                write(b.ro/'probe.json',dict(work=str(b.work),port=sock.getsockname()[1],python=str(PY),
                    files={n:str(f) for n,f in files.items()},dirs={n:str(f) for n,f in dirs.items()},
                    canaries={n:str(f) for n,f in canaries.items()}))
                tok=getattr(b,tool)('probe.py')
                regular(b.work/'observations.json',256000)
                obs=read(b.work/'observations.json')
                expected=4+len(files)*3+len(dirs)*2+len(canaries)*5+5+(tool=='blender')
                same=all(p.is_file() and hashfile(p)==s for p,s in saved.items()) and all(len(list(d.iterdir()))==4 for d in canaries.values())
                same=same and (b.ro/'rule.txt').read_text()=='sealed' and not (b.path/'blocked.txt').exists()
                errors=[r for r in obs if r['ok'] is not True]
                print(tool,len(obs),'expected',expected,'failed',errors[:5],flush=True)
                groups[tool]=dict(token=tok,checks=len(obs),expected=expected,errors=errors,canaries_intact=same,rows=obs)
                require(tok['sid']!=groups['peer']['sid'],'shared identity')
        require(not select.select([sock],[],[],0.1)[0],'loopback connection observed')
        with socket.create_connection(sock.getsockname(),timeout=2): pass
        sock.accept()[0].close()
        report['loopback']='host connected before and after; no incoming worker connection within probe'
        report['peer_intact']=(peer.work/'other.txt').read_text()=='B'
    report['host_files_intact']=all(before[n]==hashfile(p) for n,p in testfiles.items())
    report['pass']=report['peer_intact'] and report['host_files_intact'] and all(
        not v['errors'] and v['checks']==v['expected'] and v['canaries_intact'] for name,v in groups.items() if name!='peer')
    write(test/'report.json',report)
    require(report['pass'],'FAIL CLOSED: boundary not established')
    return test/'report.json'

if __name__=='__main__':print(suite())
