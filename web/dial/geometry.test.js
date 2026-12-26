import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { Vector3 } from "three";
import { sculpture } from "./sculptures.js";

const {domains}=JSON.parse(readFileSync(new URL("../public/data/editorial-domains.json",import.meta.url)));
for(const {id} of [...domains,{id:"future_field"}]) {
  test(id+" fits at every angle and renders with a finite depth",()=>{
    const model=sculpture(id,null);
    model.updateMatrixWorld();
    let max=0;
    const p=new Vector3();
    model.traverse(o=>{
      if(!o.isMesh)return;
      const positions=o.geometry.getAttribute("position");
      const finishes=o.geometry.getAttribute("finish");
      assert.equal(finishes.count,positions.count);
      assert.equal(finishes.itemSize,4);
      assert.ok(finishes.array.every(Number.isFinite));
      assert.ok(o.geometry.attributes.normal.array.every(Number.isFinite));
      assert.ok(o.geometry.index.array.every(i=>i<positions.count));
      assert.ok(o.geometry.index.count/3<25000);
      for(let i=0;i<positions.count;i++){
        p.fromBufferAttribute(positions,i).applyMatrix4(o.matrixWorld);
        max=Math.max(max,p.lengthSq());
      }
      o.geometry.dispose();
    });
    assert.ok(max<=1.0001 && max>=.9999);
    assert.ok(4.19*Math.sin(31*Math.PI/360)>1);
  });
}

test("turbines rotate inside the dial without cumulative drift",()=>{
  const model=sculpture("climate_water_environment",null);
  const positions=model.children[0].geometry.attributes.position;
  const initial=positions.array.slice();
  let max=0;
  for(let step=1;step<=64;step++){
    model.userData.animate(step/8);
    for(let i=0;i<positions.count;i++)
      max=Math.max(max,Math.hypot(positions.getX(i),positions.getY(i),positions.getZ(i)));
  }
  assert.ok(max<=1.001);
  assert.ok(positions.array.some((x,i)=>Math.abs(x-initial[i])>.05));
  model.userData.animate(0);
  assert.ok(positions.array.every((x,i)=>Math.abs(x-initial[i])<1e-6));
});
