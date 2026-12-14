import { $, el, btn, icon, toast, tools, modes, entry, dialog, close } from './ui.js';
import { result } from './results.js';
import { form } from './forms.js';

const key='rongxing:v1';
const mobile=matchMedia('(max-width: 800px)');
const scroll=$('#scroll'), q=$('#q'), chat=$('#chat');
let data={active:null,items:[]}, busy=false, meta, page=0;
try {data=JSON.parse(sessionStorage.getItem(key))||data;} catch {}
const current=()=>data.items.find(c=>c.id===data.active);
const last=()=>current()?.turns.at(-1)?.r;
function save() {
  try {sessionStorage.setItem(key,JSON.stringify(data));}
  catch {toast('浏览器存储不可用，刷新后可能丢失本次对话');}
}
const samples=[
 ['周三尾号8的燃油小客车能进绕城内吗？','从春熙路到万家湾，怎么坐地铁换乘少？','明天成都下雨吗，出门要带伞吗？'],
 ['温泉大道施工期间，小客车怎么绕行？','从天府广场到成都东客站坐几号线？','测点42第240窗，未来一小时车流量如何？'],
 ['周末调休补班，成都还限号吗？','路况拥堵，结合天气给我出行建议','天府通学生卡坐地铁有什么优惠？']
];
function examples() {
  $('#examples').replaceChildren(...samples[page].map(text=>{
    const b=btn(text,'message-square-text',()=>ask({q:text}),'example');
    b.append(icon('arrow-up-right'));
    return b;
  }));
}
function updateInput() {
  q.style.height='auto';
  q.style.height=Math.min(q.scrollHeight,112)+'px';
  $('#count').textContent=q.value.length?q.value.length+'/200':'';
  $('#send').disabled=busy||!q.value.trim();
}
function nav(open=false) {
  document.body.classList.toggle('open',open);
  $('#veil').hidden=!open;
  $('#side').inert=mobile.matches&&!open;
  $('main').inert=open;
  $('#toggle').setAttribute('aria-expanded',String(mobile.matches?open:!document.body.classList.contains('compact')));
  if(open) $('#hide').focus();
}
function activate(id) {
  if(busy) return toast('请等待本轮回答完成');
  data.active=id;
  q.value='';
  nav();
  save();
  render();
  updateInput();
  if(!mobile.matches) q.focus();
}
function discard(items) {
  if(busy) return toast('请等待本轮回答完成');
  const desc=el('p','muted','将清除当前标签页中的记录，并请求本地服务释放对应会话。此操作无法撤销。');
  dialog('删除'+items.length+' 条对话？',desc,btn('确认删除','trash-2',()=>{
    close();
    for(const item of items) {
      fetch('/reset',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({session:item.sid})}).catch(()=>toast('服务离线，服务器记录将在超时后失效'));
    }
    data.items=data.items.filter(c=>!items.includes(c));
    activate(current()?.id||null);
  },'primary red'));
}
function history() {
  const list=$('#history');
  list.replaceChildren();
  $('#clear').hidden=!data.items.length;
  if(!data.items.length) list.append(el('p','empty','还没有对话记录'));
  for(const item of data.items) {
    const row=el('div','record'+(item===current()?' active':''));
    const name=item.turns[0].q;
    const pick=btn('','message-square-text',()=>activate(item.id),'resume',name);
    pick.append(el('span','',name));
    row.append(pick,btn('','trash-2',()=>discard([item]),'icon remove','删除对话'));
    list.append(row);
  }
}
function bottom() {scroll.scrollTop=scroll.scrollHeight;}
function question(text) {return el('div','question',text);}
function followups(r) {
  const choices={
    A:/限|尾号/.test(r.decision||r.summary)?['那周四呢？','新能源车呢？','周末调休呢？']:['温泉大道怎么绕行？','今天限什么尾号？'],
    B:['明天天气呢？','结合天气给我出行建议'],
    C:['如果路况缓行呢？','明天怎么出行？'],
    D:r.plans?['带大件行李选哪条？','反过来呢？','沿途经过哪些站？']:['从春熙路出发','终点是天府广场'],
    E:['只看一刻钟呢？','换成测点80','和实测相比误差多大？'],
    F:['成都现在天气如何？','今天限什么尾号？']
  };
  const row=el('div','follow');
  choices[r.mode].forEach(t=>row.append(btn(t,null,()=>ask({q:t}),'chip')));
  return row;
}
function render() {
  history();
  const c=current();
  $('#landing').hidden=!!c;
  $('#topic').textContent=c?.turns[0].q||'出行助手';
  q.placeholder=c?'继续追问，或更改出行条件…':'想去哪儿？输入出行问题，或选择下方工具…';
  chat.hidden=!c;
  chat.replaceChildren();
  if(c) {
    for(const t of c.turns) chat.append(question(t.q),result(t.r));
    chat.append(followups(last()));
    bottom();
  } else scroll.scrollTop=0;
}
async function connect() {
  const status=$('#status');
  try {
    const response=await fetch('/meta',{cache:'no-store',signal:AbortSignal.timeout(6000)});
    const info=await response.json();
    if(!info.ready||!info.names?.length) throw Error();
    meta=info;
    status.className='online';
    status.textContent='本地模型在线';
  } catch {
    meta=null;
    status.className='offline';
    status.textContent='重新连接';
  }
}
function about() {
  const info=el('div','help');
  const entries=[
    ['本机推理',meta?meta.version+' + LoRA 生成回答，'+meta.rag+' 检索 '+meta.documents+' 条资料。模型会参考最近三轮问答与本次出行条件。':'服务离线。请先启动本地系统，再点击重新连接。'],
    ['对话与隐私','Enter 发送，Shift + Enter 换行。当前标签页最多保留 12 个对话，每个显示最近 30 轮。服务端空闲 30 分钟后会话过期。请勿输入完整车牌等敏感信息。'],
    ['成都出行','地铁按站数和换乘次数规划，未接入班次与耗时。天气来自 Open-Meteo，路况由你提供。交管和线网资料可在回答下方查阅。'],
    ['流量预测','ASTG-Former 对 PeMS08 历史数据做回放，展示每 5 分钟的预测与实测。请勿将其用于判断成都当前拥堵程度。']
  ];
  for(const [title,text] of entries) info.append(el('h3','',title),el('p','muted',text));
  dialog('关于蓉行问答',info);
}
async function tool(mode) {
  if(busy) return toast('请等待本轮回答完成');
  nav();
  if(!meta) await connect();
  if(!meta) return toast('未连接服务，请启动本地系统后重试');
  form(mode,meta.names,last(),ask);
}
async function stream(payload,stage) {
  const resp=await fetch('/stream',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload),signal:AbortSignal.timeout(180000)});
  if(!resp.ok) throw Error();
  const reader=resp.body.pipeThrough(new TextDecoderStream()).getReader();
  let buffer='';
  while(true) {
    const {done,value}=await reader.read();
    if(done) throw Error();
    buffer+=value;
    const lines=buffer.split('\n');
    buffer=lines.pop();
    for(const line of lines) {
      if(!line.trim()) continue;
      const event=JSON.parse(line);
      if(event.result) return event.result;
      if(event.stage) stage.textContent=event.stage;
    }
  }
}
async function ask(payload,fromInput=false) {
  if(busy||!payload.q.trim()) return;
  busy=true;
  if(fromInput) q.value='';
  updateInput();
  render();
  $('#landing').hidden=true;
  chat.hidden=false;
  chat.querySelector('.follow')?.remove();
  const pending=el('div','pending');
  const stage=el('span','','正在连接本地模型');
  pending.setAttribute('role','status');
  pending.append(icon('loader-circle'),stage);
  chat.append(question(payload.q),pending);
  bottom();
  let c=current();
  try {
    const r=await stream({...payload,session:c?.sid||''},stage);
    if(r.error) {
      const expired=/会话/.test(r.error);
      pending.className='problem';
      pending.replaceChildren(el('p','',r.error));
      pending.append(btn(expired?'新对话中编辑':'修改问题','square-pen',()=>{
        if(expired) activate(null); else render();
        q.value=payload.q;
        updateInput();
        q.focus();
      },'chip'));
      if(payload.mode) pending.append(btn('调整参数','settings-2',()=>tool(payload.mode),'chip'));
      pending.append(btn('返回',null,render,'chip'));
      bottom();
      return;
    }
    if(!c) c={id:crypto.randomUUID(),sid:r.session,turns:[]};
    delete r.session;
    c.turns.push({q:payload.q,r});
    c.turns=c.turns.slice(-30);
    data.items=[c,...data.items.filter(x=>x!==c)].slice(0,12);
    data.active=c.id;
    save();
    if(!meta) connect();
    render();
    const latest=chat.querySelectorAll('.question');
    scroll.scrollTop=Math.max(0,latest[latest.length-1].offsetTop-20);
  } catch {
    connect();
    pending.className='problem';
    pending.replaceChildren(el('p','','连接中断，未收到完整回答。请确认本地服务已启动。'),btn('重试','rotate-cw',()=>ask(payload),'chip'),btn('返回',null,render,'chip'));
    bottom();
  } finally {
    busy=false;
    updateInput();
  }
}

