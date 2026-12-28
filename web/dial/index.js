/*! PolyEmergence data flow · Three.js r180 · MIT · /licenses/three.txt */
import { wrap } from "./motion.js";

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
    browse:"选择领域",go:"阅读简报",prev:"上一领域",next:"下一领域",pause:"暂停动画",play:"播放动画",
    hint:"左右滑动或点选领域",help:"可用左右方向键切换，按回车阅读简报。",count:"领域",hours:"近 48 小时",
  }:{
    browse:"Choose a field",go:"Read brief",prev:"Previous field",next:"Next field",pause:"Pause animation",play:"Play animation",
    hint:"Swipe or select a field",help:"Use left or right arrows to change field and Enter to read.",count:"Field",hours:"Past 48h",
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
  wheel.innerHTML=`<div class="pd-scene" aria-hidden="true"></div>
  <div class="pd-targets"></div>
  <span class="pd-hint" aria-hidden="true">${icon("M2 12h20M7 7l-5 5 5 5M17 7l5 5-5 5")} ${t.hint}</span>
  <span id="pd-help" class="pd-help">${t.help}</span>`;
  const get=sel=>fieldInfo.querySelector(sel)||wheel.querySelector(sel);
  const targets=get(".pd-targets"),scene=get(".pd-scene");
  const title=get(".pd-title"),enter=get(".pd-enter"),play=get(".pd-play");
  const motion=matchMedia("(prefers-reduced-motion: reduce)");
  const pad=n=>String(n).padStart(2,"0");
  let fields=[],selected=0,grab=null,cycling=true;
  let width=0,height=0,visible=false;
  let timer=0,clock=0,last=0,frame=0,playing=!motion.matches,dirty=true;
  let preventClick=false,draw,loading=false;
  let restoreId="";
  try {
    const transfer=JSON.parse(sessionStorage.getItem("pe-dial-locale") || "null");
    sessionStorage.removeItem("pe-dial-locale");
    if(transfer?.locale===(zh?"zh":"en") && Date.now()-transfer.at<60000){
      restoreId=transfer.id;
      playing=transfer.play && !motion.matches;
      cycling=transfer.cycling!==false;
    } else if(history.state?.peDial) {
      restoreId=history.state.peDial;
      cycling=false;
    }
  } catch {}
  for(const link of document.querySelectorAll("[data-locale-button]")){
    link.addEventListener("click",event=>{
      if(!fields.length||event.metaKey||event.ctrlKey||event.shiftKey||event.altKey)return;
      try {
        sessionStorage.setItem("pe-dial-locale",JSON.stringify({
          locale:link.dataset.localeButton,id:fields[selected].id,play:playing,cycling,at:Date.now()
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
    playing=enabled;
    timer=0;
    play.innerHTML=enabled?pauseIcon:playIcon;
    play.title=enabled?t.pause:t.play;
    play.setAttribute("aria-label",play.title);
    play.classList.toggle("pd-paused",!enabled);
    title.setAttribute("aria-live",enabled&&cycling?"off":"polite");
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
    if(manual){
      cycling=false;
      title.setAttribute("aria-live","polite");
    }
    selected=wrap(index,fields.length);
    refreshSelection();
    if(manual)remember();
    redraw();
  }
  function measure(){
    const box=scene.getBoundingClientRect();
    width=box.width;height=box.height;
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
      selected=Math.max(0,items.findIndex(item=>item.id===old));
      wheel.style.setProperty("--pd-rows",String(items.length));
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
      const label=btn.lastElementChild;
      const short=item.short||item.label;
      if(label.textContent!==short)label.textContent=short;
      btn.dataset.fieldId=item.id;
      btn.setAttribute("aria-label",item.label);
      item.btn=btn;
    });
    fields=items;
    hero.classList.add("pd-ready");
    refreshSelection();
    measure();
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
    const active=playing&&!grab;
    const dt=last?Math.min((now-last)*.001,.1):0;
    if(active&&!dirty&&dt<.031){schedule();return;}
    last=active?now:0;
    if(active){
      clock+=dt;
      if(cycling&&!hero.querySelector(".pd-point:hover,.pd-scene:hover,.pd-controls:hover,.pd-title a:hover"))timer+=dt;
      if(timer>6.8){timer=0;select(selected+1,false);}
    }
    if(draw && height){
      try {draw(selected,clock,width,height,fields.length);}
      catch {draw=null;scene.classList.add("pd-no-scene");}
    }
    dirty=false;
    if(active)schedule();
  }
  function pointerDown(e) {
    if(!e.isPrimary||e.button!==0||grab||!width)return;
    preventClick=false;
    grab={id:e.pointerId,x:e.clientX,y:e.clientY,start:selected,dragged:false};
  }
  function pointerMove(e) {
    if(!grab && draw && e.pointerType==="mouse" && scene.contains(e.target)){
      const box=scene.getBoundingClientRect();
      scene.style.cursor=draw.hit(e.clientX-box.left,e.clientY-box.top)>=0?"pointer":"ew-resize";
    }
    if(!grab||grab.id!==e.pointerId)return;
    const dx=e.clientX-grab.x;
    if(!grab.dragged){
      if(Math.abs(dx)<12||Math.abs(dx)<Math.abs(e.clientY-grab.y))return;
      grab.dragged=true;
      wheel.setPointerCapture(e.pointerId);
      wheel.classList.add("pd-dragging");
    }
    const next=wrap(grab.start-Math.round(dx/Math.max(50,width*.19)),fields.length);
    if(next!==selected)select(next);
  }
  function release(e) {
    if(!grab||grab.id!==e.pointerId)return;
    preventClick=grab.dragged;
    grab=null;
    wheel.classList.remove("pd-dragging");
    redraw();
  }
  get(".pd-prev").addEventListener("click",()=>select(selected-1));
  get(".pd-next").addEventListener("click",()=>select(selected+1));
  play.addEventListener("click",()=>setPlaying(!playing));
  for (const link of [enter,title.firstElementChild])link.addEventListener("click",remember);
  wheel.addEventListener("click",e=>{
    if(preventClick && e.detail){e.preventDefault();e.stopPropagation();preventClick=false;return;}
    if(draw && scene.contains(e.target)){
      const box=scene.getBoundingClientRect();
      const index=draw.hit(e.clientX-box.left,e.clientY-box.top);
      if(index>=0 && index<fields.length) select(index);
    }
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
    if(e.target!==play&&e.target.matches(":focus-visible"))cycling=false;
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
  setPlaying(playing);
  sync();
  new MutationObserver(sync).observe(grid,{childList:true});
  new ResizeObserver(measure).observe(scene);
  document.fonts?.ready.then(measure);
  new IntersectionObserver(async ([entry])=>{
    visible=entry.isIntersecting;
    if(!visible){last=0;return;}
    if(!loading) {
      loading=true;
      try {
        const {makeStage}=await import("./stage.js");
        draw=makeStage(scene);
      }
      catch {get(".pd-scene").classList.add("pd-no-scene");}
    }
    redraw();
  }).observe(wheel);
}
