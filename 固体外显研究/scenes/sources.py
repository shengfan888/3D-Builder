"""Read local temporary inventories or fetch into RAM. Return compact normalized identifiers."""
import hashlib, subprocess, re, json
from pathlib import Path
SOURCES={
    'P':('https://raw.githubusercontent.com/CSAILVision/places365/master/categories_places365.txt',365),
    'U':('https://huggingface.co/datasets/tanganke/sun397/raw/main/README.md',397)}
sha=lambda b:hashlib.sha256(b).hexdigest()
def fetch(source):
    url,expected=SOURCES[source] if source!='T' else ('https://unstats.un.org/unsd/demographic-social/time-use/icatus-2016/tableview/',165)
    temp=Path(__file__).with_name('_'+source)
    b=temp.read_bytes() if temp.exists() else subprocess.run(['curl.exe','-4','--location','--silent','--show-error','--fail','--max-time','15','--retry','3','--retry-all-errors','--max-filesize','2000000',url],capture_output=True,check=True).stdout
    text=b.decode('utf-8-sig')
    if source=='T':
        from html import unescape
        rows=[[unescape(re.sub('<[^>]*>','',k)).strip() for k in re.findall('<td[^>]*>(.*?)</td',t,re.S)][:4] for t in re.split('<tr[^>]*>',text)[2:]]
        triples={int(k):t for p,d,k,t in rows if k}
        if len(rows)!=230 or len(triples)!=165 or len({p for p,d,k,t in rows})!=9 or len({d for p,d,k,t in rows if d})!=56:
            raise ValueError('ICATUS schema or count changed')
        return list(triples),dict(url=url,bytes=len(b),sha256=sha(b),count=len(triples),normalized_sha256=sha((''.join(f'{k} {t}\n' for k,t in triples.items())).encode()))
    if source=='P':
        pairs=[(int(i),a.replace('/','_')) for a,i in re.findall(r'^/[a-z]/([\w/]+)\s+(\d+)\s*$',text,re.M)]
    else:
        pairs=[(int(i),a.strip().replace(' ','_')) for i,a in re.findall(r"^\s*'(\d+)': ([^\r\n]+)$",text,re.M)]
    if [j for j,a in pairs]!=list(range(expected)) or len(set(a for j,a in pairs))!=expected:
        raise ValueError((source,len(pairs),pairs[:3],pairs[-2:]))
    labels=[a for j,a in pairs]
    return labels,dict(url=url,bytes=len(b),sha256=sha(b),count=len(pairs),normalized_sha256=sha(('\n'.join(labels)+'\n').encode()))
if __name__=='__main__':
    for key in SOURCES:
        print(key,json.dumps(fetch(key)[1]))
