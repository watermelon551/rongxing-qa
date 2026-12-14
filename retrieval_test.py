from kb import Retriever,kb
import json
from pathlib import Path
queries={
 'P1':'绕城这条高速本身在管控圈内吗|普通工作日夜里几点以后解除限制',
 'P2':'礼拜四哪两个数不能开|牌子最后的数是零，工作日哪天受限',
 'P3':'重庆的小车到蓉以后也要遵守吗|纸质临时号牌最末一位是字母怎么办',
 'P4':'挂新能源牌照的小客车是否例外|纯电小轿车也按尾数分组吗',
 'P5':'星期天调成上班日还管吗|周六法定节假日补班开车会受限吗',
 'W1':'华新路到光华大道三段什么时候可以恢复|温江那段下穿隧道哪天开始不让小车过',
 'W2':'小汽车过不了温泉大道可以走哪边|施工时轿车能经清泉北街走吗',
 'W3':'挂大型新能源号牌的货运车辆如何绕过隧道工程|卡车能改走凤凰北大街吗',
 'H1':'空气质量差时曾经把时段延长到几点|十一月底污染橙色警报当时怎么管车',
 'M1':'金沙遗址那场长跑当时限制交通了吗|去年的成马通告今年还能用吗',
 'L1':'地铁的最低消费包含多远|坐城市轨道交通是数站还是量距离收钱',
 'L2':'蓉2号线坐到底会多收费吗|坐有轨电车有几种价格',
 'K1':'我家娃一米二坐地铁需要买票吗|地铁小朋友免费标准按岁数还是个头',
 'Y1':'我每月坐轨道交通花三百，能少付多少|地铁月消费跨过四百以后还可以六折吗',
 'G1':'市区的普通巴士收几元|空调公交单次基础价',
 'G2':'大人用公交次数卡转乘能免几回|成年人充值公交卡刷电子钱包打几折',
 'G3':'持学生卡坐轨道交通能半价吗|学生次卡在两个小时里换公交怎么收费',
 'G4':'七十多岁的老人刷卡进地铁扣几次|六十六岁办的老年卡坐空调公交扣几次'}
if __name__=='__main__':
 r=Retriever();rows=[]
 assert set(queries)==set(kb)
 for target,qs in queries.items():
  for q in qs.split('|'):rows.append(dict(target=target,q=q,**r.rank(q)))
 for method in ['bm25','bge','fusion']:
  print(method,[sum(x['target'] in x[method][:k] for x in rows) for k in [1,3]],len(rows))
 print('miss',[(x['q'],x['fusion']) for x in rows if x['target'] not in x['fusion']])
 Path('retrieval.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),'utf8')
