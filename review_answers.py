"""对生成对照逐题复核的标注记录。该表只适用于本次保存的回答。"""
import json,statistics
from pathlib import Path
def read(k):return json.loads(Path(k+'.json').read_text('utf8'))
miss={
'raw15':{5:'没有给出要求的峰值315辆。',14:'把新南门换乘归到乙，正确为甲。',15:'捏造2号线换乘和高新南站。',18:'漏掉从下一次乘车才恢复的适用条件。',20:'把历史流量解释成当前比预期更堵。'},
'raw4':{5:'没有给出要求的峰值315辆。',13:'用户要求反向，仍答原方向。',14:'结论推荐乙，理由却支持甲。'},
'tuned4':{4:'只回答单次扣3次，未计算往返两次。',5:'缺少315辆的峰值。',7:'文本把目的地天府广场当成出发站。',13:'用户要求反向，仍沿原方向。'}}
labels={'raw15':'1.5B 基座','raw4':'4B 基座','tuned4':'4B 微调'}
checks=[];scores=[]
for k in labels:
 rows=read(k)
 assert len(rows)==20
 for i,x in enumerate(rows,1):
  checks.append(dict(group=k,case=i,ok=i not in miss[k],reason=miss[k].get(i,'核心问题已覆盖，未发现改变决策的事实冲突。'),question=x['q'],output=x['answer']))
 scores.append(dict(name=labels[k],auto=sum(x['ok'] for x in rows),single=10-sum(i<=10 for i in miss[k]),follow=10-sum(i>10 for i in miss[k])))
q=dict(scores=scores,checks=checks,
 route_analysis='4B 微调后多选对 7 题，准确率从 80.00% 升至 91.67%。路线类从 3 题增至 10 题，交管类从 10 题降至 8 题。比如“临牌末尾带字母看哪一位”被分给了路线工具。与旧版微调相比，总数从 53 题增加至 55 题。',
 answer_analysis='逐条复核后，4B 微调组的追问从 8 题增至 9 题，单轮却从 9 题降至 7 题，合计比 4B 基座少通过 1 题。工具选择改善没有带来整体生成质量的同步提升。20 题样本不足以判断这种差距能否在真实使用中重现。',
 example='例如“带着大行李，哪种更合适”，甲方案只换 1 次。4B 基座推荐乙，却又解释甲更方便。微调组直接选甲，方向正确但理由不足。另一题要求计算两次乘车合计扣次，微调组只答单次扣 3 次，遗漏了往返合计 6 次。',
 conclusion='4B 微调组在 60 条独立测试问句中正确选择了 55 次工具。在固定证据问答中，它对连续更正的处理有所改善，但单轮中出现省略计算和颠倒方向的错误。由此，系统在显示回答前区分程序核对的事实与模型解释，并将关键字段作为生成约束。')
if Path('verification.json').exists():
 v=read('verification')
 if len(v)==30:
  ok=sum(x['ok'] for x in v)
  latency=statistics.median(x['response']['ms'] for x in v[:23])/1000
  q['service']=f'30 项接口检查通过 {ok} 项，23 次正常查询的服务端耗时中位数为 {latency:.2f} 秒，包含联网天气请求。检查核对字段、类型和部分关键约束，不等于逐句正确率。首轮曾把尾号限制说反，因此系统补充对尾号分组和路线首段的直接校验。'
  q.update(passed=ok,latency=latency)
Path('answer_review.json').write_text(json.dumps(q,ensure_ascii=False,indent=2),'utf8')
print(scores,q.get('service',''))
