import sys, fitz
sys.path.insert(0, 'npttf2utf')  # unpacked wheel
from npttf2utf.base.fontmapper import FontMapper
fm=FontMapper('npttf2utf/npttf2utf/map.json')
doc=fitz.open(sys.argv[1]); out=open(sys.argv[2],'w')
for pno,page in enumerate(doc):
    out.write(f'=== page {pno+1}\n')
    d=page.get_text('dict')
    for b in d['blocks']:
        for l in b.get('lines',[]):
            t=''
            for s in l['spans']:
                txt=s['text']
                if 'Preeti' in s['font']: txt=fm.map_to_unicode(txt,'Preeti')
                t+=txt
            x0=round(l['bbox'][0]); y0=round(l['bbox'][1])
            if t.strip(): out.write(f'{y0}\t{x0}\t{t}\n')
