import sys, glob, json, numpy as np
from PIL import Image
from scipy import ndimage as nd
rows=[]
for f in sorted(glob.glob('work/img/*.png')):
    im=Image.open(f).convert('L'); a=np.asarray(im)
    if a.shape[1]<200: continue
    b=a<128
    if b.mean()<0.002: continue
    lab,n=nd.label(b, structure=np.ones((3,3)))
    sl=nd.find_objects(lab)
    for i,s in enumerate(sl):
        h=s[0].stop-s[0].start; w=s[1].stop-s[1].start; px=int((lab[s]==i+1).sum())
        rows.append((f.split('/')[-1],s[0].start,s[1].start,h,w,px))
print(len(rows),'components')
H=np.array([r[3] for r in rows]); W=np.array([r[4] for r in rows])
print('height pct', np.percentile(H,[10,25,50,75,90,99]).round())
print('width pct', np.percentile(W,[10,25,50,75,90,99]).round())
print('images', len({r[0] for r in rows}))
json.dump(rows, open('work/comps.json','w'))
