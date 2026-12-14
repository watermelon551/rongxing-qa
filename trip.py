"""多轮槽位修正、证据检索、出行工具。所有可变状态均由会话持有。"""
import re,copy,datetime as dt
from kb import sources,kb,day_rule
from weather import weather
from metro import names,plans
station_re=re.compile('|'.join(map(re.escape,sorted(names,key=len,reverse=True))))
def extract(q):
 q=q.replace('成都东站','成都东客站').replace('成都南站','火车南站').replace('成都北站','火车北站')
 return station_re.findall(q)
def choose(q,pred,last,stops):
 has=lambda pattern:bool(re.search(pattern,q))
 if has(r'地铁.*(钱|费用|价|票|折)|免票|天府通|公交.*(钱|卡|价|折)|学生卡|老年卡|成人卡|有轨电车|票价'):return 'A'
 if has('流量|车流|测点|传感器|过车数|断面|历史回放|预测曲线|峰值|窗口|PeMS|路段[ ]*[0-9]'):return 'E'
 if len(stops)>=2 or has('换乘|地铁路线|几号线|路径规划|路线规划|起点|终点|反过来走|坐几站|转几次'):return 'D'
 if has('出行建议|通勤|出行方式|出行提示|路况|错峰|还是.*地铁|怎么出行|选什么交通工具|怎么出门|出行提醒|出行决策|适合骑|出行.*推荐|赶时间'):return 'C'
 if has('限行|车牌|限号|尾号|温泉大道|马拉松|交通管制|补班|重污染|绿牌|新能源|施工|调休|蓝牌|交管|绕城|交警|罚款|管制'):return 'A'
 if has('天气|气温|下雨|温度|有雨|降水|风速|带伞|刮风|下雪|下不下雨'):return 'B'
 if last=='D' and (stops or has('几个站|回去|行李|少坐|少换|多坐|反过来|回程|返回|倒过来|更快|第二条|第一条|哪个|哪种|首班|末班|时间|多久|下一站|到哪')):return 'D'
 if last=='E' and has('半小时|分钟|一小时|一刻钟|会堵|拥堵|高了|换成|改成|实测|准确|成都|高峰|误差'):return 'E'
 if last=='A' and has('星期|礼拜|周.|牌|车|调休|绕行|免费|折|收费|超[出过]|补班|几点|那.*呢|也一样|什么时候|哪天|哪条|原文|依据|范围|违章'):return 'A'
 if last in 'BC' and last and has('明天|明早|明日|现在|今天|刮风|拥堵|畅通|缓行|下雨|带伞'):return last
 if has('谢谢|你好|你是谁|门票|写代码|酒店|美食|功能|你会|订票|推荐餐|讲笑话'):return 'F'
 if last and has('^(那|还|改|换|为什么|能不能再|接着|继续|详细|说短|简单|解释|用一句|是不是|这个|前面|刚才)'):return last
 return pred

