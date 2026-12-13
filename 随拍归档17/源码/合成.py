"""Build on the self-contained release without modifying versions 15 and 16."""
from pathlib import Path
import sys
D = Path(__file__).resolve().parent
H = D.parent
def read(file): return (D / file).read_text(encoding='utf-8')
base = H.parent/'照片归档16'/'取景与照片归档.html'
if not base.is_file(): base=D/'基准页.html'
s=base.read_text(encoding='utf-8')
def splice(marker, replacement):
    global s
    assert s.count(marker)==1, marker
    s=s.replace(marker, replacement)
splice('取景练习与照片归档','取景 · 随拍归档')
splice('media-src \'none\'', "media-src 'self' blob:")
splice('</svg>取景练习</div>', '</svg>取景助手</div>')
splice('<body>', '<body data-mode="prepare">')
splice('</style>', '\n'+read('随拍.css')+'\n</style>')
for part in ['header','choose','frame','lesson','body']:
    header, body=read('界面.html').split('<!-- '+part+' -->',1)
    fragment=body.split('<!-- END -->',1)[0].strip()
    marker={'header':'<header>','choose':'<div class="choose">','frame':'<img id="preview" draggable="false" alt="">','lesson':'<div class="controls">','body':'<script>'}[part]
    splice(marker,marker+fragment if part in ['header','choose','frame'] else fragment+'\n'+marker)
splice('return {plan,copies,zip}', 'return {plan,copies,zip,suffix}')
splice("if(location.hash==='#archive')archiveSheet()", '')
splice('</script>', '\n'+'\n'.join(read(f) for f in ['本机归档.js','随拍.js','交付.js'])+'\n</script>')
assert "connect-src 'none'" in s and s.count('data:image/jpeg')>=34
(H/'取景与随拍归档.html').write_bytes(s.encode('utf-8'))
print('html',len(s.encode('utf-8')),'extra',len(s.encode('utf-8'))-base.stat().st_size)

