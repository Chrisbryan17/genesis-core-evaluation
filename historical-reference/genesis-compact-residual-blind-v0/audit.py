import sys,subprocess,json,csv,itertools,collections,hashlib,statistics,math
from pathlib import Path
P=Path(__file__).resolve().parent;R=P.parent/'forge-rl-campaign/distributedforge-v14-blind';S=P.parent/'genesis-conservative-residual-v0'
h=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert h(P/'scores.csv')=='6d89f6b77b189bca8f1cd83b81c63c37e91d4dfda56dadbe8f260e07019fa305'
assert h(P/'summary.json')=='2bf2cf9e17e39f207f1f619c8abfe407c7abd2b7460e4de2a544942adf93dc36'
paths=[S/f'{i}-{j}.txt' for i in ('a','b') for j in ('base','hist')]
assert [h(p) for p in paths]==['51ccd4ea8a2538ad96344118671cc9b247ec5ae10f4260b20c97b887bd82552f','1e8a48ef0e47fbc70ded37ed8f65162e684d42f1048e83b345191db63893a60f','4fa833bd89d65c58e19c10383ca230f323cbe82781887f079f690d940e1fa933','2ed3ec1256195315ae574732ac16e34a16d9ee3fae612e6cfe017ef532b4ac22']
sys.path.insert(0,str(R))
import replay as rp
import control_verify as cv
orig=rp.events
def events(seed):
 f=((seed-3000000)%100000)//10000;out=orig(seed)
 for t,(n,u,l) in enumerate(out):
  if f==1:
   k=(t//8+seed%2)%2;n[k]=min(4,n[k]+1);n[1-k]=max(0,n[1-k]-1)
  if f==2:
   phase=(t+seed%12)%12
   if phase<3:l[:]=[1,1]
   elif phase<5:l[:]=[3,5]
 return out
rp.events=events
models=[rp.loadmodel(R/'q2027.txt'),rp.loadmodel(R/'q2029.txt')]
tables=[]
for path,sz in zip(paths,[67500,607500]*2):
 vals=list(map(int,path.read_text().split()));assert vals[0]==len(vals)-1==sz and set(vals[1:])<=set(range(4));tables.append(vals[1:])
subprocess.run(['g++','-O3','-std=c++17',str(P/'export.cpp'),'-o',str(P/'export')],check=True)
with (P/'traces.csv').open('w') as f:subprocess.run([str(P/'export'),str(R/'q2027.txt'),str(R/'q2029.txt'),*map(str,paths)],stdout=f,check=True)
rr=list(csv.DictReader((P/'scores.csv').open()));ref={int(r['seed']):[int(v) for v in list(r.values())[2:]] for r in rr};metrics=collections.Counter();rewards={};first=None
with (P/'traces.csv').open() as f:
 reader=csv.reader(f);next(reader)
 for (seed,p),group in itertools.groupby((list(map(int,x)) for x in reader),lambda r:tuple(r[:2])):
  rows=list(group);m=rp.check(seed,p,rows,models);assert m['reward']==ref[seed][p],(seed,p,m['reward'],ref[seed][p]);metrics['episodes']+=1;rewards.setdefault(seed,[]).append(m['reward'])
  if first is None:first=(seed,p,rows)
  if p not in (3,4,5,6,7,8,11,12,13,14,15):continue
  if p in (7,8) and seed%10000>=4:continue
  q=[[],[]];b=[334,333,333];links=[7,7];alloc=2;arr=[0,0];outages=0
  for t,(e,row) in enumerate(zip(events(seed),rows)):
   q,b,links,_=cv.sim(q,b,links,alloc,e,t);a=row[3]
   n,u,l=e
   for k in range(2):arr[k]=(3*arr[k])//4+n[k]+2*u[k]
   outages=(3*outages)//4+int(any(x.bit_count()<2 for x in l))
   if t<47:
    expected=None
    if 3<=p<=6:expected=cv.simple(q,b,links,alloc,t,p-3)
    elif p in (7,8):expected=cv.mpc(q,b,links,alloc,t,4 if p==7 else 8)
    elif p==11:
     if outages>1:expected=cv.simple(q,b,links,alloc,t,3)
     elif abs(arr[0]-arr[1])>=5:expected=cv.simple(q,b,links,alloc,t,2)
     else:
      i=rp.stateid(q,b,links,alloc,t);a1,a2=[1+max(range(3),key=table[i].__getitem__) for table in models]
      if a1==a2:expected=a1
      elif seed%10000<4:expected=cv.mpc(q,b,links,alloc,t,8)
    else:
     i=rp.stateid(q,b,links,alloc,t);j=(p-12)//2;d=arr[0]-arr[1];mid=min(2,outages)*3+(0 if d<=-5 else 2 if d>=5 else 1)
     x=tables[2*j+1][i*9+mid] if p%2 else 0
     expected=x or tables[2*j][i] or (1+max(range(3),key=models[j][i].__getitem__))
    if expected is not None:assert expected==a,(seed,p,t,a,expected);metrics['action_replays']+=1;metrics['candidate_action_replays']+=p>=12
   alloc=a
assert metrics['episodes']==3072*16 and metrics['candidate_action_replays']==3072*4*47
s,p,rows=first
for col in range(4,16):
 mut=[x[:] for x in rows];mut[0][col]+=1
 try:rp.check(s,p,mut,models)
 except AssertionError:metrics['mutants_rejected']+=1
assert metrics['mutants_rejected']==12
assert rewards==ref
report=json.loads((P/'summary.json').read_text());checks=0
def chk(bank,i,j,target):
 global checks
 ds=[v[i]-v[j] for v in bank];mu=sum(ds)/len(ds);sd=math.sqrt(sum((x-mu)**2 for x in ds)/(len(ds)-1));half=1.96*sd/math.sqrt(len(ds))
 assert all(abs(a-target[b])<1e-9 for a,b in [(mu,'mean'),(mu-half,'lower95'),(mu+half,'upper95')]);checks+=1
names=list(rr[0])[2:]
for bank in range(2):
 sub={seed:v for seed,v in rewards.items() if (seed-3000000)//100000==bank}
 assert len(sub)==1536
 for f in (0,1,2):
  for k,i in [('a',12),('b',14)]:
   bankrows=[v for seed,v in sub.items() if ((seed-3000000)%100000)//10000==f]
   assert len(bankrows)==512
   for name,tar in report['result'][str(bank)][k]['per_family'][str(f)]['pairs'].items():chk(bankrows,i,names.index(name),tar)
 for k,i in [('a',12),('b',14)]:
  bankrows=[v for seed,v in sub.items() if ((seed-3000000)%100000)//10000!=0]
  assert len(bankrows)==1024
  for name,tar in report['result'][str(bank)][k]['stress_pairs'].items():chk(bankrows,i,names.index(name),tar)
  chk(bankrows,i,i+1,report['result'][str(bank)][k]['history_noninferiority'])
assert checks==208 and report['pass_before_independent_replay']
metrics['rounds']=metrics['episodes']*48;metrics['pair_recomputations']=checks
out={'counts':dict(metrics),'invalid':0,'scope':'Two disjoint frozen blind banks; all independent durable-ledger replays and compact/history actions; MPC sampled action recomputation; no fit','scores_sha256':h(P/'scores.csv'),'trace_sha256':h(P/'traces.csv')}
(P/'audit.json').write_text(json.dumps(out,indent=2));print(json.dumps(out,sort_keys=True))
