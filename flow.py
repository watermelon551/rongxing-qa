from graph import ASTGFormer
import torch,numpy as np,json
from pathlib import Path
from safetensors.torch import load_file,save_file
class Flow:
 def __init__(self,device='cpu'):
  self.device=device
  self.model=ASTGFormer()
  weights=load_file('traffic.safetensors')
  self.mean=weights.pop('mean').numpy()
  self.std=weights.pop('std').numpy()
  self.model.load_state_dict(weights)
  self.model.to(device).eval()
  self.data=np.load('data.npz')['data'].astype('float32')
  self.idx=np.load('index.npz')['test']
 @torch.inference_mode()
 def predict(self,starts):
  t=np.array(starts)[:,None]+np.arange(12)
  batch=[(self.data[t]-self.mean)/self.std,t%288,t//288%7]
  out=self.model(*(torch.from_numpy(x).to(self.device) for x in batch))
  return np.maximum(0,out.cpu().numpy()[...,0]*self.std[0]+self.mean[0])
 def ask(self,sensor,window,horizon):
  if not 1<=sensor<=170 or not 1<=window<=len(self.idx) or horizon not in (15,30,60):raise ValueError('请选择测点 1–170、窗口 1–3566 和 15 / 30 / 60 分钟。')
  s,m,e=self.idx[window-1]
  n=sensor-1
  values=self.predict([s])[0,:horizon//5,n].round(1).astype(float)
  actual=self.data[m:m+len(values),n,0]
  base=float(self.data[m-3:m,n,0].mean())
  delta=values.mean()-base
  trend='增加' if delta>0 else '减少'
  advice='预计流量抬升，可考虑错峰或改走替代路线。' if delta>max(5,base*.1) else '未见明显增量，仍需结合实际车速判断是否拥堵。'
  clock=lambda t:f'{t%288//12:02d}:{t%12*5:02d}'
  info=f'测点 {sensor} · 第 {window} 窗 · {clock(m-1)} 后 {horizon} 分钟'
  answer=f'预测每 5 分钟平均 {values.mean():.1f} 辆，比此前三个时段{trend} {abs(delta):.1f} 辆。峰值在 {clock(m+values.argmax())}，约 {values.max():.0f} 辆。{advice}'
  return dict(info=info,answer=answer,labels=[clock(t) for t in range(m,m+len(values))],pred=[round(x,1) for x in values],actual=actual.tolist(),mae=round(float(abs(values-actual).mean()),2))
if __name__=='__main__':
 # 只在首次转换本项目自己训练的旧检查点时执行，服务端只读取安全张量。
 if not Path('traffic.safetensors').exists():
  p=torch.load('astg_former_pems08.pt',weights_only=False,map_location='cpu')
  save_file(dict(**p['model_state'],mean=torch.tensor(p['mean']),std=torch.tensor(p['std'])),'traffic.safetensors')
 f=Flow('cuda' if torch.cuda.is_available() else 'cpu')
 ix=f.idx[11:]
 y=f.data[ix[:,1,None]+np.arange(12),:,0]
 naive=f.data[ix[:,1]-1,None,:,0]
 pred=np.concatenate([f.predict(ix[i:i+16,0]) for i in range(0,len(ix),16)])
 def err(x):
  d=x-y
  return dict(mae=float(abs(d).mean()),rmse=float(np.sqrt(np.mean(d*d))),per_step=abs(d).mean((0,2)).tolist())
 res=dict(n=len(ix),persistence=err(naive),astg=err(pred))
 print(res)
 Path('flow_eval.json').write_text(json.dumps(res,indent=2))
 print(f.ask(42,240,60))
