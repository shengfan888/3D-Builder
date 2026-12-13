from pathlib import Path,PurePosixPath
import json,csv,collections,os
root=Path(__file__).resolve().parents[1];p=root.parent;idx=root/'01-现状'
with (idx/'历史文件清单.csv').open(encoding='utf-8-sig') as f: rows=list(csv.reader(f))[1:]
data={x[0]:x[-1] for x in rows if x[1]=='file'}
def write(n,head,arr):
 with (idx/n).open('w',encoding='utf-8-sig',newline='') as f:w=csv.writer(f);w.writerow(head);w.writerows(arr)
checks=[]
for k in data:
 n=PurePosixPath(k)
 if len(n.parts)>4 or not (k.endswith('.sha256') or n.name=='SHA256SUMS.txt'):continue
 fp=p.parent/k; base=fp.parent
 if base.name=='reports':base=base.parent
 for line in fp.read_text('utf-8-sig').splitlines():
  if not line.strip():continue
  h,entry=line.split(None,1);q=(base/entry.strip()).relative_to(p.parent).as_posix();check=data.get(q,'')
  r='一致' if h.lower()==check else '路径未找到' if not check else '内容不同'
  checks.append([k,q,r,h.lower(),check])
write('旧清单校对.csv',['旧清单','原相对路径','校对','历史摘要','归档摘要'],checks)
print('baseline',collections.Counter(x[2] for x in checks))
print([x[:3] for x in checks if x[2]!='一致'][:12])
sets=collections.Counter();stats=collections.defaultdict(lambda:[0,0,0]);useful=[]
for path,kind,size,tm,h in rows:
 n=PurePosixPath(path); parts=n.parts
 group='附件' if parts[:2]==('3D-Builder','采样规划14') else parts[0]
 stats[group][0]+=int(kind=='file');stats[group][1]+=int(size);stats[group][2]+=int(kind=='dir')
 if kind=='dir':continue
 if parts[0]=='3D-Builder-Runs' and parts[1] not in ['accepted','origin.json']:continue
 if any(v in {'.deps','.venv','.runtime','.analysis','.npm','.sam','__pycache__','node_modules','venv','runtime','.cache','cache','vendor','venv310','env','site-packages'} for v in parts):continue
 ext=n.suffix.lower()
 if group=='附件':tag='初始材料'
 elif ext=='.md':tag='说明与决策'
 elif ext in ('.js','.mjs','.py','.ps1','.ts','.cs','.css','.cmd','.sh','.swift','.rs','.cpp','.bat','.c','.jsx','.vue'):tag='代码与样式'
 elif ext in ('.blend','.blend1','.glb','.gltf','.step','.stp','.obj','.usd','.usda','.usdc','.ply','.fbx','.stl','.dxf'):tag='模型与工程'
 elif ext in ('.sha256','.zip') or n.name=='SHA256SUMS.txt':tag='历史包与摘要'
 elif ext in ('.html','.htm'):tag='查看器与报告'
 elif ext in ('.tsv','.csv','.toml','.yaml','.json') and len(parts)<6:tag='结构数据与配置'
 elif ext in ('.png','.jpeg','.jpg') and ('交付' in parts or '结果' in parts or 'accepted' in parts) and len(parts)<6:tag='对照与成图'
 else:continue
 sets[tag]+=1;useful.append([tag,path,size,h])
write('重点文件索引.csv',['分类','相对全量包根路径','字节','SHA256'],sorted(useful))
print('index',len(useful),sets,'stats',dict(stats))
summs=collections.Counter((x[0],x[2]) for x in checks)
print('manifests',[(PurePosixPath(k[0]).name,k[1],v) for k,v in summs.items()])
report=['# 快照盘点与历史摘要对照','','只读取原文件，历史项目和运行区分别按原相对路径收录。归档前检查未发现两棵目录下的链接或目录联接。隐藏目录、冻结清单、曾经失败的试验、依赖缓存、已有压缩包及空子目录均计入。','','|来源|文件|字节|子目录|','|---|---:|---:|---:|']+[f'|{k}|{a:,}|{b:,}|{c:,}|'for k,(a,b,c) in stats.items()]
report+=['',f'历史资料共 {len(data):,} 个文件，{sum(x[1] for x in stats.values()):,} 字节。另生的第 14 轮设计、样机、台账、工具不在该数字内。重点索引挑出 {len(useful):,} 条。完整目录账在全量包 01-现状/历史文件清单.csv。目录统计.json 每组按文件数、文件字节和子目录数记录。','','## 逐份对照既有摘要','','|历史清单|结果|条目|','|---|---|---:|']+[f'|{a}|{b}|{c}|' for (a,b),c in summs.items()]
report+=['','[逐条对照](旧清单校对.csv)按旧清单当时的相对路径与本次读到的内容摘要比对。阶段性冻结表可能早于最后改稿，差异保留在表中，不能据此回写旧文件。这里检查已有清单所指的文件，不把项目内每个历史压缩包解开重做其内部验收。新全量 ZIP 的逐文件解压和摘要比对另在交付目录产生结果。']
(idx/'盘点结果.md').write_text('\n'.join(report)+'\n','utf8')
