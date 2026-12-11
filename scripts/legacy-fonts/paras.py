import sys, re, collections
import os
NOGAP=os.environ.get('NOGAP')=='1'
uni, out = sys.argv[1], sys.argv[2]; xmin=float(sys.argv[3]) if len(sys.argv)>3 else -1; xmax=float(sys.argv[4]) if len(sys.argv)>4 else 1e9
rows=[]; p=0
for l in open(uni):
    if l.startswith('=== page'): p=int(l.split()[2]); continue
    y,x,t=l.rstrip('\n').split('\t',2); x=float(x); y=float(y)
    if not (xmin<=x<xmax): continue
    rows.append((p,y,x,t))
# merge pieces of the same visual line (same page, |dy|<3)
rows.sort(key=lambda r:(r[0],round(r[1]/3),r[2])); L=[]
for r in rows:
    if L and L[-1][0]==r[0] and abs(L[-1][1]-r[1])<3: L[-1]=(r[0],L[-1][1],L[-1][2],L[-1][3].rstrip()+' '+r[3].strip())
    else: L.append(r)
L.sort(key=lambda r:(r[0],r[1]))
body=collections.Counter(round(r[2]) for r in L).most_common(1)[0][0]
import statistics
gaps=[b[1]-a[1] for a,b in zip(L,L[1:]) if a[0]==b[0] and 0<b[1]-a[1]<60]
sp=statistics.median(gaps) if gaps else 99
print('line spacing',sp)
prev=None
paras=[]
for p,y,x,t in L:
    t=' '.join(t.split())
    m=re.match(r'^(.*\S)\s+(प्रस्ता[वब]ना\W*)$',t)
    if m: paras.append([m.group(1),True]); t=m.group(2)
    if not re.search(r'[ऀ-ॿ]',t): continue      # English header lines, page numbers
    head=(re.search(os.environ.get('HEAD','धारा'),t) is not None and len(t)<40) or re.match(r'^प्रस्ता[वब]ना\W*$',t) is not None
    gap=not NOGAP and prev is not None and prev[0]==p and y-prev[1]>1.5*sp
    if gap and os.environ.get('PUNCT') and paras and not re.search(r'[।,:;?]\s*$',paras[-1][0]): gap=False
    item=re.match(r'^(\(?[०-९]{1,2}[.)])',t) is not None
    prev=(p,y)
    if os.environ.get('HEAD') and re.match(os.environ['HEAD'],t): head=False; new=True
    else: new=False
    if new or head or not paras or (x>body+15 and not os.environ.get('NOINDENT')) or paras[-1][1] or gap or item:
        paras.append([t,head])
    else: paras[-1][0]+=' '+t
open(out,'w').write('\n'.join(t for t,_ in paras)+'\n')
print(len(paras),'paragraphs, body x',body, sum(h for _,h in paras),'headings')