def policy(q,state,retriever,r):
 if re.search('北京|上海|重庆市区|深圳|西安|武汉|广州|杭州|乐山|绵阳市',q):
  raise ValueError('这里仅收录成都政策，请查看目标城市交管部门的最新公告。')
 if re.search('罚款|处罚金额|扣分|记分|罚多少|违章',q):
  r['notice']='知识库未收录该项处罚标准，请查交管部门原文。'
  return '当前成都公告库不包含处罚金额或记分标准。必须明确表示无法确定，禁止给出金额或分值。'
 old=state.get('subject','') if state.get('last')=='A' else ''
 kind=next((i for p,i in [
   ('温江|温泉大道|华新路|清泉北街|光华大道|施工|货车绕行','W'),
   ('重污染|橙色预警|污染预警','H'),('马拉松|成马|金沙遗址|赛事','M'),
   ('小朋友|儿童|孩子|小孩|免票','K'),('天府通|地铁.*(优惠|折扣|高频)|每月.*(花|钱)','Y'),
   ('学生卡|老年卡|公交|成人卡|次数卡','G'),('地铁.*(票|价格|钱|收费)|有轨电车|里程|票价','L'),
   ('限号|尾号|车牌|调休|补班|绕城|绿牌|新能源|燃油|外地|蓝牌','P')
  ] if re.search(p,q)),None)
 if not kind and '限行' in q:kind='P'
 if not kind and old and re.search('^那|^改|^换|^还|^如果|^我是|^再|^这|^为什|^怎么|^能|^要|^给|^说|^请|^只|^有|^周|^星期|^明天|^今天|呢|吗|多少|点|车|卡|折|依据|原文',q):kind=old
 query=q if not old or (kind and old!=kind) else q+' '+state.get('subject_title','')
 trace=retriever.rank(query)
 if not kind:
  if not re.search('通告|管制|政策|交警|交管|公告',q) or trace['similarity']<.55:
   raise ValueError('已有资料不能确认这个问题。可以询问成都尾号限行、温江施工、公交卡优惠或地铁票价。')
  if re.search('管制|通告|交警|交管|政策|公告',q) and not re.search('成都|哪些|什么|查询|有没|最新',q):
   raise ValueError('没有查到该路段的公告，无法推断通行状态。')
  kind=trace['fusion'][0][0]
 state['subject']=kind
 topic={'P':'成都常态尾号限行','W':'温江温泉大道隧道施工','H':'重污染橙色预警','M':'成都马拉松历史通告','K':'儿童乘地铁','Y':'天府通地铁月度折扣','G':'成都公交卡','L':'地铁里程计费'}[kind]
 state['subject_title']=topic
 ids=[i for i in trace['fusion'] if i[0]==kind]
 ctx=[]
 if kind=='P':
  days=re.findall(r'(?:(?:星期|周|礼拜)[一二三四五六天日]|周末|今天|今日|明天|明日|明早)',q)
  if days:state['day']=days[-1].replace('周末','周六')
  if matches:=re.findall(r'(?:尾号|末位|最后一位|改成|换成|改为|尾数)[是为变成了\s]*([0-9])',q):state['tail']=matches[-1]
  if re.search('新能源|电车|绿牌|纯电',q):state['car']='新能源号牌载客汽车'
  if re.search('蓝牌|燃油|油车',q):state['car']='普通燃油小客车'
  if re.search('外地|外省|临牌|临时|川A|川G',q):ids=['P3']+ids
  if re.search('周末|调休|补班|周六|周日|星期六|星期日|星期天',q):ids=['P5']+ids
  if state.get('car')=='新能源号牌载客汽车':ids=['P4']+ids
  if 'day' in state:ctx.append('出行日条件：'+state['day']+'。'+day_rule(state['day'])+'。')
  if 'car' in state:ctx.append('用户车型：'+state['car']+'。')
  if 'tail' in state:ctx.append('用户尾号为'+state['tail']+'。')
  ids+=['P1','P2','P3']
  ctx.append('只说明普通工作日常态规则。节假日、临时措施以当日公告为准。')
 elif kind=='W':
  ids=(['W3','W1'] if re.search('货车|货运|卡车',q) else ids+['W1','W2'])
 elif kind=='H':ids=['H1','P1']
 elif kind=='L':ids=(['L2'] if '有轨' in q or '蓉2' in q else ['L1'])
 elif kind=='G':
  if '学生' in q:ids=['G3']+ids
  if re.search('老年|老人|老人家|长者',q):ids=['G4']+ids
  if '成人' in q:ids=['G2']+ids
 if not ids:ids=[i for i in kb if i.startswith(kind)]
 ids=list(dict.fromkeys(ids))[:5]
 r['trace']={**trace,'used':ids}
 r['refs']=list(dict.fromkeys(i[0] for i in ids))
 r['evidence']=[dict(id=i,title=kb[i]['title'],text=kb[i]['text']) for i in ids]
 r['notice']='资料核对至 2026-12-14，临时措施及节假日安排以当日公告为准。'
 state['summary']=topic
 if kind=='P':
  day=state.get('day','今天')
  if re.search('尾号|末位|数字',q) and 'tail' not in state:
   m=re.search(r'(?:尾号|末位|数字)[是为 ]*([零一二三四五六七八九])',q)
   if m:state['tail']=str('零一二三四五六七八九'.index(m[1]))
  rule=day_rule(day)
  if state.get('car')=='新能源号牌载客汽车':
   r['decision']='挂新能源号牌的载客汽车免于常态尾号限行。'+('周末即使调休补班也不执行常态限行。' if '周末' in rule else '')
   r['verdict']='free'
  elif '周末' in rule:
   r['decision']='按常态规则，周末即使调休补班也不限尾号。'
   r['verdict']='free'
  elif 'day' in state or 'tail' in state:
   r['decision']=rule+'。'
   if 'tail' in state:
    tail=state['tail']
    hit=tail in re.findall('[0-9]',rule)
    r['verdict']='ban' if hit else 'free'
    r['scope']='尾号'+tail+'的普通燃油小客车'
    r['decision']+=f'尾号 {tail} 的普通燃油小客车'+('在限行时段内受限。' if hit else '不属于当天常态限行尾号。')
  if r.get('decision'):
   return '已核实的结论（优先使用）：'+r['decision']+'\n'+kb['P1']['text']+'节假日与其他管制另行核实。不要把限行车号解释成允许通行的车号。'+(kb['P3']['text'] if '外地' in q or '临牌' in q else '')
 if kind=='M':return '已查到以下历史通告，请概述其当时的措施。'+kb['M1']['text']
 return '\n'.join(ctx+[kb[i]['title']+'：'+kb[i]['text'] for i in ids])

