"""验证已启动的 4B 服务和跨请求上下文。检查结构与关键字段，不等价于全面事实核验。"""
from pathlib import Path
import json,requests,time,sys
url='http://127.0.0.1:7866'
assert requests.get(url+'/meta',timeout=12).json()['version']=='Qwen3.5-4B'
results=[]
def run(q,sid='',mode=None,expect=None,has=(),**opts):
 d={'q':q,'session':sid,**opts}
 r=requests.post(url+'/ask',json=d,timeout=100).json()
 text=json.dumps(r,ensure_ascii=False)
 good=(('error' in r) if mode=='error' else (r.get('mode')==mode and r.get('generated') and r.get('tokens',0)>0))
 if expect:good=good and all(r.get(k)==v for k,v in expect.items())
 good=good and all(k in text for k in has)
 if r.get('plans') and '万家湾' in q:good=good and [(p['total'],p['changes']) for p in r['plans']]==[(11,1),(10,2)]
 if r.get('verdict')=='ban':good=good and '受限' in r['answer'] and '可以进入' not in r['answer']
 if r.get('verdict')=='free':good=good and '不受' in r['answer'] and '不能进入' not in r['answer']
 if r.get('plans'):good=good and ('从'+r['od'][0]+'乘'+r['plans'][r['preferred']]['legs'][0]['line']+'号线') in r['answer'] and '更宽敞' not in r['answer']
 if r.get('flow'):good=good and len(r['flow']['pred'])==r['params'][2]//5
 sid=r.pop('session',sid)
 print(len(results)+1,'OK' if good else 'FAIL',q,r.get('mode'),r.get('turn'),r.get('ms'),r.get('answer',r.get('error')),flush=True)
 results.append(dict(ok=bool(good),q=q,expected=mode,has=has,expect=expect,options=opts,response=r))
 Path('verification.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),'utf8')
 return sid
a=run('周三尾号8的燃油小客车能进绕城内吗？',mode='A',expect={'turn':1},has=['P2','cbgc.scol.com.cn'])
b=run('春熙路到万家湾怎么坐地铁？',mode='D',expect={'turn':1,'history':0},has=['新南门','人民公园'])
run('那周四呢？',a,'A',{'turn':2,'history':1},['周四'])
run('我带两个行李箱，怎么选？',b,'D',{'turn':2,'od':['春熙路','万家湾']},['新南门'])
run('如果换成新能源牌照的小客车呢？',a,'A',{'turn':3},['P4'])
run('终点改为天府广场',b,'D',{'od':['春熙路','天府广场']},['2'])
run('反过来呢？',b,'D',{'od':['天府广场','春熙路'],'history':3})
run('经过几个站？',b,'D',{'turn':5,'history':3})
c=run('温泉大道施工怎么绕路？',mode='A',has=['W2','thepaper.cn'])
run('大货车呢？',c,'A',has=['W3'])
run('2025成都马拉松封路公告',mode='A',has=['M1'])
run('成都儿童坐地铁免票条件是什么？',mode='A',has=['1.3','K1'])
run('成都地铁起步价多少钱？',mode='A',has=['L1'])
d=run('成都现在天气如何？',mode='B',has=['stamp','open-meteo.com'])
run('明天呢？',d,'B',{'turn':2},['明天'])
run('路况拥堵，结合天气给我出行建议',d,'C',has=['拥堵','cbgc.scol.com.cn'])
run('成都天气怎么样？',mode='B',offline=True,has=['历史快照'])
e=run('测点42窗口240未来60分钟车流量',mode='E',expect={'params':[42,240,60]},has=['23.35','PeMS08'])
run('只看一刻钟呢？',e,'E',{'params':[42,240,15]})
run('改成测点16',e,'E',{'params':[16,240,15]})
run('能说明成都实时拥堵吗？',e,'E',has=['成都'])
f=run('地铁路线，从火车南站出发',mode='D',expect={'od':['火车南站','']})
run('到成都东站',f,'D',{'od':['火车南站','成都东客站']},['大观'])
run('',mode='error',has=['请输入'])
run('天府广场到天府广场',mode='error',has=['相同'])
run('测点171车流',mode='error',has=['请选择'])
run('测点1窗口0的流量',mode='error',has=['请选择'])
run('北京限行吗？',mode='error',has=['仅收录成都'])
run('下周成都天气',mode='error',has=['明日'])
requests.post(url+'/reset',json={'session':a},timeout=20).raise_for_status()
run('那周四呢？',a,'error',has=['过期'])
print('total',sum(x['ok'] for x in results),len(results))
