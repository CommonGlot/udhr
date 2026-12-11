import pickle, numpy as np, collections, sys
sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
S=pickle.load(open('work/state.pkl','rb')); G=S['glyphs']
V=np.load('work/V.npy')
L=collections.defaultdict(list)
for i,g in enumerate(G): L[(g['img'],g['line'])].append(i)
base={}
for k,ids in L.items():
    bots=[G[i]['bot'] for i in ids if G[i]['bot']-G[i]['top']>=8]
    b=np.median(bots) if bots else max(G[i]['bot'] for i in ids)
    for i in ids: base[i]=b
F=[(G[i]['bot']-G[i]['top']+1, G[i]['x1']-G[i]['x0'], G[i]['bot']-base[i], G[i]['top']-base[i]) for i in range(len(G))]
TH=float(sys.argv[1]) if len(sys.argv)>1 else 0.85
reps=[]; mem=[]
for i in range(len(G)):
    h,w,db,dt=F[i]; best=-1; bj=-1
    for j,(r,rh,rw,rdb,rdt) in enumerate(reps):
        if abs(h-rh)>max(2,0.25*max(h,rh)) or abs(w-rw)>max(2,0.25*max(w,rw)) or abs(db-rdb)>3 or abs(dt-rdt)>3: continue
        c=(r*V[i]).sum()
        if c>best: best,bj=c,j
    if best>TH: mem[bj].append(i)
    else: reps.append((V[i],h,w,db,dt)); mem.append([i])
print('clusters',len(mem),'>=5:',sum(len(m)>=5 for m in mem),'singletons',sum(len(m)==1 for m in mem))
S['mem']=mem; pickle.dump(S,open('work/state_rc.pkl','wb'))
