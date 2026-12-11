import glob, json, numpy as np, unicodedata as ud
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as nd
N=32
def norm(b):
    ys,xs=np.nonzero(b)
    b=b[ys.min():ys.max()+1, xs.min():xs.max()+1]
    h,w=b.shape; s=max(h,w); c=np.zeros((s,s),bool); c[(s-h)//2:(s-h)//2+h,(s-w)//2:(s-w)//2+w]=b
    im=Image.fromarray((c*255).astype(np.uint8)).resize((N,N),Image.BILINEAR)
    v=np.asarray(im,float)/255; v=nd.gaussian_filter(v,1.0); v-=v.mean(); return v/ (np.linalg.norm(v)+1e-9)
glyphs=[]
for f in sorted(glob.glob('work/img/*.png')):
    a=np.asarray(Image.open(f).convert('L')); b=a<140
    if a.shape[1]<200 or b.mean()<0.002: continue
    # lines by row projection
    rp=b.sum(1)>0; lines=[]; y=0
    while y<len(rp):
        if rp[y]:
            y0=y
            while y<len(rp) and rp[y]: y+=1
            lines.append((y0,y))
        y+=1
    # merge lines separated by tiny gaps (dots above/below)
    m=[]
    for l in lines:
        if m and l[0]-m[-1][1]<=3 and (l[1]-l[0]<8 or m[-1][1]-m[-1][0]<8): m[-1]=(m[-1][0],l[1])
        else: m.append(l)
    for li,(y0,y1) in enumerate(m):
        if y1-y0<6: continue
        lb=b[y0:y1]; lab,n=nd.label(lb,np.ones((3,3))); sl=nd.find_objects(lab)
        comps=[(s[1].start,s[1].stop,i+1) for i,s in enumerate(sl) if (lab[s]==i+1).sum()>=3]
        comps.sort()
        groups=[]
        for c in comps:
            if groups:
                g=groups[-1]; ov=min(g[1],c[1])-max(g[0],c[0])
                if ov>0.5*min(c[1]-c[0],g[1]-g[0]): g[0]=min(g[0],c[0]); g[1]=max(g[1],c[1]); g[2].append(c[2]); continue
            groups.append([c[0],c[1],[c[2]]])
        for x0,x1,ids in groups:
            bb=np.isin(lab[:,x0:x1],ids)
            ys=np.nonzero(bb.any(1))[0]
            glyphs.append(dict(img=f.split('/')[-1],line=li,x0=int(x0),x1=int(x1),top=int(ys.min()),bot=int(ys.max()),lh=int(y1-y0),bm=bb[ys.min():ys.max()+1]))
print(len(glyphs),'glyphs', len({(g['img'],g['line']) for g in glyphs}),'lines')
H=np.array([g['bot']-g['top']+1 for g in glyphs]); print('glyph h pct',np.percentile(H,[5,25,50,75,95]).round())
# font templates
font=ImageFont.truetype('work/font/NotoSansAvestan-Regular.ttf',40)
T=[]
for cp in list(range(0x10B00,0x10B36))+list(range(0x10B39,0x10B40))+[0x2E31,0xB7,0x2E]:
    ch=chr(cp); im=Image.new('L',(80,80),0); ImageDraw.Draw(im).text((10,10),ch,font=font,fill=255)
    bb=np.asarray(im)>100
    if bb.sum()<3: continue
    ys,xs=np.nonzero(bb); T.append((ch,ud.name(ch,hex(cp)),norm(bb),(ys.max()-ys.min()+1)/(xs.max()-xs.min()+1),(ys.max()-ys.min()+1)))
print(len(T),'templates')
# cluster glyphs greedily by correlation
V=[norm(g['bm']) for g in glyphs]; reps=[]; mem=[]
for i,v in enumerate(V):
    best=-1;bj=-1
    for j,r in enumerate(reps):
        c=(r*v).sum()
        if c>best: best,bj=c,j
    if best>0.85: mem[bj].append(i)
    else: reps.append(v); mem.append([i])
print(len(reps),'clusters;', sum(len(m)>=5 for m in mem),'with >=5')
np.save('work/V.npy',np.array(V))
json.dump(dict(glyphs=[{k:v for k,v in g.items() if k!='bm'} for g in glyphs],mem=mem),open('work/clusters.json','w'))
import pickle; pickle.dump(dict(glyphs=glyphs,T=T,mem=mem),open('work/state.pkl','wb'))
