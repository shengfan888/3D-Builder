"""Repeatable paired adversarial records. Only test the stated observable on constructed data."""
import csv,json,datetime as dt,hashlib
from pathlib import Path
from collections import Counter
D=Path(__file__).resolve().parent
f=D.parent/'framework/features.csv'
features={r['id'] for r in csv.DictReader(f.open(encoding='utf-8-sig'))}
cases=[];records=[]
def pair(name,ids,how,a,b,weak,strong):
    assert set(ids.split())<=features
    assert weak(a)==weak(b),name
    assert strong(a)!=strong(b),name
    cases.append([name,ids,how,'无'])
    records.append(dict(case=name,ids=ids,weak=weak(a),positive=strong(a),negative=strong(b),resolved=True))
pair('温室苗盘每行都有两株苗但品种越过分区','E10 F07 G08','按盘格和品种联查，不仅看每行的数量与全盘总量',['AA','BB'],['AB','AB'],lambda t:[list(map(len,t)),sorted(''.join(t))],lambda t:[sorted(r) for r in t])
pair('多张邮票齿孔数量一样却有一处双距异常','H02 E03 D09','测相邻孔距而非只查总数及两端宽度',[0,4,8,12,16],[0,4,6,14,16],lambda t:[len(t),min(t),max(t)],lambda t:[b-a for a,b in zip(t,t[1:])])
pair('皮革包缝线上一小段浮在包外','F05 E02 P12','保留最差局部偏差。平均偏差相同仍可能越界',[1,1,1,1],[0,0,0,4],sum,max)
pair('双排演出座位数量和排号相同但轮椅位发生互换','L09 F01 E10','将座位类型逐个绑定行号与位置，再查组合',[(1,'A'),(2,'B')],[(1,'B'),(2,'A')],lambda t:sorted(k for _,k in t),dict)
pair('玩具列车走过一圈回到同站但中途车厢掉队','F01 N02 N11','比较完整采样序列车厢间距，此测试只断言所采帧',[(0,-1),(1,0),(2,1),(0,-1)],[(0,-1),(1,-1),(2,1),(0,-1)],lambda t:[t[0],t[-1]],lambda t:[a-b for a,b in t])
pair('方珠手串的花色总数不变而环形相邻关系错','E03 H02 E10','去掉起点影响后查跨闭合缝的全部相邻对','ABABAB','AABBAB',sorted,lambda t:sorted(x+y for x,y in zip(t,t[1:]+t[:1])))
pair('标签价目数字相同但小数点位移','L01 L06 L09','保留标点与单位，核对解析值和印字，不只匹配数字','12.50','125.0',lambda s:s.replace('.',''),float)
pair('同一地板木纹在旋转拼片上仍按世界方向铺设','H03 A04 H08','换算到每片的局部轴向，再检验木纹与长边夹角',[0,90,0,90],[0,0,90,90],sorted,lambda t:[(x-y)%180 for x,y in zip(t,[0,90,0,90])])
pair('纺织机样带首末行针数正确但交替穿越少了一次','D07 H07 E06','沿编织路线检查交替性和越线位置，不能只看两面色比','101010','110010',lambda t:[t[0],t[-1],sum(map(int,t))],lambda t:sum(a==b for a,b in zip(t,t[1:])))
pair('橱柜显示温度和指示灯同时对但状态切换晚一拍','N07 L07 N06','对齐输入事件和灯态，核对延迟，分开稳定态与过渡态',[0,1,1,1],[0,0,1,1],lambda t:[t[0],t[-1]],lambda t:t.index(1))
with (D/'transfer.csv').open('w',encoding='utf-8-sig',newline='') as out:
    wr=csv.writer(out);wr.writerow(['case','ids','how','gap']);wr.writerows(cases)
(D/'transfer.json').write_text(json.dumps(dict(utc=dt.datetime.now(dt.timezone.utc).isoformat(),framework=hashlib.sha256(f.read_bytes()).hexdigest(),pairs=records),ensure_ascii=False,indent=2),'utf-8')
print('PASS',len(cases),'pairs with same coarse observation, discriminated by existing rules')
