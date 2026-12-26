// Build only the object currently on the homepage. A single vertex-coloured
// mesh keeps the fine mechanical details down to one draw call per frame.
import { Box3, BoxGeometry, BufferGeometry, CatmullRomCurve3, CylinderGeometry,
  Float32BufferAttribute, Group, Mesh, SphereGeometry, TorusGeometry,
  TubeGeometry, Vector3 } from "three";
import { RoundedBoxGeometry } from "three/addons/geometries/RoundedBoxGeometry.js";

const pi=Math.PI, tau=pi*2, up=new Vector3(0,1,0);
const v=(x,y,z)=>new Vector3(x,y,z);
const sides=[-1,1];
const circle=(a,r,y=0)=>v(r*Math.cos(a),y,r*Math.sin(a));
// Surface values are sRGB reflectance plus a finish: matte, metal, glass, light.
const white=[.94,.96,.98,.18], alloy=[.68,.73,.79,.85], graphite=[.24,.28,.33,.55],
  ink=[.085,.103,.13,.32], glass=[.036,.055,.09,1.45], orange=[1,.325,.062,.32],
  copper=[.96,.52,.19,.93], gold=[1,.72,.29,.87], amber=[1,.30,.025,2],
  led=[1,.84,.53,2], blue=[.085,.24,.48,.75], jade=[.28,.61,.29,.12];

function workshop(root,material) {
  function part(geometry,finish,position,group=root) {
    const m=new Mesh(geometry,material);
    m.position.copy(position);
    m.userData.finish=finish;
    group.add(m);
    return m;
  }
  function group(at,parent=root){
    const g=new Group();
    g.position.copy(at);
    parent.add(g);
    return g;
  }
  function box(at,w,h,d,color,r=0,parent){
    return part(r?new RoundedBoxGeometry(w,h,d,1,r):new BoxGeometry(w,h,d),color,at,parent);
  }
  function ball(at,x,y,z,color,parent,n=24){
    const m=part(new SphereGeometry(1,n,Math.floor(n*.65)),color,at,parent);
    m.scale.set(x,y,z);
    return m;
  }
  function rod(a,b,r,color,top=r,n=20,parent){
    const dir=b.clone().sub(a);
    const m=part(new CylinderGeometry(top,r,dir.length(),n),color,a.clone().lerp(b,.5),parent);
    m.quaternion.setFromUnitVectors(up,dir.normalize());
    return m;
  }
  function disc(y,r,h,color,x=0,z=0,top=r,parent){
    return rod(v(x,y-h/2,z),v(x,y+h/2,z),r,color,top,36,parent);
  }
  function tube(points,r,color,n=20,parent){
    return part(new TubeGeometry(new CatmullRomCurve3(points),n,r,8,false),color,v(),parent);
  }
  function ring(at,r,wire,color,parent){
    const m=part(new TorusGeometry(r,wire,8,40),color,at,parent);
    m.rotation.x=pi/2;
    return m;
  }
  return {part,group,box,ball,rod,disc,tube,ring};
}

