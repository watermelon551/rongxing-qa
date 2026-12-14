import { el, btn, icon, toast, tools } from './ui.js';

function disclosure(title, glyph, cls='') {
  const box=el('details',cls);
  const summary=el('summary','',title);
  if(glyph) summary.prepend(icon(glyph));
  summary.append(icon('chevron-down'));
  box.append(summary);
  return box;
}

const colors={1:'#176b9c',2:'#d6531d',3:'#ba3965',4:'#068767',5:'#80499e',6:'#995240',7:'#1586a2',8:'#719020',9:'#9c7b17',10:'#1a5795',13:'#a57329',17:'#699723',18:'#127a77',19:'#4678aa',27:'#594394',30:'#386157'};

function itinerary(r) {
  const card=el('div','result itinerary');
  const heading=el('h3','',r.summary);
  heading.prepend(icon('train-front'));
  const tabs=el('div','tabs'),timeline=el('div','timeline');
  function show(i) {
    Array.from(tabs.children).forEach((b,j)=>b.setAttribute('aria-pressed',String(i===j)));
    timeline.replaceChildren();
    const legs=r.plans[i].legs;
    for(const [j,leg] of legs.entries()) {
      const line=el('div','leg');
      line.style.setProperty('--line',colors[leg.line]||'#087768');
      const station=el('strong','',leg.stops[0]);
      station.append(el('small','',leg.kind));
      const stops=leg.stops.slice(1,-1);
      const info=el('div','legInfo');
      info.append(el('b','line',leg.line+' 号线'));
      const text='乘坐 '+(leg.stops.length-1)+' 站';
      if(stops.length) {
        const expand=disclosure(text,null,'stops');
        expand.append(el('p','',stops.join(' → ')));
        info.append(expand);
      } else info.append(text);
      line.append(station,info);
      timeline.append(line);
      if (j===legs.length-1 || legs[j+1].stops[0]!==leg.stops.at(-1)) {
        const end=el('div','leg dest');
        end.style.setProperty('--line',colors[leg.line]||'#087768');
        end.append(el('strong','',leg.stops.at(-1)));
        timeline.append(end);
      }
    }
  }
  r.plans.forEach((p,i)=>{
    const tab=btn('',null,()=>show(i));
    tab.append(el('strong','',(r.plans.length>1?'方案'+('甲乙'[i])+' · ':'')+p.prefer),el('span','',p.total+' 站  ·  '+(p.changes?'换乘 '+p.changes+' 次':'直达')));
    tabs.append(tab);
  });
  show(r.preferred||0);
  card.append(heading,tabs,timeline);
  return card;
}

function traffic(f) {
  const card=el('div','result traffic');
  const title=el('h3','','PeMS08 历史回放');
  title.prepend(icon('chart-no-axes-combined'));
  const legend=el('div','legend');
  legend.append(el('span','','预测'),el('span','','实测'),el('small','','平均绝对误差 '+f.mae+' 辆'));
  const chart=el('div','chart');
  chart.tabIndex=0;
  chart.setAttribute('role','slider');
  chart.setAttribute('aria-label','车流量对比，用左右方向键查看每 5 分钟数值');
  const n=f.labels.length;
  chart.setAttribute('aria-valuemin',1);
  chart.setAttribute('aria-valuemax',n);
  const values=[...f.pred,...f.actual], min=Math.min(...values),max=Math.max(...values);
  const step=Math.max(1,Math.ceil((max-min)/3));
  const low=Math.max(0,Math.floor(min-step/2));
  const high=low+4*step;
  const y=v=>100*(high-v)/(high-low),x=i=>100*i/(n-1);
  for(let i=0;i<=4;i++) {
    const grid=el('div','gridline');
    grid.style.top=i*25+'%';
    grid.append(el('span','',high-i*step));
    chart.append(grid);
  }
  const svg=document.createElementNS('http://www.w3.org/2000/svg','svg');
  svg.setAttribute('viewBox','0 0 100 100');
  svg.setAttribute('preserveAspectRatio','none');
  for(const series of [f.pred,f.actual]) {
    const curve=document.createElementNS(svg.namespaceURI,'polyline');
    curve.setAttribute('points',series.map((v,i)=>x(i)+','+y(v)).join(' '));
    curve.setAttribute('vector-effect','non-scaling-stroke');
    svg.append(curve);
  }
  chart.append(svg);
  f.labels.forEach((t,i)=>{
    const tick=el('span','tick',t);
    tick.style.left=x(i)+'%';
    if(n>4 && i%Math.ceil(n/4)!==0 && i!==n-1) tick.classList.add('minor');
    if(n===6&&i===4) tick.classList.add('minor');
    chart.append(tick);
  });
  const line=el('div','probe'), a=el('i'),b=el('i'),read=el('div','reading');
  line.append(a,b);
  chart.append(line);
  let current=0;
  function readAt(i) {
    current=Math.max(0,Math.min(i,n-1));
    line.style.left=x(current)+'%';
    a.style.top=y(f.pred[current])+'%';
    b.style.top=y(f.actual[current])+'%';
    read.replaceChildren(el('b','',f.labels[current]),el('span','','预测 '+f.pred[current]+' 辆'),el('span','','实测 '+f.actual[current]+' 辆'));
    chart.setAttribute('aria-valuenow',current+1);
    chart.setAttribute('aria-valuetext',read.innerText);
  }
  chart.onpointermove=chart.onpointerdown=e=>{
    const rect=chart.getBoundingClientRect();
    readAt(Math.round((e.clientX-rect.left)/rect.width*(n-1)));
  };
  chart.onkeydown=e=>{
    const moves={ArrowLeft:current-1,ArrowRight:current+1,Home:0,End:n-1};
    if(Object.hasOwn(moves,e.key)){e.preventDefault();readAt(moves[e.key]);}
  };
  readAt(f.pred.indexOf(Math.max(...f.pred)));
  const detail=disclosure('逐时数据（辆 / 5 分钟）','list-ordered','data');
  const table=el('table');
  const row=(tag,...items)=>{
    const tr=el('tr');
    tr.append(...items.map(v=>el(tag,'',v)));
    table.append(tr);
  };
  row('th','时刻','预测','实测','绝对误差');
  f.labels.forEach((t,i)=>row('td',t,f.pred[i],f.actual[i],Math.abs(f.pred[i]-f.actual[i]).toFixed(1)));
  detail.append(table);
  card.append(title,el('p','muted',f.info),legend,chart,read,detail);
  return card;
}

