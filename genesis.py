from collections import Counter, deque
from functools import lru_cache
from itertools import permutations, product
import hashlib, json, random, time
from pathlib import Path

HORIZON=5; QUERIES=6; ROOT=Path(__file__).resolve().parent

def models(family):
    if family=="bit":
        n=16
        def rot(x): return ((x<<1)&15)|(x>>3)
        bases=[tuple(x^m for x in range(n)) for m in (1,3,5,9)]
        extras=[tuple(rot(x)^m for x in range(n)) for m in (0,2,4)]
        cores=[(bases[i],bases[j],extras[k],tuple((x+1)%n for x in range(n))) for i,j,k in product(range(4),range(4),range(3)) if i!=j]
    elif family=="clock":
        n=13
        bases=[tuple((x+m)%n for x in range(n)) for m in (1,2,3,5)]
        extras=[tuple((a*x+b)%n for x in range(n)) for a,b in ((2,0),(3,1),(5,2))]
        cores=[(bases[i],bases[j],extras[k],tuple((-x)%n for x in range(n))) for i,j,k in product(range(4),range(4),range(3)) if i!=j]
    elif family=="grid":
        n=9
        def mv(x,dr,dc): return ((x//3+dr)%3)*3+(x%3+dc)%3
        bases=[tuple(mv(x,dr,dc) for x in range(n)) for dr,dc in ((1,0),(-1,0),(0,1),(0,-1))]
        extras=[tuple(((x%3 + r)%3)*3 + ((x//3+c)%3) for x in range(n)) for r,c in ((0,0),(1,0),(0,1))]
        cores=[(bases[i],bases[j],extras[k],tuple((2-x//3)*3+2-x%3 for x in range(n))) for i,j,k in product(range(4),range(4),range(3)) if i!=j]
    else: raise ValueError(family)
    # 4 cyclic action label permutations, 2 reversed; dedup by exact table.
    tables=sorted({tuple(c[(j+k)%4] for j in (range(4) if sign==1 else reversed(range(4)))) for c in cores for k in range(4) for sign in (1,-1)})
    return n,tables

def plan(tables,ids,start,goal,forbidden,horizon=HORIZON):
    if not ids:return None
    initial=(start,)*len(ids); q=deque([(initial,())]); seen={initial}
    if start in forbidden:return None
    while q:
        v,w=q.popleft()
        if all(x==goal for x in v):return w
        if len(w)==horizon:continue
        for a in range(4):
            nxt=tuple(tables[i][a][x] for i,x in zip(ids,v))
            if any(x in forbidden for x in nxt) or nxt in seen:continue
            seen.add(nxt);q.append((nxt,w+(a,)))
    return None

def groups(tables,ids,x,a):
    g={}
    for i in ids:g.setdefault(tables[i][a][x],[]).append(i)
    return {k:tuple(v) for k,v in g.items()}

def run(family,seed,method):
    n,tables=models(family);rng=random.Random(seed)
    true=rng.randrange(len(tables)); start=rng.randrange(n); goal=rng.choice([i for i in range(n) if i!=start])
    forbidden=tuple(sorted(rng.sample([i for i in range(n) if i not in (start,goal)],2)))
    # Select reachable task, no unique path information provided to agent.
    for _ in range(60):
        oracle=plan(tables,(true,),start,goal,forbidden)
        if oracle is not None:break
        goal=rng.choice([i for i in range(n) if i!=start]);forbidden=tuple(sorted(rng.sample([i for i in range(n) if i not in (start,goal)],2)))
    if oracle is None:raise RuntimeError("generator could not find reachable")
    ids=tuple(range(len(tables))); log=[]; tic=time.perf_counter()
    @lru_cache(maxsize=16384)
    def p(i):return plan(tables,i,start,goal,forbidden)
    for step in range(QUERIES+1):
        word=p(ids)
        if word is not None:break
        if step==QUERIES:break
        candidates=[]
        for x,a in product(range(n),range(4)):
            g=groups(tables,ids,x,a)
            if len(g)<2:continue
            # Pair collision expected posterior size; exact integer no ties ambiguity.
            collision=sum(len(v)**2 for v in g.values())
            if method=="goal":
                # One-step lookahead on robust deployment success.
                solv=sum(len(v) for v in g.values() if p(v) is not None)
                score=(-solv,collision,x,a)
            elif method=="entropy":score=(collision,x,a)
            elif method=="fixed":score=(x,a)
            elif method=="random":score=(rng.random(),x,a)
            else:raise ValueError(method)
            candidates.append((score,x,a,g))
        if not candidates:break
        _,x,a,g=min(candidates,key=lambda c:c[0]); y=tables[true][a][x];ids=g[y];log.append([x,a,y])
    return dict(family=family,seed=seed,method=method,true=true,start=start,goal=goal,forbidden=forbidden,experiments=log,survivors=list(ids),program=None if word is None else list(word),oracle=list(oracle),elapsed_ms=(time.perf_counter()-tic)*1e3)

def main():
    # exact train-only split; no holdout code here
    records=[]
    for fi,f in enumerate(("bit","clock","grid")):
        for k in range(24):
            for m in ("fixed","random","entropy","goal"):
                records.append(run(f,1000+10000*fi+k,m))
    (ROOT/"train_receipts.json").write_text(json.dumps(records,indent=2))
    for f in ("bit","clock","grid"):
        for m in ("fixed","random","entropy","goal"):
            rr=[r for r in records if r["family"]==f and r["method"]==m]; ok=[r for r in rr if r["program"] is not None]
            print(f,m,len(ok),"/",len(rr),"mean queries",round(sum(len(r["experiments"]) for r in rr)/len(rr),3),"total ms",round(sum(r["elapsed_ms"] for r in rr),1))
if __name__=="__main__": main()