// The visor, seals and ceramic shell follow the same tapered head profile.
function android({part,group,box,ball,rod,disc,ring}){
  const head=group(v(0,.15,0));
  head.rotation.y=-.245;
  const profiles=[
    [-.89,.29,.36,.31],[-.84,.43,.45,.25],[-.56,.62,.63,.15],
    [-.34,.76,.77,.06],[-.24,.79,.86,.055],[.05,.84,.91,.025],
    [.27,.84,.90,0],[.43,.81,.85,-.01],[.64,.71,.74,-.04],
    [.80,.53,.55,-.06],[.90,.32,.34,-.07],[.95,.09,.10,-.07],[.955,0,0,-.07]
  ];
  function shell(from,to,color,offset=0,arc=pi) {
    const positions=[],indices=[],n=56;
    for(let j=from;j<=to;j++){
      const [y,w,d,z]=profiles[j];
      for(let i=0;i<=n;i++){
        const a=arc*(2*i/n-1);
        positions.push((w+offset)*Math.sin(a),y,z+(d+offset)*Math.cos(a));
        const b=(j-from)*(n+1)+i;
        if(j>from&&i)indices.push(b-n-2,b-n-1,b,b-n-2,b,b-1);
      }
    }
    const geom=new BufferGeometry();
    geom.setAttribute("position",new Float32BufferAttribute(positions,3));
    geom.setIndex(indices);geom.computeVertexNormals();
    part(geom,color,v(),head);
  }
  shell(0,12,ink);
  shell(0,3,white,.014);
  shell(3,7,glass,.016,1.58);
  shell(7,12,white,.029);
  shell(6,7,graphite,.022,1.58);
  // Inset brow and a curved strip of warm light above the twin optical units.
  function strip(y,r,h,arc,finish,z){
    const geo=new CylinderGeometry(r,r,h,60,1,true,-arc,arc*2);
    const band=part(geo,finish,v(0,y,z),head);
    band.scale.x=.922;
  }
  strip(.29,.932,.032,1.24,amber,0);
  strip(.423,.889,.026,1.4,ink,-.01);
  strip(-.335,.803,.034,1.3,graphite,.06);
  for(const s of sides){
    const eye=group(v(s*.343,.014,.876),head);
    eye.rotation.y=s*.454;
    box(v(0,0,0),.274,.116,.06,ink,.029,eye);
    box(v(0,0,.032),.21,.064,.029,amber,.014,eye);
    box(v(-s*.01,.006,.049),.158,.022,.007,led,.003,eye);
    const ear=(x1,x2,r,color)=>rod(v(s*x1,.015,-.01),v(s*x2,.015,-.01),r,color,r,40,head);
    ear(.68,.866,.385,ink);
    ear(.866,.91,.337,alloy);
    ear(.91,.953,.301,white);
    ear(.953,.969,.215,orange);
    ear(.969,.987,.16,graphite);
    ear(.987,1,.093,glass);
    ear(1,1.008,.046,amber);
    const jaw=box(v(s*.642,-.415,.23),.155,.675,.243,white,.07,head);
    jaw.rotation.set(-.63,.12*s,-s*.44);
    for(let i=0;i<3;i++) {
      const vent=box(v(s*(.31+.065*i),-.588,.73-i*.037),.031,.145,.038,graphite,.009,head);
      vent.rotation.set(.22,s*.6,-s*.39);
    }
    const socket=v(s*.49,-.429,.128);
    rod(v(s*.37,-1.265,.04),socket,.084,alloy,.084,20,head);
    ball(socket,.149,.149,.149,graphite,head);
    box(v(s*.72,.15,-.416),.235,.47,.22,graphite,.055,head);
  }
  box(v(0,-.703,.783),.27,.038,.025,ink,.012,head);
  disc(-.73,.347,.775,ink,0,-.06);
  ball(v(0,-.833,.286),.379,.093,.394,graphite,head);
  for(let i=0;i<5;i++)ring(v(0,-.765-i*.087,-.06),.355,.039,i===3?orange:graphite);
  disc(-1.16,.691,.18,white,0,-.055,.53);
  disc(-1.264,.69,.048,orange,0,-.055);
  disc(-1.319,.61,.07,graphite,0,-.055,.68);
}

function molecule({tube,ball,rod,group}){
  const g=group(v());
  g.rotation.z=-.53;
  const path=(u,s)=>circle(tau*1.47*u+s*pi+.5,.57,2.96*(u-.5));
  for(let s=0;s<2;s++){
    const color=s?white:orange;
    tube(Array.from({length:45},(_,i)=>path(i/44,s)),.091,color,88,g);
    for(let i=0;i<=16;i++){
      const p=path(i/16,s),end=path(i/16,1-s);
      ball(p,.113,.113,.113,color,g,10);
      if(i&&i<16) rod(p,p.clone().lerp(end,.49),.045,(i+s)%2?gold:alloy,.045,10,g);
    }
  }
}

