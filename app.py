"""蓉行问答 4B。本地单 GPU 串行推理，HTTP 请求可并行接入。"""
import json,logging,re,threading,time,os,webbrowser,secrets,queue
from logging.handlers import RotatingFileHandler
from pathlib import Path
from datetime import datetime
from flask import Flask,request,jsonify,send_file,Response
from language import Engine,message
from kb import Retriever
from metro import names
from trip import context
from flow import Flow
app=Flask(__name__,static_folder='web',static_url_path='/assets')
app.config['MAX_CONTENT_LENGTH']=16384
log=logging.getLogger('trip')
log.setLevel(logging.INFO)
log.addHandler(RotatingFileHandler('events.jsonl',maxBytes=2000000,backupCount=2,encoding='utf8'))
lock=threading.Lock()
sessions={}
model=retriever=flow=None
def load():
 global model,retriever,flow
 retriever=Retriever()
 flow=Flow()
 model=Engine()
 model.chat(message('你好','成都出行助手'),limit=3)
 print('Qwen3.5-4B LoRA / BGE / ASTG ready',flush=True)

def check_answer(ans,facts,r,q):
 if not ans or re.search(r'<\|im_|<think>|</think>|(.)\1{11}',ans):return '无法解析生成结果'
 compact=lambda s:re.sub(r'\s+','',s)
 a=compact(ans);f=compact(facts)
 if r.get('plans'):
  origin,dest=r['summary'].split(' → ')
  if ('从'+dest in a or ('到'+origin in a and '从'+origin not in a)):return '起终点方向相反，请从'+origin+'出发，前往'+dest
  if '行李' in q and len(r['plans'])>1 and ('选乙' in a or '乙方案更' in a):return '携带行李优先选择换乘次数少的甲方案'
  if re.search('宽敞|车厢.*更大|舒适度|座位多|人更少|不拥挤|更空旷|车厢.*较空|人少|车厢.*更空',a):return '只根据换乘次数比较，无法确认车厢状况'
  allowed={l['line'] for p in r['plans'] for l in p['legs']}
  expected=[l['line'] for l in r['plans'][r.get('preferred',0)]['legs']]
  actual=re.findall(r'(\d+)号线',a)
  if actual and actual[0]!=expected[0] and not re.search('比较|两条|对比',q):return '首段应乘'+expected[0]+'号线'
  if len(actual)>1 and actual[:len(expected)]!=expected and not re.search('比较|两条|对比',q):return '线路顺序不符'
  if any(i not in allowed for i in re.findall(r'(\d+)号线',a)):return '出现路线之外的线路'
  if re.search(r'\d+(?:分钟|小时|元)',a):return '路线工具未提供行车时间或价格'
  if all(p['changes']==0 for p in r['plans']) and re.search(r'换乘\d+号线|换乘[1-9]次|需要转车|需要换乘[1-9]',a):return '与直达方案冲突'
  if all(p['changes']>0 for p in r['plans']) and re.search('全程直达|全程无需换乘|不用换乘',a):return '与换乘方案冲突'
 if r['mode'] in ('A','B','C','E'):
  if r.get('weather',{}).get('cache') and re.search(r'\d+(?:℃|°C|毫米|度)',a):return '气象信息过期'
  critical=r'\d{1,2}[:：]\d{2}|\d+(?:\.\d+)?(?=元|折|辆|公里|毫米|℃|°C|年|月|日|点|次|号线)'
  if any(n.replace('：',':') not in f.replace('：',':') for n in re.findall(critical,a)):return '数字缺少本轮证据'
 if r['mode']=='A':
  if r.get('scope') and '限行尾号为' in a:
   ns=re.findall(r'\d',a.split('限行尾号为')[-1].split('。')[0])[:2]
   if ns!=re.findall(r'\d',r['decision'])[:2]:return '尾号与分组不符，请核对当前日期。'
  if r.get('verdict')=='ban' and re.search('^可以|^能[，。]|可以(进入|通行|开车)|不限行|不受限|允许进入|不属于.*限行',a):return '该车尾号命中限制，禁止声称可在限行时段通行'
  if r.get('verdict')=='free' and re.search('^不能|^不可以|^受限|禁止进入|不能(进入|通行)|仍需限行|不在允许|不允许|不能开车',a):return '这辆车未受常态尾号限制'
  if 'P4' in (r.get('trace') or {}).get('used',[]) and '用户车型：新能源' in f and re.search('仍需限行|仍然限行|不能进入|依然限行',a):
   return '车型与常态豁免条件冲突'
 return ''
def clean(q):
 if not isinstance(q,str) or not 1<=len(q.strip())<=200:raise ValueError('请输入 1–200 个字的问题。')
 return q.strip().replace('<|','＜|').replace('|>','|＞').replace('<think>','').replace('</think>','')
