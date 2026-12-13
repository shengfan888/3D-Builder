"""Read-only checks of the published evidence. No images or network required."""
from pathlib import Path
from collections import Counter
import csv,hashlib,json,re,sys,io
R=Path(__file__).resolve().parents[1]
def rows(p):
    with (R/p).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def digest(p):return hashlib.sha256((R/p).read_bytes()).hexdigest()
def load(p):return json.loads((R/p).read_text('utf-8-sig'))
def unique(data,keys):
    assert len({tuple(r[k] for k in keys) for r in data})==len(data)>0
def index(p,key,n):
    data=rows(p)
    assert len(data)==n and all(all(r.values()) for r in data),p
    unique(data,[key]);return {r[key]:r for r in data}
def verify():
    assert sys.flags.optimize==0,'Run without -O'
    version={}
    recs=[json.loads(x) for x in (R/'framework/freeze.jsonl').read_text('utf8').splitlines()]
    prev={}
    for i,n in enumerate([153,160,162,168,169],1):
        p='framework/v%d.csv'%i; version[i]=reg=index(p,'id',n)
        assert digest(p)==recs[i-1]['sha256'] and all(reg[k]==val for k,val in prev.items())
        prev=reg
    assert digest('framework/features.csv')==digest('framework/v5.csv')
    assert len({v['domain'] for v in reg.values()})==16
    print('PASS 5 frozen hashes and additive IDs, 16 domains and',len(reg),'features')
    for n,typ in [(86,'scenes'),(75,'objects'),(69,'changes')]:
        entries=index(typ+'/'+typ+'.csv','id',n)
        assert set(entries)=={typ[0].upper()+str(i).zfill(2) for i in range(1,n+1)}
    sm=rows('scenes/mapping.csv')
    unique(sm,['source','key'])
    assert Counter(r['source'] for r in sm)=={'P':365,'U':397,'T':165,'W':11}
    seen={v for r in sm for v in re.findall('S[0-9]{2}',r['primary']+' '+r['also'])}
    assert seen=={'S%02d'%i for i in range(1,87)}-{'S72','S80'}
    om=rows('objects/mapping.csv')
    unique(om,['dataset','row'])
    assert Counter(r['dataset'] for r in om)=={'L':1203,'G':601,'P':24}
    assert Counter(r['status'] for r in om)=={'主映射':1678,'条件归入':23,'待消歧':35,'分相待证':21,'液体':31,'超范围':40}
    assert len({r['family'] for r in om if r['status'] in ['主映射','条件归入']})==71
    ext=rows('evidence/external_map.csv')
    unique(ext,['dataset','index0'])
    assert Counter(r['dataset'] for r in ext)=={'VAW':620,'PACO':59,'DTD':47}
    for r in ext: assert set(r['route'].split('+'))<=reg.keys()
    assert sum(r['native_type_matches']=='0' for r in ext if r['dataset']=='VAW')==32
    t=load('changes/temporal_totals.json')
    assert (t['category_rows'],t['clips'],t['unique_names'],t['flags']['missing_before_or_after'],t['flags']['full_once_disjoint_in_order'])==(409,5423,5391,2565,1397)
    print('PASS 938 scene rows, 1828 object rows incl. exclusions, 706 attribute entries incl. 4 reserved, timing aggregates')
    routes=index('framework/routes.csv','key',230)
    links=list(routes.values())+rows('framework/special.csv')+rows('framework/uses.csv')+rows('framework/examples.csv')
    assert set(reg)=={k for x in links for k in x['feature_ids'].split()}
    print('PASS 230 unique routes + 10 uses + 11 special topics + 11 examples reach all 169 features')
    methods=[
      ['scenes/challenge','objects/challenge','changes/challenge'],
      ['evidence/round2'],
      ['scenes/late1','scenes/late2','scenes/late3','critique/life','critique/logic','critique/representation'],
      ['critique/life2','critique/logic2','critique/representation2','evidence/transfer'],
      ['evidence/round5'],
      ['critique/end_rules','critique/end_rep'],
      ['evidence/round7']]
    total=set()
    for i,files in enumerate(methods,1):
        n=ng=0
        for p in files:
            for row in rows(p+'.csv'):
                assert set(row)=={'case','ids','how','gap'} and all(row.values()),row
                assert set(row['ids'].split())<=version[min(5,i)].keys(),row
                assert row['case'] not in total,row
                total.add(row['case']);n+=1;ng+=row['gap'].strip()!='无'
        print('Round',i,'cases',n,'flagged rows',ng)
        assert n==[38,10,70,45,10,22,17][i-1] and ng==[7,2,7,1,0,0,0][i-1]
    assert len(total)==212
    assert len(load('evidence/round5.json')['cases'])==10 and load('evidence/round5.json')['sha']==recs[4]['sha256']
    assert len(load('evidence/transfer.json')['pairs'])==10 and load('evidence/transfer.json')['framework']==recs[3]['sha256']
    print('PASS 212 distinct case titles. Last 3 groups cover 49 no-addition cases. Substantive decisions are manual.')
    screens=load('audit/browser.json')
    assert {r['width'] for r in screens}=={390,1440}
    for r in screens:
        assert r['special']==11 and r['cases']==11 and not r['errors'] and r['offline'] and r['entryAndUseSwitches']==240
    assert load('audit/style.json')['errors']==0
    print('PASS interactive publication records')
if __name__=='__main__':verify()