function cells({disc,ring,box,rod,group}){
  // Three cylindrical cells with crimped terminals and insulated shoulders.
  for(const [x,z,finish] of [[-.565,-.31,alloy],[.565,-.31,white],[0,.65,orange]]){
    disc(0,.54,1.91,finish,x,z);
    for(const s of sides){
      ring(v(x,s*.942,z),.493,.047,finish);
      disc(s*.966,.47,.035,graphite,x,z);
    }
    disc(1,.418,.046,alloy,x,z);
    disc(1.04,.294,.05,ink,x,z);
    disc(1.091,.238,.105,white,x,z,.217);
    for(const y of [-.84,-.764,.76])disc(y,.544,.038,ink,x,z);
    box(v(x,.533,z+.54),.18,.045,.014,ink);
    box(v(x,.533,z+.54),.045,.18,.014,ink);
    box(v(x,-.56,z+.54),.185,.042,.014,ink);
  }
  const bolt=group(v(0,0,1.2));
  for(const [x,y,l,a] of [[-.023,.164,.441,-.56],[0,0,.262,pi/2],[.036,-.164,.44,-.56]])
    box(v(x,y,0),.099,l,.027,white,.01,bolt).rotation.z=a;
}

function arm({group,disc,rod,box,tube}){
  const a=v(-.56,-.87,0), b=v(-.98,.34,0), c=v(.33,.898,0), d=v(.933,.434,0);
  disc(-1.276,.604,.166,graphite,-.56,0,.534);
  disc(-1.105,.497,.189,orange,-.56,0,.414);
  disc(-.99,.419,.071,ink,-.56);
  for(const [p,q,w] of [[a,b,.419],[b,c,.348],[c,d,.223]]){
    const frame=group(p.clone().lerp(q,.5));
    frame.rotation.z=Math.atan2(p.x-q.x,q.y-p.y);
    box(v(),w,p.distanceTo(q),w,orange,w*.19,frame);
    for(const s of sides) box(v(0,0,s*w*.5),w*.43,p.distanceTo(q)*.62,.027,graphite,.013,frame);
  }
  tube([v(-.75,-.99,-.16),v(-1.32,.22,-.14),v(-1.17,.628,-.11),v(.23,1.16,-.08),v(.85,.649,0)],.046,ink);
  rod(v(-.39,-.73,.03),v(-.52,.24,.03),.078,graphite);
  rod(v(-.52,.24,.03),v(-.59,.495,.03),.044,white);
  for(const [p,r] of [[a,.327],[b,.293],[c,.249],[d,.183]]){
    const shaft=(z,w,m)=>rod(p.clone().setZ(-z),p.clone().setZ(z),w,m);
    shaft(r*1.05,r,ink);shaft(r*1.09,r*.803,alloy);
    shaft(r*1.16,r*.582,white);shaft(r*1.21,r*.342,graphite);
    shaft(r*1.25,r*.177,orange);
  }
  rod(d,v(.933,.06,0),.117,graphite);
  box(v(.933,.018,0),.52,.149,.28,white,.046);
  for(const s of sides){
    box(v(.933+s*.235,-.147,0),.092,.269,.182,graphite,.027).rotation.z=s*.27;
    box(v(.933+s*.166,-.348,0),.09,.263,.137,alloy,.022).rotation.z=-s*.524;
    box(v(.933+s*.109,-.48,0),.072,.145,.14,ink,.018);
  }
}

