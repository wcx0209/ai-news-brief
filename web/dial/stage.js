import { PerspectiveCamera, Matrix4, Scene, ShaderMaterial, WebGLRenderer, DoubleSide } from "three";
import { sculpture } from "./sculptures.js";

// Fine, etched ribs follow each surface. Screen-space filtering keeps their
// width reasonable when the display scale or the viewing angle changes.
const vertexShader=`
varying vec3 surface;
varying vec3 normalView;
varying vec2 tex;
void main(){
  vec4 pos=modelViewMatrix*vec4(position,1.);
  surface=pos.xyz;
  normalView=normalMatrix*normal;
  tex=uv;
  gl_Position=projectionMatrix*pos;
}`;
const fragmentShader=`
varying vec3 surface;
varying vec3 normalView;
varying vec2 tex;
uniform float ribs;
uniform float metal;
void main(){
  vec3 N=normalize(normalView)*(gl_FrontFacing?1.:-1.);
  vec3 V=normalize(-surface);
  vec3 R=reflect(-V,N);
  float rim=pow(1.-clamp(dot(N,V),0.,1.),2.);
  float l=dot(N,normalize(vec3(-.4,.73,.55)))*.5+.5;
  float key=pow(max(0.,dot(R,normalize(vec3(-.55,.72,.45)))),8.);
  float gloss=pow(max(0.,1.-abs(R.x*.66+R.y*.5-.18)),11.);
  float bright=clamp(l*.93+key*.3+rim*.5+gloss*.15,0.,1.);
  vec3 ink=mix(vec3(.115,.024,.012),vec3(1.,.215,.022),smoothstep(.03,.78,bright));
  ink=mix(ink,vec3(1.,.61,.24),smoothstep(.78,1.14,bright));
  float wire=1.;
  if (ribs>0.) {
    float u=tex.x*ribs;
    float slope=max(.01,fwidth(u));
    wire=smoothstep(.31-min(slope*.45,.305),.31+min(slope*.45,.305),abs(fract(u)-.5));
    wire=mix(wire,.35,smoothstep(.46,1.15,slope));
    ink*=.34+.79*wire;
    ink+=vec3(.21,.06,.024)*wire;
  }
  ink+=vec3(.63,.27,.13)*rim+vec3(.30,.28,.19)*(key*.84+gloss*.45)*wire;
  vec3 silver=vec3(.96,.98,1.)*(.05+bright*.81+gloss*.23+key*.27)*(.47+.59*wire);
  gl_FragColor=vec4(mix(ink,silver,metal),1.);
}`;

