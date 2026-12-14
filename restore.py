"""分块下载，最终以原始 SHA-256 校验权重。"""
from concurrent.futures import ThreadPoolExecutor,as_completed
from pathlib import Path
import requests,hashlib,json,time,threading,os
CHUNK=16*1024*1024
tls=threading.local()
def sha(path):
 h=hashlib.sha256()
 with path.open('rb') as f:
  for b in iter(lambda:f.read(4*1024*1024),b''):h.update(b)
 return h.hexdigest()
def fetch(url,dest,a,b):
 if dest.exists() and dest.stat().st_size==b-a+1:return
 if not hasattr(tls,'client'):tls.client=requests.Session()
 for i in range(8):
  try:
   with tls.client.get(url,headers={'Range':f'bytes={a}-{b}'},timeout=(12,45),stream=True) as res:
    res.raise_for_status()
    assert (res.status_code==206 and res.headers.get('Content-Range','').startswith(f'bytes {a}-{b}/')) or (a==0 and res.status_code==200 and b+1<=CHUNK)
    with dest.with_suffix('.tmp').open('wb') as f:
     for block in res.iter_content(256*1024):f.write(block)
   assert dest.with_suffix('.tmp').stat().st_size==b-a+1
   dest.with_suffix('.tmp').replace(dest)
   return
  except Exception as e:
   if i>=7:raise
   print('retry',dest,str(e)[:70],flush=True);time.sleep(i+1)
def main():
 jobs=[];pieces={}
 for root,repo in [('bge','BAAI/bge-small-zh-v1.5'),('base','Qwen/Qwen3.5-4B')]:
  for item in json.loads((Path(root)/'manifest.json').read_text('utf-8-sig')):
   name,size=item['Name'],item['Size']
   assert Path(name).name==name
   target=Path(root)/name
   if target.exists() and target.stat().st_size==size and sha(target)==item['Sha256']:continue
   url='https://modelscope.cn/models/'+repo+'/resolve/master/'+name
   parts=Path(root)/'chunks';parts.mkdir(exist_ok=True)
   pieces[target]=(item,[])
   for a in range(0,size,CHUNK):
    part=parts/f'{name}-{a}.part'
    pieces[target][1].append(part)
    jobs.append((url,part,a,min(size,a+CHUNK)-1))
 def join(target):
  item,parts=pieces[target]
  if target.exists() and target.stat().st_size==item['Size'] and sha(target)==item['Sha256']:return
  temp=target.with_suffix('.new')
  with temp.open('wb') as f:
   for part in parts:f.write(part.read_bytes())
  if sha(temp)!=item['Sha256']:raise ValueError('hash mismatch '+str(target))
  temp.replace(target)
  print('verified',target,flush=True)
 with ThreadPoolExecutor(max_workers=12) as pool:
  pending=[pool.submit(fetch,*job) for job in jobs]
  for i,job in enumerate(as_completed(pending)):
   job.result()
   if i%5==0:print(time.ctime(),i+1,len(jobs),flush=True)
   if i==15 and Path('bge/model.safetensors') in pieces and all(p.exists() for p in pieces[Path('bge/model.safetensors')][1]):join(Path('bge/model.safetensors'))
 for target in pieces:join(target)
if __name__=='__main__':main()
