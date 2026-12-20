export const TAU = Math.PI*2;
export const wrap = (index,n) => ((index%n)+n)%n;
export function nearest(index,position,n){
  return index+n*Math.round((position-index)/n);
}
export function angleDelta(from,to){
  return Math.atan2(Math.sin(to-from),Math.cos(to-from));
}
export function labelPosition(phase, r, width, height, labelW, labelH){
  const x=Math.sin(phase),y=-Math.cos(phase);
  const edge=Math.min(20,width*.028);
  const clamp=(value,limit)=>Math.min(limit,Math.max(-limit,value));
  const lx=clamp(x*(r+labelW*.5+edge),width*.5-labelW*.5-2);
  const ly=clamp(y*(r+labelH*.5+edge*.85),height*.5-labelH*.5-1);
  return {lx,ly,dx:r*x-lx,dy:r*y-ly};
}