// Suspended dilution refrigerator, from vacuum flange to mixing chamber.
function cryostat({disc,ring,rod,tube}){
  const levels=[[1.32,.97],[.955,.86],[.512,.8],[.029,.704],[-.439,.611],[-.893,.525]];
  for(const [i,[y,r]] of levels.entries()){
    disc(y,r,.088,i?gold:alloy);
    disc(y-.056,r*.98,.03,copper);
    ring(v(0,y+.033,0),r,.021,i?copper:white);
    const [lower,small]=levels[i+1]||[-1.3,.294];
    for(let k=0;k<12;k++){
      const a=k*tau/12+.15;
      const start=circle(a,r*.848,y-.061),end=circle(a,small*.85,lower+.039);
      if(k%3===0){
        rod(start,end,.033,alloy);
      }else{
        const bend=circle(a+.28,r*1.02,(y+lower)*.5);
        tube([start,bend,end],.019,k%3===1?copper:gold,10);
      }
      rod(start,start.clone().add(v(0,-.077,0)),.046,graphite,.046,8);
    }
    disc((y+lower)/2,small*.35,y-lower,graphite);
  }
  for(let i=0;i<8;i++){
    const a=tau*i/8;
    disc(1.455,.087,.198,alloy,.66*Math.cos(a),.66*Math.sin(a));
  }
  disc(-1.31,.361,.219,copper);
  disc(-1.472,.21,.137,orange);
}

function satellite({group,box,disc,rod,ring,ball}){
  const g=group(v());
  g.rotation.z=.395;
  box(v(),.968,1.107,.89,gold,.066,g);
  for(const s of sides){
    box(v(0,s*.532,0),1.034,.105,.96,white,.027,g);
    rod(v(s*.4,0,0),v(s*.912,0,0),.094,alloy,.094,14,g);
    const wing=group(v(s*1.591,0,0),g);
    wing.rotation.x=-.39;
    box(v(),1.55,1.018,.074,alloy,0,wing);
    for(let i=0;i<6;i++)for(let j=0;j<4;j++)
      box(v((i-2.5)*.248,(j-1.5)*.24,.04),.235,.226,.023,
        (i+j)%3?blue:[.105,.31,.591,.73],0,wing);
    for(const x of [-.736,0,.736])box(v(x,0,.07),.028,.993,.045,white,0,wing);
    box(v(s*.398,0,.453),.065,1,.05,graphite,0,g);
    rod(v(s*.388,.54,-.334),v(s*.388,1.219,-.334),.027,alloy,.027,9,g);
    ball(v(s*.388,1.219,-.334),.053,.053,.053,orange,g,10);
  }
  disc(.7,.255,.28,graphite,0,0,.178,g);
  const dish=group(v(0,.865,0),g);
  dish.rotation.x=.882;
  disc(.097,.114,.283,white,0,0,.522,dish);
  ring(v(0,.237,0),.514,.026,alloy,dish);
  for(let i=0;i<3;i++)rod(circle(i*tau/3,.488,.238),v(0,.639,0),.019,graphite,.019,8,dish);
  disc(.62,.084,.117,orange,0,0,.07,dish);
  for(const s of sides)disc(-.742,.176,.316,graphite,.225*s,0,.092,g);
  rod(v(0,0,.429),v(0,0,.566),.277,ink,.277,24,g);
  rod(v(0,0,.566),v(0,0,.628),.212,orange,.212,24,g);
  rod(v(0,0,.628),v(0,0,.657),.15,glass,.15,24,g);
}

// A polished wafer on a vacuum chuck. The die grid is part of the
// surface so the lanes and reflections remain aligned throughout the turn.
function wafer({rod,box,group,ring}){
  const g=group(v());
  g.rotation.z=.29;
  const plate=(z,h,r,color)=>rod(v(0,0,z),v(0,0,z+h),r,color,r,80,g);
  plate(-.245,.144,1.034,graphite);
  plate(-.106,.089,1.069,alloy);
  plate(-.017,.045,1.042,ink);
  plate(.028,.042,1.016,gold);
  plate(.07,.014,1.007,[.099,.19,.301,.81]);
  ring(v(0,0,.051),1.012,.022,copper,g).rotation.x=0;
  for(let i=-7;i<=7;i++)for(let j=-7;j<=7;j++){
    if(Math.hypot(i,j)>7.29)continue;
    const x=i*.128,y=j*.128;
    const f=.5+.5*Math.sin(x*5.3-y*3.9+.44);
    const tint=[.115+.22*f,.289+.088*f,.47+.147*f,.64];
    box(v(x,y,.092),.119,.119,.015,tint,0,g);
    box(v(x-.016,y+.017,.102),.072,.071,.009,[.066+.13*f,.182,.313+.091*f,.56],0,g);
  }
  for(let i=0;i<3;i++){
    const tab=group(v(),g);
    tab.rotation.z=i*tau/3;
    box(v(0,-1.021,.026),.226,.152,.207,orange,.036,tab);
    box(v(0,-1.002,.137),.116,.044,.022,ink,.01,tab);
  }
}

