"""独立交叉检查路线代价，模拟断网时的天气回退。"""
from metro import edges,names,lines,route
from weather import weather
import networkx as nx,json,random
from pathlib import Path
rng=random.Random(42)
pairs=[rng.sample(names,2) for _ in range(200)]
for pref in ('站数少','换乘少'):
 g=nx.Graph()
 for u,row in edges.items():
  for v,k in row:
   g.add_edge(u,v,weight=1 if (k=='ride')==(pref=='换乘少') else 1000)
 for a,b in pairs:
  oracle=nx.multi_source_dijkstra_path_length(g,[(a,l) for l in lines[a]])
  exp=min(oracle[b,l] for l in lines[b])
  got=route(a,b,pref)
  actual=1000*got['changes']+got['total'] if pref=='换乘少' else 1000*got['total']+got['changes']
  assert exp==actual,(a,b,got,exp)
w=weather('成都天气',offline=True)
assert w['cache']
result=dict(seed=42,sampled_pairs=len(pairs),checks=len(pairs)*2,weather_cache=w['cache'],snapshot=w['stamp'])
Path('audit.json').write_text(json.dumps(result))
print(result)
