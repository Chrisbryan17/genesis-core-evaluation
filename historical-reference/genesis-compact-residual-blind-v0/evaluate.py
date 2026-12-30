from pathlib import Path
import subprocess,csv,json,hashlib,statistics,math
P=Path(__file__).resolve().parent;S=P.parent/'genesis-conservative-residual-v0';R=P.parent/'forge-rl-campaign/distributedforge-v14-blind';C=P.parent/'genesis-compact-residual-v0'
h=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
a=json.loads((C/'audit.json').read_text());assert a['invalid']==0 and a['counts']['episodes']==24576 and a['counts']['candidate_action_replays']==288768 and a['counts']['mutants_rejected']==12
assert h(C/'scores.csv')=='dc9f331b76adca1fe8da651cbf76db82de4cb9abbf902ad82237973e7c2750a2'
paths=[S/f'{i}-{j}.txt' for i in ('a','b') for j in ('base','hist')]
assert [h(p) for p in paths]==['51ccd4ea8a2538ad96344118671cc9b247ec5ae10f4260b20c97b887bd82552f','1e8a48ef0e47fbc70ded37ed8f65162e684d42f1048e83b345191db63893a60f','4fa833bd89d65c58e19c10383ca230f323cbe82781887f079f690d940e1fa933','2ed3ec1256195315ae574732ac16e34a16d9ee3fae612e6cfe017ef532b4ac22']
assert [h(R/p) for p in ('q2027.txt','q2029.txt')]==['2a88c3f7aec0db7b10ffdf2d25c92d2c6dab6e933b3cd1f8853a74d739bdadfd','f96fe3a50dadf6b43c1a5210d6ece73a6087d971d9a6ac9fbf32b9dc1df25b92']
assert (P/'eval.cpp').read_text()==(C/'eval.cpp').read_text().replace('for(int f=0;f<3;f++)for(int j=0;j<512;j++){int seed=2000000+10000*f+j;', 'for(int bank=0;bank<2;bank++)for(int f=0;f<3;f++)for(int j=0;j<512;j++){int seed=3000000+100000*bank+10000*f+j;')
subprocess.run(['g++','-O3','-std=c++17',str(P/'eval.cpp'),'-o',str(P/'eval')],check=True)
out=P/'scores.csv';assert not out.exists()
with out.open('w') as stream:r=subprocess.run([str(P/'eval'),'eval',str(R/'q2027.txt'),str(R/'q2029.txt'),*map(str,paths)],stdout=stream,stderr=subprocess.PIPE,text=True,check=True)
rows=list(csv.DictReader(out.open()));assert len(rows)==3072 and len({x['seed'] for x in rows})==3072
def pair(rs,a,b):
 z=[int(x[a])-int(x[b]) for x in rs];m=statistics.mean(z);s=statistics.stdev(z)/math.sqrt(len(z));return {'mean':m,'lower95':m-1.96*s,'upper95':m+1.96*s}
controls=list(rows[0])[2:14];res={};gate=True
for bank in range(2):
 sub=[x for x in rows if (int(x['seed'])-3000000)//100000==bank];assert len(sub)==1536
 stress=[x for x in sub if x['family']!='0'];res[str(bank)]={}
 for k,anchor in [('a','q1'),('b','q2')]:
  w=k+'_base';hist=k+'_hist';pairs={x:pair(stress,w,x) for x in controls};his=pair(stress,w,hist);p=all(x['lower95']>0 for x in pairs.values()) and his['lower95']>=-1;per={}
  for f in range(3):
   rr=[x for x in sub if int(x['family'])==f];assert len(rr)==512;d={x:pair(rr,w,x) for x in controls+[hist]};good=all(v['mean']>=-1 for v in d.values()) and (f!=0 or d[anchor]['lower95']>0);p=p and good;per[str(f)]={'pairs':d,'pass':good}
  res[str(bank)][k]={'stress_pairs':pairs,'history_noninferiority':his,'per_family':per,'pass_before_replay':p};gate=gate and p
report={'result':res,'pass_before_independent_replay':gate,'override_log':r.stderr.strip(),'scope':'two disjoint blind banks, frozen policies, no fit; distinct declared regimes, not unseen-family transfer'}
(P/'summary.json').write_text(json.dumps(report,indent=2));print(json.dumps({'pass':gate,'worst':{f'{b}/{k}':min((v['lower95'],name,v['mean']) for name,v in m['stress_pairs'].items()) for b,x in res.items() for k,m in x.items()},'scores_sha256':h(out),'summary_sha256':h(P/'summary.json')},sort_keys=True))
