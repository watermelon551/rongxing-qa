export const $ = sel => document.querySelector(sel);
export const tools = {
  D: ['地铁路线','train-front','查询站点与换乘'],
  A: ['交管政策','traffic-cone','限行、施工与票价'],
  B: ['成都天气','cloud-sun','今天与明天的天气'],
  C: ['出行建议','compass','结合天气与路况'],
  E: ['流量预测','chart-no-axes-combined','历史车流回放'],
  F: ['出行助手','messages-square','']
};
export const modes = ['D','A','B','C','E'];
export function el(tag, cls='', text='') {
  const node = document.createElement(tag);
  if (cls) node.className = cls;
  node.textContent = text;
  return node;
}
export function icon(name) {
  const s = document.createElementNS('http://www.w3.org/2000/svg','svg');
  s.setAttribute('class','ico');
  s.setAttribute('aria-hidden','true');
  const use = document.createElementNS(s.namespaceURI,'use');
  use.setAttribute('href','/assets/icons.svg#'+name);
  s.append(use);
  return s;
}
export function btn(text, glyph, action, cls='', title='') {
  const b = el('button',cls,text);
  b.type = 'button';
  if (glyph) b.prepend(icon(glyph));
  if (title) { b.title = title; b.setAttribute('aria-label',title); }
  b.addEventListener('click', action);
  return b;
}
export function badge(mode) {
  const b = el('span','badge mode'+mode);
  b.append(icon(tools[mode][1]));
  return b;
}
let timer;
export function toast(msg) {
  const t = $('#toast');
  t.textContent = msg;
  t.hidden = false;
  clearTimeout(timer);
  timer = setTimeout(()=>t.hidden=true,3200);
}
export function dialog(title, ...content) {
  $('#dialogTitle').textContent = title;
  $('#body').replaceChildren(...content);
  $('dialog').showModal();
}
export const close = ()=>$('dialog').close();
export function entry(mode, action, cls) {
  const [name,,tip] = tools[mode];
  const b = btn('',null,action,cls);
  const group = el('div');
  group.append(el('strong','',name),el('small','',tip));
  b.append(badge(mode),group,icon(cls==='card'?'arrow-up-right':'chevron-right'));
  return b;
}
