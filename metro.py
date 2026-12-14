import csv,heapq
from collections import defaultdict
edges=defaultdict(list)
lines=defaultdict(set)
for file in ('ride_edges.csv','transfer_edges.csv'):
 with open(file,encoding='utf-8-sig') as fp:
  for a,b,la,lb,kind in list(csv.reader(fp))[1:]:
   lines[a].add(la);lines[b].add(lb)
   edges[a,la].append(((b,lb),kind));edges[b,lb].append(((a,la),kind))
names=sorted(set(lines)-{'天府站'})
def route(start,end,prefer='换乘少'):
 if start not in names or end not in names:raise ValueError('请从站名列表选择两个有效车站。可输入“天府广场”和“成都东客站”试试。')
 if start==end:raise ValueError('起终点相同，无需乘车。请更换一个站点。')
 seen=set()
 queue=[((0,0,0),(start,l),[]) for l in sorted(lines[start])]
 heapq.heapify(queue)
 while queue:
  cost,u,path=heapq.heappop(queue)
  if u in seen:continue
  seen.add(u)
  if u[0]==end:break
  for v,k in edges[u]:
   change=int(k!='ride')
   w=(change,1-change,int(k=='external'))
   if prefer=='站数少':w=(w[1],w[0],w[2])
   heapq.heappush(queue,(tuple(x+y for x,y in zip(cost,w)),v,path+[(u,v,k)]))
 else:raise ValueError('该站对暂时不连通。')
 legs=[];new='进站'
 for (a,la),(b,lb),k in path:
  if k!='ride':
   new='站外换乘' if k=='external' else '站内换乘'
   continue
  if not legs or legs[-1]['line']!=la:
   legs.append(dict(line=la,stops=[a],kind=new))
  legs[-1]['stops'].append(b)
 total=sum(len(r['stops'])-1 for r in legs)
 return dict(legs=legs,total=total,changes=sum(k!='ride' for a,b,k in path),prefer=prefer)
def plans(a,b):
 p,q=route(a,b),route(a,b,'站数少')
 if p['legs']==q['legs']:
  p['prefer']='换乘与站数均最少'
  return [p]
 return [p,q]
