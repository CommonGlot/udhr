import sys, random, collections
sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__))); import solve2 as S2
corpus=open('work/corpus_avst.txt').read()
# domain shift: last 15% of corpus (later books) as test, rest as LM
cut=int(len(corpus)*0.85); test=corpus[cut:cut+9000]; lp=S2.build_lm(' '+corpus[:cut]+' ')
letters=sorted(set(corpus)-{' '})
for noise in (0.0,0.05,0.10,0.20):
    rng=random.Random(7); var={}; nid=0
    for c in letters: k=rng.choice([2,3,4,5]); var[c]=list(range(nid,nid+k)); nid+=k
    seq=[' ']; truth={v:c for c,vs in var.items() for v in vs}
    for c in test:
        if c==' ': seq.append(' '); continue
        r=rng.random()
        if r<noise/3: continue                       # dropped letter
        if r<2*noise/3: seq.append(rng.randrange(nid)); continue   # wrong cluster
        seq.append(rng.choice(var[c]))
        if r<noise: seq.append(rng.randrange(nid))  # inserted junk
    sc,a=S2.solve(seq,{},letters,lp,rng,sweeps=10,restarts=3)
    toks=[t for t in seq if not isinstance(t,str)]
    # accuracy over cluster ids (what we would publish = cluster->letter map), weighted by use
    cnt=collections.Counter(toks); ok=sum(n for t,n in cnt.items() if a.get(t)==truth[t])
    print('noise',noise,'clusters',nid,'map accuracy (token-weighted) %.3f'%(ok/sum(cnt.values())),'per letter %.2f'%(sc/len(seq)),flush=True)
