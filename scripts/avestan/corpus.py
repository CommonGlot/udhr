import re, glob, html, unicodedata as ud, collections
lines=[]
for f in sorted(glob.glob('work/web/titus/*.htm')):
    s=open(f,encoding='utf-8',errors='replace').read()
    s=re.sub(r'<(script|style)[^>]*>.*?</\1>','',s,flags=re.S|re.I)
    t=html.unescape(re.sub(r'<[^>]+>','',s))
    for m in re.finditer(r'Verse:\s*\S+\s+(.*?)(?=Verse:|Paragraph:|Chapter:|Book:|$)',t,flags=re.S):
        lines.append(re.sub(r'\s+',' ',m.group(1)).strip())
print(len(lines),'verses')
txt='\n'.join(lines); open('work/corpus_translit.txt','w').write(txt)
c=collections.Counter(txt)
for ch,n in c.most_common(): print(repr(ch), hex(ord(ch)), ud.name(ch,'?'), n)