function brain({group,ball,tube,rod}){
  const g=group(v());
  g.rotation.y=-.18;
  // Two hemispheres separated by a central fissure. Continuous folds run
  // from the medial edge towards the temporal lobe on each side.
  for(const s of sides){
    ball(v(s*.453,.047,0),.443,.68,1.023,graphite,g);
    for(let i=0;i<10;i++){
      const a=(i+.5)*pi/10;
      const points=[];
      for(let k=0;k<=26;k++){
        const u=k/26, b=u*4.75-.878;
        const theta=a+.102*Math.sin(b*5+i*.7)+.051*Math.sin(b*8+i*.31);
        const r=Math.sin(theta);
        points.push(v(s*(.513-.362*Math.cos(b))*(.453+.558*r),
          (.735*r+.062)*Math.sin(b)+.085,1.09*Math.cos(theta)+.06*Math.sin(i+b*4)));
      }
      const radius=.118+.061*Math.sin(a);
      tube(points,radius,white,32,g);
      for(const p of [points[0],points.at(-1)])ball(p,radius,radius,radius,white,g,10);
    }
    ball(v(.315*s,-.533,-.427),.359,.316,.537,alloy,g);
    const contacts=[v(s*.46,1.017,.14),v(s*.847,.753,.361),v(s*1.065,.237,.18),v(s*.979,.019,.598)];
    tube(contacts,.038,orange,24,g);
    for(const p of contacts){
      ball(p,.113,.113,.113,graphite,g,14);
      ball(p.clone().multiplyScalar(1.065),.085,.085,.085,amber,g,14);
    }
  }
  rod(v(0,-.394,-.359),v(0,-1.05,-.24),.212,alloy,.112,24,g);
  for(let i=0;i<3;i++){
    tube([v(.463,.996,.134),v(.014,1.047,.041),v(-.46,.996,.134)].map(p=>p.add(v(0,-i*.026,-i*.171))),.025,i===0?orange:graphite,18,g);
  }
}

function wind({group,disc,rod,box,ball,ring}){
  disc(-1.22,.984,.183,blue,0,0,1.04);
  disc(-1.116,1.037,.039,[.12,.52,.67,.55]);
  for(const [x,z,h,r,phase] of [[.548,-.42,1.154,.593,1.03],[-.456,.258,1.83,1.125,.26]]){
    disc(-.97,.169,.293,orange,x,z,.13);
    ring(v(x,-1.09,z),.26,.013,white);
    const y=h-1.1;
    rod(v(x,-.893,z),v(x,y,z),r*.101,white,r*.05);
    box(v(x,y,z-.045),.183,.181,.418,white,.066);
    const hub=group(v(x,y,z+.215));
    hub.userData.speed=1.25/r;
    for(let i=0;i<3;i++){
      const blade=group(v(),hub);
      blade.rotation.z=phase+i*tau/3;
      const profile=(lo,hi,w1,w2,finish)=>{
        const m=rod(v(0,lo*r,0),v(0,hi*r,0),w1*r,finish,w2*r,12,blade);
        m.scale.z=.325;
      };
      profile(0,.25,.035,.093,white);
      profile(.25,.875,.093,.028,white);
      profile(.875,1,.028,.009,orange);
    }
    ball(v(),.124,.124,.141,alloy,hub);
    ball(v(0,0,.077),.087,.087,.092,orange,hub);
  }
}

