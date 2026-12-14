import re,math,datetime as dt
from collections import Counter
sources={
 'P':('川观新闻 · 12 月 7 日恢复常态限行','https://cbgc.scol.com.cn/news/8202945'),
 'W':('成都交警 · 温泉大道施工通告','https://www.thepaper.cn/newsDetail_forward_34487107'),
 'H':('重污染天气临时措施 · 历史公告','https://www.thepaper.cn/newsDetail_forward_34594752'),
 'M':('成都发布 · 2025 成马管制回顾','https://news.chengdu.cn/2025/1023/68f968a1580a8a6634f9bf3e.shtml'),
 'T':('成都轨道交通 · 线网图','https://www.chengdurail.com/ckfw/xlt.htm'),
 'B':('Open-Meteo · 成都中心网格','https://open-meteo.com/en/docs'),
 'E':('PeMS08 · STAEformer 数据说明','https://github.com/XDZhelheim/STAEformer')}
records=[
 ('P1','常态限行时段与范围','工作日 07:30–20:00 实行尾号限行，范围为成都绕城高速 G4202 以内道路，不含绕城高速本身。','几点 时间 什么时候 哪些路 区域 三环 几环 早上 晚上 开始 结束 绕城'),
 ('P2','尾号对应表','按车牌最后一位数字分组。周一限 1、6，周二限 2、7，周三限 3、8，周四限 4、9，周五限 5、0。','周一 周二 周三 周四 周五 星期 今天 明天 尾号 限号 几和几 车牌 数字'),
 ('P3','适用车辆与临时号牌','川 A、川 G 及外地的小型、微型载客汽车都在适用范围内，临时号牌也按最后一位数字判断。','外地牌 外省 跨省 外地车 牌照 临牌 临时车牌 川A 川G 字母'),
 ('P4','新能源等豁免情形','挂新能源汽车号牌的载客汽车不受这项常态尾号限制。其他豁免条件请核对原公告第五项。','电车 新能源 纯电 绿牌 例外 豁免 免限行'),
 ('P5','周末调休','周六、周日即使因法定节假日调整为上班日，也不执行这项常态尾号限制。','补班 调休 周末 周六 周日 星期六 星期天 双休日'),
 ('W1','温泉大道施工管制','2026 年 11 月 25 日至 2028 年 2 月 23 日，温江温泉大道光华大道三段至华新路段施工，机动车禁行。步行和骑车需按现场标志通行。','温江 封闭 温泉大道 交通管制 施工 公告 通告 通行 隧道 禁行 封路'),
 ('W2','温泉大道绕行方案','施工期间，小客车可考虑江浦路、清泉北街或花都大道等。大型号牌货车的绕行线路另有规定，详见通告第二条。','温江 温泉大道 绕行 绕路 怎么绕 货车 替代路线'),
 ('H1','重污染预警时段样例','2026 年 11 月 30 日启动的橙色预警曾把工作日限制时段改为 06:00–22:00。该轮预警已解除，不能据此判断今天的时段。','橙色 预警 重污染 雾霾 空气污染 临时措施'),
 ('M1','成都马拉松历史管制','2025 年 10 月 26 日清晨，金沙遗址附近部分道路曾分时管制。该通告仅供回顾，无法据此判断其他届次或当前通行情况。','赛事 马拉松 金沙 成马 比赛')]

sources.update({
 'L':('成都轨道交通集团 · 票制说明第 59 页','https://static.sse.com.cn/bond/bridge2/disclosure/announcement/c/202606/9dbefc_20260618_SLKT.pdf#page=59'),
 'K':('四川日报 · 交通运输局答儿童免票','https://epaper.scdaily.cn/shtml/scrb/20261123/1095030.html'),
 'Y':('四川在线 · 天府通回复通勤优惠','https://sichuan.scol.com.cn/ggxw/202610/83339289.html'),
 'G':('天府通 · 持卡乘车须知','https://www.cdtft.cn/archives/82Mv6NCn')})
