"""仅验证工具、检索、状态和参数。实际模型接口另见 check.py。"""
from trip import context
from kb import Retriever
from flow import Flow
from weather import weather
import json
from pathlib import Path
retr=Retriever();flow=Flow()
results=[]
def tests(turns):
 s={}
 for q,expected in turns:
  try:
   s,r,f=context(q,{},s,retr,flow,'F')
   text=f+' '+r['summary'];print(q,r['mode'],text[:65])
  except ValueError as e:text=str(e)
  ok=expected in text
  if not ok:print('FAILED',q,expected,text)
  results.append(dict(q=q,expected=expected,ok=ok,text=text))
tests([('周三尾号8限行吗','周三限 3 和 8'),('那周四呢','周四限 4 和 9'),('如果改成绿牌呢？','新能源号牌的载客汽车'),('周末调休呢','周末即使调休补班')])
tests([('春熙路到万家湾地铁怎么走','新南门'),('我带行李哪条更好','优先少换乘'),('改到天府广场呢？','春熙路 → 天府广场'),('回程呢','天府广场 → 春熙路')])
tests([('地铁路线，从火车南站出发','终点为未知'),('去成都东站','火车南站 → 成都东客站')])
tests([('测点119窗口84未来1小时车流量','测点 119'),('改看15分钟','15 分钟'),('那一刻钟呢','第 84 窗'),('能说明成都拥堵吗','不能判断')])
tests([('温泉大道通行吗','光华大道'),('那大货车呢','凤凰北大街'),('成都马拉松交通管制','2025 年')])
tests([('儿童坐地铁免票按年龄吗','1.3 米'),('天府通地铁优惠','9 折'),('那超过400之后呢','6 折'),('学生卡呢','5 折')])
tests([('测点 200 车流','请选择'),('春熙路到春熙路','相同'),('北京限行','仅收录成都'),('下周天气','仅覆盖'),('成都实时车流','不能判断')])
assert weather('成都',offline=True)['cache']
print('tool checks',sum(x['ok'] for x in results),len(results))
Path('tool_checks.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),'utf8')
