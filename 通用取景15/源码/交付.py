from pathlib import Path
import json,hashlib,csv,io,zipfile,os,uuid,re
H=Path(__file__).resolve().parents[1]
dest=H/'交付';dest.mkdir(exist_ok=True)
def sha(b):return hashlib.sha256(b).hexdigest()
def docstatus(n):
    if n.startswith('验证/初版记录/') or n.startswith('验证/明细/seat/') or n.startswith('原创模型/源文件/seat') or (n.startswith(('画面/近物/','画面/过渡/')) and n.endswith('.jpg') and n.split('/')[-1].startswith(('join','seat','midSeat','midJoin'))):return '历史木椅，勿作本版'
    if n.startswith('原创模型/'):return '原创示例与母版'
    if n.startswith('画面/'):return '演示与机位'
    if n.startswith('验证/明细/'):return '留出视角与模型实测'
    if n.startswith('源码/'):return '本轮源码'
    if n.startswith('检查图/'):return '浏览器截图'
    if n.startswith('验证/'):return '验证资料'
    return '入口与说明'
def source(full):
    s={}
    for p in sorted(H.rglob('*')):
        if not p.is_file():continue
        name=p.relative_to(H).as_posix()
        if name.startswith(('工作/','交付/')) or '__pycache__' in p.parts:continue
        if not full and (name.startswith(('源码/','画面/','原创模型/','验证/初版记录/','验证/明细/')) or name=='说明/资料与重放.md') and name!='验证/明细/留出视角.csv':continue
        s[name]=p
    if full:
        for n in ['390','步2','木椅','沿拍','转角','近处','木细','补拍对照','清单','选择','现场对照','对照大','对照小','大图']:
            s['检查图/'+n+'.png']=H/'工作'/(n+'.png')
    for key in ['打开取景练习','看重建对照','src']:
        p=H/'工作'/('check-'+key+'.json');data=json.loads(p.read_text(encoding='utf-8-sig'))
        assert data['errors']==data['warnings']==0
        s['验证/页面校对/'+key+'.json']=p
    for n,p in s.items():
        if p.suffix=='.md':
            for link in re.findall(r'\]\(([^)]+)\)',p.read_text(encoding='utf8')):
                assert (p.parent/link).resolve().relative_to(H).as_posix() in s,(p.name,link)
    return s
def build(full):
    name='取景15-建模验证与源码' if full else '取景15-离线体验'
    parts=source(full);o=dest/(name+'.zip')
    summary=io.StringIO();w=csv.writer(summary)
    w.writerow(['文件','字节','用途','SHA-256'])
    base='通用取景15/' if full else ''
    expected={}
    with zipfile.ZipFile(o.with_suffix('.zip.tmp'),'w',compression=zipfile.ZIP_DEFLATED,compresslevel=3) as z:
        for n,p in parts.items():
            b=p.read_bytes();h=sha(b);expected[n]=h
            w.writerow([n,len(b),docstatus(n),h])
            z.writestr(base+n,b)
        idx=summary.getvalue().encode('utf-8-sig')
        z.writestr(base+'包内文件清单.csv',idx)
    with zipfile.ZipFile(o.with_suffix('.zip.tmp')) as z:
        assert len(parts)+1==len(z.namelist())==len(set(z.namelist()))
        assert z.read(base+'包内文件清单.csv')==idx
        for n,h in expected.items():
            assert h==sha(z.read(base+n)),n
    os.replace(o.with_suffix('.zip.tmp'),o)
    o.with_suffix('.sha256').write_text(sha(o.read_bytes())+'  '+o.name+'\n',encoding='utf8')
    print(name,len(parts)+1,o.stat().st_size,flush=True)
    if not full:
        with zipfile.ZipFile(o) as z:
            test=H/'工作'/('解压核对-'+uuid.uuid4().hex[:6]);z.extractall(test)
            print('restored',test.name)
    return expected
a=build(False);b=build(True)
assert all(b[k]==v for k,v in a.items())
print('all light package files present in full package')

