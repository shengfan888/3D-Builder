"""Inline only the production offline assets. Does not contact a server."""
from pathlib import Path
import json,base64,sys,hashlib
D=Path(__file__).resolve().parent;H=D.parent
def compose():
    j=lambda x:json.dumps(x,ensure_ascii=False,separators=(',',':'))
    # The public JPEGs omit a Blender comment containing the local path.
    changes=json.loads((H/'画面/公开版摘要.json').read_text(encoding='utf8'))
    shots={};poses=None
    for g in ('空间','近物','过渡','木椅修订'):
        folder=H/'画面'/g
        now=json.loads((folder/'poses.json').read_text(encoding='utf8'))
        if poses is None:poses={}
        for name in now.keys() & poses.keys():assert now[name]==poses[name]
        poses.update(now)
        seal=json.loads((folder/'seal.json').read_text(encoding='utf8'))
        for f in sorted(folder.glob('*.jpg')):
            if (now[f.stem][0]=='seat') != (g=='木椅修订'):continue
            expected=seal['outputs'][f.name]
            item=changes.get(g+'/'+f.name)
            if item:
                if expected!=item['original']:
                    raise ValueError(f'Original receipt differs for {f.name}')
                expected=item['public']
            if hashlib.sha256(f.read_bytes()).hexdigest()!=expected:
                raise ValueError(f'Image differs from receipt for {f.name}')
            shots[f.stem]='data:image/jpeg;base64,'+base64.b64encode(f.read_bytes()).decode()
    assert len(shots)==34
    s=(D/'练习.html').read_text(encoding='utf8')
    for key,txt in dict(TOKENS=(D/'取景.tokens.css').read_text(encoding='utf8')+(D/'模型.tokens.css').read_text(encoding='utf8'),DATA=j(json.loads((D/'拍法.json').read_text(encoding='utf8'))),SHOTS=j(shots),POSES=j({x:poses[x] for x in shots}),STYLE=(D/'界面.css').read_text(encoding='utf8'),MAP=(D/'走位.js').read_text(encoding='utf8'),APP=(D/'交互.js').read_text(encoding='utf8')).items():
        tag='/*'+key+'*/';assert s.count(tag)==1;s=s.replace(tag,txt)
    (H/'打开取景练习.html').write_text(s,encoding='utf8')
    print('built screen',len(s))
if __name__=='__main__':compose()

