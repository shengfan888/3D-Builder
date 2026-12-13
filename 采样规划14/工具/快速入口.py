from pathlib import Path
import json,base64,shutil,subprocess
root=Path(__file__).resolve().parents[1];src=root/'工具';out=root/'02-产品';w=root/'工作';photos=root/'06-原始资料'
images={n:'data:image/jpeg;base64,'+base64.b64encode(next(photos.glob(nm+'*.jpg')).read_bytes()).decode() for n,nm in [(7,'ref-07'),(5,'ref-05'),(6,'ref-06'),(4,'ref-04')]}
page=(src/'直接拍.html').read_text('utf8').replace('/*PHOTOS*/',json.dumps(images))
(w/'easy.html').write_text(page,'utf8')
for f in ['easy.tokens.css','easy.js','对象示意.js']:shutil.copyfile(src/f,w/f)
tool=Path.home()/'.agents/skills/frontend-taste/scripts/inline.mjs'
if tool.is_file():subprocess.run(['node',str(tool),str(w/'easy.html'),'--strict-offline','-o',str(out/'移动取景样机.html')],check=True)
else:
 page=page.replace('<link rel="stylesheet" href="easy.tokens.css">','<style>'+(src/'easy.tokens.css').read_text('utf8')+'</style>')
 for k in ['对象示意.js','easy.js']:page=page.replace('<script src="'+k+'"></script>','<script>'+(src/k).read_text('utf8')+'</script>')
 (out/'移动取景样机.html').write_text(page,'utf8')
