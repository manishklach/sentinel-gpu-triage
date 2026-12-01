import hashlib,json,sys,tarfile
from pathlib import Path
bundle=Path(sys.argv[1])
digest=hashlib.sha256(bundle.read_bytes()).hexdigest()
assert digest==sys.argv[2]
with tarfile.open(bundle) as archive:
 files={}
 for e in archive:
  if e.isdir():continue
  assert e.isfile() and len(Path(e.name).parts)==2
  name=Path(e.name).name
  assert name not in files
  files[name]=archive.extractfile(e).read()
 inventory={name:h for h,name in (line.split('  ',1) for line in files['SHA256SUMS'].decode().splitlines())}
 assert set(inventory)==set(files)-{'SHA256SUMS'}
 for name,h in inventory.items(): assert hashlib.sha256(files[name]).hexdigest()==h
 summary=json.loads(files['summary.json'])
 assert len(files['components.jsonl'].splitlines())==summary['host']['samples']>0
 for mode in ('idle','forward','reverse','duplex'):
  phase=summary['phases'][mode]
  for stage in ('before','after'):
   snaps=list(map(json.loads,files[f'{mode}-{stage}.jsonl'].splitlines()))
   assert {r['gpu'] for r in snaps if r['type']=='metrics'}=={0,1}
   assert {r['src'] for r in snaps if r['type']=='topology' and r.get('xgmi')}=={0,1}
  if mode=='idle':continue
  runs=list(map(json.loads,files[f'{mode}-copies.jsonl'].splitlines()))
  assert {r['src'] for r in runs}=={'forward':{0},'reverse':{1},'duplex':{0,1}}[mode]
  assert len(runs)==len(phase['transfers'])
  for r,t in zip(runs,phase['transfers']):
   assert r['dst']==1-r['src'] and r['verified_bytes']==r['bytes_per_copy']==64<<20
   assert r['copies']>0 and r['seconds']>=12 and r['copies']*r['bytes_per_copy']==t['bytes']
  if mode=='duplex':assert min(r['end_s'] for r in runs)-max(r['start_s'] for r in runs)>11.9
print('Verified',len(inventory),'files',digest)
