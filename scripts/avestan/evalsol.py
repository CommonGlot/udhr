import json, glob, sys, collections, pickle, numpy as np
S=pickle.load(open('work/state_rc.pkl','rb')); G=S['glyphs']; M=S['mem']
cid={i:j for j,m in enumerate(M) for i in m}
L=collections.defaultdict(list)
for i,g in enumerate(G): L[(g['img'],g['line'])].append(i)
seq=[' ']
for k in sorted(L):
    ids=sorted(L[k],key=lambda i:-G[i]['x1'])
    for a,b in zip(ids,ids[1:]+[None]):
        g=G[a]
        if g['bot']-g['top']+1<=4 and g['x1']-g['x0']<=4:
            if seq[-1]!=' ': seq.append(' ')
            continue
        seq.append(cid[a])
        if (b is None or G[a]['x0']-G[b]['x1']>=24) and seq[-1]!=' ': seq.append(' ')
vocab=collections.Counter(open('work/corpus_avst.txt').read().split())
def dec(a): return ''.join(t if isinstance(t,str) else a.get(str(t),'?') for t in seq)
for pat in sys.argv[1:]:
    fs=sorted(glob.glob(pat)); sols=[json.load(open(f))['assign'] for f in fs]
    order=sorted(range(len(M)),key=lambda j:-len(M[j])); tot=sum(len(M[j]) for j in order[:100])
    ag=sum(len(M[j]) for j in order[:100] if len({s.get(str(j)) for s in sols})==1)
    print('==',pat,'runs',len(fs),f'agree top100 {ag/tot:.0%}')
    for f,a in zip(fs,sols):
        w=dec(a).split(); hit=sum(1 for x in w if vocab[x]>0)
        hit3=sum(1 for x in w if len(x)>=3 and vocab[x]>0); n3=sum(1 for x in w if len(x)>=3)
        print(f'  {f.split("sol2_")[1][:-5]}: words {len(w)}, in Avesta vocab {hit/len(w):.0%}, (len>=3: {hit3/max(1,n3):.0%})')
