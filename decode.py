"""对单词元解码捕获 CUDA Graph，预填充仍由 Transformers 执行。"""
import torch
from types import SimpleNamespace
class Decoder:
 def __init__(self,model,example,capacity=1792):
  self.model=model
  self.capacity=capacity
  self.graph=torch.cuda.CUDAGraph()
  self.pos=torch.zeros((1,),device='cuda',dtype=torch.long)
  self.token=torch.zeros((1,1),device='cuda',dtype=torch.long)
  self.steps=torch.arange(capacity,device='cuda')
  self.layers=[]
  for i,typ in enumerate(model.config.layer_types):
   old=example.layers[i]
   if typ=='linear_attention':
    self.layers.append(SimpleNamespace(conv_states=torch.zeros_like(old.conv_states),recurrent_states=torch.zeros_like(old.recurrent_states)))
   else:
    shape=(*old.keys.shape[:2],capacity,old.keys.shape[-1])
    self.layers.append(SimpleNamespace(keys=old.keys.new_zeros(shape),values=old.values.new_zeros(shape)))
  stream=torch.cuda.Stream()
  stream.wait_stream(torch.cuda.current_stream())
  with torch.cuda.stream(stream):
   for _ in range(3):self._step()
  torch.cuda.current_stream().wait_stream(stream)
  with torch.device("cuda"),torch.cuda.graph(self.graph,stream=stream):
   self.output=self._step()
 def has_previous_state(self,idx):
  return True
 def update_recurrent_state(self,state,idx):
  self.layers[idx].recurrent_states.copy_(state)
 def update(self,k,v,idx):
  entry=self.layers[idx]
  entry.keys.index_copy_(2,self.pos,k)
  entry.values.index_copy_(2,self.pos,v)
  return entry.keys,entry.values
 def _step(self):
  body=self.model.model
  h=body.embed_tokens(self.token)
  pos=self.pos.view(1,1)
  pe=body.rotary_emb(h,pos.unsqueeze(0).expand(3,1,1))
  mask=(self.steps<=self.pos).view(1,1,1,-1)
  for block in body.layers:
   h=block(h,position_embeddings=pe,attention_mask=None if block.layer_type=='linear_attention' else mask,
           position_ids=pos,past_key_values=self,use_cache=True)
  logits=self.model.lm_head(body.norm(h))
  self.pos.add_(1)
  return logits[0,0].float()
 def reset(self,cache,n):
  self.pos.fill_(n)
  for i,typ in enumerate(self.model.config.layer_types):
   src,dst=cache.layers[i],self.layers[i]
   if typ=='linear_attention':
    dst.conv_states.copy_(src.conv_states)
    dst.recurrent_states.copy_(src.recurrent_states)
   else:
    dst.keys[:,:,:n].copy_(src.keys)
    dst.values[:,:,:n].copy_(src.values)
 def step(self,token):
  self.token.copy_(token)
  self.graph.replay()
  return self.output.clone()

if __name__=='__main__':
 from language import Engine,message
 import time
 e=Engine(False,True)
 with torch.inference_mode():
  inp=torch.tensor([e.prompt(message('成都今天限号吗','四川成都当前是周二。'))],device='cuda')
  z=e.model(input_ids=inp,use_cache=True,logits_to_keep=1)
  cache=z.past_key_values
  g=Decoder(e.model,cache)
  g.reset(cache,inp.shape[1])
  x=z.logits[0,-1].argmax().reshape(1,1)
  for i in range(3):
   standard=e.model(input_ids=x,use_cache=True,past_key_values=cache,logits_to_keep=1).logits[0,-1].float()
   opt=g.step(x)
   print('cos',float(torch.cosine_similarity(standard,opt,0)),int(standard.argmax()),int(opt.argmax()))
   x=standard.argmax().reshape(1,1)
  torch.cuda.synchronize()
  t=time.time()
  for _ in range(50):x=g.step(x).argmax().reshape(1,1)
  torch.cuda.synchronize()
  print('graph',50/(time.time()-t),'tokens/s',torch.cuda.max_memory_allocated()/2**20)
