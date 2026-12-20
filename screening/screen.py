"""SpeedCliff screening: where does an upgraded rural road meet a village or school?

The speeds come from Indian standards, not from measurements:
  50 km/h  ruling design speed, village roads, plain terrain (NRIDA, 'Choice of low cost standards...', Table 1)
  25 km/h  value for light vehicles where an NH/SH passes through a village (IRC:99-2018, Table 4.1); borrowed here,
           because the code gives no figure for village roads themselves
  25 km/h  maximum near schools                                 (IRC:99-2018, cl. 4.1.2)
Input: PMGSY Rural Connectivity Datasets, Ministry of Rural Development, 2022 (Government Open Data Licence - India),
       zips from github.com/datameet/pmgsy-geosadak saved as data_<Layer>_<State>.zip, and data/MasterData.xls saved as md.xls
Usage: python screen.py DATA_DIR APP_DATA_DIR
"""
import sys,os,io,json,glob,zipfile,re,collections,math
import numpy as np, shapefile
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter1d
D,O=sys.argv[1],sys.argv[2]
STEP=10.; V_DESIGN=50.; V_VILLAGE=25.; EF=.22; R_MIN=15.
R_HAB,R_SCH,POP=150.,100.,250
A_ACC=.6; MIN_RUN=100.       # a stop counts only if the road lets a driver reach >=45 km/h before it
def layer(name,st):
    z=zipfile.ZipFile(os.path.join(D,f'data_{name}_{st}.zip')); n=[x[:-4] for x in z.namelist() if x.endswith('.shp')]
    if not n: return None
    f=lambda e: io.BytesIO(z.read(n[0]+e))
    return shapefile.Reader(shp=f('.shp'),shx=f('.shx'),dbf=f('.dbf'),encodingErrors='replace')
def resample(P):
    P=P[np.r_[True,np.hypot(*np.diff(P,axis=0).T)>.01]]
    if len(P)<2: return None
    s=np.r_[0,np.cumsum(np.hypot(*np.diff(P,axis=0).T))]
    if s[-1]<300: return None
    t=np.arange(0,s[-1],STEP); return np.column_stack([np.interp(t,s,P[:,0]),np.interp(t,s,P[:,1])])
def radius(Q):
    X=gaussian_filter1d(Q,2,axis=0,mode='nearest'); d=np.gradient(X,STEP,axis=0); dd=np.gradient(d,STEP,axis=0)
    return 1/np.maximum(np.abs(d[:,0]*dd[:,1]-d[:,1]*dd[:,0])/np.maximum(np.hypot(*d.T),1e-6)**3,1e-6)
def profile(cap):
    """speed reachable if the driver obeys each cap only on reaching it, then accelerates"""
    v=np.empty(len(cap)); v[0]=min(20,cap[0])
    for i in range(1,len(cap)): v[i]=min(cap[i],3.6*math.sqrt((v[i-1]/3.6)**2+2*A_ACC*STEP))
    return v
def entries(zone,bend):
    """zone: bool per sample. returns list of (start,end,runup_m) with runup = metres at >=45 km/h just before entry, best direction"""
    n=len(zone); out=[]; d=np.diff(np.r_[0,zone.astype(int),0]); A=np.where(d==1)[0]; B=np.where(d==-1)[0]
    # merge zones closer than 100 m: a driver does not speed up in between
    m=[]
    for a,b in zip(A,B):
        if m and a-m[-1][1]<10: m[-1][1]=b
        else: m.append([a,b])
    z=np.zeros(n,bool)
    for a,b in m: z[a:b]=True
    cap=np.where(z,V_VILLAGE,bend); f=profile(cap); r=profile(cap[::-1])[::-1]
    for a,b in m:
        i=a-1; run1=0
        while i>=0 and f[i]>=45 and not z[i]: run1+=STEP; i-=1
        i=b; run2=0
        while i<n and r[i]>=45 and not z[i]: run2+=STEP; i+=1
        out.append((a,b,run1,run2))
    return out
