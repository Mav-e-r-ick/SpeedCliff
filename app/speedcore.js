/* SpeedCliff speed engine. No browser or network calls, so the same file runs in the app and in the tests.
   Four marks on the road (two lines a measured distance apart) -> homography -> metres along the road -> speed. */
(function(root){
'use strict';
function solve(A,b){const n=b.length;for(let i=0;i<n;i++){let p=i;for(let r=i+1;r<n;r++)if(Math.abs(A[r][i])>Math.abs(A[p][i]))p=r;
  [A[i],A[p]]=[A[p],A[i]];[b[i],b[p]]=[b[p],b[i]];if(Math.abs(A[i][i])<1e-12)return null;
  for(let r=i+1;r<n;r++){const f=A[r][i]/A[i][i];for(let c=i;c<n;c++)A[r][c]-=f*A[i][c];b[r]-=f*b[i];}}
  const x=Array(n).fill(0);for(let i=n-1;i>=0;i--){let s=b[i];for(let c=i+1;c<n;c++)s-=A[i][c]*x[c];x[i]=s/A[i][i];}return x;}
/* marks: {a1,a2,b1,b2}, each [x,y] in image pixels. a = first line, b = second; 1 = near edge, 2 = far edge. dist in metres.
   The width of the road is not needed: it only scales the across-road axis. */
function roadMap(m,dist){const s=[m.a1,m.a2,m.b1,m.b2],d=[[0,0],[0,1],[dist,0],[dist,1]],A=[],b=[];
  const c=1/500;                                   // conditioning
  s.forEach(([X,Y],i)=>{const x=X*c,y=Y*c,[u,v]=d[i];A.push([x,y,1,0,0,0,-u*x,-u*y]);b.push(u);A.push([0,0,0,x,y,1,-v*x,-v*y]);b.push(v);});
  const h=solve(A,b);if(!h)return null;
  const f=(X,Y)=>{const x=X*c,y=Y*c,w=h[6]*x+h[7]*y+1;return[(h[0]*x+h[1]*y+h[2])/w,(h[3]*x+h[4]*y+h[5])/w];};
  f.inv=(u,v)=>{const a=h[0]-u*h[6],b1=h[1]-u*h[7],e=u-h[2],d1=h[3]-v*h[6],g=h[4]-v*h[7],k=v-h[5],D=a*g-b1*d1;return[(e*g-b1*k)/D/c,(a*k-e*d1)/D/c];};return f;}
const iou=(a,b)=>{const w=Math.min(a.x2,b.x2)-Math.max(a.x1,b.x1),h=Math.min(a.y2,b.y2)-Math.max(a.y1,b.y1);if(w<=0||h<=0)return 0;const i=w*h;
  return i/((a.x2-a.x1)*(a.y2-a.y1)+(b.x2-b.x1)*(b.y2-b.y1)-i);};
/* Greedy tracker with constant-velocity prediction. push(t, boxes) for each frame; boxes {x1,y1,x2,y2,score,cls}. */
function Tracker(W,H){const live=[],done=[];let id=0;
  const pred=(k,t)=>{const l=k.box,dt=t-k.t;return{x1:l.x1+k.vx*dt,x2:l.x2+k.vx*dt,y1:l.y1+k.vy*dt,y2:l.y2+k.vy*dt};};
  return{push(t,boxes){const pairs=[];live.forEach((k,i)=>{const p=pred(k,t),sz=Math.hypot(p.x2-p.x1,p.y2-p.y1);boxes.forEach((b,j)=>{
      const o=iou(p,b),dc=Math.hypot((p.x1+p.x2-b.x1-b.x2)/2,(p.y1+p.y2-b.y1-b.y2)/2)/sz,r=Math.hypot(b.x2-b.x1,b.y2-b.y1)/sz;
      if((o>.15||dc<.45)&&r>.5&&r<2)pairs.push([o+Math.max(0,.5-dc),i,j]);});});
    pairs.sort((a,b)=>b[0]-a[0]);const ui=new Set,uj=new Set;
    for(const[,i,j]of pairs){if(ui.has(i)||uj.has(j))continue;ui.add(i);uj.add(j);const k=live[i],b=boxes[j],dt=t-k.t;
      if(dt>0){const q=k.pts.length>1?.5:1;k.vx+=q*(((b.x1+b.x2-k.box.x1-k.box.x2)/2)/dt-k.vx);k.vy+=q*(((b.y1+b.y2-k.box.y1-k.box.y2)/2)/dt-k.vy);}
      k.box=b;k.t=t;add(k,t,b);}
    boxes.forEach((b,j)=>{if(!uj.has(j)&&b.score>=.4){const k={id:++id,box:b,t,vx:0,vy:0,pts:[],cls:{}};add(k,t,b);live.push(k);}});
    for(let i=live.length-1;i>=0;i--)if(t-live[i].t>.5)done.push(...live.splice(i,1));},
    end(){done.push(...live.splice(0));return done;}};
  function add(k,t,b){const cut=b.x1<3||b.y1<3||b.x2>W-3||b.y2>H-3;      // box cut by the picture edge: its base is not the real base
    k.cls[b.cls]=(k.cls[b.cls]||0)+b.score;k.pts.push({t,x:(b.x1+b.x2)/2,y:b.y2,cut,b});}}
const median=a=>{const s=[...a].sort((x,y)=>x-y),n=s.length;return n?(s[(n-1)>>1]+s[n>>1])/2:NaN;};
const WIDE={car:1.7,'two-wheeler':.7,bicycle:.6,bus:2.5,truck:2.4};
/* Robust speed (Theil-Sen). Seen from the roadside, one end of the box is a near corner and the other a FAR corner, so the box centre
   drifts towards the point opposite the camera and reads about 3% slow. `fix` undoes that drift from the marks' own perspective. */
function speedOf(track,map,dist,road=3.75){const cls=Object.entries(track.cls).sort((a,b)=>b[1]-a[1])[0][0],wide=(WIDE[cls]||1.5)/road;
  const gap=u=>map.inv(u,1)[0]-map.inv(u,0)[0],g0=gap(0),g1=gap(dist),u0=g0===g1?dist/2:dist*g0/(g0-g1);       // u0: point square-on to the camera
  const fix=(q,v)=>{const l=map(q.b.x1,q.y)[0],r=map(q.b.x2,q.y)[0],c=(l+r)/2-u0,w=Math.abs(r-l),k=v=>Math.hypot(map.inv(dist,v)[0]-map.inv(0,v)[0],map.inv(dist,v)[1]-map.inv(0,v)[1]);
    const R=Math.min(1,k(v+wide)/k(v)),a=Math.abs(c);let L=w;for(let i=0;i<4;i++)L=w-Math.max(0,a-L/2)*(1-R);const x=a<=L/2?a:(a-L*(1-R)/4)/(1-(1-R)/2);return u0+Math.sign(c)*x;};
  const p=track.pts.filter(q=>!q.cut).map(q=>{const v=map(q.x,q.y)[1];return{t:q.t,u:fix(q,v),v,b:q.b};})
    .filter(q=>q.u>-.1*dist&&q.u<1.1*dist&&q.v>-.35&&q.v<1.35);
  if(p.length<5)return null;const us=p.map(q=>q.u),span=Math.max(...us)-Math.min(...us);if(span<.6*dist)return null;
  const s=[];for(let i=0;i<p.length;i++)for(let j=i+1;j<p.length;j++)if(p[j].t-p[i].t>.08)s.push([(p[j].u-p[i].u)/(p[j].t-p[i].t),p[j].t-p[i].t]);
  s.sort((x,y)=>x[0]-y[0]);let W=0,acc=0,m=0;s.forEach(x=>W+=x[1]);for(const x of s){acc+=x[1];if(acc>=W/2){m=x[0];break;}}
  const c=median(p.map(q=>q.u-m*q.t)),res=median(p.map(q=>Math.abs(q.u-m*q.t-c)));
  if(!isFinite(m)||Math.abs(m)<.8||res>.06*dist)return null;const mid=p[p.length>>1];
  return{id:track.id,kmh:Math.abs(m)*3.6,dir:m>0?1:-1,t0:(m>0?-c/m:(dist-c)/m),t1:(m>0?(dist-c)/m:-c/m),cls,n:p.length,res,tm:mid.t,box:mid.b};}
/* Free-flowing = at least gap seconds behind the previous vehicle in the same direction. Followers do not choose their speed. */
function markFree(v,gap=4){v.sort((a,b)=>a.t0-b.t0);const last={};v.forEach(x=>{x.free=last[x.dir]===undefined||x.t0-last[x.dir]>=gap;last[x.dir]=x.t0;});return v;}
function rng(s){return()=>{s|=0;s=s+0x6D2B79F5|0;let t=Math.imul(s^s>>>15,1|s);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296;};}
const mean=a=>a.reduce((x,y)=>x+y,0)/a.length;
const pct=(a,p)=>{const s=[...a].sort((x,y)=>x-y);if(!s.length)return NaN;const i=p*(s.length-1),k=Math.floor(i);return s[k]+(s[Math.min(k+1,s.length-1)]-s[k])*(i-k);};
function boot(f,groups,n=2000,seed=7){const r=rng(seed),o=[];for(let i=0;i<n;i++)o.push(f(...groups.map(g=>g.map(()=>g[Math.floor(r()*g.length)]))));return[pct(o,.025),pct(o,.975)];}
function summary(a,limit){if(!a.length)return null;const ov=x=>x.filter(v=>v>limit).length/x.length;const big=a.length>=10;
  return{n:a.length,mean:mean(a),v85:pct(a,.85),over:ov(a),ciMean:big?boot(mean,[a]):null,ciV85:big?boot(x=>pct(x,.85),[a]):null};}
function compare(b,a){if(b.length<10||a.length<10)return null;const d=(x,y)=>mean(y)-mean(x),e=(x,y)=>pct(y,.85)-pct(x,.85);
  const cm=boot(d,[b,a]),cv=boot(e,[b,a]);return{dMean:d(b,a),ciMean:cm,dV85:e(b,a),ciV85:cv,clear:cm[1]<0||cm[0]>0};}
function wilson(k,n){if(!n)return null;const z=1.96,p=k/n,d=1+z*z/n,c=(p+z*z/(2*n))/d,w=z*Math.sqrt(p*(1-p)/n+z*z/(4*n*n))/d;return[Math.max(0,c-w),Math.min(1,c+w)];}
/* NanoDet (Apache-2.0, OpenCV Zoo) decoding */
const KEEP={1:'bicycle',2:'car',3:'two-wheeler',5:'bus',7:'truck'};
function nms(o,th=.55){o.sort((a,b)=>b.score-a.score);const k=[];for(const b of o)if(!k.some(q=>iou(q,b)>th))k.push(b);return k;}
function decode(outs,scale,px,py,th=.35){const o=[];[8,16,32].forEach((st,l)=>{const g=416/st,c=outs.cls[l],r=outs.reg[l];
  for(let i=0;i<g*g;i++){let best=0,bc=0;for(const k in KEEP){const s=c[i*80+ +k];if(s>best){best=s;bc=+k;}}if(best<th)continue;
    const cx=(i%g)*st+(st-1)/2,cy=Math.floor(i/g)*st+(st-1)/2,d=[0,0,0,0];
    for(let e=0;e<4;e++){let z=0,s=0;for(let b=0;b<8;b++){const v=Math.exp(r[i*32+e*8+b]);z+=v;s+=v*b;}d[e]=s/z*st;}
    o.push({x1:(cx-d[0]-px)/scale,y1:(cy-d[1]-py)/scale,x2:(cx+d[2]-px)/scale,y2:(cy+d[3]-py)/scale,score:best,cls:KEEP[bc]});}});return nms(o);}
/* Is the camera set up well enough to trust? Based on the failures found in tests/geometry.test.js */
const TURN=1.35;
function setupCheck(m,dist){const f=roadMap(m,dist);if(!f)return{ok:false,msg:'The four marks do not make a usable shape. Place them again.'};
  const g=u=>f.inv(u,1)[0]-f.inv(u,0)[0],a=g(0),b=g(dist),pos=a===b?.5:a/(a-b),depth=Math.min(Math.hypot(m.a1[0]-m.a2[0],m.a1[1]-m.a2[1]),Math.hypot(m.b1[0]-m.b2[0],m.b1[1]-m.b2[1])),len=Math.hypot(m.a1[0]-m.b1[0],m.a1[1]-m.b1[1]);
  if(len<120)return{ok:false,msg:'The two lines are too close together in the picture. Film from nearer or zoom in.'};
  if(!(pos>.2&&pos<.8)||a*b>0)return{ok:false,msg:'The camera is not square-on. Stand opposite the middle of the two lines; angled filming can be wrong by 10 to 20%.'};
  const la=Math.hypot(m.a1[0]-m.a2[0],m.a1[1]-m.a2[1]),lb=Math.hypot(m.b1[0]-m.b2[0],m.b1[1]-m.b2[1]),turn=Math.max(la,lb)/Math.min(la,lb);
  if(turn>TURN)return{ok:false,msg:'One line looks much longer than the other, so the phone is turned or not opposite the middle. Turn it to face the road squarely; angled filming can be wrong by 10 to 20%.'};
  if(depth<18)return{ok:false,msg:'The road looks almost flat in the picture. Hold the phone higher so both road edges are clearly apart.'};
  return{ok:true,msg:'Set-up looks good.'};}
const api={setupCheck,roadMap,Tracker,speedOf,markFree,summary,compare,wilson,decode,nms,iou,pct,mean,median,rng,KEEP};
if(typeof module!=='undefined'&&module.exports)module.exports=api;else root.SC=api;
})(typeof self!=='undefined'?self:this);
