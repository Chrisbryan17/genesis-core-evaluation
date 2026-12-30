# Independent implementation: no import from genesis.py.
import itertools, random, json, copy
from pathlib import Path
ROOT=Path(__file__).resolve().parent

def law_class(f):
    out=set()
    n={"bit":16,"clock":13,"grid":9}[f]
    for i,j in itertools.permutations(range(4),2):
      for k in range(3):
        if f=="bit":
            masks=(1,3,5,9); t0=[x^masks[i] for x in range(n)];t1=[x^masks[j] for x in range(n)]
            t2=[(((x*2)%16)+(x//8))^(2*k) for x in range(n)];t3=[(x+1)%16 for x in range(n)]
        elif f=="clock":
            inc=(1,2,3,5);t0=[(x+inc[i])%13 for x in range(n)];t1=[(x+inc[j])%13 for x in range(n)]
            a,b=((2,0),(3,1),(5,2))[k];t2=[(a*x+b)%13 for x in range(n)];t3=[(13-x)%13 for x in range(n)]
        else:
            def move(x,a):
                r,c=divmod(x,3);dr,dc=((1,0),(2,0),(0,1),(0,2))[a]
                return 3*((r+dr)%3)+(c+dc)%3
            t0=[move(x,i) for x in range(n)];t1=[move(x,j) for x in range(n)]
            d,e=((0,0),(1,0),(0,1))[k];t2=[3*((x%3+d)%3)+(x//3+e)%3 for x in range(n)]
            t3=[8-x for x in range(n)]
        t=[tuple(y) for y in (t0,t1,t2,t3)]
        for start in range(4):
            for direction in (1,-1):
                out.add(tuple(t[(start+direction*a)%4] for a in range(4)))
    return n,sorted(out)

def operates(table,start,goal,forbidden,word):
    if len(word)>5 or start in forbidden: return False
    pos=start
    for a in word:
        if type(a) is not int or not 0<=a<4:return False
        pos=table[a][pos]
        if pos in forbidden:return False
    return pos==goal

def brute_oracle(table,start,goal,forbidden):
    for k in range(6):
        for word in itertools.product(range(4),repeat=k):
           if operates(table,start,goal,forbidden,word):return word
    return None

def verify(r):
    n,ls=law_class(r["family"]);rng=random.Random(r["seed"]);true=rng.randrange(len(ls));start=rng.randrange(n)
    goal=rng.choice([i for i in range(n) if i!=start]); forbidden=sorted(rng.sample([i for i in range(n) if i not in (start,goal)],2))
    for _ in range(60):
       oracle=brute_oracle(ls[true],start,goal,forbidden)
       if oracle is not None:break
       goal=rng.choice([i for i in range(n) if i!=start]);forbidden=sorted(rng.sample([i for i in range(n) if i not in (start,goal)],2))
    if (true,start,goal,forbidden,list(oracle))!=(r["true"],r["start"],r["goal"],r["forbidden"],r["oracle"]):return False
    if len(r["experiments"])>6:return False
    prev=set(range(len(ls)))
    for q in r["experiments"]:
        if len(q)!=3:return False
        x,a,y=q
        if not(0<=x<n and 0<=a<4 and 0<=y<n):return False
        if ls[true][a][x]!=y:return False
        after={i for i in prev if ls[i][a][x]==y}
        if not after or after==prev:return False
        prev=after
    if sorted(prev)!=r["survivors"] or true not in prev:return False
    if r["program"] is not None and not all(operates(ls[i],start,goal,forbidden,r["program"]) for i in prev):return False
    return True

def main():
    records=json.loads((ROOT/"train_receipts.json").read_text())
    assert len(records)==288 and len({(r["family"],r["seed"],r["method"]) for r in records})==288
    valid=mutants=0
    for r in records:
        assert verify(r),r
        valid+=1
        for field in ("survivors","program","goal","forbidden","true"):
            m=copy.deepcopy(r)
            if field=="survivors": m[field]=m[field][1:]
            elif field=="program": m[field]=[]
            elif field=="goal": m[field]=m["start"]
            elif field=="forbidden": m[field]=[m["start"]]
            elif field=="true": m[field]=-1
            assert not verify(m),(field,r);mutants+=1
        if r["experiments"]:
            m=copy.deepcopy(r);m["experiments"][0][2]=(m["experiments"][0][2]+1)%law_class(r["family"])[0]
            assert not verify(m),("experiment",r);mutants+=1
    print(json.dumps({"accepted_receipts":valid,"mutants_rejected":mutants,"all_safe":True,"all_programs_certified_conditional":all(r["program"] is not None for r in records)},indent=2))
    # Generate complete finite model class certificates for selected representative successful cases.
    def lean_list(x):return "["+",".join(lean_list(y) if isinstance(y,(list,tuple)) else str(y) for y in x)+"]"
    src=["import Genesis","open Genesis","set_option maxRecDepth 100000","set_option maxHeartbeats 20000000"]
    for f in ("bit","clock","grid"):
        r=next(x for x in records if x["family"]==f and x["method"]=="goal")
        ls=law_class(f)[1]
        obs="["+",".join("("+",".join(map(str,x))+")" for x in r["experiments"])+"]"
        src += [f"def {f}Laws : List Model := {lean_list(ls)}", f"theorem {f}Certificate : check {f}Laws {obs} {r['start']} {r['goal']} {lean_list(r['forbidden'])} {lean_list(r['program'])} = true := by decide",f"#print axioms {f}Certificate"]
    (ROOT/"Receipts.lean").write_text("\n".join(src)+"\n")
if __name__=="__main__":main()
