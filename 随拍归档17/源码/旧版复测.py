"""Reuse release 15/16 browser checks against the integrated app. Test files stay under 检查/."""
from pathlib import Path
import subprocess,sys,json
here=Path(__file__).resolve().parent
root=here.parent
work=root/'检查'
work.mkdir(exist_ok=True)
old=root.parent/'通用取景15'
prev=root.parent/'照片归档16'
def read(p):return p.read_text(encoding='utf-8')
a=read(old/'源码/验证.mjs')
a=a.replace("new URL('../',import.meta.url)","new URL('../../通用取景15/',import.meta.url)")
a=a.replace("await load('打开取景练习.html')","await page.goto(pathToFileURL(path.resolve(fileURLToPath(new URL('../',import.meta.url)),'取景与随拍归档.html')).href+'#practice')")
a=a.replace('filter(n=>!n.hidden)','filter(n=>n.clientWidth&&n.clientHeight)')
a=a.replace("if(!process.argv[2])fs.writeFileSync(path.join(home,'验证/浏览器记录.json')","fs.writeFileSync(path.join(fileURLToPath(new URL('./',import.meta.url)),'取景复验.json')")
b=read(prev/'源码/实测.mjs')
b=b.replace('取景与照片归档.html','取景与随拍归档.html').replace('p.goto(link)','p.goto(link+"#practice")')
b=b.replace("await p.goto('https://archive.test/fixture')","await p.goto('https://archive.test/fixture#practice')")
b=b.replace("r.url()!=='https://archive.test/fixture'","!r.url().startsWith('https://archive.test/fixture')")
b=b.replace("await tap('#compare');","await tap('#learn');await tap('#compare');")
b=b.replace("const screenshots=!process.argv[2]","const screenshots=false").replace("if(screenshots)fs.writeFileSync(path.join(tmp,'页面实测.json')","fs.writeFileSync(path.join(tmp,'选片复验.json')")
for name,script,args in [('练习',a,[str(old)]),('归档',b,[])]:
    path=work/(name+'复验.mjs')
    path.write_text(script,encoding='utf8')
    subprocess.run(['node',str(path),*args],check=True)

