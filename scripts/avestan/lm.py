import re, unicodedata as ud, collections, json, math
M={'a':0x10B00,'ā':0x10B01,'å':0x10B02,'å̄':0x10B03,'ą':0x10B04,'ą̇':0x10B05,'ə':0x10B06,'ə̄':0x10B07,'e':0x10B08,'ē':0x10B09,
'o':0x10B0A,'ō':0x10B0B,'i':0x10B0C,'ī':0x10B0D,'u':0x10B0E,'ū':0x10B0F,'k':0x10B10,'x':0x10B11,'x́':0x10B12,'xᵛ':0x10B13,'g':0x10B14,
'ġ':0x10B15,'γ':0x10B16,'c':0x10B17,'j':0x10B18,'t':0x10B19,'ϑ':0x10B1A,'θ':0x10B1A,'d':0x10B1B,'δ':0x10B1C,'t̰':0x10B1D,'p':0x10B1E,
'f':0x10B1F,'b':0x10B20,'β':0x10B21,'ŋ':0x10B22,'ŋ́':0x10B23,'ŋᵛ':0x10B24,'n':0x10B25,'ń':0x10B26,'ṇ':0x10B27,'m':0x10B28,'m̨':0x10B29,
'ẏ':0x10B2A,'y':0x10B2B,'v':0x10B2C,'r':0x10B2D,'l':0x10B2E,'s':0x10B2F,'z':0x10B30,'š':0x10B31,'ž':0x10B32,'š́':0x10B33,'ṣ̌':0x10B34,'ṣ̌':0x10B34,'h':0x10B35,'ā̊':0x10B03}
M={ud.normalize('NFC',k):v for k,v in M.items()}
txt=open('work/corpus_translit.txt').read()
txt=re.sub(r'\([^)]*\)|\[[^\]]*\]|\{[^}]*\}','',txt)
units=collections.Counter(); bad=collections.Counter(); words=[]
for line in txt.split('\n'):
    for w in re.split(r'[.:\s]+',line):
        if not w or re.search(r'[A-Z0-9]',w): continue
        w=ud.normalize('NFD',w); cl=re.findall(r'[^̀-ͯᵛ][̀-ͯᵛ]*',w)
        out=[]
        for c in cl:
            k=ud.normalize('NFC',c)
            if k in M: out.append(chr(M[k]))
            elif k=='w': out.append(None)
            else: bad[k]+=1; out=None; break
        if out and None not in out: words.append(''.join(out))
print(len(words),'words', sum(map(len,words)),'letters'); print('unmapped',bad.most_common(12))
c=collections.Counter(''.join(words)); print(len(c),'letters used'); print([(ud.name(k)[8:],n) for k,n in c.most_common()])
open('work/corpus_avst.txt','w').write(' '.join(words))
