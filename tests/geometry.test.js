// Known-answer test: a virtual camera films boxes moving at KNOWN speeds. Checks geometry, tracker and speed fit (not the detector).
const S=require('../app/speedcore.js'),r=S.rng(11),g=()=>Math.sqrt(-2*Math.log(r()+1e-12))*Math.cos(2*Math.PI*r());
function cam(h,back,yaw){const f=1000,cx=960,cy=540,p=Math.atan2(h,back*.95);   // phone held h metres up, back metres off the road edge
  return(x,y,z)=>{const X=x,Y=y+back,Z=z-h,a=X*Math.cos(yaw)-Y*Math.sin(yaw),b=X*Math.sin(yaw)+Y*Math.cos(yaw),d=b*Math.cos(p)-Z*Math.sin(p),v=-(b*Math.sin(p)+Z*Math.cos(p));return[cx+f*a/d,cy+f*v/d];};}
let ok;function trial({D=20,h=1.5,back=12,yaw=0,fps=15,px=2,mark=3,tape=0,kmh}){const P=cam(h,back,yaw),W=3.75,v=kmh/3.6,nz=s=>s*g();
  const mk=(x,y)=>P(x,y,0).map(q=>q+nz(mark)),m=S.roadMap({a1:mk(-D/2,0),a2:mk(-D/2,W),b1:mk(D/2,0),b2:mk(D/2,W)},D*(1+tape)),T=S.Tracker(1920,1080),y=1.2+r()*1.4,L=2+r()*2.5,o=r();
  for(let k=0;k<400;k++){const t=(k+o)/fps,x=-D/2-12+v*t;if(x>D/2+12)break;const c=[];for(const dx of[-L/2,L/2])for(const dy of[0,.8+L/5])for(const z of[0,1.5])c.push(P(x+dx,y+dy,z));
    const xs=c.map(q=>q[0]),ys=c.map(q=>q[1]),b={x1:Math.max(0,Math.min(...xs)+nz(px)),x2:Math.min(1920,Math.max(...xs)+nz(px)),y1:Math.min(...ys)+nz(px),y2:Math.max(...ys)+nz(px),score:.8,cls:'car'};
    T.push(t,b.x2-b.x1>20&&r()>.05?[b]:[]);}
  ok=S.setupCheck({a1:mk(-D/2,0),a2:mk(-D/2,W),b1:mk(D/2,0),b2:mk(D/2,W)},D).ok;const s=T.end().map(k=>S.speedOf(k,m,D)).filter(Boolean);return s.length===1?(s[0].kmh-kmh)/kmh*100:null;}
function run(name,o,n=300){const e=[];let miss=0;for(let i=0;i<n;i++){const x=trial({...o,kmh:20+r()*60});x===null?miss++:e.push(x);}
  const a=e.map(Math.abs),R={name,n,missed:miss,bias:+S.mean(e).toFixed(1),medianAbs:+S.median(a).toFixed(1),p95:+S.pct(a,.95).toFixed(1)};console.log(JSON.stringify(R));return R;}
const R=[run('good set-up: 12 m back, 15 fps',{}),run('close: 8 m back',{back:8,D:12}),run('angled 25 degrees',{yaw:.44,back:15}),run('careless marks, 8 px off',{mark:8}),run('tape wrong by 5%',{tape:.05}),run('short 10 m gap',{D:10})];
// Which camera angles does the app accept, and how wrong can those be?
for(const deg of[0,5,10,15,20,25]){const e=[];let acc=0;for(let i=0;i<300;i++){const x=trial({yaw:deg*Math.PI/180,back:13,kmh:20+r()*60});if(ok){acc++;if(x!==null)e.push(Math.abs(x));}}console.log(`angle ${deg}: app accepts ${Math.round(acc/3)}%, error of accepted p95 ${e.length>20?S.pct(e,.95).toFixed(1)+'%':'n/a'}`);}
if(R[0].p95>10||Math.abs(R[0].bias)>3)process.exit(1);
console.log('PASS');