def execute(data,emit):
 t=time.perf_counter()
 r={}
 try:
  if not isinstance(data,dict):raise ValueError('请求格式无效。')
  q=clean(data.get('q'))
  sid=data.get('session','')
  if not isinstance(sid,str) or len(sid)>100:raise ValueError('会话无效，请新建对话。')
  with lock:
   for k in list(sessions):
    if time.monotonic()-sessions[k]['at']>1800:sessions.pop(k)
   if sid and sid not in sessions:raise ValueError('本轮会话已过期，请新建对话并重新输入条件。')
   sid=sid or secrets.token_urlsafe(24)
   s=sessions.get(sid,dict(history=[],state={},turn=0))
   history=s['history']
   emit(dict(stage='正在理解问题和上下文'))
   pred,prob=model.classify([q])[0]
   emit(dict(stage='正在查询本轮出行资料'))
   state,r,facts=context(q,data,s['state'],retriever,flow,pred)
   r.update(pred=pred,prob=prob,session=sid,turn=s['turn']+1,history=len(history),model='Qwen3.5-4B + LoRA')
   emit(dict(stage='正在根据证据生成回答',mode=r['mode']))
   msgs=message(q,facts,history)
   first=[]
   def progress(text):
    if not first:first.append(round((time.perf_counter()-t)*1000))
    emit(dict(stage='正在生成并核对回答 · 已生成 '+str(len(text))+' 字'))
   prefix=''
   if r.get('plans'):
    leg=r['plans'][r['preferred']]['legs'][0]
    prefix='从'+leg['stops'][0]+'乘'+leg['line']+'号线'
    if re.search('行李|少换乘|少换车',q) and len(r['plans'])>1 and r['preferred']==0:
     prefix='考虑到换乘次数，建议优先选择少换乘方案。'+prefix
   elif r.get('verdict')=='ban':prefix='受限。'+r.get('scope','该车')+'在'+state.get('day','当日')
   elif r.get('verdict')=='free':prefix='不受常态尾号限制。'+(state.get('day','今天')+'的常态限行尾号为' if 'scope' in r else '原因是')
   ans,n=model.chat(msgs,callback=progress,prefix=prefix)
   flag=check_answer(ans,facts,r,q) if n else '需要说明条件及理由'
   if flag:
    emit(dict(stage='正在重新核对数值与来源'))
    restate=state.get('summary','')+'。'+q
    ans2,n2=model.chat(message(restate,facts+'\n严格校对：'+flag+'。回答尽量简短，只引用上述已给出的事实。',[]),prefix=prefix)
    n+=n2
    flag=check_answer(ans2,facts,r,q) if n2 else '没有生成解释'
    ans=ans2
   if flag:
    ans='模型解释与工具结果不一致，请以核对后的条件和下方明细为准。'
    if not r.get('plans') and not r.get('evidence') and not r.get('flow'):r['supplement']=facts
   r.update(answer=ans,tokens=n,first_ms=first[0] if first else None,guard=flag,generated=not bool(flag))
   if len(sessions)>=64 and sid not in sessions:sessions.pop(min(sessions,key=lambda k:sessions[k]['at']))
   sessions[sid]=dict(history=(history+[dict(user=q,assistant=ans)])[-3:],state=state,turn=r['turn'],at=time.monotonic())
   if state.get('od'):r['od']=state['od']
   if state.get('params'):r['params']=state['params']
 except (TypeError,ValueError) as exc:
  r=dict(error=str(exc) if isinstance(exc,ValueError) and re.search('[\u4e00-\u9fa5]',str(exc)) else '请检查站名和数值格式。')
 except Exception:
  app.logger.exception('inference error')
  r=dict(error='推理暂时不可用，请新建对话后重试，或查看本地服务窗口。')
 r['ms']=round((time.perf_counter()-t)*1000)
 log.info(json.dumps(dict(time=datetime.now().isoformat(timespec='seconds'),ok='error' not in r,**{k:r.get(k) for k in ('mode','pred','turn','history','tokens','ms','first_ms','trace','model','guard')}),ensure_ascii=False))
 return r
@app.get('/')
def home():return send_file('index.html')
@app.get('/cover')
def cover():return send_file('cover.png',max_age=86400)
@app.get('/meta')
def meta():return jsonify(names=names,ready=model is not None,version='Qwen3.5-4B',rag='BGE + BM25',documents=18)
@app.post('/reset')
def reset():
 d=request.get_json(silent=True) or {}
 if isinstance(d,dict) and isinstance(d.get('session'),str):
  with lock:sessions.pop(d['session'],None)
 return jsonify(ok=True)
@app.post('/ask')
def ask():return jsonify(execute(request.get_json(silent=True),lambda _:None))
@app.post('/stream')
def stream():
 data=request.get_json(silent=True)
 bus=queue.Queue()
 def work():
  try:bus.put(dict(result=execute(data,bus.put)))
  finally:bus.put(None)
 threading.Thread(target=work,daemon=True).start()
 def chunks():
  while True:
   event=bus.get()
   if event is None:return
   yield json.dumps(event,ensure_ascii=False)+'\n'
 return Response(chunks(),mimetype='application/x-ndjson',headers={'Cache-Control':'no-store'})
if __name__=='__main__':
 load()
 if os.environ.get('OPEN_BROWSER')=='1':threading.Timer(1,lambda:webbrowser.open('http://127.0.0.1:7866')).start()
 app.run('127.0.0.1',7866,threaded=True)
