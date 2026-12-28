// Three.js paths projected onto one canvas. Each field has a persistent
// endpoint. Packets move at a constant distance per second along each rail.
/*! Copyright 2010-2025 Three.js Authors · MIT · /licenses/three.txt */
import { CubicBezierCurve3 } from "three/src/extras/curves/CubicBezierCurve3.js";
import { Vector3 } from "three/src/math/Vector3.js";

const TAU = 2 * Math.PI;
const point = (x, y, z = 0) => new Vector3(x, y, z);
const fract = x => x - Math.floor(x);
const noise = n => fract(Math.sin(n * 78.233 + .745) * 43758.5453);
const orange = "#ff531e", white = "#dde3eb";

export function routes(count, width, height) {
  const h = height;
  const w = width;
  const paths = [];
  // A loose ribbon with several windings converges into a narrow throat,
  // then separates into one level output per row. All units are CSS pixels.
  for (let i = 0; i < count; ++i) {
    const lane = (i + .5) / count - .5;
    const end = h * lane;
    const phase = i * 2.399963229728653; // Golden angle keeps inputs distinct as fields are added.
    const entry = Math.sin(phase) * .335 * h;
    const depth = Math.cos(phase) * .15 * h;
    const center = point(w * .505, lane * .06 * h, 0);
    const input = new CubicBezierCurve3(
      point(-w * .04, entry, depth),
      point(.16*w, entry + depth * .66, depth * .35),
      point(.275*w, -entry * .8 + .065*h, -depth),
      center
    );
    const output = new CubicBezierCurve3(
      center,
      point(.694*w, lane * .14 * h, depth * .23),
      point(.726*w, end, 0),
      point(w, end)
    );
    const samples = [];
    let length = 0;
    for (let j = 0; j <= 120; j++) {
      const p = j < 60 ? input.getPoint(j/60) : output.getPoint((j-60)/60);
      const scale = 1 / (1 - p.z / (h*1.4));
      const x = p.x, y = h*.5 + p.y * scale;
      const prev = samples[j-1];
      if (prev) length += Math.hypot(x-prev.x, y-prev.y);
      samples.push({x, y, length, scale});
    }
    paths.push({samples, length});
  }
  return paths;
}

export function locate(path, progress) {
  const {samples, length} = path;
  const distance = Math.min(1, Math.max(0, progress)) * length;
  let lo = 0, hi = samples.length - 1;
  while (hi - lo > 1) {
    const mid = (hi+lo) >> 1;
    if (samples[mid].length <= distance) lo=mid;
    else hi=mid;
  }
  const a = samples[lo], b = samples[hi];
  const t = (distance - a.length)/(b.length-a.length);
  return {x:a.x+(b.x-a.x)*t, y:a.y+(b.y-a.y)*t, lo};
}

function stroke(ctx, samples, from, to) {
  ctx.beginPath();
  ctx.moveTo(from.x, from.y);
  for (let j=from.lo+1;j<=to.lo;j++) ctx.lineTo(samples[j].x, samples[j].y);
  ctx.lineTo(to.x,to.y);
  ctx.stroke();
}

function haze(ctx, x, y, w, h, strength) {
  ctx.save();
  ctx.translate(x,y);
  ctx.scale(w,h);
  const fill=ctx.createRadialGradient(0,0,0,0,0,1);
  fill.addColorStop(0,"#ff6826");
  fill.addColorStop(.32,"#ff551948");
  fill.addColorStop(1,"#ff440000");
  ctx.fillStyle=fill;
  ctx.globalAlpha=strength;
  ctx.fillRect(-1,-1,2,2);
  ctx.restore();
}

function backing(paths, width, height, ratio, selected) {
  const layer=document.createElement("canvas");
  layer.width=Math.round(width*ratio);
  layer.height=Math.round(height*ratio);
  const ctx=layer.getContext("2d");
  ctx.scale(ratio,ratio);
  const compact=width<320;
  const strands=compact?13:16;
  const band=Math.min(height*.082,width*.11);
  const core=width*.505;
  haze(ctx,core,height*.5,width*.34,band*3,.24);
  // Faint parallel fibres fan out in depth. The diffuse glow and tracks are
  // drawn just once per resize or selection, never rebuilt for each frame.
  ctx.globalCompositeOperation="lighter";
  for (let n=0;n<paths.length;n++){
    const path=paths[n];
    const active=n===selected;
    for (let k=0;k<strands;k++){
      const seed=37*n+k+1;
      const dy=(noise(seed)-.5)*band*2.6;
      const ripple=(noise(seed+59)-.5)*band;
      ctx.strokeStyle=active?orange:white;
      ctx.globalAlpha=active ? .075+noise(seed+3)*.17 : .024+noise(seed+3)*.055;
      ctx.lineWidth=compact ? .6 : .85;
      ctx.beginPath();
      for (let j=0;j<=120;j+=2){
        const {x,y,scale}=path.samples[j];
        const t=j/120;
        const spread=t<.5? .06+Math.pow(1-t*2,1.35) : .06*(2-2*t)+.07*Math.sin(t*TAU-Math.PI);
        const shift=spread*(dy+ripple*Math.sin(10*t+seed))*scale;
        ctx.lineTo(x,y+shift);
      }
      ctx.stroke();
    }
    ctx.lineWidth=active?1.5:.72;
    ctx.globalAlpha=active ? .85 : .23;
    stroke(ctx,path.samples,locate(path,0),locate(path,1));
    if(active){
      ctx.globalAlpha=.11;
      ctx.lineWidth=6;
      stroke(ctx,path.samples,locate(path,.44),locate(path,1));
    }
  }
  return layer;
}