def simplify(Q,tol=12.):
    keep=np.zeros(len(Q),bool); keep[[0,-1]]=True; st=[(0,len(Q)-1)]
    while st:
        a,b=st.pop()
        if b-a<2: continue
        u=Q[b]-Q[a]; L=np.hypot(*u); w=Q[a+1:b]-Q[a]
        dist=np.abs(u[0]*w[:,1]-u[1]*w[:,0])/L if L>1 else np.hypot(*w.T)
        k=int(dist.argmax())
        if dist[k]>tol: k+=a+1; keep[k]=True; st+= [(a,k),(k,b)]
    return np.where(keep)[0]
import xlrd
_w=xlrd.open_workbook(os.path.join(D,'md.xls')).sheet_by_index(0); DN={int(_w.cell_value(i,2)):str(_w.cell_value(i,3)).strip() for i in range(1,_w.nrows)}   # MasterData.xls from the same source
rng=np.random.default_rng(1); summ=[]; val=collections.Counter(); per_state_val={}
for path in sorted(glob.glob(os.path.join(D,'data_Proposals_*.zip'))):
    st=re.search(r'Proposals_(.+)\.zip',path)[1]; pr=layer('Proposals',st)
    if pr is None or len(pr)==0: continue
    pt=[s.points[0] for s in pr.iterShapes() if s.points]; lat0=float(np.median([p[1] for p in pt]))
    KX,KY=111320*math.cos(math.radians(lat0)),110700.
    lo=np.percentile(pt,1,axis=0)-1.5; hi=np.percentile(pt,99,axis=0)+1.5
    xy=lambda P:np.asarray(P,float)*[KX,KY]
    ok=lambda P:np.isfinite(P).all(1)&(P>lo).all(1)&(P<hi).all(1)
    h=layer('Habitation',st); f=layer('Facilities',st)
    hr=[(s.points[0],r['HAB_NAME'],r['TOT_POPULA'] or 0) for s,r in zip(h.iterShapes(),h.iterRecords()) if s.points]
    H=np.array([x[0] for x in hr],float); k=ok(H)&(np.array([x[2] for x in hr])>=POP); bad=int((~ok(H)).sum())
    hr=[x for x,y in zip(hr,k) if y]; HT=cKDTree(xy(H[k]))
    fr=[(s.points[0],r['FAC_DESC'],r['FAC_CATEGO']) for s,r in zip(f.iterShapes(),f.iterRecords()) if s.points]
    F=np.array([x[0] for x in fr],float); kk=ok(F); fr=[x for x,y in zip(fr,kk) if y]; F=F[kk]
    edu=np.array([x[2]=='Education' for x in fr]); fs=[x for x,e in zip(fr,edu) if e]
    ST=cKDTree(xy(F[edu])); OT=cKDTree(xy(F[~edu]))       # OT: non-school facilities, GPS-tagged in a separate survey
    roads={}; 
    for s,r in zip(pr.iterShapes(),pr.iterRecords()):
        e=roads.setdefault(r['MRL_ID'],dict(n=r['WORK_NAME'].strip(),d=r['DISTRICT_I'],y=r['IMS_YEAR'],L=float(r['PROPOSED_L'] or 0),parts=[]))
        q=list(s.parts)+[len(s.points)]
        for a,b in zip(q[:-1],q[1:]):
            P=np.array(s.points[a:b],float)
            if b-a>1 and ok(P).all():
                Q=resample(xy(P))
                if Q is not None: e['parts'].append(Q)
    out=[]; c=collections.Counter(); kmT=0; v=collections.Counter()
    for mid,e in roads.items():
        if not e['parts']: c['no_geometry']+=1; continue
        stops=[]; segs=[]; off=0.
        for pi,Q in enumerate(e['parts']):
            R=radius(Q); bend=np.where(R<R_MIN,V_DESIGN,np.minimum(V_DESIGN,np.sqrt(127*R*EF)))
            dh,ih=HT.query(Q); ds,is_=ST.query(Q); zone=(dh<R_HAB)|(ds<R_SCH)
            for a,b,r1,r2 in entries(zone,bend):
                run=max(r1,r2)
                names=[]; pop=0
                for j in dict.fromkeys(ih[a:b][dh[a:b]<R_HAB]): names.append(hr[j][1].strip()); pop+=hr[j][2]
                sch=[fs[j][1].strip() for j in dict.fromkeys(is_[a:b][ds[a:b]<R_SCH])]
                if run<MIN_RUN: c['slow_anyway']+=1; continue
                i=a if r1>=r2 else b-1
                stops.append([round(off+a*STEP/1000,2),round(off+b*STEP/1000,2),round(Q[a][1]/KY,5),round(Q[a][0]/KX,5),round(Q[b-1][1]/KY,5),round(Q[b-1][0]/KX,5),int(r1),int(r2),int(pop),names[:3],sch[:3]])
                c['stop']+=1; c['school']+=bool(sch); c['village']+=bool(names)
                if names:                          # validation A: is there an independently surveyed facility at the flagged village?
                    v['flag_n']+=1; v['flag_hit']+=bool((OT.query(Q[a:b])[0]<150).any())
                    w=b-a                          # control: same-length stretch, random place, same road, outside flagged zones
                    for _ in range(20):
                        x=int(rng.integers(0,max(1,len(Q)-w)))
                        if not zone[x:x+w].any() and x+w<=len(Q): v['ctrl_n']+=1; v['ctrl_hit']+=bool((OT.query(Q[x:x+w])[0]<150).any()); break
            ix=simplify(Q); segs.append([[int(round(Q[i][1]/KY*1e5)),int(round(Q[i][0]/KX*1e5))] for i in ix]); off+=len(Q)*STEP/1000
        kmT+=off; a5=e['L']>5
        c['roads']+=1; c['audit' if a5 else 'noaudit']+=1; c['stops_noaudit']+=0 if a5 else len(stops); c['roads_with_stop']+=bool(stops)
        c['pop_noaudit']+=0 if a5 else sum(s[8] for s in stops); c['sch_noaudit']+=0 if a5 else sum(bool(s[10]) for s in stops); c['noaudit_with_stop']+=(not a5) and bool(stops)
        for g in segs:
            for j in range(len(g)-1,0,-1): g[j]=[g[j][0]-g[j-1][0],g[j][1]-g[j-1][1]]
        stops.sort(key=lambda s:(-bool(s[10]),-max(s[6],s[7])))
        out.append([mid,e['n'],e['d'],e['y'],round(e['L'],3),round(off,2),segs,stops])
    json.dump(dict(state=st,districts={str(r[2]):DN.get(r[2],'District '+str(r[2])) for r in out},roads=out),open(os.path.join(O,st+'.json'),'w'),separators=(',',':'),ensure_ascii=False)
    summ.append(dict(state=st,roads=c['roads'],km=round(kmT),audit=c['audit'],noaudit=c['noaudit'],stops=c['stop'],villages=c['village'],schools=c['school'],roads_with_stop=c['roads_with_stop'],noaudit_with_stop=c['noaudit_with_stop'],stops_noaudit=c['stops_noaudit'],schools_noaudit=c['sch_noaudit'],pop_noaudit=c['pop_noaudit'],slow_anyway=c['slow_anyway'],bad_points=bad,no_geometry=c['no_geometry'],val=dict(v)))
    val.update(v); print(summ[-1],flush=True)
tot={k:sum(s[k] for s in summ) for k in summ[0] if k not in('state','val')}
print('TOTAL',tot); print('VAL',dict(val),{k:round(val[k+'_hit']/val[k+'_n'],3) for k in('flag','ctrl')})
json.dump(dict(states=summ,total=tot,val=dict(val)),open(os.path.join(O,'summary.json'),'w'),indent=1)
