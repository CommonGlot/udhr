import pickle, collections, json, pandas as pd, unicodedata as ud
S=pickle.load(open('work/state_rc.pkl','rb')); G=S['glyphs']; M=S['mem']
cid={i:j for j,m in enumerate(M) for i in m}
A=json.load(open('work/sp_sol2_ct0_3_24_full.json'))['assign']
L=collections.defaultdict(list)
for i,g in enumerate(G): L[(g['img'],g['line'])].append(i)
SEP='⸱'
def line_text(k):
    ids=sorted(L[k],key=lambda i:-G[i]['x1']); out=''
    for a,b in zip(ids,ids[1:]+[None]):
        g=G[a]
        if g['bot']-g['top']+1<=4 and g['x1']-g['x0']<=4: out+=SEP; continue
        v=A.get(str(cid[a]),'')
        out+=(SEP if v==' ' else v)
        if b is not None and G[a]['x0']-G[b]['x1']>=24: out+=' '
    t=' '.join(w.strip(SEP) for w in out.replace(SEP+' ',' ').replace(' '+SEP,' ').split())
    return t.replace(SEP,' ').strip()
heads=set(map(tuple,json.load(open('work/heads.json'))))
keys=sorted(L); sec=[[]]
for k in keys:
    if k in heads: sec.append([k])
    else: sec[-1].append(k)
path=json.load(open('work/align.json'))
eng=[json.loads(l) for l in open('udhr/jsonl/eng_Latn.jsonl')]
E={r['unit']:r['text'] for r in eng}; units=[r['unit'] for r in eng]
text={}
text['title']=line_text(sec[0][0])
if len(sec[0])>1: text['note.1.p1']=' '.join(line_text(k) for k in sec[0][1:])
for ss,uu in path:
    lines=[k for s in ss for k in sec[s]]
    head=line_text(lines[0]); body=' '.join(line_text(k) for k in lines[1:])
    u0=uu[0]
    if u0==0: text['preamble.title']=head; text['preamble.p1']=body
    else:
        text[f'article.{u0}.title']=head
        first=[u for u in units if u.startswith(f'article.{u0}.') and not u.endswith('.title')][0]
        text[first]=body
rows=[]
order=(['title','note.1.p1'] if 'note.1.p1' in text else ['title'])+['preamble.title','preamble.p1']+[u for u in units if u.startswith('article.')]
for u in order:
    t=text.get(u); t=' '.join(t.split()) if t else None
    rows.append(dict(subset='ave_Avst',unit=u,lang='ave_Avst',legacy_lang=None,relabel=None,key='avestan',name='Avestan',iso639_3='ave',iso15924='Avst',
        bcp47='ae',dir='rtl',stage=0,ohchr='ave',text=t,missing=t is None,issue=None if t else 'absent',english=E.get(u),aligned=False))
pd.DataFrame(rows).to_parquet('work/out/ave_Avst.parquet',index=False)
print(len(rows),'units', sum(r['text'] is not None for r in rows),'with text')
for r in rows[:5]+rows[5:9]: print(r['unit'], (r['text'] or '-')[:90])
print('words',sum(len((r['text'] or '').split()) for r in rows),'chars',sum(len(r['text'] or '') for r in rows))
print('non-Avestan chars',collections.Counter(c for r in rows for c in (r['text'] or '') if not (0x10B00<=ord(c)<=0x10B3F or c==' ')).most_common(5))
with open('build/data-pdf/ave_Avst.ocr.txt','w') as f:
    for s_ in sec:
        for k in s_: f.write(' '.join(line_text(k).split())+'\n')
        f.write('\n')