records.extend([
 ('W3','大型号牌货车施工绕行','温泉大道施工期间，挂大型汽车或大型新能源汽车号牌的货车可经光华大道三段、凤凰北大街、花都大道、南熏大道等道路绕行。','货运 大货车 温泉大道 货车 黄色号牌 卡车'),
 ('L1','成都地铁里程计价','地铁起步 2 元覆盖前 4 公里。其后至 12、24、40、50 公里各段的加价步长依次为 4、6、8、10 公里，超过 50 公里后为 20 公里。每档加 1 元。无法单凭站数计算票价。','地铁 多少钱 里程 票价 起步价 公里 收费'),
 ('L2','有轨电车票价','成都有轨电车单程基础票价为 2 元，按一票制计费。','有轨电车 蓉2号线 票制 票价'),
 ('K1','成都地铁儿童免票','据 2026 年 11 月交通运输局回复，成都轨道交通以身高为标准，身高 1.3 米以下儿童免费乘车。','儿童 小孩 小朋友 身高 免费 免票 年龄'),
 ('Y1','天府通地铁通勤优惠','使用天府通支付地铁基本票价打 9 折。符合条件的 20 位卡号实体卡、天府通 App 乘车码或 NFC 卡，当月消费超过 200 元后，200 至 400 元区间可享 6 折。超过 400 元后从下一次乘车恢复 9 折。','月累计 天府通 高频 通勤 折扣 优惠 省钱'),
 ('G1','成都中心城区公交票价','中心城区“12+2”区域的公交普通车基础票价 1 元，空调车 2 元。','公交车 空调车 普通车 多少钱'),
 ('G2','公交成人卡与换乘','中心城区成人公交次卡按 5 折计，2 小时内可免费换乘 3 次。成人卡电子钱包为 9 折。','成人次卡 公交换乘 刷次 免费'),
 ('G3','学生卡折扣','学生卡公交次卡按 2 折计，2 小时内可免费换乘 3 次。学生卡电子钱包乘地铁 5 折，乘公交 9 折。','学生卡 地铁 学校 优惠 公交'),
 ('G4','老年卡乘车','65 至 69 岁老年卡公交每月免费 100 次，空调车扣 2 次、普通车扣 1 次。70 岁以上老年卡每月免费 100 次，乘地铁扣 3 次、空调车扣 2 次。','老年卡 老人 长者 敬老 公交 地铁 扣次')])
kb={i:dict(id=i,title=t,text=s,tags=k) for i,t,s,k in records}
def grams(text):
 s=re.sub(r'[^一-龥a-z0-9]','',text.lower().replace('星期','周'))
 return Counter(list(s)+[s[i:i+2] for i in range(len(s)-1)])
docs={i:grams(r['title']+' '+r['tags']+' '+r['text']) for i,r in kb.items()}
idf={g:math.log(1+(len(kb)-n+.5)/(n+.5)) for g,n in Counter(g for d in docs.values() for g in d).items()}
avg=sum(sum(d.values()) for d in docs.values())/len(docs)
def bm25(q):
 query=grams(q)
 def score(i):
  d=docs[i];l=sum(d.values())/avg
  return sum(idf.get(g,0)*d[g]*2.5/(d[g]+1.5*(.25+.75*l)) for g in query)+sum(5 for tag in kb[i]['tags'].split() if tag in q)
 return sorted(kb,key=score,reverse=True)
class Retriever:
 def __init__(self):
  from transformers import AutoModel,AutoTokenizer
  import torch
  self.torch=torch
  self.tok=AutoTokenizer.from_pretrained('bge',local_files_only=True)
  self.encoder=AutoModel.from_pretrained('bge',local_files_only=True).eval()
  self.bank=self.encode([r['title']+'。'+r['text'] for r in kb.values()])
 def encode(self,texts):
  x=self.tok(texts,padding=True,truncation=True,max_length=256,return_tensors='pt')
  with self.torch.inference_mode():
   y=self.encoder(**x).last_hidden_state[:,0]
   return self.torch.nn.functional.normalize(y,dim=-1)
 def rank(self,q):
  lex=bm25(q)
  scores=(self.bank@self.encode(['为这个句子生成表示以用于检索相关文章：'+q])[0]).tolist()
  sim=dict(zip(kb,scores))
  dense=sorted(kb,key=sim.get,reverse=True)
  rrf=lambda i:1/(11+lex.index(i))+1/(11+dense.index(i))
  fused=sorted(kb,key=lambda i:(rrf(i),sim[i]),reverse=True)
  return dict(bm25=lex[:3],bge=dense[:3],fusion=fused[:3],similarity=round(max(scores),3))
def day_rule(q):
 d=dt.date.today()+dt.timedelta(days=1 if re.search('明天|明日|明早',q) else 0)
 m=re.search('(?:周|星期|礼拜)([一二三四五六日天])',q)
 n='一二三四五六日天'.index(m[1]) if m else d.weekday()
 return '周末按常态规则不限尾号' if n>4 else f'普通工作日周{"一二三四五"[n]}限 {n+1} 和 {(n+6)%10}'
