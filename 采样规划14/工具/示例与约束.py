"""Contract examples and negative tests, scoped to metadata. Not a production importer."""
from pathlib import Path,PurePosixPath
import copy, json, hashlib, re
root=Path(__file__).resolve().parents[1];files=root/'06-原始资料';docs=root/'03-研发'
guides=json.loads((root/'02-产品/场景策略.json').read_text('utf8'))
roles={(scene['id'],q['id']):q['role'] for scene in guides['scenes'] for q in scene['slots']}
def need(v,label):
 if not v:raise ValueError(label)
def validate(m,verify=None):
 need(m.get('schema')=='capture.1' and m.get('kind')=='private-backup','format')
 need(m['guide']==guides['version'],'guideVersion')
 need(m['projectID'] and m['revision'] and m['batches'],'identity')
 batches={b['batchID']:b for b in m['batches']};need(len(batches)==len(m['batches']),'batchID')
 attempts={};paths=set();seen={};selected=set();fileset={'fit':[],'holdout':[],'reference':[],'light':[]}
 for a in m['attempts']:
  k=a['attemptID'];need(k and k not in attempts,'attemptID');attempts[k]=a
  need(a['batchID'] in batches and a['objectID']==batches[a['batchID']]['objectID'],'binding')
  r=a['role'];need(r in fileset,'role')
  slot=a['slotID'];plan=a['plan']
  if slot is not None:need(roles.get((plan['route'],slot))==r,'slotRole')
  else:need(r=='reference','unassigned')
  need(a['poseMeasured'] is None and a['intrinsicsMeasured'] is None,'unverifiedCalibration')
  e=a['resource'];path=e['path'];h=e['sha256']
  need(re.fullmatch('originals/[a-z0-9_-]+[.](jpg|jpeg|heic|dng|png)',path) and '..' not in path and not PurePosixPath(path).is_absolute(),'unsafeName')
  need(path.casefold() not in paths,'pathCollision');paths.add(path.casefold())
  need(re.fullmatch('[0-9a-f]{64}',h) and type(e['bytes']) is int and e['bytes']>0,'hash')
  if verify is not None:
   orig=verify.get(h);need(orig and orig[0]==e['bytes'] and orig[1]==e['sourceName'],'fileMismatch')
  prior=seen.setdefault(h,r);need((prior=='holdout')==(r=='holdout'),'splitLeak')
  if a['status']=='selected':
   need(slot is not None,'selectionNeedsSlot')
   obj=batches[a['batchID']]
   key=(a['objectID'],obj['poseGroup'],plan['route'],a['segmentID'],slot)
   need(key not in selected,'twoChosen');selected.add(key)
   need(h not in [x for z in fileset.values() for x in z],'doubleCredit')
   fileset[r].append(h)
  else:need(a['status']=='pending','unknownStatus')
 return fileset
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def run():
 known={sha(p):(p.stat().st_size,p.name) for p in files.glob('*.jpg')}
 old=json.loads((root.parent/'拍摄与转译09/实验/capture09-9ff1b888cf/profile.json').read_text('utf8'))['photos']
 m=dict(schema='capture.1',kind='private-backup',projectID='demo-figures',revision='r001',parent=None,guide=guides['version'],purpose='手办旧片登记示例',access='private',batches=[],attempts=[],gaps=['正背和高位','独立留验未采集','实尺未核'])
 for id in range(4,8):
  t=old[str(id)];h=t['sha256'];size,original=known[h]
  b='import-'+str(id)
  m['batches'].append(dict(batchID=b,sessionID='legacy-import',objectID='group',poseGroup='unknown-'+str(id),source='file',condition='unknown'))
  m['attempts'].append(dict(attemptID='old-'+str(id),batchID=b,objectID='group',segmentID='legacy',slotID=None,role='reference',status='pending',plan=None,poseMeasured=None,intrinsicsMeasured=None,takenAt=None,resource=dict(sourceName=original,path='originals/old-'+str(id)+'.jpg',bytes=size,sha256=h,pixels=t['size'],orientation=None)))
 assert not any(validate(m,known).values())
 (docs/'导入清单示例.json').write_text(json.dumps(m,indent=2,ensure_ascii=False),'utf8')
 # Exercise partitions with temporary synthetic classifications, never applied to real assets.
 z=copy.deepcopy(m)
 for a,slot,r in zip(z['attempts'],['A01','B01','C01','A02'],['fit','reference','holdout','fit']):
  a.update(status='selected',slotID=slot,role=r,plan={'route':'group'},batchID='import-4')
 good=validate(z,known);assert list(map(len,good.values()))==[2,1,1,0]
 cases={}
 for label,fn in [
  ('format',lambda z,a:a.clear() or z.update(kind='simulation-only')),
  ('guideVersion',lambda z,a:z.update(guide='unavailable')),
  ('attemptID',lambda z,a:a.update(attemptID='old-5')),
  ('binding',lambda z,a:a.update(batchID='wrong')),
  ('slotRole',lambda z,a:a.update(slotID='C02')),
  ('twoChosen',lambda z,a:a.update(slotID='A02')),
  ('unverifiedCalibration',lambda z,a:a.update(poseMeasured={'az':90})),
  ('unsafeName',lambda z,a:a['resource'].update(path='../test.jpg')),
  ('pathCollision',lambda z,a:a['resource'].update(path='originals/old-5.jpg')),
  ('fileMismatch',lambda z,a:a['resource'].update(bytes=1)),
  ('splitLeak',lambda z,a:a['resource'].update({k:v for k,v in z['attempts'][2]['resource'].items() if k!='path'})),
  ('doubleCredit',lambda z,a:a['resource'].update({k:v for k,v in z['attempts'][3]['resource'].items() if k!='path'}))]:
  y=copy.deepcopy(z);fn(y,y['attempts'][0])
  try:validate(y,known)
  except ValueError as e:assert str(e)==label,(e,label);cases[label]='rejected'
  else:raise AssertionError(label)
 (root/'05-核验/清单规则测试.json').write_text(json.dumps(dict(inputPhotos=len(known),priorSHA='matched',exampleSelected=0,roleTest='synthetic',syntheticSelected={k:len(v) for k,v in good.items()},negative=cases),indent=2),'utf8')
 print('pass negative',len(cases),'verified imported',len(known))
if __name__=='__main__':run()
