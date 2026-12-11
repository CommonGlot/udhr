import json, glob, pickle, collections, numpy as np, unicodedata as ud
S=pickle.load(open('work/state_rc.pkl','rb')); M=S['mem']; T=S['T']
V=np.load('work/V.npy')
sols=[json.load(open(f)) for f in sorted(glob.glob('work/sp_sol2_*'))]
best=max(sols,key=lambda s:s['score'])['assign']
order=sorted(range(len(M)),key=lambda j:-len(M[j]))
tl=[t[0] for t in T]
ranks=[]; rows=[]
for j in order[:100]:
    a=best.get(str(j))
    if a is None or a==' ' or a not in tl: continue
    v=V[M[j]].mean(0); v-=v.mean(); v/=np.linalg.norm(v)+1e-9
    sc=sorted(((float((t[2]*v).sum()),t[0]) for t in T),reverse=True)
    r=[c for _,c in sc].index(a)+1; ranks.append((r,len(M[j])))
    rows.append((len(M[j]),a,ud.name(a)[15:],r,sc[0][1],round(sc[0][0],2)))
w=sum(n for _,n in ranks)
for k in (1,3,5):
    print(f'assigned letter is Noto top-{k}: {sum(n for r,n in ranks if r<=k)/w:.0%} of glyphs (chance ~{k/49:.0%})')
for r in rows[:20]: print(r)
