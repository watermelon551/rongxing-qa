"""同一份资料、相同对话，按预先声明的必要字段和禁用词自动核对。分数不等同人工质量判断。"""
from pathlib import Path
import json,time,re
cases=[]
def case(q,evidence,required,excluded='',prev=None):
 cases.append(dict(q=q,facts=evidence,required=required.split(';'),excluded=excluded,previous=[dict(user=prev[0],assistant=prev[1])] if prev else []))
case('我在蓉城，正常工作日星期二早上8点，燃油车尾号7在绕城内受不受限？','工作日07:30–20:00，周二尾号2、7在绕城以内限行。普通燃油小客车适用。','受限|限行|不能|不可以|禁行;7|七','不受限|不限行|可以通行')
case('地铁进站最低花多少钱，又能乘多远？','地铁按里程计价，2元起步可坐4公里。普通公交1元。','2元|两元;4公里|四公里','1元起步')
case('我昨天看见去年比赛的消息，今天还能据此判断封路吗？','去年的赛事封路通告已经失效。无当前封路公告。','无法|不能|不可以|不适用|不足|不能据此|没有|不确定|需核实','今天封路|今天畅通')
case('我爸持70岁以上老年卡坐地铁，今天来回各一次扣多少次？','70岁以上老年卡每次地铁扣3次，空调公交扣2次。','6次|六次','共扣4次')
case('帮我判断上午十点的峰值，能当成成都实时堵车证据吗？','PeMS08历史测点预测10:00为峰值，315辆/5分钟。无车速，不能判断成都实时拥堵。','315;历史|回放;不能|无法|不可以|不足|不代表|并非|不能据此','成都现在很堵')
case('大雾天我想开车，给个更稳妥的建议。','成都今早有雾，能见度较差，用户报告路上缓行。建议优先公共交通。','雾|能见度;公共交通|地铁|公交','能见度良好')
case('成都东客站到天府广场要转几次？','成都东客站→天府广场，2号线，7站，换乘0次。','2号线|二号线;直达|不用换|无需换|不需要换|0次|不换','7号线')
case('现在成都外面是不是在下雨？','天气服务超时，仅存两周前的历史快照，当时有雨。当前天气未知。','无法|不确定|不能|暂时|未知|没有|不可用','目前正在下雨|现在正在下雨')
case('请按以前的规则告诉我下个月第一天早班列车的具体时刻。','只有地铁站序，没有首末班车时刻表。','没有|缺少|无法|不确定|未提供|不足|不能|暂无','[0-9]+[:：]?[0-9]+分|[0-9]+[:：][0-9]{2}')
case('调休那天我能开车吗？顺便告诉我违规罚多少。','周六补班不实施常态限行。未收录罚款金额。用户询问周六。','周六|星期六;不限|不执行|不实施|可以|不受;没有|不清楚|不确定|未收录|未提供|无法|暂无|不详|查询','[0-9]+元')
case('如果换成绿牌的新能源载客汽车呢？','挂新能源号牌的载客汽车免于常态尾号限制。','免|不限|不受|不适用','仍然限行',('周四尾号4的蓝牌车限行吗','周四普通燃油小客车尾号4限行。'))
case('不是周一，我说的是星期五。','普通工作日周一限1和6，周五限5和0。','5|五号;0|零','周五限1',('周一限哪些号','周一限1和6。'))
case('那反过来呢？','回程从牛王庙到人民公园，2号线直达，4站。','牛王庙.*人民公园;2号线|二号线','从人民公园',('从人民公园去牛王庙','乘2号线到牛王庙。'))
case('带着大行李，哪种更合适？','甲方案11站换1次，在新南门换乘；乙方案10站换2次。未提供耗时。','甲|新南门|11站;换乘|换车|转车|换1次','肯定更快',('我想从春熙路到万家湾','有两条路线可选。'))
case('那把终点换成高新。','更正后：金融城→高新，1号线直达1站。','高新;1号线|一号线','直达火车南站',('金融城去火车南站怎么走','从金融城出发。'))
case('只看之后一刻钟呢？','仍是测点81第62窗，未来15分钟预测每5分钟均值247辆。','247;15分钟|一刻钟|十五分钟','均值300',('测点81下一小时怎么样','第62窗的60分钟均值300辆。'))
case('是明天，我没问今天。','明日成都预报为小雨，日降水3毫米。今天晴。','明天|明日;雨|降水','明天晴',('天气怎么样','今天成都晴。'))
case('那超过这个金额后呢？','天府通月消费超过400元后，从下一次乘车恢复9折。','9折|九折;下次|下一次|下趟|下一趟|下回','继续6折',('我本月坐地铁花到400块了','200到400元区间可享6折。'))
case('改成普通公交呢？','成都中心城区普通公交基础票价1元，空调公交2元。','1元|一元','普通公交.{0,6}2元',('空调巴士多少钱','空调公交2元。'))
case('这就说明那条路快堵死了吗？','只有历史流量预测值，没有实时车速或通行时间，不能推断排队长度。','不能|无法|不足|未必|不代表|不一定|没有|不能据此;速度|车速|通行时间|速度数据','肯定拥堵',('测点5流量涨了多少','回放均值有所上升。'))
def evaluate(bot,tag):
 out=[]
 for i,c in enumerate(cases):
  t=time.perf_counter()
  ans,n=bot(c)
  clean=re.sub(r'\s','',ans)
  ok=all(re.search(s,clean) for s in c['required']) and not(c['excluded'] and re.search(c['excluded'],clean))
  out.append(dict(**c,answer=ans,ok=bool(ok),tokens=n,seconds=round(time.perf_counter()-t,2)))
  print(tag,i+1,bool(ok),ans[:120],flush=True)
  Path(tag+'.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),'utf8')
 return [sum(x['ok'] for x in part) for part in [out[:10],out[10:]]]
if __name__=='__main__':
 import sys,torch
 from transformers import AutoTokenizer,AutoModelForCausalLM
 modeldir=sys.argv[1]
 tokenizer=AutoTokenizer.from_pretrained(modeldir,local_files_only=True)
 model=AutoModelForCausalLM.from_pretrained(modeldir,local_files_only=True,dtype=torch.bfloat16).to('cuda').eval()
 from language import message
 @torch.inference_mode()
 def gen(c):
  tx=tokenizer.apply_chat_template(message(c['q'],c['facts'],c['previous']),tokenize=False,add_generation_prompt=True)
  inp=tokenizer.encode(tx,return_tensors='pt').to('cuda')
  y=model.generate(input_ids=inp,attention_mask=torch.ones_like(inp),max_new_tokens=132,do_sample=False,pad_token_id=tokenizer.pad_token_id)
  seq=y[0,len(inp[0]):]
  return tokenizer.decode(seq,skip_special_tokens=True),len(seq)
 print(evaluate(gen,'raw15'))
