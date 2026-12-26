import { PerspectiveCamera, Scene, ShaderMaterial, WebGLRenderer, DoubleSide } from "three";
import { sculpture } from "./sculptures.js";

const vertexShader=`
attribute vec4 finish;
varying vec3 surface;
varying vec3 normalView;
varying vec4 coat;
void main(){
  vec4 pos=modelViewMatrix*vec4(position,1.);
  surface=pos.xyz;
  normalView=normalMatrix*normal;
  coat=finish;
  gl_Position=projectionMatrix*pos;
}`;
// A broad key, overhead strip and two opposing soft boxes. The reflected
// lights stay still as the object turns. No external textures or HDR files.
const fragmentShader=`
varying vec3 surface;
varying vec3 normalView;
varying vec4 coat;
void main(){
  vec3 base=coat.rgb;
  if(coat.a>1.8){gl_FragColor=vec4(base,1.);return;}
  vec3 N=normalize(normalView)*(gl_FrontFacing?1.:-1.);
  vec3 V=normalize(-surface);
  vec3 R=reflect(-V,N);
  float metal=min(1.,coat.a);
  float glass=step(1.2,coat.a);
  float edge=pow(1.-clamp(dot(N,V),0.,1.),3.);
  float key=max(dot(N,normalize(vec3(-.51,.71,.52))),0.);
  float diffuse=.27+.63*key+.12*N.y+.21*max(N.z,0.);
  float sky=smoothstep(-.1,.76,R.y);
  float panel=pow(max(0.,dot(R,normalize(vec3(-.72,.54,.48)))),10.);
  float strip=1.-smoothstep(.026,.13,abs(R.y-.32*R.x-.62));
  float soft=1.-smoothstep(.05,.34,abs(R.x-.86));
  float studio=.22+.48*sky+.34*panel+.27*soft+.26*strip+.2*max(0.,-R.y);
  float shine=.64*panel+.45*strip+.37*soft;
  vec3 color=base*mix(diffuse,studio,metal*.81);
  color+=mix(vec3(1.),base,.56*metal)*shine*(.19+.63*metal);
  color+=vec3(.73,.84,1.)*edge*(.36+metal*.28);
  color+=vec3(.92,.229,.055)*max(0.,dot(N,normalize(vec3(.85,-.48,-.26))))*.38;
  if(glass>.5){
    color=vec3(.016,.027,.05)+vec3(.105,.142,.194)*(sky+panel*.85+soft*.54)
        +vec3(.63,.76,.92)*(.25*strip*sky+.57*edge);
  }
  gl_FragColor=vec4(color,1.);
}`;

