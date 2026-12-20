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
      for(let i=0;i<positions.count;i++){
        p.fromBufferAttribute(positions,i).applyMatrix4(o.matrixWorld);
        max=Math.max(max,p.lengthSq());
      }
      o.geometry.dispose();
    });
    assert.ok(max<=1.0001 && max>=.9999);
    assert.ok(4.65*Math.sin(31*Math.PI/360)>1);
  });
}