function seedling({group,disc,rod,tube,ring,part,box}){
  disc(-.793,.575,1.053,white,0,0,.894);
  disc(-.288,.903,.174,graphite);
  disc(-.187,.826,.05,ink);
  ring(v(0,-.207,0),.881,.042,orange);
  disc(-1.308,.578,.102,graphite);
  for(let i=-1;i<=1;i++)
    box(v(.115*i,-.656,.776),.058,.115,.043,i===0?amber:graphite,.018).rotation.x=.304;
  rod(v(0,-.23,0),v(0,1.31,0),.07,jade,.028);
  for(const [a,height,len,bend] of [[.08,.35,1.29,.44],[pi+.28,.58,1.199,.57],
    [-1.875,.12,1.03,.39],[.89,.949,1.022,.784],[3.78,1.127,.852,.764]]){
    const leaf=group(v(0,height,0));
    leaf.rotation.y=a;
    function point(t,s){
      const r=Math.sin(t*pi);
      return v(len*t,len*(Math.sin(t*2.35)*bend+.099*t+s*s*r*.129),s*r*len*.32);
    }
    const pos=[],tri=[];
    for(let i=0;i<=16;i++)for(let j=0;j<=6;j++){
      const p=point(i/16,j/3-1),b=i*7+j;
      pos.push(p.x,p.y,p.z);
      if(i&&j)tri.push(b-8,b-1,b,b-8,b,b-7);
    }
    const geo=new BufferGeometry();
    geo.setAttribute("position",new Float32BufferAttribute(pos,3));
    geo.setIndex(tri);geo.computeVertexNormals();
    part(geo,height>.8?[.52,.79,.24,.12]:jade,v(),leaf);
    const vein=[.69,.872,.374,.13];
    tube(Array.from({length:17},(_,i)=>point(i/16,0)),.02,vein,18,leaf);
    for(let i=1;i<=4;i++)for(const s of sides){
      const t=i*.149;
      tube([point(t,0),point(t+.11,s*.435),point(t+.2,s*.923)],.009,vein,6,leaf);
    }
  }
}

function printer({box,rod,disc}){
  box(v(0,-1.069,0),2.12,.383,1.609,white,.076);
  box(v(0,-.848,0),1.875,.099,1.482,graphite,.025);
  box(v(-.42,-1.065,.811),.747,.231,.051,glass,.021);
  box(v(-.52,-1.05,.844),.435,.051,.021,amber);
  rod(v(.69,-1.06,.806),v(.69,-1.06,.912),.088,ink);
  for(const s of sides){
    box(v(s*.912,.13,-.24),.198,2.084,.277,graphite,.026);
    box(v(s*.912,.13,-.094),.061,2.017,.034,alloy);
    box(v(s*.914,.724,-.105),.278,.315,.347,orange,.039);
  }
  box(v(0,1.195,-.24),2.056,.194,.334,white,.044);
  for(const y of [.672,.79])rod(v(-.94,y,.023),v(.94,y,.023),.047,alloy);
  box(v(.118,.679,.12),.514,.463,.396,ink,.055);
  box(v(.118,.679,.329),.407,.356,.045,orange,.029);
  for(let i=-2;i<=2;i++)box(v(.118+i*.058,.679,.352),.03,.209,.021,graphite);
  disc(.382,.059,.185,gold,.118,.145,.135);
  rod(v(.118,.297,.145),v(.118,.168,.145),.021,amber);
  // A fluted vase under the print head, with individual deposited layers.
  const radius=t=>.327+.187*Math.sin(t*6.15+.245);
  for(let i=0;i<19;i++){
    const t=i/19;
    rod(v(0,-.793+t,0),v(0,-.741+t,0),radius(t),orange,radius(t+1/19),12).rotation.y=t*1.16;
  }
}