// Software projection of the same indexed mesh on devices without WebGL.
// Depth testing matters here: a visor must obscure its back and internal
// wiring. Interpolate vertex lighting and reuse the buffers between frames.
function softwareRenderer(canvas){
  const ctx=canvas.getContext("2d");
  if(!ctx)throw Error("Canvas unavailable");
  let image,depth,vertices=new Float32Array(0),width;
  return {
    size(n){
      width=canvas.width=canvas.height=Math.min(n,440);
      image=ctx.createImageData(width,width);
      depth=new Float32Array(width*width);
    },
    draw(scene,camera){
      scene.updateMatrixWorld();
      const mesh=scene.children[0].children[0];
      const {position,normal,finish}=mesh.geometry.attributes;
      const matrix=mesh.matrixWorld.elements;
      const half=width*.5,f=half*camera.projectionMatrix.elements[0];
      if(vertices.length<position.count*6)vertices=new Float32Array(position.count*6);
      const screen=vertices;
      for(let i=0;i<position.count;i++){
        const x=position.getX(i),y=position.getY(i),z=position.getZ(i);
        const w=1/(camera.position.z-(x*matrix[2]+y*matrix[6]+z*matrix[10]));
        const o=6*i;
        screen[o]=half+f*w*(x*matrix[0]+y*matrix[4]+z*matrix[8]);
        screen[o+1]=half-f*w*(x*matrix[1]+y*matrix[5]+z*matrix[9]);
        screen[o+2]=w;
        const a=normal.getX(i),b=normal.getY(i),c=normal.getZ(i);
        const nx=a*matrix[0]+b*matrix[4]+c*matrix[8];
        const ny=a*matrix[1]+b*matrix[5]+c*matrix[9];
        const nz=a*matrix[2]+b*matrix[6]+c*matrix[10];
        const key=Math.max(0,-.51*nx+.71*ny+.52*nz);
        const coat=finish.getW(i);
        const diffuse=coat>1.8?1:.32+.64*key+.12*ny+.19*Math.max(0,nz);
        const spec=Math.max(0,-.38*nx+.29*ny+.87*nz);
        const rim=Math.max(0,1-Math.abs(nz));
        const glow=coat>1.8?0:255*(rim**3*.32+spec**22*(coat>1.2?.18:coat*.62+.13));
        screen[o+3]=255*finish.getX(i)*diffuse+glow;
        screen[o+4]=255*finish.getY(i)*diffuse+glow;
        screen[o+5]=255*finish.getZ(i)*diffuse+glow;
      }
      const rgba=image.data, index=mesh.geometry.index.array;
      rgba.fill(0);depth.fill(0);
      for(let i=0;i<index.length;i+=3){
        const a=index[i]*6,b=index[i+1]*6,c=index[i+2]*6;
        const ax=screen[a],ay=screen[a+1],bx=screen[b],by=screen[b+1],cx=screen[c],cy=screen[c+1];
        const det=(by-cy)*(ax-cx)+(cx-bx)*(ay-cy);
        if(Math.abs(det)<.0001)continue;
        const x0=Math.max(0,Math.ceil(Math.min(ax,bx,cx))),x1=Math.min(width-1,Math.max(ax,bx,cx));
        const y0=Math.max(0,Math.ceil(Math.min(ay,by,cy))),y1=Math.min(width-1,Math.max(ay,by,cy));
        const dax=(by-cy)/det,day=(cx-bx)/det,dbx=(cy-ay)/det,dby=(ax-cx)/det;
        for(let y=y0;y<=y1;++y){
          let u=(x0-cx)*dax+(y-cy)*day,v=(x0-cx)*dbx+(y-cy)*dby;
          for(let x=x0;x<=x1;++x,u+=dax,v+=dbx){
            const t=1-u-v;
            if(u<0||v<0||t<0)continue;
            const k=y*width+x,z=u*screen[a+2]+v*screen[b+2]+t*screen[c+2];
            if(z<=depth[k])continue;
            depth[k]=z;
            for(let j=0;j<3;j++)rgba[4*k+j]=u*screen[a+3+j]+v*screen[b+3+j]+t*screen[c+3+j];
            rgba[4*k+3]=255;
          }
        }
      }
      ctx.putImageData(image,0,0);
    }
  };
}

export function makeStage(container, redraw) {
  let canvas=document.createElement("canvas");
  const scene=new Scene();
  const camera=new PerspectiveCamera(31,1,.1,30);
  const material=new ShaderMaterial({vertexShader,fragmentShader,side:DoubleSide});
  let renderer, model, id, lastSize;
  try {
    const context=canvas.getContext("webgl2",{alpha:true,antialias:true,powerPreference:"low-power"});
    if(!context)throw Error("No WebGL2");
    const gpu=new WebGLRenderer({canvas,context,alpha:true,antialias:true});
    gpu.setClearColor(0,0);
    renderer={draw:(s,c)=>gpu.render(s,c),size:n=>gpu.setSize(n,n,false)};
    canvas.addEventListener("webglcontextlost",event=>{
      event.preventDefault();
      const fallback=document.createElement("canvas");
      canvas.replaceWith(fallback);
      canvas=fallback;
      renderer=softwareRenderer(canvas);
      lastSize=0;
      redraw();
    },{once:true});
  } catch {
    canvas=document.createElement("canvas");
    renderer=softwareRenderer(canvas);
  }
  container.append(canvas);
  return (field,time,turn,width)=>{
    const size=Math.max(2,Math.min(840,Math.round(width*Math.min(window.devicePixelRatio||1,2))));
    if(size!==lastSize){
      renderer.size(size);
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
    // Upright turntable. The face remains in view even at the end of a sweep.
    const yaw=.395*Math.sin(time*.795-.36)+turn*1.56;
    model.rotation.set(.047*Math.sin(time*.95),yaw,turn*.115,"YXZ");
    camera.position.z=4.19+Math.abs(turn)*1.31;
    model.userData.animate?.(time);
    renderer.draw(scene,camera);
  };
}
