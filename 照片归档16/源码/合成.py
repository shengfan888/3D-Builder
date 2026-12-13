"""Extend the tested lesson without rebuilding its models or changing release 15."""
from pathlib import Path
import hashlib,re,json
D=Path(__file__).resolve().parent
H=D.parent
base=H.parent/'通用取景15'/'打开取景练习.html'
if not base.exists():base=D/'基准页.html'
def read(name):return (D/name).read_text(encoding='utf8')
s=base.read_text(encoding='utf8')
nav='''<nav aria-label="照片工具"><button id="compare" aria-label="照片对照"><span data-i="photos"></span><span>对照</span></button><button id="list" aria-label="现场清单"><span data-i="list"></span><span>清单</span></button><button id="batchOpen" aria-label="照片归档" aria-haspopup="dialog"><svg class="ico" aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M2.5 7.5h19M3 7.5V5a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2zM12 17v-6m-3 3 3-3 3 3"/></svg><span>归档</span></button></nav>'''
assert s.count('<nav>')==s.count('</style>')==s.count('</script>')==1
s=s[:s.index('<nav>')]+nav+s[s.index('</nav>')+6:]
s=s.replace('<title>取景练习 · 离线拍摄指南</title>','<title>取景练习与照片归档</title>')
s=s.replace('</style>','\n'+read('归档.css')+'\n</style>').replace('</script>','\n'+read('命名和打包.js')+'\n'+read('同步目录.js')+'\n'+read('归档.js')+'\n</script>')
assert "connect-src 'none'" in s and 'id="batchOpen"' in s and s.count('data:image/jpeg')>=34
(H/'取景与照片归档.html').write_bytes(s.encode('utf8'))
print('standalone bytes',len(s.encode('utf8')),'additional bytes',len(s.encode('utf8'))-base.stat().st_size)

