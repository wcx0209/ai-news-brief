import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { routes, locate, hitRoute, makeStage } from "./stage.js";

const {domains}=JSON.parse(readFileSync(new URL("../public/data/editorial-domains.json",import.meta.url)));
const n=domains.length;

for(const [width,height,count] of [[148,374,n],[228,431,n],[578,508,n],[515,616,14]]) {
  test(`flow fits ${count} field buttons on ${width} × ${height}`,()=>{
    const tracks=routes(count,width,height);
    assert.equal(tracks.length,count);
    assert.equal(hitRoute(tracks,width*.51,height/2),-1);
    for(let i=0;i<count;i++){
      const route=tracks[i];
      let lastX=-Infinity;
      for(let j=0;j<=160;j++){
        const {x,y}=locate(route,j/160);
        assert.ok(x>lastX && x<=width && y>=0 && y<=height);
        lastX=x;
      }
      const end=locate(route,1);
      assert.equal(end.x,width);
      assert.ok(Math.abs(end.y-height*(i+.5)/count)<1e-7);
      assert.equal(hitRoute(tracks,width-3,end.y),i);
    }
  });
}

test("particles move with time, pause deterministically, and update on selection or resize",t=>{
  const frames=[];
  const gradient={addColorStop(){}};
  const ctx=new Proxy({arc:(x,y)=>frames.at(-1).push([x,y]),
    createLinearGradient:()=>gradient, createRadialGradient:()=>gradient},
    {get:(o,k)=>o[k]??(()=>{})});
  const canvas={getContext:()=>ctx};
  globalThis.window={devicePixelRatio:3};
  globalThis.document={createElement:()=>canvas};
  t.after(()=>{delete globalThis.window; delete globalThis.document;});
  const draw=makeStage({append(){}});
  for(const args of [[0,1],[0,1],[0,2],[1,2]]){
    frames.push([]);
    draw(...args,408,495,n);
  }
  assert.deepEqual(frames[0],frames[1]);
  assert.notDeepEqual(frames[1],frames[2]);
  assert.notDeepEqual(frames[2],frames[3]);
  assert.equal(canvas.width,816);
  draw(0,2,202,374,n);
  assert.equal(canvas.width,404);
  assert.equal(draw.hit(200,374*.5/n),0);
});