// For browsers with hardware acceleration disabled reuse the same Three.js
// scene, camera and meshes. Draw depth-sorted sections in the 2D context.
function contourRenderer(canvas) {
  const ctx=canvas.getContext("2d");
  if (!ctx) throw Error("Canvas unavailable");
  const vp=new Matrix4(), m=new Matrix4();
  const cache = new WeakMap();
  function sections(mesh){
    const attr=mesh.geometry.attributes.position;
    const g=mesh.geometry;
    const p=g.parameters;
    const sphere=g.type==="SphereGeometry";
    const width=(g.type==="TorusGeometry"?p.tubularSegments:p.radialSegments||p.widthSegments)+1;
    const along=g.type==="TorusGeometry"||sphere;
    const count=along?width-1:p.tubularSegments;
    const rows=along?attr.count/width:width;
    const lines=[];
    const max=sphere?14:mesh.userData.ribs?130:22;
    for(let i=0;i<Math.min(max,count);i++) {
      const k=Math.floor(i*count/Math.min(max,count));
      const points=[];
      for(let j=0;j<rows;j++){
        const idx=along?j*width+k:k*width+j;
        points.push([attr.getX(idx),attr.getY(idx),attr.getZ(idx)]);
      }
      lines.push({points,xy:new Float32Array(points.length*2),metal:mesh.userData.metal>.45,
        thickness:!mesh.userData.ribs&&p.tube<.05?1.3:.96});
    }
    cache.set(mesh,lines);
    return lines;
  }
  return {
    draw(scene,cam){
      scene.updateMatrixWorld();
      cam.updateMatrixWorld();
      vp.multiplyMatrices(cam.projectionMatrix,cam.matrixWorldInverse);
      const half=canvas.width*.5;
      const contours=[];
      scene.traverseVisible(mesh=>{
        if(!mesh.isMesh)return;
        const mat=m.multiplyMatrices(vp,mesh.matrixWorld).elements;
        for(const line of cache.get(mesh)||sections(mesh)){
          let zSum=0, index=0;
          for(const [x,y,z] of line.points){
            const depth=mat[3]*x+mat[7]*y+mat[11]*z+mat[15];
            line.xy[index++]=half+half*(mat[0]*x+mat[4]*y+mat[8]*z+mat[12])/depth;
            line.xy[index++]=half-half*(mat[1]*x+mat[5]*y+mat[9]*z+mat[13])/depth;
            zSum+=depth;
          }
          line.depth=zSum/line.points.length;
          contours.push(line);
        }
      });
      contours.sort((a,b)=>b.depth-a.depth);
      ctx.clearRect(0,0,canvas.width,canvas.height);
      for(const {xy,depth,metal,thickness} of contours){
        ctx.beginPath();ctx.moveTo(xy[0],xy[1]);
        for(let j=2;j<xy.length;j+=2)ctx.lineTo(xy[j],xy[j+1]);
        const glow=Math.min(1,Math.max(.13,.64+(cam.position.z-depth)*.65));
        ctx.fillStyle=metal?"rgba(35,35,36,.28)":"rgba(46,13,3,.19)";
        ctx.fill();
        ctx.strokeStyle=metal?`rgba(245,245,245,${glow})`:`rgba(255,${48+glow*72},${glow*38},${glow})`;
        ctx.lineWidth=thickness*canvas.width/306;
        ctx.stroke();
      }
    }
  };
}

export function makeStage(container, redraw) {
  let canvas=document.createElement("canvas");
  const scene=new Scene();
  const camera=new PerspectiveCamera(31,1,.1,30);
  camera.position.z=4.65;
  const material=new ShaderMaterial({vertexShader,fragmentShader,
    uniforms:{metal:{value:0},ribs:{value:0}},side:DoubleSide});
  let renderer, model, id, lastSize;
  try {
    const context=canvas.getContext("webgl2",{alpha:true,antialias:true,powerPreference:"low-power"});
    if(!context)throw Error("No WebGL2");
    const gpu=new WebGLRenderer({canvas,context,alpha:true,antialias:true});
    gpu.setClearColor(0,0);
    renderer = {draw:(s,c)=>gpu.render(s,c),size:n=>gpu.setSize(n,n,false)};
    canvas.addEventListener("webglcontextrestored",redraw);
    canvas.addEventListener("webglcontextlost",event=>{
      event.preventDefault();
      const fallback=document.createElement("canvas");
      canvas.replaceWith(fallback);
      canvas=fallback;
      renderer=contourRenderer(canvas);
      lastSize=0;
      redraw();
    },{once:true});
  } catch {
    canvas=document.createElement("canvas");
    renderer=contourRenderer(canvas);
  }
  container.append(canvas);
  return (field,time,turn,width)=>{
    const size=Math.max(2,Math.min(840,Math.round(width*Math.min(window.devicePixelRatio||1,2))));
    if(size!==lastSize){
      if(renderer.size)renderer.size(size);
      else canvas.width=canvas.height=size;
      lastSize=size;
    }
    if(field!==id){
      if(model){
        model.traverse(mesh=>mesh.geometry?.dispose());
        scene.remove(model);
      }
      model=sculpture(field,material);
      id=field;
      scene.add(model);
    }
    // Retain a legible silhouette during slow rotation. Turn the sculpture
    // edge-on only at the midpoint of a user-initiated field change.
    const side=Math.sin(time*.33)*.50 + turn*1.75;
    model.rotation.set(.18*Math.sin(time*.28+.26),side,time*.089+turn*.54);
    camera.position.z=4.65+Math.abs(turn)*1.15;
    renderer.draw(scene,camera);
  };
}
