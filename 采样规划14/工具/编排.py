from pathlib import Path
import json,base64,subprocess
root=Path(__file__).resolve().parents[1];src=root/'工具';out=root/'02-产品';w=root/'工作';w.mkdir(exist_ok=True)
assets=root/'06-原始资料'
imgs={n:'data:image/jpeg;base64,'+base64.b64encode(next(assets.glob(nm+'*.jpg')).read_bytes()).decode() for n,nm in [(7,'ref-07'),(5,'ref-05'),(6,'ref-06')]}
s=(src/'界面模板.html').read_text('utf8').replace('/*CONFIG*/',(out/'场景策略.json').read_text('utf8')).replace('/*PHOTOS*/',json.dumps(imgs))
(w/'sample.html').write_text(s,'utf8')
css=(root.parent/'拍摄与转译09/随身手册.html').read_text('utf8').split('<style>')[1].split('*{box-sizing')[0]
(w/'field.tokens.css').write_text(css+'\nmain{--fs-body:16px;--fs-cue:17px}.phone{--camera:#121719;--plate:#364043;--mark:#ffdb76;--whisper:#ccd1d3;--tint:#ffffff20;--tap:#ffffff33}\n','utf8')
(w/'preview.js').write_bytes((src/'preview.js').read_bytes())
tool=Path.home()/'.agents/skills/frontend-taste/scripts/inline.mjs'
if tool.is_file():
 subprocess.run(['node',str(tool),str(w/'sample.html'),'--strict-offline','-o',str(out/'取景交互样机.html')],check=True)
else:
 (out/'取景交互样机.html').write_text(s.replace('<link rel="stylesheet" href="field.tokens.css">','<style>'+(w/'field.tokens.css').read_text('utf8')+'</style>').replace('<script src="preview.js"></script>','<script>'+(w/'preview.js').read_text('utf8')+'</script>'),'utf8')
