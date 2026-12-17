const $ = id => document.getElementById(id);
const canvas = document.querySelector('canvas');
const ctx = canvas.getContext('2d');
const palette = ['#bafaab','#ffb181','#95caff','#ead0ff','#f9df80','#83e1d3','#ffaabc','#c9dbef','#dcdca9','#dfc6ae','#a0d5bf','#e2b4da'];
const clock = t => new Date(Math.floor(t)*1000).toISOString().slice(11,19);
const pct = p => p.toFixed(1)+'%';
const gap = 120;
let race, frames, start, end, current, focusRunner, order, colors, last, animation, previous;
const seek=$('seek'), toggle=$('toggle');
function loadRace(index) {
  pause();
  race=meetings[index];
  focusRunner=null;
  frames=race.frames.map(([t,...odds])=>{
    const total=odds.reduce((sum,o)=>sum+1/o,0);
    return {t,odds,p:odds.map(o=>100/o/total)};
  });
  [...$('races').children].forEach((btn,i)=>btn.setAttribute('aria-pressed',i===index));
  $('post').textContent='Scheduled '+clock(race.end).slice(0,5);
  setWindow();
}
function setWindow(){
  pause();
  end=frames.at(-1).t;
  const duration=Number($('window').value);
  start=duration?Math.max(frames[0].t,end-duration):frames[0].t;
  seek.min=start;
  seek.max=end;
  const sample=frames.filter(f=>f.t>=start);
  const peaks=race.names.map((_,i)=>Math.max(...sample.map(f=>f.p[i])));
  order=peaks.map((_,i)=>i).sort((a,b)=>peaks[b]-peaks[a]);
  colors=peaks.map((_,i)=>palette[order.indexOf(i)]);
  $('note').textContent=sample.length+' observations · '+clock(start)+' – '+clock(end)+(race.end-end>120?' · Coverage ends early':'');
  previous=undefined;
  const point=start+(end-start)*0.69;
  update(frames.find(row=>row.t>=point).t,true);
  icon(false);
}
function draw(){
  const w=canvas.clientWidth,h=canvas.clientHeight,dpr=window.devicePixelRatio||1;
  if(canvas.width!==Math.round(w*dpr)||canvas.height!==Math.round(h*dpr)){
    canvas.width=Math.round(w*dpr);canvas.height=Math.round(h*dpr);
  }
  ctx.setTransform(dpr,0,0,dpr,0,0);
  ctx.clearRect(0,0,w,h);
  const l=34,r=w-6,top=12,b=h-30;
  const x=t=>l+(r-l)*(t-start)/(end-start);
  const visible=frames.filter((f,i)=>f.t>=start||frames[i+1]?.t>=start);
  const max=5*Math.ceil(Math.max(...visible.map(f=>Math.max(...f.p)))/5);
  const y=v=>b-(b-top)*v/max;
  ctx.font='11px Arial';
  ctx.fillStyle='#adc4ba';
  ctx.textAlign='left';
  for(let v=0;v<=max;v+=max>30?10:5){
    ctx.fillText(v+'%',0,y(v)+4);
    ctx.fillStyle='#ffffff1c';ctx.fillRect(l,y(v),r-l,1);ctx.fillStyle='#adc4ba';
  }
  const ticks=w<480?3:5;
  for(let i=0;i<=ticks;i++){
    const t=start+(end-start)*i/ticks;
    ctx.textAlign=i===0?'left':i===ticks?'right':'center';
    ctx.fillText(clock(Math.round(t/60)*60).slice(0,5),x(t),h-6);
  }
  ctx.save();ctx.beginPath();ctx.rect(l-1,0,r-l+6,b+1);ctx.clip();
  for(let j=1;j<visible.length;j++){
    const a=visible[j-1].t,z=visible[j].t;
    if(z-a>gap){
      ctx.fillStyle='#ffffff15';ctx.fillRect(x(a),top,x(z)-x(a),b-top);
      if(x(z)-x(a)>58){ctx.textAlign='center';ctx.fillStyle='#c4d4cb';ctx.fillText('No data',x((z+a)/2),h/2)}
    }
  }
  const highlight=focusRunner===null?order.slice(0,4):[focusRunner];
  for(const i of [...order.filter(n=>!highlight.includes(n)),...highlight]){
    const bold=highlight.includes(i);
    ctx.strokeStyle=colors[i];ctx.lineWidth=bold?2:1.1;
    const path=new Path2D();
    visible.forEach((f,j)=>{
      const prev=visible[j-1];
      if(!prev||f.t-prev.t>gap)path.moveTo(x(f.t),y(f.p[i]));
      else {path.lineTo(x(f.t),y(prev.p[i]));path.lineTo(x(f.t),y(f.p[i]));}
    });
    ctx.globalAlpha=bold ? .26 : .09;
    ctx.stroke(path);
    ctx.save();ctx.beginPath();
    ctx.rect(l-1,0,x(current)-l+1,h);ctx.clip();
    ctx.globalAlpha=bold ? 1 : .27;
    ctx.stroke(path);ctx.restore();
  }
  ctx.globalAlpha=1;ctx.fillStyle='#ffffff88';ctx.fillRect(x(current),top,1,b-top);
  if(previous)for(const i of highlight){
    ctx.beginPath();ctx.arc(x(current),y(previous.p[i]),4,0,2*Math.PI);
    ctx.fillStyle=colors[i];ctx.fill();ctx.strokeStyle='#0c302a';ctx.lineWidth=1.5;ctx.stroke();
  }
  ctx.restore();
}
function update(t,force=false){
  current=Math.min(end,Math.max(start,t));
  seek.value=current;
  $('clock').textContent=clock(current);
  seek.setAttribute('aria-valuetext',clock(current)+' HKT');
  let f=frames.findLast(row=>row.t<=current);
  const next=frames[frames.indexOf(f)+1];
  if(next&&next.t-f.t>gap&&current>f.t+.001) f=null;
  if(force||f!==previous){
    previous=f;
    const rank=f?[...order].sort((a,b)=>f.odds[a]-f.odds[b]||a-b):order;
    const winners=f?rank.filter(i=>f.odds[i]===f.odds[rank[0]]):[];
    $('leader').textContent=!f?'Observation gap':winners.length>1?'Tied for first · '+pct(f.p[rank[0]]):race.names[rank[0]]+' · '+pct(f.p[rank[0]]);
    $('stamp').textContent=f?'Observed '+clock(f.t):'No observation';
    const labels=focusRunner===null?order.slice(0,4):[focusRunner];
    $('legend').innerHTML=labels.map(i=>'<span><i style="--c:'+colors[i]+'"></i>'+race.names[i]+'</span>').join('');
    const active=document.activeElement?.dataset.runner;
    $('rows').replaceChildren(...rank.map(i=>{
      const btn=document.createElement('button');
      btn.className='runner';btn.dataset.runner=i;
      btn.setAttribute('aria-pressed',focusRunner===i);
      btn.innerHTML='<b><small style="--c:'+colors[i]+'">'+(i+1)+'</small>'+race.names[i]+'</b><span>'+(f?f.odds[i].toFixed(1):'—')+'</span><strong>'+(f?pct(f.p[i]):'—')+'</strong>';
      btn.onclick=()=>{focusRunner=focusRunner===i?null:i;update(current,true)};
      return btn;
    }));
    if(active)document.querySelector('[data-runner="'+active+'"]')?.focus({preventScroll:true});
  }
  draw();
}
function icon(playing){
  toggle.setAttribute('aria-label',playing?'Pause':current===end?'Replay':'Play');
  toggle.innerHTML='<svg width="20" height="20" viewBox="0 0 20 20" fill="currentColor"><path d="'+(playing?'M4 3h4v14H4zM12 3h4v14h-4z':'M5 2L18 10L5 18Z')+'"/></svg>';
}
function pause(){cancelAnimationFrame(animation);animation=null;icon(false)}
function tick(now){
  update(current+(now-last)/1000*Number($('speed').value));
  last=now;
  if(current>=end)pause();else animation=requestAnimationFrame(tick);
}
toggle.onclick=()=>{
  if(animation)return pause();
  if(current>=end)update(start);
  icon(true);last=performance.now();animation=requestAnimationFrame(tick);
};
seek.onkeydown=e=>{
  if(!['ArrowRight','ArrowLeft'].includes(e.key))return;
  e.preventDefault();
  const target=e.key==='ArrowRight'?frames.find(f=>f.t>current+.0001):frames.findLast(f=>f.t<current-.0001);
  update(target?.t??current);pause();
};
seek.oninput=()=>{update(+seek.value);pause()};
function scrub(e){
  const bounds=canvas.getBoundingClientRect();
  update(start+(end-start)*(e.clientX-bounds.left-34)/(bounds.width-40));pause();
}
canvas.onpointerdown=e=>{canvas.setPointerCapture(e.pointerId);scrub(e)};
canvas.onpointermove=e=>{if(canvas.hasPointerCapture(e.pointerId))scrub(e)};
$('window').onchange=setWindow;
$('about').onclick=()=>{pause();document.querySelector('dialog').showModal()};
$('close').onclick=()=>document.querySelector('dialog').close();
meetings.forEach((_,i)=>{
  const btn=document.createElement('button');
  btn.textContent=i+1;btn.setAttribute('aria-label','Race '+(i+1));
  btn.onclick=()=>loadRace(i);$('races').append(btn);
});
loadRace(8);
new ResizeObserver(draw).observe(canvas);
document.addEventListener('visibilitychange',()=>{if(document.hidden)pause()});
