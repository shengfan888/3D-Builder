"""Rebuild the local ordinal crosswalk from the original public inventories."""
from pathlib import Path
from sources import fetch
import csv, json, sys, hashlib
from collections import Counter
ROOT=Path(__file__).resolve().parent
def read(name):
    with (ROOT/name).open('r',encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))
def write(name, rows):
    with (ROOT/name).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def index(s):
    tuples=[x.split(':') for x in s.split()]
    assert len(set(k for k,v in tuples))==len(tuples)
    return {int(k):v for k,v in tuples}
P="""41 39 38 31 33 19 25 25 30 57
47 31 31 24 10 27 19 26 13 21
09 20 20 43 26 32 06 19 43 15
58 16 07 07 25 19 52 13 17 17
50 31 26 06 26 04 64 64 56 30
66 02 02 17 17 39 11 36 42 40
15 14 51 31 26 26 36 31 26 23
39 38 16 58 30 17 62 09 55 47
16 58 39 25 24 23 23 18 11 02
22 22 09 11 58 05 15 56 39 17
63 08 08 44 49 50 32 30 13 07
55 54 33 47 16 15 60 60 34 17
17 17 19 31 02 30 05 34 15 32
32 32 13 46 32 32 44 15 49 17
49 53 34 32 75 50 64 15 17 26
52 52 34 51 47 03 35 35 35 51
15 15 15 54 26 49 49 59 26 41
41 40 15 49 41 34 08 01 12 12
65 18 18 30 18 17 54 54 27 27
54 77 43 18 56 65 13 51 15 48
24 29 09 03 56 55 48 41 05 51
09 13 10 10 40 01 45 32 47 05
30 30 64 64 55 26 23 30 32 47
22 18 58 58 58 19 21 21 20 21
02 12 16 61 08 08 08 46 12 49
19 22 24 06 51 35 35 35 50 07
51 29 15 14 11 62 40 17 25 25
33 55 07 33 17 26 26 42 37 52
14 25 73 30 17 03 17 49 55 58
51 36 24 41 25 65 09 21 63 06
15 15 15 04 27 27 61 30 30 54
26 50 26 26 26 19 19 32 06 33
37 15 17 55 55 28 28 22 01 20
22 24 14 51 31 15 39 37 49 30
44 53 57 06 58 49 29 36 30 49
58 26 14 28 47 55 55 61 17 49
46 46 07 18 51""".split()
U=index("""0:22 7:11 9:22 14:38 25:26 26:38 39:22 40:26 42:26 43:55
51:17 59:31 62:16 78:39 79:39 81:25 84:22 85:22 86:59 89:16
91:50 92:50 99:22 109:63 110:41 114:51 116:13 118:36 122:08 125:12
128:17 130:17 131:39 132:39 135:40 139:26 141:46 143:32 148:43 149:26
155:13 160:52 166:25 168:48 183:51 185:58 190:65 207:13 210:29 214:03
215:51 223:42 224:36 226:39 240:22 241:22 248:15 250:46 253:21 257:46
261:04 269:01 277:39 278:21 282:19 283:19 285:25 286:25 287:46 288:42
290:22 291:26 304:26 310:56 314:56 321:26 322:18 329:26 336:39 343:22
346:22 347:22 348:26 349:26 350:62 351:19 352:19 353:15 356:34 360:26
361:37 366:57 369:39 371:07 374:15 378:26 381:45 383:55 384:55 385:55
392:45 393:45 394:26""")
T=index("""110:08/43 121:49 122:50 123:52/85 124:42/85 125:50 126:44 127:43/86 128:44 129:86/83
131:64/15 132:73/48 133:08/86 134:39/45 135:66/81 136:05/04 139:86/83
141:08/86 142:83/17 150:09/86 160:82/14 170:82/86 181:38/39 182:74/37
211:49/07 212:50 213:85/52 214:52/85 215:85/52 216:85/40 217:50 218:44
221:03/16 222:73/05 223:73/77 224:44/79 225:73/85 226:73/79 227:73 229:45/48 230:44/77
241:85/52 242:85/55 250:85/74
311:03 312:17/81 313:03/04 314:06/76 319:03/83
321:04/05 322:07/33 323:48 324:51/07 325:46/79 329:07/83
331:73/44 332:73/01 333:35 339:73/83
341:05 342:05/07 343:05 344:73/05 349:05/83
351:82/71 352:82/86 359:82/83
361:29 362:29/12 369:29/83
371:15/64 372:14/66 380:74/45 390:86/83
411:81/02 412:12/81 413:09/81 414:81/10 415:25/81 416:83/81 417:09/82 419:81/83
421:81/78 422:12/81 423:82/81 424:83/81 425:83/81 426:14/82 429:81/83
431:81/04 432:83/81 439:81/83
441:74/81 442:81/74 443:81/78 444:81/38 490:81/83
511:75/73 512:75/15 513:75/81 514:75/81 515:75/86 519:75/83
521:75/44 522:75/03 523:75/84 524:75/08 529:75/83 530:86/09 540:74/75 590:83/86
611:09 612:09/26 613:09/83 614:86/71 619:09/83 620:09/86 630:09/20 640:74/38 690:09/83
711:83/71 712:17/84 713:82/71 719:83/01
721:84/24 722:84/23 723:84/19 729:84/83 730:13/14
741:83/22 742:22/84 749:22/83 750:74/38 790:83/84
811:19/21 812:51 813:26/27 819:25/83
821:20 822:73/25 823:25 829:25/83
831:26/28 832:26
841:10/01 842:01/71 843:01/63 849:71/83 850:83/01
860:74/38 890:83/25
911:02/83 912:83/02 913:83/02 919:83/02 921:17 922:17/03
931:04/66 932:12/66 939:66/83
941:81/66 942:12/81 949:81/83 950:74/38 990:83/66""")
W=index("""10:52 20:53 30:53 40:49 50:30 60:60 70:54 80:61 90:55 95:55 100:53""")
PA=index("""1:41 3:01 8:31 9:21 10:36 11:33 13:44 15:26 17:50 18:30 20:20 22:86 29:35 33:31 37:06 41:50 48:60 49:56 50:15 55:42 57:33 58:40 59:30 60:10 61:64 62:49 64:25 67:30 68:19 72:15 75:03 77:30 78:61 79:30 89:25 90:31 95:06 96:05 98:41 100:09 103:68 105:44 112:78 114:17 117:53 118:60 122:17 127:35 128:12 133:42 136:24 137:05 138:50 141:49 143:31 145:55 147:51 151:33 152:52 154:61 155:39 156:06 158:46 159:31 163:58 165:31 166:31 172:73 173:50 176:86 180:55/61 186:61 191:54 194:61 195:28 197:77 198:66 200:77 204:61 205:61 207:42 213:31 214:31 218:40 221:77 224:61 227:77 229:24/61 234:54 239:69 240:49 241:81 242:49 243:56 245:31 247:42 251:77 253:03 260:31 261:15 262:12 265:17 267:03 271:61 275:50 278:36 282:35 285:16 287:55 288:61 290:07 292:68 300:05 301:71 304:18 308:77 309:58 311:49 316:84 317:78 319:34 320:38 323:61 324:28/61 329:71 330:77 332:38 335:25 336:37 338:52 339:52 340:58 342:61 343:05 346:12 348:77 350:79 352:83 355:61 356:61 357:56 358:01 361:49 362:51 364:77""")
UA=index("""7:20 9:31 14:41 26:45 43:61 62:43 86:58 89:43 99:32 109:46 110:31 114:07 125:66 130:01 131:17 132:17/37 141:43 143:78 155:26 166:01 183:49 190:28 214:86 215:25 223:28 224:47 253:70 261:30 277:42 278:70 282:31 283:84 286:01 304:50 310:60 314:58 321:33 322:27 336:37 346:77 347:77 350:77 353:48 356:14 366:56 374:71 383:61 384:61 385:61 392:16 393:16""")
def rebuild():
    p,mp=fetch('P')
    u,mu=fetch('U')
    t,mt=fetch('T')
    meta={'P':mp,'U':mu,'T':mt}
    if (ROOT/'sources.json').is_file():
        old=json.loads((ROOT/'sources.json').read_text(encoding='utf-8'))
        for k,v in meta.items():
            if old[k]['normalized_sha256']!=v['normalized_sha256']:
                raise ValueError('source order or label changed: '+k)
    else:
        (ROOT/'sources.json').write_text(json.dumps(meta,indent=2),encoding='utf-8')
    assert set(T)==set(t)
    assert set(U)=={i for i,x in enumerate(u) if x not in p}
    values=[]
    def route(source,key,path,ident='',pair=''):
        ids=['S'+x for x in path.split('/') if x]
        assert ids and len(ids)==len(set(ids)),(source,key,ids)
        values.append(dict(source=source,key=key,primary=ids[0],also=' '.join(ids[1:]),label_sha256=hashlib.sha256(ident.encode()).hexdigest() if ident else '',equal_to=pair))
    for i,x in enumerate(p):route('P',i,P[i]+'/'+PA.get(i,''),x)
    for j,x in enumerate(u):
        if x in p:
            i=p.index(x)
            route('U',j,P[i]+'/'+PA.get(i,''),x,'P'+str(i))
        else:
            route('U',j,U[j]+'/'+UA.get(j,''),x)
    for code in t:route('T',code,T[code])
    for code,tag in W.items():
        extra={60:'58',80:'55/56',95:'52/56'}.get(code,'')
        route('W',code,tag+'/67/'+extra)
    write('mapping.csv',values)
