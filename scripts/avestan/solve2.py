# fast solver: letters-only clusters keep positions fixed; tiny clusters fixed to the consensus SP/letters from stage 1
import numpy as np, collections, math, random, sys, json, pickle
O=4
def build_lm(txt):
    cnt=[collections.Counter() for _ in range(O+1)]
    for n in range(1,O+1):
        for i in range(len(txt)-n+1): cnt[n][txt[i:i+n]]+=1
    tot=[collections.Counter() for _ in range(O+1)]; typ=[collections.Counter() for _ in range(O+1)]
    for n in range(2,O+1):
        for k,v in cnt[n].items(): tot[n][k[:-1]]+=v; typ[n][k[:-1]]+=1
    V=len(cnt[1])+1; t1=sum(cnt[1].values()); cache={}
    def lp(g):  # g: string of up to O chars, last is predicted
        if g in cache: return cache[g]
        c=g[-1]; pr=(cnt[1][c]+0.5)/(t1+0.5*V)
        for n in range(2,len(g)+1):
            hh=g[-n:-1]; T=tot[n][hh]
            if T==0: continue
            u=typ[n][hh]; lam=T/(T+u); pr=lam*cnt[n][hh+c]/T+(1-lam)*pr
        cache[g]=math.log(pr); return cache[g]
    return lp
def solve(seq, fixed, letters, lp, rng, sweeps=8, restarts=6, init=None, prior=None):
    # seq: list of tokens (cluster ids, or fixed strings ' '), fixed: dict cluster->char
    occ=collections.defaultdict(list)
    for i,t in enumerate(seq):
        if not isinstance(t,str) and t not in fixed: occ[t].append(i)
    cl=sorted(occ,key=lambda c:-len(occ[c]))
    def ch(a,t): return t if isinstance(t,str) else (fixed[t] if t in fixed else a[t])
    def local(a,c,val):
        old=a[c]; a[c]=val; s=0.0; seen=set()
        for i in occ[c]:
            for j in range(i,min(len(seq),i+O)):
                if j in seen or j==0: continue
                seen.add(j); s+=lp(''.join(ch(a,seq[k]) for k in range(max(0,j-O+1),j+1)))
        a[c]=old; return s
    best=None
    for r in range(restarts):
        a={c:(init[c] if init and r==0 else rng.choice(letters)) for c in cl}
        for sw in range(sweeps):
            changed=0
            for c in cl:
                sc={v:local(a,c,v)+((prior[c].get(v,-5.0)*len(occ[c])) if prior and c in prior else 0) for v in letters}
                v=max(sc,key=sc.get)
                if v!=a[c]: a[c]=v; changed+=1
            if changed==0: break
        tot=sum(lp(''.join(ch(a,seq[k]) for k in range(max(0,j-O+1),j+1))) for j in range(1,len(seq)))
        if best is None or tot>best[0]: best=(tot,dict(a))
        print(' restart',r,'score',round(tot),'sweeps',sw+1,flush=True)
    return best
if __name__=='__main__':
    corpus=open('work/corpus_avst.txt').read()
    rng=random.Random(1)
    test=corpus[-12000:]; train=' '+corpus[:-12000]+' '
    lp=build_lm(train)
    letters=sorted(set(train)-{' '})
    # synthetic: each letter -> 1..3 variant clusters, ~140 clusters total
    var={}; nid=0
    for c in letters: k=rng.choice([1,2,3]); var[c]=list(range(nid,nid+k)); nid+=k
    seq=[' ']+[(c if c==' ' else rng.choice(var[c])) for c in test[:9000]]
    truth={v:c for c,vs in var.items() for v in vs}
    print('clusters',nid)
    sc,a=solve(seq,{},letters,lp,rng,sweeps=10,restarts=int(sys.argv[1]) if len(sys.argv)>1 else 4)
    n=sum(1 for t in seq if not isinstance(t,str)); ok=sum(1 for t in seq if not isinstance(t,str) and a.get(t)==truth[t])
    print('token accuracy %.3f'%(ok/n))
