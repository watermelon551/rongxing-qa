from language import *
from bench import evaluate
import sys,hashlib
def save_report(rep,path):
 Path(path).write_text(json.dumps(rep,ensure_ascii=False,indent=2),'utf8')
def run(dry=False):
 random.seed(42);torch.manual_seed(42)
 t=time.perf_counter()
 r=Engine(False,synthetic=dry)
 data=readrows('sft.jsonl')
 routes=[r.encode(x) for x in data if x['task']=='route']
 answers=[r.encode(x) for x in data if x['task']=='answer']
 assert len(routes)==2*len(answers)
 rep=dict(parameters=sum(p.numel() for p in r.weights.values()),torch=torch.__version__,gpu=torch.cuda.get_device_name(),epochs=[],seed=42,nf4=r.nf4,training_sha256=hashlib.sha256(Path('sft.jsonl').read_bytes()).hexdigest())
 print('loaded',time.perf_counter()-t,rep,flush=True)
 if not dry:
  rep['base']=classify_test(r)
  print('before',rep['base']['correct'],rep['base']['matrix'],flush=True)
  save_report(rep,'evaluation.json')
 opt=torch.optim.AdamW(r.weights.values(),lr=0.00016,weight_decay=.01)
 n_epochs=2
 start=time.perf_counter()
 torch.cuda.reset_peak_memory_stats()
 for epoch in range(n_epochs):
  random.shuffle(routes);random.shuffle(answers)
  if dry:answers.sort(key=lambda x:len(x[0]),reverse=True)
  values=[]
  for j in range(len(answers)):
   lr=.00016*(.25+.75*(1+math.cos(math.pi*(epoch*len(answers)+j)/(n_epochs*len(answers))))/2)
   opt.param_groups[0]['lr']=lr
   opt.zero_grad(set_to_none=True)
   x=r.loss(routes[2*j:2*j+2])
   (x*.4).backward()
   y=r.loss([answers[j]])
   (y*.6).backward()
   norm=torch.nn.utils.clip_grad_norm_(r.weights.values(),1.0,error_if_nonfinite=True)
   opt.step()
   values.append([float(x.detach()),float(y.detach())])
   if j%10==0 or dry:
    print('epoch',epoch+1,'update',j+1,'loss',values[-1],'elapsed',round(time.perf_counter()-start,1),'peakMiB',round(torch.cuda.max_memory_allocated()/2**20),flush=True)
   if dry and j>=5:return
  rep['epochs'].append(dict(route=sum(a for a,b in values)/len(values),answer=sum(b for a,b in values)/len(values),steps=len(values),loss=values))
  rep['seconds']=round(time.perf_counter()-start,2)
  rep['peak_MiB']=round(torch.cuda.max_memory_allocated()/2**20)
  save_file({k:p.detach().cpu().contiguous() for k,p in r.weights.items()},'answer.safetensors')
  save_report(rep,'evaluation.json')
 rep['lora']=classify_test(r)
 print('after',rep['lora']['correct'],rep['lora']['matrix'],flush=True)
 save_report(rep,'evaluation.json')
 del opt
 for p in r.weights.values():p.grad=None
 r.model.eval()
 for enabled,tag in [(False,'raw4'),(True,'tuned4')]:
  r.enable(enabled)
  torch.cuda.empty_cache()
  scores=evaluate(lambda c:r.chat(message(c['q'],c['facts'],c['previous'])),tag)
  print(tag,scores)
  rep[tag]=scores
  save_report(rep,'evaluation.json')
if __name__=='__main__':
 run('--shapes' in sys.argv)
