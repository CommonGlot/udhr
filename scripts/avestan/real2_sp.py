import sys, json, pickle, collections, random, numpy as np
sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__))); import solve2 as S2
S=pickle.load(open('work/state_rc.pkl','rb')); G=S['glyphs']; M=S['mem']
cid={i:j for j,m in enumerate(M) for i in m}
L=collections.defaultdict(list)
for i,g in enumerate(G): L[(g['img'],g['line'])].append(i)
GAP=int(sys.argv[2]) if len(sys.argv)>2 else 24
seq=[' ']
for k in sorted(L):
    ids=sorted(L[k],key=lambda i:-G[i]['x1'])
    for a,b in zip(ids,ids[1:]+[None]):
        g=G[a]
        if g['bot']-g['top']+1<=4 and g['x1']-g['x0']<=4:
            if seq[-1]!=' ': seq.append(' ')
            continue
        seq.append(cid[a])
        if (b is None or G[a]['x0']-G[b]['x1']>=GAP) and seq[-1]!=' ': seq.append(' ')
corpus=open('work/corpus_avst.txt').read()
half=len(sys.argv)>3 and sys.argv[3]=='half'
lp=S2.build_lm(' '+(corpus[:len(corpus)//2] if half else corpus)+' ')
letters=sorted(set(corpus)-{' '})
HW={j:(np.median([G[i]['bot']-G[i]['top']+1 for i in M[j]]),np.median([G[i]['x1']-G[i]['x0'] for i in M[j]])) for j in range(len(M))}
TINY={j for j,(h,w) in HW.items() if h<=6 and w<=7}
# patch solve(): per-cluster value sets
orig=S2.solve
def solve(seq,fixed,letters,lp,rng,**kw):
    S2_letters=letters
    return orig(seq,fixed,letters,lp,rng,**kw)
rng=random.Random(int(sys.argv[1]))
# tiny clusters: decide letter-vs-space inside the solver by giving them the space option
import types
vals_tiny=letters+[' ']
src=open(__import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)),'solve2.py')).read()
best=None
TAU=float(sys.argv[5]) if len(sys.argv)>5 else 0
prior=None
if TAU>0:
    V=np.load('work/V.npy'); T=S['T']; prior={}
    for j in range(len(M)):
        v=V[M[j]].mean(0); v-=v.mean(); v/=np.linalg.norm(v)+1e-9
        cs={t[0]:float((t[2]*v).sum()) for t in T if t[0] in letters}
        mx=max(cs.values()); z=np.log(sum(np.exp((x-mx)/TAU) for x in cs.values()))
        prior[j]={k:(x-mx)/TAU-z for k,x in cs.items()}
        prior[j][' ']=-5.0
import os
FIX={}
if os.environ.get('CRIB'):
    F='𐬟'; R='𐬭'; Mm='𐬨'; Nn='𐬥'
    for c in (299,302,174): FIX[c]=F
    for c in (313,236,102): FIX[c]=Mm
    for c in (113,46,254): FIX[c]=R
    for c in (281,167): FIX[c]=Nn
sc,a=S2.solve(seq,FIX,vals_tiny,lp,rng,prior=prior,sweeps=12,restarts=int(sys.argv[4]) if len(sys.argv)>4 else 6)
a.update(FIX)
out=''.join(t if isinstance(t,str) else a[t] for t in seq)
nchar=sum(1 for c in out if c!=' ')
print('score',round(sc),'per letter',round(sc/len(out),3))
json.dump(dict(score=sc,assign={str(k):v for k,v in a.items()},gap=GAP,half=half),open(f'work/sp_sol2_{os.environ.get("CRIB","")}t{sys.argv[5] if len(sys.argv)>5 else 0}_{sys.argv[1]}_{GAP}_{"half" if half else "full"}.json','w'),ensure_ascii=False)
open(f'work/sp_dec2_{sys.argv[1]}_{GAP}.txt','w').write(out)
print(out[:400])
