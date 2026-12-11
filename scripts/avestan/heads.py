import pickle, collections, numpy as np, json
S=pickle.load(open('work/state_rc.pkl','rb')); G=S['glyphs']; M=S['mem']
cid={i:j for j,m in enumerate(M) for i in m}
L=collections.defaultdict(list)
for i,g in enumerate(G): L[(g['img'],g['line'])].append(i)
best=max([json.load(open(f)) for f in __import__('glob').glob('work/sp_sol2_[0-9]*')],key=lambda s:s['score'])['assign']
lines=[]
for k in sorted(L):
    ids=sorted(L[k],key=lambda i:-G[i]['x1']); words=[];cur=[]
    for a,b in zip(ids,ids[1:]+[None]):
        g=G[a]; sp=g['bot']-g['top']+1<=4 and g['x1']-g['x0']<=4
        if not sp: cur.append(cid[a])
        if sp or b is None or G[a]['x0']-G[b]['x1']>=24:
            if cur: words.append(tuple(cur)); cur=[]
    x0=min(G[i]['x0'] for i in ids); x1=max(G[i]['x1'] for i in ids)
    lines.append(dict(k=k,words=words,x0=x0,x1=x1))
short=[l for l in lines if 1<=len(l['words'])<=3]
print('lines',len(lines),'short (<=3 words)',len(short))
fw=collections.Counter(l['words'][0] for l in short)
print('most common first word of short lines:',[(len(w),n) for w,n in fw.most_common(5)])
for l in short[:45]:
    print(l['k'], ' | '.join(''.join(best.get(str(c),'?') for c in w) for w in l['words']), [len(w) for w in l['words']], l['x0'],l['x1'])
cand=[l for l in lines if len(l['words'])==1 and len(l['words'][0]) in (5,6,7) and l['x0']>800]
print('heading-like lines',len(cand))
pos=[collections.Counter() for _ in range(7)]
for l in cand:
    for i,c in enumerate(l['words'][0]): pos[i][c]+=1
for i,p in enumerate(pos[:6]): print(i,[(c,n,best.get(str(c))) for c,n in p.most_common(4)])
json.dump([l['k'] for l in cand],open('work/heads.json','w'))
