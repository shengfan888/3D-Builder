from urllib.request import urlopen
import sys,json,hashlib,pathlib
root=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root.parent/'手办实测10/.analysis'))
import onnxruntime as ort
m=json.load(urlopen("https://huggingface.co/api/models/SWHL/RapidOCR?blobs=true",timeout=12))
assert m['sha']=='1cfba2e90fc938db55889873735088de210cc173'
o=next(x for x in m['siblings'] if x['rfilename']=='PP-OCRv3/en_PP-OCRv3_rec_infer.onnx')
url='https://huggingface.co/SWHL/RapidOCR/resolve/'+m['sha']+'/'+o['rfilename']
p=root/'models/english.onnx'
b=urlopen(url,timeout=25).read() if not p.is_file() else p.read_bytes()
assert hashlib.sha256(b).hexdigest()==o['lfs']['sha256']
p.write_bytes(b)
s=ort.InferenceSession(b,providers=['CPUExecutionProvider'])
data=s.get_modelmeta().custom_metadata_map
print(o['size'],s.get_inputs()[0].shape,s.get_outputs()[0].shape,str(data)[:235])
(root/'models/english.json').write_text(json.dumps(dict(url=url,metadata=data,sha=o['lfs']['sha256'])))