document.querySelectorAll('[data-icon]').forEach(n=>n.prepend(icon(n.dataset.icon)));
for(const mode of modes) {
  $('#tools').append(btn(tools[mode][0],tools[mode][1],()=>tool(mode)));
  if(mode!=='D') $('#cards').append(entry(mode,()=>tool(mode),'card'));
}
$('[data-tool="D"]').onclick=()=>tool('D');
$('#pick').onclick=()=>dialog('选择出行工具',...modes.map(m=>entry(m,()=>{close();tool(m);},'picker')));
$('#toggle').onclick=()=>{
  if(mobile.matches) nav(true);
  else {document.body.classList.toggle('compact');nav();}
};
$('#veil').onclick=$('#hide').onclick=()=>nav();
mobile.onchange=()=>nav();
document.addEventListener('keydown',e=>{
  if(e.key==='Escape'&&!$('dialog').open) nav();
});
$('#close').onclick=close;
$('dialog').onclick=e=>{if(e.target===$('dialog')) close();};
$('#clear').onclick=()=>discard(data.items);
$('#create').onclick=()=>activate(null);
$('#about').onclick=()=>{nav();about();};
$('#status').onclick=()=>meta?about():connect();
$('#cycle').onclick=()=>{page=(page+1)%samples.length;examples();};
$('#date').textContent=new Intl.DateTimeFormat('zh-CN',{timeZone:'Asia/Shanghai',month:'long',day:'numeric',weekday:'short'}).format(new Date()).replace('日周','日 · 周');
q.oninput=updateInput;
q.onkeydown=e=>{
  if(e.key==='Enter'&&!e.shiftKey&&!e.isComposing&&e.keyCode!==229) {
    e.preventDefault();
    $('#composer').requestSubmit();
  }
};
$('#composer').onsubmit=e=>{e.preventDefault();ask({q:q.value.trim()},true);};
nav();
connect();
examples();
render();
updateInput();
document.addEventListener('visibilitychange',()=>{if(!document.hidden) connect();});
