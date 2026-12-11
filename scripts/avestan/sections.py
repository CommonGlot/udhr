import pickle, collections, numpy as np, json, glob
S=pickle.load(open('work/state_rc.pkl','rb')); G=S['glyphs']; M=S['mem']
cid={i:j for j,m in enumerate(M) for i in m}
L=collections.defaultdict(list)
for i,g in enumerate(G): L[(g['img'],g['line'])].append(i)
heads=set(map(tuple,json.load(open('work/heads.json'))))
keys=sorted(L); sec=[[]]; 
for k in keys:
    if k in heads: sec.append([k])
    else: sec[-1].append(k)
n=[sum(len(L[k]) for k in s) for s in sec]
print('sections',len(sec),'glyphs per section',n)
eng=[json.loads(l) for l in open('udhr/jsonl/eng_Latn.jsonl')]
art=collections.Counter()
for r in eng:
    u=r['unit']
    if u.startswith('article.'): art[int(u.split('.')[1])]+=len(r['text'] or '')
    elif u.startswith('preamble'): art[0]+=len(r['text'] or '')
e=[art[i] for i in range(31)]
print('english chars',e)
a=np.array(n[-31:]); b=np.array(e)
print('corr last31 vs preamble+30 articles: %.3f'%np.corrcoef(a,b)[0,1])
a2=np.array(n[-30:]); print('corr last30 vs articles: %.3f'%np.corrcoef(a2,np.array(e[1:]))[0,1])
import math
sl=n[1:]; eu=e  # 31 sections vs 31 units
R=np.median([s/u for s,u in zip(sorted(sl),sorted(eu))])
INF=1e9; D={}; P={}
def c(gl,ch): return (math.log((gl+5)/(R*ch+5)))**2
D[(0,0)]=0
for i in range(len(sl)+1):
    for j in range(len(eu)+1):
        if (i,j) not in D: continue
        for di,dj,pen in ((1,1,0),(2,1,0.6),(1,2,0.6),(3,1,1.5)):
            ii,jj=i+di,j+dj
            if ii>len(sl) or jj>len(eu): continue
            v=D[(i,j)]+c(sum(sl[i:ii]),sum(eu[j:jj]))+pen
            if v<D.get((ii,jj),INF): D[(ii,jj)]=v; P[(ii,jj)]=(i,j)
k=(len(sl),len(eu)); path=[]
while k!=(0,0): pk=P[k]; path.append((list(range(pk[0]+1,k[0]+1)),list(range(pk[1],k[1])))); k=pk
path.reverse()
for s,u in path: print('sections',s,'->',['pre' if x==0 else f'art{x}' for x in u], sum(n[i] for i in s), sum(e[x] for x in u))
json.dump(path,open('work/align.json','w'))