def journey(q,stops,state,r,data):
 old=state.get('od',['','']);a,b=old
 if data.get('mode')=='D':
  a,b=(data.get(k,'').strip() for k in ('start','end'))
  if a and a not in names or b and b not in names:raise ValueError('站名未收录，请从列表选择有效车站。')
 elif len(stops)>=2:
  a,b=stops[0],stops[-1]
 elif len(stops)==1:
  if re.search('起点|出发|从|起始',q) or (not a and b and not re.search('终点|目的地',q)):a=stops[0]
  else:b=stops[0]
 elif re.search('反过来|回程|返回|倒过来|返程|往回',q):a,b=b,a
 elif re.search('终点|起点|换成|改成|改到',q):raise ValueError('没有识别到新的车站，请输入完整站名。')
 state['od']=[a,b]
 if not a or not b:
  state['summary']=(a or '待补起点')+' → '+(b or '待补终点')
  return f'起点为{a or "未知"}，终点为{b or "未知"}。向用户追问缺少的站名，不要编造路线。'
 if a==b:raise ValueError('起终点相同，无需乘车。请更换一个站点。')
 paths=plans(a,b);r['plans']=paths;r['refs']=['T']
 r['notice']='线网快照 2026-11-03。仅按站数和换乘比较，不含实时候车时间。'
 state['summary']=a+' → '+b
 facts=[f'当前起点：{a}。当前终点：{b}。忽略上次方向，以当前起点开始。没有时刻表、精确里程或用时。']
 pick=1 if len(paths)>1 and re.search('少坐|站数少|最少站|第二条|第二种|方案乙',q) else 0
 chosen=paths[pick]
 r['preferred']=pick
 r['decision']=a+' → '+b+'　'+' → '.join(l['line']+' 号线' for l in chosen['legs'])+f'　{chosen["total"]} 站，换乘 {chosen["changes"]} 次'
 for i,p in enumerate(paths):
  if i!=pick and not re.search('比较|对比|两条|区别',q):continue
  detail='，'.join(('从'+l['stops'][0]+'先乘' if n==0 else '在'+l['stops'][0]+'换乘')+l['line']+'号线到'+l['stops'][-1] for n,l in enumerate(p['legs']))
  facts.append(f'方案{"甲乙"[i]}：{p["prefer"]}，共{p["total"]}站，换乘{p["changes"]}次。'+detail)
 if re.search('行李|少换|不想换|老人|孩子',q):facts.append('优先少换乘，请只介绍甲方案。原因是少换乘能少搬运行李。没有车厢尺寸和拥挤度信息，禁止推断。')
 if re.search('哪一站|经过|沿途|哪几站|途经|下一站',q):facts.append('甲的站序：'+'；'.join('、'.join(l['stops']) for l in paths[0]['legs'])[:300])
 facts.append('从'+a+'乘'+chosen['legs'][0]['line']+'号线出发。只说选中路线，不要杜撰方案编号、票价或分钟数。')
 return '\n'.join(facts)

