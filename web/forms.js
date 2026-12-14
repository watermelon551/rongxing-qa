import { $, el, icon, btn, tools, dialog, close } from './ui.js';

function field(label, value, bounds) {
  const box = el('label','field',label);
  const input = el('input');
  input.required = true;
  input.autocomplete = 'off';
  input.value = value || '';
  if (bounds) {
    input.type='number';
    [input.min,input.max]=bounds;
  }
  box.append(input);
  return [box,input];
}

function stations(input, names) {
  const list = el('div','options');
  input.parentElement.after(list);
  input.placeholder='输入或选择车站';
  let index = -1;
  const choose = name => {
    input.value = name;
    input.setCustomValidity('');
    list.replaceChildren();
    input.blur();
  };
  function suggest() {
    input.setCustomValidity('');
    index = -1;
    const q = input.value.trim();
    const matched = names.filter(n=>n.includes(q)).sort((a,b)=>a.indexOf(q)-b.indexOf(q)).slice(0,7);
    list.replaceChildren(...matched.map(n=>btn(n,'map-pin',()=>choose(n))));
    if (!matched.length) list.append(el('small','','没有匹配车站，请检查站名'));
  }
  input.onfocus = ()=>{input.select();suggest();};
  input.oninput = suggest;
  input.onclick = suggest;
  input.onkeydown = e=>{
    if (e.isComposing) return;
    const options = list.querySelectorAll('button');
    if (!options.length) return;
    if (e.key==='Enter' && index>=0) {
      e.preventDefault();
      options[index].click();
    }
    if (['ArrowDown','ArrowUp'].includes(e.key)) {
      e.preventDefault();
      index=(index+(e.key==='ArrowDown'?1:-1)+options.length)%options.length;
      options.forEach((b,i)=>b.classList.toggle('chosen',i===index));
      options[index].scrollIntoView({block:'nearest'});
    }
  };
  list.onmousedown = e=>e.preventDefault();
  input.parentElement.parentElement.onfocusout = e=>{
    if (!list.contains(e.relatedTarget)) list.replaceChildren();
  };
}

function segment(title, values, initial) {
  const box=el('fieldset');
  box.append(el('legend','',title));
  const row=el('div','seg');
  for (const v of values) {
    const l=el('label','',v), radio=el('input');
    Object.assign(radio,{type:'radio',name:title,value:v,checked:v===initial});
    l.prepend(radio);
    row.append(l);
  }
  box.append(row);
  return [box,()=>row.querySelector(':checked').value];
}

export function form(mode, names, last, submit) {
  const form=el('form','params');
  const send=data=>{close();submit(data);};
  let pack, label;
  if (mode==='D') {
    const [start,end]=last?.od || ['春熙路','万家湾'];
    const [a,x]=field('起点站',start),[b,y]=field('终点站',end);
    const left=el('div','station'),right=el('div','station');
    left.append(a);
    right.append(b);
    stations(x,names);
    stations(y,names);
    const swap=btn('','arrow-left-right',()=>{
      [x.value,y.value]=[y.value,x.value];
      x.setCustomValidity('');y.setCustomValidity('');
    },'icon swap','交换起终点');
    const row=el('div','pair');
    row.append(left,swap,right);
    form.append(el('p','muted','覆盖 '+names.length+' 个车站，按换乘次数和站数比较方案。'), row);
    const hot=el('div','presets');
    for (const [from,to] of [['春熙路','万家湾'],['天府广场','成都东客站'],['宽窄巷子','火车南站']]) {
      if (names.includes(from)&&names.includes(to)) hot.append(btn(from+' → '+to,null,()=>{
        x.value=from;y.value=to;
        x.setCustomValidity('');y.setCustomValidity('');
      },'chip'));
    }
    form.append(hot);
    label='查询地铁路线';
    pack=()=>{
      for(const input of [x,y]) {
        if(!names.includes(input.value.trim())) {
          input.focus();
          input.setCustomValidity('请从列表选择有效车站');
          input.reportValidity();
          return;
        }
      }
      const start=x.value.trim(),end=y.value.trim();
      if(start===end) {
        y.focus();
        y.setCustomValidity('请更换终点站');
        y.reportValidity();
        return;
      }
      return {q:'从'+start+'到'+end+'怎么坐地铁？',start,end};
    };
  } else if(mode==='E') {
    const [sensor,windowId,horizon]=last?.params || [42,240,60];
    form.append(el('p','muted','选取 PeMS08 历史窗口，比较预测与实测流量。数据不代表成都实时路况。'));
    const [a,x]=field('测点编号（1–170）',sensor,[1,170]);
    const [b,y]=field('历史窗口（1–3566）',windowId,[1,3566]);
    const row=el('div','pair');
    row.append(a,b);
    const [group,minutes]=segment('预测时长',['15 分钟','30 分钟','60 分钟'],horizon+' 分钟');
    form.append(row,group);
    label='运行流量预测';
    pack=()=>({q:'预测测点'+x.value+'第'+y.value+'窗未来'+minutes()+'的车流量。',sensor:+x.value,window:+y.value,horizon:parseInt(minutes())});
  } else if(mode==='A') {
    form.append(el('p','muted','选择常见问题，或输入想查询的成都交管政策。'));
    for(const q of ['周三尾号8的燃油小客车能进绕城内吗？','新能源小客车怎么限行？','温泉大道施工怎么绕行？','天府通学生卡有什么优惠？']) {
      form.append(btn(q,'book-open',()=>send({mode,q}),'option'));
    }
    const [box,input]=field('自定义问题','');
    input.maxLength=200;
    input.placeholder='例如，周末补班会限行吗？';
    input.oninput=()=>input.setCustomValidity('');
    form.append(box);
    label='查询政策';
    pack=()=>{
      if(!input.value.trim()) {
        input.setCustomValidity('请输入有效问题');
        input.reportValidity();
        return;
      }
      return {q:input.value.trim()};
    };
  } else {
    const [day,when]=segment('出行日期',['今天','明天'],'今天');
    form.append(el('p','muted','气象数据来自 Open-Meteo 成都中心网格。'),day);
    if(mode==='B') {
      label='查询天气';
      pack=()=>({q:'成都'+when()+'天气怎样，需要带伞吗？'});
    } else {
      const [traffic,road]=segment('你观察到的路况',['未知','畅通','缓行','拥堵'],'未知');
      form.append(traffic);
      label='生成出行建议';
      pack=()=>({q:when()+'路况'+road()+'，请结合天气与限行给我出行建议。',road:road()});
    }
  }
  const go=el('button','primary',label);
  go.append(icon('arrow-right'));
  form.append(go);
  form.onsubmit=e=>{
    e.preventDefault();
    const data=pack();
    if(data) send({mode,...data});
  };
  dialog(tools[mode][0],form);
}
