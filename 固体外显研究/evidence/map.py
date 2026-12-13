"""Audit official class indices. Output route decisions by source index, without republishing vocabulary."""
from pathlib import Path
from collections import Counter
import csv,json,ast,re
from fetch import L,D
features={r['id']:r for r in csv.DictReader((D.parent/'framework/features.csv').open(encoding='utf-8-sig'))}
v=json.loads((L/'vaw').read_text('utf8'))
typ=json.loads((L/'vaw2').read_text('utf8'))
paco=ast.literal_eval(next(s for s in (L/'paco').read_text('utf8').splitlines() if s.startswith("['black'")))
dtd=(L/'dtd_names').read_text('utf8').splitlines()
assert set(v.values())==set(range(620)) and len(paco)==59 and len(dtd)==47
raw={w for group in typ.values() for w in group}
print('VAW',len(v),'type groups',len(typ),'type tokens',sum(map(len,typ.values())),'type unique',len(raw),'outside type',len(v.keys()-raw),'outside index',len(raw-v.keys()))
V={}
def assign(dst,rule):
    for s in rule.strip().splitlines():
        group,codes=s.split()
        assert all(code in features for code in codes.split('+')),codes
        for r in group.split(','):
            limits=list(map(int,r.split('-')))
            for i in range(limits[0],limits[-1]+1):
                if i in dst: raise ValueError(('duplicate',i))
                dst[i]=codes
assign(V,'''
0-57 G01
58-60 G08+L01
61-65 G08+H06
66-67 G06+K08
68-74 G08+K07
75-76 G02
77-82 G03+G04
83-84 G02+G06
85-92,94-102 C02+A03
93,103 C06+C02
104-105 C03+A03
106-120,124-125,127-132,134,136-139,141,143,145-150,153-154 J01
121,123 H06+J01
122 J03+D04
126,142 J06
133,144 J09+J03
135 H05
140 J01+H05
151 E04+E03
152 E06+H07
155 A08+J03
156-161,165-170,172-173,175,178,180 C01+C03
162-164,179 C04+C05
171,176 C11
174 C07
177 C10
181-186 A04+F01
187-200 H01+H02+G08
201-202 F01+A03
203-215 K03+K08
216-219 K02+N02
220-234 K02+N01
235-274 F06+N01+K02
275-278 K03+A04
279-288 A06+A08
289-290 A08
291-295 F01+F03+A08
296-300 K08+M09
301 M03+M09
302-305 M01
306-308 J08+J04
309-310,314-315 K08
311-313 I05
316 C01+C07
317 J09
318-320 H05
321 J05
322 J03+A08
323,328,330 M07+E07
324-325 M04
326,331,333 M02
327,329 E08
332 M03
334-341 K07+F04
342-344 G08+E01
345-346 H06+C02
347 D04+H07
348,443,575 E03+E04
349 F04+J05
350 J02+D06
351 L04+H08
352 C02+K07
353,408,462,618 J09+K05
354,388,484,524,604,613 F07+Q07
355,405,460,523,571 J02+E04
356,385,409,463 A06+I01
357,361,391,430,442,477,495,507,585 Q02+Q07
358,482,494 B08+Q02
359,401,416 L01+L04
360,581,593 N01+N02
362,560 B07
363,397 I10+G01
364,446 M01
365,417,459,535,567,617 F03+F09
366,374,378,439,491,543,605 M09
367,436 J05
368,400,497,576 E08
369,380,425,469,515 E06+H07
370,389,411,473,485 K05+K06
371,384,488 M03+H09
372,386,415,465,508,511 J09+H04
373,431,499,522 G08+J01+I02
375,596 L07+N06
376,382,412,566 N04+B07
377,475,597 F07+B06
379,540,541 A08+J03
381,398,451,479,480,506,509,519,533,554,583,592,608 F06+N01
383,458 B05+F07
387,418,433,452,453,455,517,537,544,589 Q07+K08
390 C01+G02
392,396,440,449 I02
393,610 J01
394,572 L07+J08
395,404 P01
399 H04+M01
402 E04+F03
403,478,493,552,579 F04
406,461 A07+A06
407,534 N03+C05
410 A04+L03
413,549 I05+J09
414,448,573 E07+F01
419,578 F03+J03
420,422-424,438,456,474,489,490,601 K02+K03
421 C05
426,427,447,450,454,466,468,471,476,502,504,505,510,531,547,574 K07+E01
428 H01+Q01
429,444 J02+J04
432,500,526,557,564,568,569,586,600,614 H06+K04
434,551,599 K09+Q07
435 L04+K04
437 I09
441 D07+C10
445 C05+L07
457,548,555 B07+M06
464,556,616 M04
467 E06+C11
470,492,516,518,527,538,542,545,553,591,595 J03+M09
472,530 N01+M09
481,501,594 J05+F04
483 L04+E01
486 Q07+M09
487,503 C04+H05
498 J08
512,525,550 B06+B03
513 B07+E01
514 J02+L04
520,536,580 M07+E07
521 C07+P01
528,561,563,612 E01+A05
529,558 K08+K06
532 J09+L08
539 C08+J07
546 K04+E01
559,562 K06+M09
565,584 L08+H01
570,590 F09+N02
577 I04+J02
582 E01+F04
598 J04+C03
602 D01
603 K01+K08
606 A04
607 E01+E07
609 A05
611 C08+H05
615 A03+A04
496 E03+D09
587 F04+A05
588 F05+E02
619 L01
''')
P={}
assign(P,'''0-28 G01
29,38,54,58 A09
30 H01+L08
31-33,37 H01+H02
34 H07
35 C08
36 D04
39 L03
40 L01
41-53 J01
55-57 I05''')
T={}
assign(T,'''0,5,8,16,22,39 H01+H02
1,12,13,23,36 H04
2,19,20,44 E06+H07
3,4,28,32,40,43 H05+C08
6,18,21,25,27,31 D04+H07
7 H09+M04
9 C03+I09
10,26,30,46 H01
11,24 H06
14,29,45 J05
15 I05+H07
17 C08+H03
33,38 E04
34,37 M01
35,41 C10+H03
42 E05+H03''')
def policy(code):
    if code=='A09':return '来源保留类'
    if 'K08' in code or 'M09' in code or 'J08' in code or 'Q07' in code:return '限制断言'
    if 'J01' in code or 'N01' in code or 'J03' in code:return '候选或补证'
    return '按指定观察条件记录'
with (D/'external_map.csv').open('w',encoding='utf-8-sig',newline='') as file:
    w=csv.writer(file);w.writerow(['dataset','index0','route','fields','policy','native_type_matches'])
    for dataset,size,mapping in [('VAW',620,V),('PACO',59,P),('DTD',47,T)]:
        print(dataset,len(mapping),'missing',sorted(set(range(size))-mapping.keys()),'policy',Counter(map(policy,mapping.values())))
        assert set(mapping)==set(range(size))
        inv={i:key for key,i in v.items()}
        for i in range(size):
            val=mapping[i]
            w.writerow([dataset,i,val,'、'.join(features[k]['name'] for k in val.split('+')),policy(val),sum(inv[i] in group for group in typ.values()) if dataset=='VAW' else ''])
