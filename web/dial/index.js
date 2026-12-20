/*! PolyEmergence field dial · Three.js r180 · MIT · /licenses/three.txt */
import { TAU, wrap, nearest, angleDelta, labelPosition } from "./motion.js";

const grid = document.querySelector("#field-grid");
const hero = document.querySelector(".hero-stage");
if (grid && hero && /^\/(zh|en)\/(?:index\.html)?$/.test(location.pathname) &&
    !new URLSearchParams(location.search).has("field") && window.ResizeObserver && window.IntersectionObserver) {
  try { mount(); } catch (error) {
    hero.classList.remove("pd-ready");
    console.warn("Field index available in list view.",error);
  }
}

function mount(){
  const zh=document.documentElement.lang.startsWith("zh");
  const t=zh?{
    browse:"旋转选择领域",go:"阅读简报",prev:"上一领域",next:"下一领域",pause:"暂停旋转",play:"自动旋转",
    hint:"拖动旋转 · 点选领域",help:"可用左右方向键切换，按回车阅读简报。",count:"领域",hours:"近 48 小时",
  }:{
    browse:"Choose a field",go:"Read brief",prev:"Previous field",next:"Next field",pause:"Pause rotation",play:"Start rotation",
    hint:"Drag to rotate · Tap a field",help:"Use left or right arrows to change field and Enter to read.",count:"Field",hours:"Past 48h",
  };
  const copy=hero.querySelector(".hero-copy");
  const icon=(paths)=>`<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="${paths}"/></svg>`;
  const right=icon("M5 12h14m-6-6 6 6-6 6"),left=icon("M19 12H5m6-6-6 6 6 6");
  const pauseIcon=icon("M9 6v12m6-12v12"), playIcon=icon("M7.5 5 18 12 7.5 19Z");
  const fieldInfo=document.createElement("div");
  fieldInfo.className="pd-info";
  fieldInfo.innerHTML=`<div class="pd-caption"><span>${t.count} <b class="pd-number"></b> <i>/</i> <span class="pd-total"></span></span>
    <span class="pd-meta"></span></div>
    <h2 class="pd-title" aria-live="off" aria-atomic="true"><a></a></h2>
    <div class="pd-controls">
      <a class="pd-enter">${t.go} ${icon("M6 18 18 6M7 6h11v11")}</a>
      <button type="button" class="pd-prev" aria-label="${t.prev}" title="${t.prev}">${left}</button>
      <button type="button" class="pd-next" aria-label="${t.next}" title="${t.next}">${right}</button>
      <button type="button" class="pd-play"></button>
    </div>`;
  const wheel=document.createElement("div");
  wheel.className="pd-wheel";
  wheel.setAttribute("role","group");
  wheel.setAttribute("aria-label",t.browse);
  wheel.innerHTML=`<div class="pd-instrument" aria-hidden="true">
    <div class="pd-scale"></div><div class="pd-dashes"></div><div class="pd-bezel"></div>
    <div class="pd-scene"></div>
  </div>
  <div class="pd-targets"></div>
  <span class="pd-hint" aria-hidden="true">${icon("M2 12h20M7 7l-5 5 5 5M17 7l5 5-5 5")} ${t.hint}</span>
  <span id="pd-help" class="pd-help">${t.help}</span>`;
  const get=sel=>fieldInfo.querySelector(sel)||wheel.querySelector(sel);
  const targets=get(".pd-targets"),instrument=get(".pd-instrument"),scale=get(".pd-scale");
  const title=get(".pd-title"),enter=get(".pd-enter"),play=get(".pd-play");
  const motion=matchMedia("(prefers-reduced-motion: reduce)");
  const pad=n=>String(n).padStart(2,"0");
  let fields=[],selected=0,position=0,target=0,grab=null;
  let width=0,height=0,radius=0,side=0,visible=true;
  let timer=0,clock=0,last=0,frame=0,rotating=!motion.matches,dirty=true;
  let preventClick=false,draw,loading=false;
  let restoreId="";
  try {
    const transfer=JSON.parse(sessionStorage.getItem("pe-dial-locale") || "null");
    sessionStorage.removeItem("pe-dial-locale");
    if(transfer?.locale===(zh?"zh":"en") && Date.now()-transfer.at<60000){
      restoreId=transfer.id;
      rotating=transfer.play && !motion.matches;
    } else if(history.state?.peDial) {
      restoreId=history.state.peDial;
      rotating=false;
    }
  } catch {}
  for(const link of document.querySelectorAll("[data-locale-button]")){
    link.addEventListener("click",event=>{
      if(!fields.length||event.metaKey||event.ctrlKey||event.shiftKey||event.altKey)return;
      try {
        sessionStorage.setItem("pe-dial-locale",JSON.stringify({
          locale:link.dataset.localeButton,id:fields[selected].id,play:rotating,at:Date.now()
        }));
      } catch {}
    });
  }
  function remember(){
    try {
      history.replaceState({...history.state,peDial:fields[selected].id},"");
    }catch{}
  }
  function setPlaying(enabled) {
    rotating=enabled;
    timer=0;
    play.innerHTML=enabled?pauseIcon:playIcon;
    play.title=enabled?t.pause:t.play;
    play.setAttribute("aria-label",play.title);
    play.classList.toggle("pd-paused",!enabled);
    title.setAttribute("aria-live",enabled?"off":"polite");
    redraw();
  }
  function refreshSelection(){
    const item=fields[selected];
    get(".pd-number").textContent=pad(selected+1);
    get(".pd-total").textContent=pad(fields.length);
    const name=title.firstElementChild;
    name.href=enter.href=item.href;
    if(name.textContent!==item.label)name.textContent=item.label;
    enter.setAttribute("aria-label",t.go+" · "+item.label);
    get(".pd-meta").textContent=item.count ? item.count+"  ·  "+t.hours : t.hours;
    title.classList.toggle("pd-long",item.label.length>(zh?11:26));
    fields.forEach((field,index)=>{
      const current=index===selected;
      field.btn.setAttribute("aria-pressed",String(current));
      field.btn.tabIndex=current?0:-1;
    });
    dirty=true;
  }
  function select(index, manual=true) {
    if(!fields.length)return;
    if(manual)setPlaying(false);
    target=nearest(index,position,fields.length);
    selected=wrap(target,fields.length);
    if(motion.matches&&!rotating)position=target;
    refreshSelection();
    if(manual)remember();
    redraw();
  }
  function measure(){
    const box=wheel.getBoundingClientRect();
    if(!box.width||!box.height)return;
    width=box.width;height=box.height;
    const small=width<520;
    const compact=width<455;
    const limit=compact?60:Math.min(width*.174,150);
    targets.style.setProperty("--pd-max",limit+"px");
    for(const field of fields){
      // The full name remains in the heading, accessible name and field list.
      const abbreviated=compact&&!zh?{
        programmable_life:"Biotech",advanced_manufacturing:"Industry",
        climate_water_environment:"Climate",neurotechnology:"Neurotech"
      }[field.id]:"";
      field.btn.lastChild.textContent=abbreviated||field.short||field.label;
    }
    for(const field of fields){
      field.w=field.btn.offsetWidth;
      field.h=field.btn.offsetHeight;
    }
    const reserve=compact?(zh?65:66):small?95:Math.max(102,Math.min(150,width*.19));
    radius=Math.floor(Math.min(width*.5-reserve,height*.5-(small?40:56)));
    radius=Math.max(55,radius);
    instrument.style.width=2*radius+"px";
    side=1.69*radius;
    dirty=true;
    redraw();
  }
  function sync(){
    const old=fields[selected]?.id||restoreId;
    const items=[...grid.querySelectorAll("a.field-card")].map(a=>({
      id:a.dataset.domain||a.pathname.split("/")[3],href:a.href,
      label:a.querySelector(".field-label-full")?.textContent.trim(),
      short:a.querySelector(".field-label-short")?.textContent.trim(),
      count:a.querySelector(".field-card-meta>span")?.textContent.trim()
    })).filter(d=>d.id&&d.label);
    if(items.length<2){hero.classList.remove("pd-ready");return;}
    const same=items.length===fields.length && items.every((d,i)=>d.id===fields[i].id);
    if(!same) {
      targets.replaceChildren();
      const ticks=items.length*15;
      const marks=Array.from({length:ticks},(_,i)=>{
        const a=i*TAU/ticks,c=Math.cos(a),s=Math.sin(a);
        const len=i%15===0?28:i%5===0?19:9;
        return `M${(500+s*477).toFixed(1)} ${(500-c*477).toFixed(1)}l${(-s*len).toFixed(1)} ${(c*len).toFixed(1)}`;
      });
      scale.innerHTML=`<svg viewBox="0 0 1000 1000" fill="none" stroke="currentColor" stroke-width="2.2"><path d="${marks.join("")}"/></svg>`;
      selected=Math.max(0,items.findIndex(item=>item.id===old));
      target=selected;
      position=(!old && rotating)?selected-1.25:selected;
    }
    items.forEach((item,index)=>{
      const btn=same?fields[index].btn:document.createElement("button");
      if(!same){
        btn.type="button";
        btn.className="pd-point";
        btn.innerHTML='<i aria-hidden="true"></i><span></span>';
        btn.setAttribute("aria-describedby","pd-help");
        btn.addEventListener("click",()=>{
          if(selected===index) {remember();location.assign(fields[index].href);return;}
          select(index);
        });
        targets.append(btn);
      }
      btn.dataset.fieldId=item.id;
      btn.setAttribute("aria-label",item.label);
      item.btn=btn;
    });
    fields=items;
    hero.classList.add("pd-ready");
    refreshSelection();
    measure();
  }
  function layout(){
    const angle=TAU/fields.length;
    scale.style.transform=`rotate(${-position*angle}rad)`;
    for(let i=0;i<fields.length;++i){
      const {btn,w,h}=fields[i];
      const {lx,ly,dx,dy}=labelPosition((i-position)*angle,radius,width,height,w,h);
      btn.style.transform=`translate(-50%,-50%) translate(${lx.toFixed(2)}px,${ly.toFixed(2)}px)`;
      btn.firstElementChild.style.transform=`translate(-50%,-50%) translate(${dx.toFixed(2)}px,${dy.toFixed(2)}px)`;
    }
  }
  function redraw(){
    dirty=true;
    schedule();
  }
  function schedule(){
    if(!frame&&visible&&!document.hidden&&width&&fields.length)frame=requestAnimationFrame(tick);
  }
  function tick(now){
    frame=0;
    if(!visible||document.hidden||!width||!fields.length)return;
    const active=rotating&&!grab;
    const dt=last?Math.min((now-last)*.001,.065):0;
    const moving=Math.abs(target-position)>.0005&&!grab;
    // Keep a steady low power rate while the visitor reads. Use full display
    // cadence for the short index movement and direct manipulation.
    if(!moving&&!dirty&&dt<.031){schedule();return;}
    last=now;
    if(active) {
      clock+=dt;
      if(!hero.querySelector(".pd-point:hover, .pd-scene:hover, .pd-enter:hover, .pd-title a:hover"))timer+=dt;
      if(timer>6.8){timer=0;select(selected+1,false);}
    }
    if(!grab){
      position+=(target-position)*(1-Math.exp(-dt*7.7));
      if(Math.abs(position-target)<.0005)position=target;
    }
    if(moving||dirty||grab||position!==target)layout();
    const id=grab?wrap(Math.round(position),fields.length):selected;
    const diff=Math.max(-1,Math.min(1,target-position));
    if(draw) {
      try{draw(fields[id].id,clock,diff,side);}
      catch{draw=null;get(".pd-scene").classList.add("pd-no-scene");}
    }
    dirty=false;
    if(active||(!grab&&position!==target))schedule();
    else last=0;
  }
  function pointerDown(e) {
    if(!e.isPrimary||e.button!==0||grab||!width)return;
    const box=wheel.getBoundingClientRect();
    const cx=box.left+width/2,cy=box.top+height/2;
    const x=e.clientX-cx,y=e.clientY-cy;
    preventClick=false;
    grab={id:e.pointerId,cx,cy,x,y,phase:Math.atan2(y,x),start:position,
      linear:Math.hypot(x,y)<radius*.68,dragged:false};
  }
  function pointerMove(e) {
    if(!grab||grab.id!==e.pointerId)return;
    const x=e.clientX-grab.cx,y=e.clientY-grab.cy;
    if(!grab.dragged){
      if(Math.hypot(x-grab.x,y-grab.y)<7)return;
      grab.dragged=true;
      wheel.setPointerCapture(e.pointerId);
      wheel.classList.add("pd-dragging");
      setPlaying(false);
    }
    const angle=Math.atan2(y,x);
    if(grab.linear)position=grab.start-(x-grab.x)/Math.max(48,radius*.53);
    else position-=angleDelta(grab.phase,angle)*fields.length/TAU;
    grab.phase=angle;target=position;
    const nearestIndex=wrap(Math.round(position),fields.length);
    if(nearestIndex!==selected){selected=nearestIndex;refreshSelection();}
    redraw();
  }
  function release(e) {
    if(!grab||grab.id!==e.pointerId)return;
    const drag=grab;
    grab=null;
    wheel.classList.remove("pd-dragging");
    if(drag.dragged) {
      preventClick=true;
      select(Math.round(position));
    }else redraw();
  }
  get(".pd-prev").addEventListener("click",()=>select(selected-1));
  get(".pd-next").addEventListener("click",()=>select(selected+1));
  play.addEventListener("click",()=>setPlaying(!rotating));
  for (const link of [enter,title.firstElementChild])link.addEventListener("click",remember);
  wheel.addEventListener("click",e=>{
    if(preventClick && e.detail){e.preventDefault();e.stopPropagation();preventClick=false;return;}
    if(e.target.closest(".pd-scene")){remember();location.assign(enter.href);}
  },true);
  wheel.addEventListener("pointerdown",pointerDown);
  wheel.addEventListener("pointermove",pointerMove);
  for(const kind of ["pointerup","pointercancel","lostpointercapture"])wheel.addEventListener(kind,release);
  wheel.addEventListener("pointerleave",e=>{if(!grab?.dragged)release(e);});
  hero.addEventListener("keydown",e=>{
    if(e.altKey||e.metaKey||e.ctrlKey)return;
    const next={ArrowRight:selected+1,ArrowLeft:selected-1,ArrowUp:selected-1,ArrowDown:selected+1,Home:0,End:fields.length-1}[e.key];
    if(!Number.isInteger(next))return;
    e.preventDefault();
    select(next);
    if(wheel.contains(e.target))fields[selected].btn.focus({preventScroll:true});
  });
  hero.addEventListener("focusin",e=>{
    if(e.target!==play&&e.target.matches(":focus-visible"))setPlaying(false);
  });
  hero.addEventListener("pointerover",e=>{
    if(e.target.closest(".pd-point,.pd-scene,.pd-enter,.pd-title a"))timer=0;
  });
  motion.addEventListener?.("change",()=>setPlaying(!motion.matches));
  document.addEventListener("visibilitychange",()=>{last=0;redraw();});
  // app.js refreshes the existing links and their live counts. Do not keep
  // references to a previous render or choose a field on the reader's behalf.
  hero.append(wheel);
  copy.querySelector(".update-line").before(fieldInfo);
  setPlaying(rotating);
  sync();
  new MutationObserver(sync).observe(grid,{childList:true});
  new ResizeObserver(measure).observe(wheel);
  document.fonts?.ready.then(measure);
  new IntersectionObserver(async ([entry])=>{
    visible=entry.isIntersecting;
    if(!visible){last=0;return;}
    if(!loading) {
      loading=true;
      try {
        const {makeStage}=await import("./stage.js");
        draw=makeStage(get(".pd-scene"),redraw);
      }
      catch {get(".pd-scene").classList.add("pd-no-scene");}
    }
    redraw();
  }).observe(wheel);
}
