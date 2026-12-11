import pickle, numpy as np, json
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as nd
S=pickle.load(open('work/state.pkl','rb')); G=S['glyphs']; T=S['T']; M=S['mem']
V=np.load('work/V.npy')
font=ImageFont.truetype('work/font/NotoSansAvestan-Regular.ttf',28); lab=ImageFont.load_default()
med_h=np.median([g['bot']-g['top']+1 for g in G if g['bot']-g['top']>=8])
out=[]
order=sorted(range(len(M)),key=lambda j:-len(M[j]))
for j in order:
    v=V[M[j]].mean(0); v-=v.mean(); v/=np.linalg.norm(v)+1e-9
    h=np.median([G[i]['bot']-G[i]['top']+1 for i in M[j]])
    sc=[((t[2]*v).sum(),t[0],t[1]) for t in T]; sc.sort(reverse=True)
    out.append(dict(c=j,n=len(M[j]),h=float(h),top=[(round(float(a),2),b,c) for a,b,c in sc[:3]]))
json.dump(out,open('work/match.json','w'),ensure_ascii=False)
rows=[o for o in out if o['n']>=5]
cw,rh=330,40; cols=3; W=cw*cols; Hh=rh*((len(rows)+cols-1)//cols)
im=Image.new('L',(W,Hh),255); d=ImageDraw.Draw(im)
for k,o in enumerate(rows):
    x=(k%cols)*cw; y=(k//cols)*rh
    i=M[o['c']][0]; g=G[i]; bm=(~g['bm']).astype(np.uint8)*255
    crop=Image.fromarray(bm).resize((max(1,int(bm.shape[1]*1.6)),max(1,int(bm.shape[0]*1.6))))
    im.paste(crop,(x+4,y+4))
    d.text((x+44,y+2),f"{o['n']}",fill=0,font=lab)
    for r,(s,ch,nm) in enumerate(o['top']):
        d.text((x+80+r*80,y+2),ch,fill=0,font=font); d.text((x+110+r*80,y+24),f"{s:.2f}",fill=0,font=lab)
    d.line([(x,y+rh-1),(x+cw,y+rh-1)],fill=200)
im.save('work/sheet.png'); print(im.size, len(rows))
sc=np.array([o['top'][0][0] for o in rows]); print('top1 score pct',np.percentile(sc,[10,25,50,75,90]).round(2))