// The input fibres overlap. Only the separated outputs get pointer targets.
export function hitRoute(tracks,x,y) {
  if(!tracks.length || x<tracks[0].samples[84].x)return -1;
  let result=-1, distance=13;
  for(let i=0;i<tracks.length;i++) {
    const samples=tracks[i].samples;
    for(let j=84;j<samples.length;j++) {
      const p=samples[j];
      const d=Math.hypot(x-p.x,y-p.y);
      if(d<distance){distance=d;result=i;}
    }
  }
  return result;
}

export function makeStage(container) {
  const canvas=document.createElement("canvas");
  const ctx=canvas.getContext("2d");
  if(!ctx)throw Error("Canvas unavailable");
  container.append(canvas);
  let w,h,ratio,tracks=[],base,current;
  let packets=[];
  function draw(selected,time,width,height,count) {
    const dpr=Math.min(window.devicePixelRatio||1,2);
    if(w!==width || h!==height || ratio!==dpr || tracks.length!==count) {
      w=width;h=height;ratio=dpr;
      canvas.width=Math.round(w*dpr);
      canvas.height=Math.round(h*dpr);
      tracks=routes(count,w,h);
      packets=tracks.map((path,i)=>Array.from({length:w<320?24:50},(_,j)=>{
        const seed=i*97+j;
        return {
          start:noise(seed),speed:(.135+.14*noise(seed+30))*w/path.length,
          lateral:(noise(seed+4)-.5)*Math.min(w*.21,h*.22),
          size:noise(seed+61),phase:noise(seed+43)*TAU
        };
      }));
      base=null;
    }
    if(!base||selected!==current){
      current=selected;
      base=backing(tracks,w,h,ratio,selected);
    }
    ctx.setTransform(1,0,0,1,0,0);
    ctx.clearRect(0,0,canvas.width,canvas.height);
    ctx.drawImage(base,0,0);
    ctx.save();
    ctx.scale(ratio,ratio);
    ctx.globalCompositeOperation="lighter";
    const core=w*.505;
    const beat=.5+.5*Math.sin(time*2.2);
    haze(ctx,core,h*.5,w*.12,h*.062,.20+.08*beat);
    for (let i=0;i<count;i++) {
      const track=tracks[i], active=i===selected;
      for (const packet of packets[i]){
        const t=fract(packet.start+time*packet.speed);
        const p=locate(track,t);
        const u=p.x/w;
        const spread=Math.pow(Math.max(0,1-2*u),1.16);
        const offset=spread*packet.lateral*(1+.22*Math.sin(time+packet.phase+u*12));
        const bright=packet.size>.91;
        const size=.5+packet.size*(w<320 ? .95 : 1.3);
        const hot=active||packet.phase<.93;
        ctx.globalAlpha=Math.min(1,Math.max(0,u*6))*(bright ? .98 : .22+packet.size*.46)
          * (u<.51||active?1:.38);
        ctx.fillStyle=hot?"#ff702e":white;
        ctx.fillRect(p.x,p.y+offset,size*(bright?2.6:1),size);
      }
      // Packet fronts and their graduated tails follow the actual curves.
      const pulses=active?5:2;
      for(let k=0;k<pulses;k++){
        const t=fract((k+.19)/pulses+noise(i+100)+time*(active ? .28 : .19)*w/track.length);
        const head=locate(track,t);
        const tail=locate(track,t-(active ? .13 : .053));
        const grad=ctx.createLinearGradient(tail.x,tail.y,head.x,head.y);
        grad.addColorStop(0,active?"#ff501000":"#c3c9cf00");
        grad.addColorStop(.82,active?orange:"#b9c4d1");
        grad.addColorStop(1,active?"#ffebbb":"#ffffff");
        ctx.globalAlpha=active?1:.65;
        ctx.lineWidth=active?2:1.1;
        ctx.strokeStyle=grad;
        stroke(ctx,track.samples,tail,head);
        ctx.fillStyle=active?"#ffcf99":white;
        const r=active?1.9:1.18;
        ctx.beginPath();ctx.arc(head.x,head.y,r,0,TAU);ctx.fill();
        if(active)haze(ctx,head.x,head.y,14,11,.72);
      }
    }
    ctx.restore();
  }
  draw.hit=(x,y)=>hitRoute(tracks,x,y);
  return draw;
}