// Use the layered brand mark until a newly registered field has its own model.
function mark({box}){
  for(let i=-1;i<=1;i++)
    box(v(0,i*.38,0),1.55,.185,1.55,[graphite,white,orange][i+1],.044).rotation.y=pi/4;
}

const exhibits={
  ai:[android,.1,0],programmable_life:[molecule,.09,.1],energy_storage:[cells,.485,-.234],
  robotics_autonomy:[arm,.152,-.325],quantum_technology:[cryostat,.228,-.166],
  space_economy:[satellite,.13,-.285],advanced_materials:[wafer,.507,-.461],
  neurotechnology:[brain,.39,-.812],climate_water_environment:[wind,.097,-.204],
  agrifood_technology:[seedling,.24,-.231],advanced_manufacturing:[printer,.264,-.473]
};

export function sculpture(id,material) {
  const [build,pitch,yaw]=Object.hasOwn(exhibits,id)?exhibits[id]:[mark,.424,0];
  const shape=new Group();
  build(workshop(shape,material));
  const center=new Box3().setFromObject(shape,true).getCenter(v());
  const vertices=[],normals=[],finish=[],indices=[],rotors=new Map();
  let radius=0;
  shape.traverse(m=>{
    if(!m.isMesh)return;
    const geo=m.geometry;
    geo.applyMatrix4(m.matrixWorld);
    const start=vertices.length/3;
    const pos=geo.attributes.position,normal=geo.attributes.normal;
    for(let i=0;i<pos.count;i++){
      const x=pos.getX(i)-center.x,y=pos.getY(i)-center.y,z=pos.getZ(i)-center.z;
      radius=Math.max(radius,x*x+y*y+z*z);
      vertices.push(x,y,z);
      normals.push(normal.getX(i),normal.getY(i),normal.getZ(i));
      finish.push(...m.userData.finish);
    }
    // Record contiguous vertex ranges while flattening the rotor subtrees.
    for(let parent=m.parent;parent;parent=parent.parent){
      if(!parent.userData.speed)continue;
      if(!rotors.has(parent))rotors.set(parent,{start,end:0,pivot:parent.position.clone().sub(center)});
      rotors.get(parent).end=start+pos.count;
    }
    const index=geo.index;
    for(let i=0;i<(index?.count??pos.count);i++)indices.push(start+(index?index.getX(i):i));
    geo.dispose();
  });
  const geo=new BufferGeometry();
  geo.setAttribute("position",new Float32BufferAttribute(vertices,3));
  geo.setAttribute("normal",new Float32BufferAttribute(normals,3));
  geo.setAttribute("finish",new Float32BufferAttribute(finish,4));
  geo.setIndex(indices);
  const scale=1/Math.sqrt(radius);
  geo.scale(scale,scale,scale);
  if(rotors.size){
    const {position,normal}=geo.attributes;
    const rest=position.clone(),directions=normal.clone();
    for(const {pivot} of rotors.values())pivot.multiplyScalar(scale);
    geo.userData.spin=time=>{
      for(const [hub,{start,end,pivot}] of rotors){
        const angle=time*hub.userData.speed,s=Math.sin(angle),c=Math.cos(angle);
        for(let i=start;i<end;i++){
          const x=rest.getX(i)-pivot.x,y=rest.getY(i)-pivot.y;
          position.setXY(i,pivot.x+c*x-s*y,pivot.y+s*x+c*y);
          const nx=directions.getX(i),ny=directions.getY(i);
          normal.setXY(i,c*nx-s*ny,s*nx+c*ny);
        }
      }
      position.needsUpdate=normal.needsUpdate=true;
    };
  }
  const mesh=new Mesh(geo,material);
  mesh.rotation.set(pitch,yaw,0);
  const model=new Group();
  model.userData.animate=geo.userData.spin;
  model.add(mesh);
  return model;
}
