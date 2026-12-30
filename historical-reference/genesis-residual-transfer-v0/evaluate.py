from pathlib import Path
import subprocess,csv,json,hashlib,statistics,math
P=Path(__file__).resolve().parent;S=P.parent/'genesis-conservative-residual-v0';R=P.parent/'forge-rl-campaign/distributedforge-v14-blind';B=P.parent/'genesis-compact-residual-blind-v0'
h=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
receipt=json.loads((B/'audit.json').read_text());assert receipt['invalid']==0 and receipt['counts']['episodes']==49152 and receipt['counts']['candidate_action_replays']==577536 and receipt['counts']['pair_recomputations']==208
assert h(B/'scores.csv')=='6d89f6b77b189bca8f1cd83b81c63c37e91d4dfda56dadbe8f260e07019fa305'
paths=[S/f'{i}-{j}.txt' for i in ('a','b') for j in ('base','hist')]
assert [h(p) for p in paths]==['51ccd4ea8a2538ad96344118671cc9b247ec5ae10f4260b20c97b887bd82552f','1e8a48ef0e47fbc70ded37ed8f65162e684d42f1048e83b345191db63893a60f','4fa833bd89d65c58e19c10383ca230f323cbe82781887f079f690d940e1fa933','2ed3ec1256195315ae574732ac16e34a16d9ee3fae612e6cfe017ef532b4ac22']
assert [h(R/p) for p in ('q2027.txt','q2029.txt')]==['2a88c3f7aec0db7b10ffdf2d25c92d2c6dab6e933b3cd1f8853a74d739bdadfd','f96fe3a50dadf6b43c1a5210d6ece73a6087d971d9a6ac9fbf32b9dc1df25b92']
subprocess.run(['g++','-O3','-std=c++17',str(P/'eval.cpp'),'-o',str(P/'eval')],check=True)
out=P/'scores.csv';assert not out.exists()
with out.open('w') as stream:r=subprocess.run([str(P/'eval'),'eval',str(R/'q2027.txt'),str(R/'q2029.txt'),*map(str,paths)],stdout=stream,stderr=subprocess.PIPE,text=True,check=True)
rows=list(csv.DictReader(out.open()));assert len(rows)==1024 and len({x['seed'] for x in rows})==1024
def pair(rs,a,b):
 z=[int(x[a])-int(x[b]) for x in rs];m=statistics.mean(z);s=statistics.stdev(z)/math.sqrt(len(z));return {'mean':m,'lower95':m-1.96*s,'upper95':m+1.96*s}
controls=list(rows[0])[2:14];res={};gate=True
for k in ('a','b'):
 w=k+'_base';hist=k+'_hist';pairs={x:pair(rows,w,x) for x in controls};his=pair(rows,w,hist);p=all(x['lower95']>0 for x in pairs.values());per={}
 for f in range(4):
  rr=[x for x in rows if int(x['family'])==f];assert len(rr)==256;d={x:pair(rr,w,x) for x in controls+[hist]};good=all(d[x]['mean']>=-1 for x in controls);p=p and good;per[str(f)]={'pairs':d,'pass':good}
 res[k]={'ood_pairs':pairs,'history_diagnostic':his,'per_family':per,'pass_before_replay':p};gate=gate and p
report={'result':res,'pass_before_independent_replay':gate,'override_log':r.stderr.strip(),'scope':'four unseen synthetic disturbance families, frozen policies, no fit'}
(P/'summary.json').write_text(json.dumps(report,indent=2));print(json.dumps({'pass':gate,'worst':{k:min((v['lower95'],name,v['mean']) for name,v in m['ood_pairs'].items()) for k,m in res.items()},'families':{k:{f:v['pass'] for f,v in m['per_family'].items()} for k,m in res.items()},'scores_sha256':h(out),'summary_sha256':h(P/'summary.json')},sort_keys=True))
