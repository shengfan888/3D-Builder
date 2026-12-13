from pathlib import Path
import json,hashlib,zipfile
r=Path(__file__).resolve().parents[2]/'手办实测10';out=r/'交付'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
read=lambda p:json.loads(p.read_text('utf8'))
p=read(out/'data/results.json');q=read(out/'data/extra.json');v=read(out/'data/viewer-test.json')
assert v['views']==126 and v['min_iou']==1 and not v['errors']
f=sorted(r.glob('*.zip'))
assert len(f)==2
checks={k.name:sha(k) for k in f}
assert set(checks.values())=={'e4bed5442a1b2b77c17103c647e14307ee448d90115164436cc7aa113175178e','7a190689f6ddc8ba39cd43875976e9449a9ab556737cc02945c15ea3e754ab62'}
for z in f:
 with zipfile.ZipFile(z) as s:
  assert s.testzip() is None
  for row in s.read('SHA256SUMS.txt').decode().splitlines():
   h,n=row.split('  ',1);assert hashlib.sha256(s.read(n)).hexdigest()==h
assert len(list((out/'models').glob('*.glb')))==15
for x in [p,q]:
 for i in x['items']:
  for name,h in i['files'].items():assert sha(out/name)==h
def table(info):
 a=['|输入|轮廓 IoU|表面误差|5 mm 命中率|RGB 误差|','|---|---:|---:|---:|---:|']
 for key,s in info['overall'].items():
  a.append('|'+{'A':'A 彩照自标定','K':'K 另给内参','B':'B 给内参与位姿','C':'C 加深度','D':'D 放宽深度容差'}[key]+f"|{s['iou']:.2f}%|{s['mae']:.2f} mm|{s['within5']:.2f}%|{s['rgb']:.2f}|")
 return '\n'.join(a)
s=f"""# 第 10 轮基线记录 · 2026-12-12

[完整报告](交付/实测报告.md)　[联动预览](交付/打开实拍对照.html)　[逐帧结果](交付/data/per_view.csv)　[补测数据](交付/data/extra.csv)　[复核说明](复核说明.md)

[LINEMOD](https://huggingface.co/datasets/bop-benchmark/lm) 的粉猫、黄鸭与棕猴。原始 640 × 480，主测目标框宽 50 至 107、高 60 至 109 像素。每件 32 张建模，另留 6 张主测与 6 张补测。每件同一组 RGB 和轮廓，A、K 依靠画面中的规则标记与手工识别的方格模板。未使用官方网格。

## 主测 18 个视角

{table(p)}

## 独立补测 18 个视角

{table(q)}

## 下轮要核对的判断

1. 在内参可用且方格清楚时，外部位姿相对自估的额外收益小。全图配准可能静默失败，需核对目标坐标和留验视角。
2. 深度在棕猴胸腹等凹陷处更有价值。主测 12/18 视角的表面误差降低，18/18 的轮廓变差。把容差从 1.45 放宽到 3.45 mm 在补测的 18/18 个视角中减轻轮廓损失。
3. 两个眼部局部依然偏糊。下一轮优先扩大真实尺寸与主体像素占比，分别复核几何、颜色与细节。换物体、换传感器的绝对分数不可直接解释成提高分辨率的效果。

## 归档核验

15 个 GLB、15 个 Blender 源文件。模型与原片哈希已复核，126 次投影轮廓一致。两份压缩包均已重新验算 CRC 和内部文件摘要。完整 SHA-256 如下。

"""
s+='\n'.join('- ['+n+']('+n+')  '+h for n,h in checks.items())+'\n'
(r/'第10轮基线记录.md').write_text(s,encoding='utf8')
(r/'第10轮基线.sha256').write_text('\n'.join(sha(p)+'  '+p.relative_to(r).as_posix() for p in [*f,*sorted((out/'data').glob('*')),out/'实测报告.md',out/'打开实拍对照.html',r/'第10轮基线记录.md'])+'\n','utf8')
print('archived',checks)