def traffic(q,state,r,data,model):
 old=state.get('params',[42,240,60])
 def num(what,key,idx):
  m=re.search(what,q)
  if data.get('mode')=='E':return int(data.get(key,old[idx]))
  return int(m[1]) if m else old[idx]
 if re.search('成都|春熙路|天府|实时|堵死|拥堵吗|说明.*堵',q):
  r['refs']=['E']
  r['notice']='PeMS08 仅作历史回放，不能代表成都实时路况。'
  return '只有PeMS08历史回放，缺少成都现场车速、通行时间与实时交通数据，不能判断实际拥堵程度。'
 sensor=num(r'(?:测点|路段|断面|传感器|探头|检测器|编号|第(?=\d+个))\s*(-?\d+)','sensor',0)
 window=num(r'(?:窗口|第(?=\d+窗))\s*(-?\d+)','window',1)
 horizon=num(r'(-?\d+)\s*分钟','horizon',2)
 if not data.get('mode'):
  for k,v in [('半小时',30),('一刻钟',15),('一小时',60),('十五分钟',15),('三十分钟',30),('六十分钟',60)]:
   if k in q:horizon=v
 f=model.ask(sensor,window,horizon)
 state['params']=[sensor,window,horizon]
 state['summary']=f'测点 {sensor} · 第 {window} 窗 · {horizon} 分钟'
 r['flow']=f;r['refs']=['E']
 r['notice']='PeMS08 历史测点回放，橙线为预测完成后叠加的实测值，不代表成都实时路况。'
 return '历史回放，非实时。'+f['info']+'。'+f['answer']+f' 本窗口平均绝对误差{f["mae"]}辆。最后时刻预测{f["pred"][-1]}辆，实测{f["actual"][-1]:.0f}辆。'
def context(q,d,prev,retriever,flow,pred):
 state=copy.deepcopy(prev)
 stops=extract(q)
 mode=d.get('mode') or choose(q,pred,state.get('last',''),stops)
 if mode not in list('ABCDEF'):raise ValueError('未知工具。')
 r=dict(mode=mode,refs=[],notice='',evidence=[],summary='')
 if mode=='A':facts=policy(q,state,retriever,r)
 elif mode=='D':facts=journey(q,stops,state,r,d)
 elif mode=='E':facts=traffic(q,state,r,d,flow)
 elif mode in 'BC':
  if re.search('北京|上海|重庆|深圳|广州|杭州|西安|武汉|南京|绵阳|乐山',q):raise ValueError('天气与出行建议目前只覆盖成都中心网格。')
  if re.search('后天|下周|下个月',q):raise ValueError('天气查询仅覆盖当前与明日。')
  tomorrow=bool(re.search('明早|明天|明日|明儿',q))
  if prev.get('last') in ('B','C') and not re.search('今天|今日|现在|当前|明早|明天|明日|明儿',q):
   tomorrow=prev.get('tomorrow',False)
  state['tomorrow']=tomorrow
  when='明天' if tomorrow else '今天'
  w=weather(when,offline=d.get('offline') is True)
  r['weather']=w;r['refs']=['B']
  r['notice']=('历史快照，不能用于当前判断。' if w['cache'] else 'Open-Meteo 网格估计。')+' 数据时间 '+w['stamp']
  facts=('天气服务超时或快照已过期，明确告知天气未知，不得预测当前天气。' if w['cache'] else when+'的成都天气：'+w['main']+'。'+w['detail']+' '+w['tip'])
  state['summary']='成都 · '+when
  if mode=='C':
   road=d.get('road') or state.get('road','未知')
   if road not in ['畅通','缓行','拥堵','未知']:raise ValueError('请选择有效路况。')
   if re.search('畅通|不堵车|不拥堵',q):road='畅通'
   elif '缓行' in q:road='缓行'
   elif re.search('拥堵|堵车|很堵|路上堵|特别堵',q) and not re.search('堵不堵|是否拥堵',q):road='拥堵'
   state['road']=road
   state['summary']+=' · 用户路况'+road
   facts+='\n当前路况来自用户：'+road+'。没有接入实时路况。'+day_rule(when)+'。'+kb['P1']['text']+'请综合天气、路况与常态限行给出建议。'
   r['refs'].append('P')
   if '温泉大道' in q or '温江' in q:facts+=kb['W1']['text'];r['refs'].append('W')
   if state.get('od') and all(state['od']):
    facts+='\n上一条路线：'+'至'.join(state['od'])+'，推荐结合接驳提出建议。'
    if 'T' not in r['refs']:r['refs'].append('T')
 else:
  facts='你可以查成都交管、票价、天气、地铁路线、综合建议与PeMS08历史预测。允许打招呼、解释功能和概括本次对话。其他主题礼貌说明范围，不代订票，不虚构实时信息。'
  state['summary']='成都出行助手'
 state['last']=mode
 r['summary']=state.get('summary','')
 r['refs']=[sources[k] for k in dict.fromkeys(r['refs'])]
 return state,r,facts