function sources(r) {
  const box=disclosure('查看依据与来源（'+r.refs.length+'）','book-open','sources');
  for(const [label,url] of r.refs) {
    if(!/^https:\/\//i.test(url)) continue;
    const link=el('a','',label);
    Object.assign(link,{href:url,target:'_blank',rel:'noopener noreferrer'});
    link.append(icon('external-link'));
    box.append(link);
  }
  for(const e of r.evidence) box.append(el('b','',e.id+' · '+e.title),el('p','',e.text));
  if(r.trace) box.append(el('small','','BM25  '+r.trace.bm25.join(' / ')+'　 BGE  '+r.trace.bge.join(' / ')+'　 融合  '+r.trace.fusion.join(' / ')));
  return box;
}

export function result(r) {
  const block=el('article','reply');
  const head=el('div','byline');
  const logo=el('img');
  logo.src='/assets/logo.svg';
  logo.alt='';
  head.append(logo,el('strong','','蓉行'),el('span','',tools[r.mode][0]),el('small','','第 '+r.turn+' 轮'));
  block.append(head);
  if(r.weather) {
    const w=r.weather;
    const weather=el('div','weather'+(w.cache?' stale':''));
    const title=el('h3','',(w.cache?'历史快照 · ':'')+w.main);
    title.prepend(icon(w.cache?'triangle-alert':/雨|雷/.test(w.main)?'cloud-rain':'cloud-sun'));
    weather.append(title,el('p','',w.cache?'气象服务未提供最新数据，请稍后再查。':w.detail));
    block.append(weather);
  }
  const answer=el('div','answer');
  r.answer.split('**').forEach((part,i)=>answer.append(i%2?el('strong','',part):document.createTextNode(part)));
  block.append(answer);
  if(r.decision&&!r.plans) {
    const d=el('div','decision',r.decision);
    d.prepend(icon('shield-check'));
    block.append(d);
  }
  if(r.supplement) block.append(el('p','answer',r.supplement));
  if(r.plans) block.append(itinerary(r));
  if(r.flow) block.append(traffic(r.flow));
  if(r.notice) block.append(el('p','notice',r.notice));
  if(r.refs.length||r.evidence.length) block.append(sources(r));
  const meta=el('div','meta');
  const copy=btn('复制','copy',async()=>{
    const lines=[r.answer,r.decision,r.supplement,r.notice,...r.refs.map(([label,url])=>label+' '+url)];
    try {await navigator.clipboard.writeText(lines.filter(Boolean).join('\n'));toast('回答已复制');}
    catch {toast('无法访问剪贴板，请选中文字复制');}
  });
  meta.append(el('small','',(r.generated?r.model:'已拦截未核实的解释')+'  ·  '+(r.ms/1000).toFixed(1)+' 秒'),copy);
  block.append(meta);
  return block;
}
