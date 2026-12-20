// All geometry lives in a shared, normalized coordinate space. The active
// article category determines which object the handwheel puts on display.
import { Box3, CatmullRomCurve3, Group, Mesh, SphereGeometry, TorusGeometry,
  TorusKnotGeometry, TubeGeometry, Vector3 } from "three";

const tau = Math.PI * 2;
const v = (x,y,z) => new Vector3(x,y,z);
const circle = (r, tube, n=144) => new TorusGeometry(r,tube,24,n);

export function sculpture(id, material) {
  const shape = new Group();
  const part = (geo, ribs=60, metal=0) => {
    const mesh = new Mesh(geo, material);
    mesh.userData = {ribs, metal};
    mesh.onBeforeRender = () => {
      material.uniforms.ribs.value = ribs;
      material.uniforms.metal.value = metal;
      material.uniformsNeedUpdate = true;
    };
    shape.add(mesh);
    return mesh;
  };
  function pipe(fn, radius, ribs=70, metal=0, closed=false, n=120) {
    const pts = Array.from({length:closed?n:n+1}, (_,i)=>fn(i/n));
    return part(new TubeGeometry(new CatmullRomCurve3(pts,closed),n, radius,16,closed),ribs,metal);
  }
  function orb(pos,radius,silver=0) {
    const ball = part(new SphereGeometry(radius,36,24), 0, silver);
    ball.position.copy(pos);
    return ball;
  }
  const line = (a,b,r,metal=0) => pipe(t=>a.clone().lerp(b,t),r,0,metal,false,5);
  switch (id) {
    case "ai":
      // Three interwoven lobes echo the three sheets of the masthead.
      part(new TorusKnotGeometry(1,.36,360,48,2,3),216).rotation.z = -.35;
      break;
    case "programmable_life": {
      const helix = (t, phase) => v(.58*Math.cos(t*tau*1.38+phase),
        2.9*(t-.5), .58*Math.sin(t*tau*1.38+phase));
      for(const phase of [0,Math.PI]){
        pipe(t=>helix(t,phase), .105,112);
        for(const end of [0,1]) orb(helix(end,phase),.105);
      }
      for(let i=1;i<=16;++i) line(helix(i/17,0),helix(i/17,Math.PI),.031,.88);
      shape.rotation.z=-.57;
      break;
    }
    case "energy_storage":
      for(let i=0;i<9;i++){
        const angle=i*tau/9;
        const ring=part(circle(.41,.095,72),60,i%3===1?.82:0);
        ring.position.set(.81*Math.cos(angle),.81*Math.sin(angle),0);
        ring.rotation.set(Math.PI*.39,0,angle,"ZXY");
      }
      orb(v(0,0,0),.29);
      shape.rotation.set(.45,.1,-.15);
      break;
    case "robotics_autonomy":
      for(let i=0;i<3;i++){
        const radius = 1.18-i*.33;
        const ring = part(circle(radius,.094),86-i*18,i===1?.95:0);
        ring.rotation.set(-.9+i*.83,.43+i*.33,0);
      }
      orb(v(0,0,0),.235,.09);
      shape.rotation.z=.64;
      break;
    case "quantum_technology":
      for(let j=0;j<3;j++){
        const ring = part(circle(1,.027),0,j===1?.86:0);
        ring.scale.y=.42;
        ring.rotation.set(.55,.22,j*Math.PI/3,"ZXY");
        const t=1.6+j*2;
        orb(v(Math.cos(t),.42*Math.sin(t),0).applyEuler(ring.rotation),.105,j===2?.85:0);
      }
      orb(v(0,0,0),.31);
      break;
    case "space_economy":
      part(new SphereGeometry(.72,80,56),90).rotation.x=.28;
      for(let i=0;i<7;i++) {
        const ring=part(circle(.92+i*.054,i===1?.031:.012),0,i>3?.85:0);
        ring.rotation.x=1.27;
      }
      orb(v(-.74,.87,.08),.083,.82);
      shape.rotation.z=.45;
      break;
    case "advanced_materials":
      // Shared bonds in a small crystal lattice.
      for(let i=0;i<27;i++){
        const x=i%3-1, y=Math.floor(i/3)%3-1, z=Math.floor(i/9)-1;
        const point = v(x,y,z);
        orb(point,.145, (i%2)*.8);
        for(const key of ["x","y","z"]) {
          if(point[key]===1)continue;
          const end=point.clone();end[key]++;
          line(point,end,.025,.55);
        }
      }
      shape.rotation.set(.55,.75,0);
      break;
    case "neurotechnology":
      for(let i=-6;i<=6;i++) {
        const scale=Math.sqrt(1-(i/7)**2);
        const ring = part(circle(1,.034,90),0,Math.abs(i)>4?.76:0);
        ring.scale.set(scale*.76,scale,1);
        ring.position.x=i*.166;
        ring.rotation.set(0,1.2+Math.sin(i*.55)*.36,.06*i);
      }
      shape.rotation.z=.36;
      break;
    case "climate_water_environment":
      for (let i=0;i<24;i++) {
        const z=(i-11.5)/12, r=Math.sqrt(1-z*z);
        pipe(t=>v(1.25*(t*2-1)*r,.34*Math.sin(6*t-1+2*z)+.11*Math.cos(10*t-3*z),z),
          .021,0,i<7?.86:0,false,48);
      }
      shape.rotation.set(.54,-.47,.19);
      break;
    case "agrifood_technology":
      for(let i=0;i<13;i++){
        const phi=i*2.4, rad=.86-.045*i;
        pipe(t=>v(rad*Math.sin(t*Math.PI)*Math.cos(phi+t*1.6),
          t*1.7-1+.035*i,rad*Math.sin(t*Math.PI)*Math.sin(phi+t*1.6)),
          .041,0,i%4===0?.76:0,false,64);
      }
      shape.rotation.z=-.53;
      break;
    case "advanced_manufacturing":
      for(let i=-2;i<=2;i++) {
        const plane = pipe(t=>{
          const a=t*tau;
          const pow=x=>Math.sign(x)*Math.sqrt(Math.abs(x));
          return v(pow(Math.cos(a)),.3*i,pow(Math.sin(a)));
        },.106,100,i<0?.9:0,true);
        plane.rotation.y=i*.16;
      }
      shape.rotation.set(.43,.56,-.16);
      break;
    default:
      part(new TorusKnotGeometry(1,.24,300,32,3,4),192);
  }
  // Fit the actual vertices, not the corners of a box around each bent
  // tube. The resulting sphere stays inside the dial from any angle.
  const center=new Box3().setFromObject(shape,true).getCenter(new Vector3());
  const p=new Vector3();
  let squaredRadius=0;
  shape.traverse(mesh=>{
    if(!mesh.isMesh)return;
    const attr=mesh.geometry.attributes.position;
    for(let i=0;i<attr.count;i++) {
      p.fromBufferAttribute(attr,i).applyMatrix4(mesh.matrixWorld);
      squaredRadius=Math.max(squaredRadius,p.distanceToSquared(center));
    }
  });
  const group=new Group();
  group.add(shape);
  shape.position.copy(center.negate());
  group.scale.setScalar(1/Math.sqrt(squaredRadius));
  return group;
}
