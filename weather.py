import requests,json,re
from datetime import datetime
from pathlib import Path
url='https://api.open-meteo.com/v1/forecast?latitude=30.66&longitude=104.06&current=temperature_2m,precipitation,weather_code,wind_speed_10m&daily=weather_code,temperature_2m_max,temperature_2m_min,precipitation_sum&forecast_days=2&timezone=Asia%2FShanghai'
def weather(q,offline=False):
 path=Path('weather.json')
 cache=True
 try:
  if offline:raise OSError()
  res=requests.get(url,timeout=4)
  res.raise_for_status()
  data=res.json()
  assert data['current']['temperature_2m'] is not None and len(data['daily']['time'])==2
  if not all(k in data['daily'] for k in ('precipitation_sum','temperature_2m_max','temperature_2m_min','weather_code')):raise ValueError()
  tmp=path.with_suffix('.tmp');tmp.write_text(json.dumps(data),encoding='utf8');tmp.replace(path)
  cache=False
 except (OSError,ValueError,KeyError,AssertionError,TypeError,IndexError):
  if not path.exists():path=Path('fixtures/open-meteo.json')
  if not path.exists():raise ValueError('天气服务暂不可用，请稍后重试。')
  data=json.loads(path.read_text('utf8'))
 w,d=data['current'],data['daily']
 stamp=w['time'].replace('T',' ')
 if abs((datetime.now()-datetime.fromisoformat(stamp)).total_seconds())>7200:cache=True
 tomorrow=bool(re.search('明天|明早|明日|明儿',q))
 code=d['weather_code'][1] if tomorrow else w['weather_code']
 kind='晴' if code==0 else '少云' if code==1 else '多云' if code==2 else '阴' if code==3 else '雾' if code<=48 else '毛毛雨' if code<=57 else '雨' if code<=67 else '雪' if code<=77 else '阵雨' if code<=82 else '阵雪' if code<=86 else '雷暴'
 k=1 if tomorrow else 0
 main=f"{d['time'][k]}  ·  {kind}  ·  {d['temperature_2m_min'][k]}–{d['temperature_2m_max'][k]} °C" if tomorrow else f"成都  ·  {kind}  ·  {w['temperature_2m']} °C"
 detail=('' if tomorrow else f"近 15 分钟降水 {w['precipitation']} mm，风速 {w['wind_speed_10m']} km/h。")+f"{d['time'][k]} 预计全天降水 {d['precipitation_sum'][k]} mm，气温 {d['temperature_2m_min'][k]}–{d['temperature_2m_max'][k]} °C。"
 tip='降水可能拖慢步行和接驳，建议带伞，优先选择有遮蔽的进站口。' if code>=50 or d['precipitation_sum'][k]>.2 else '有雾时视线受限，可优先乘地铁。' if code>=45 else '预计降水较少，可考虑步行接驳，出发前再核对短时预报。'
 return dict(main=main,detail=detail,tip=tip,stamp=stamp,cache=cache)