def verify():
    seq=read('mapping.csv')
    items=read('scenes.csv')
    ids=['S%02d'%i for i in range(1,len(items)+1)]
    assert [s['id'] for s in items]==ids
    assert len({s['name'] for s in items})==len(ids)
    assert all(len(s)==6 and all(s.values()) and None not in s for s in items)
    assert len(seq)==938
    used=set()
    for key,expected in [('P',range(365)),('U',range(397)),('T',T),('W',W)]:
        sample=[s for s in seq if s['source']==key]
        assert set(int(s['key']) for s in sample)==set(expected)
        assert len(sample)==len(expected)
        primary=set(s['primary'] for s in sample)
        both=set(x for s in sample for x in [s['primary']]+s['also'].split())
        assert not (both-set(ids))
        print(key,len(sample),'entries',len(primary),'primary families',len(both),'including optional',len(both-used),'families not seen earlier')
        used|=both
    pu=[s for s in seq if s['source'] in {'P','U'}]
    assert all(len(s['label_sha256'])==64 for s in pu)
    assert len(set(s['label_sha256'] for s in pu))==468
    assert sum(bool(s['equal_to']) for s in pu)==294
    for s in pu:
        if s['equal_to']:
            z=pu[int(s['equal_to'][1:])]
            assert (s['label_sha256'],s['primary'],s['also'])==(z['label_sha256'],z['primary'],z['also'])
    print('Scene families',len(ids),'observed in references',len(used),'extensions',sorted(set(ids)-used))
    print('PASS entries, family references, ordinal coverage, consistency of 294 shared labels; 468 distinct normalized labels')
if __name__=='__main__':
    if '--rebuild' in sys.argv:rebuild()
    verify()
