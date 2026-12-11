import sys, pymupdf as fitz
sys.path.insert(0, 'krutidev-unicode')  # unpacked wheel
from krutidev_unicode._engine import kruti_to_unicode
doc=fitz.open(sys.argv[1]); out=open(sys.argv[2],'w')
for pno,page in enumerate(doc):
    out.write(f'=== page {pno+1}\n')
    for b in page.get_text('dict')['blocks']:
        for l in b.get('lines',[]):
            t=''.join(kruti_to_unicode(s['text'],keep_english=False) if 'Kruti' in s['font'] else s['text'] for s in l['spans'])
            if t.strip(): out.write(f"{round(l['bbox'][1])}\t{round(l['bbox'][0])}\t{t}\n")
