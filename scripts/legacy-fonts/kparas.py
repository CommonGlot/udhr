"""y<TAB>x<TAB>text lines (3 columns) -> one paragraph per line. Usage: kparas.py IN OUT COL0 COLW"""
import sys, re, os, statistics
inp, outp, c0, cw = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4])
rows = []; p = 0
for l in open(inp):
    if l.startswith('=== page'): p = int(l.split()[2]); continue
    y, x, t = l.rstrip('\n').split('\t', 2); x = float(x); y = float(y)
    col = int((x - c0 + 5) // cw); rows.append((p, col, y, x - c0 - col * cw, ' '.join(t.split())))
rows.sort(key=lambda r: (r[0], r[1], r[2]))
gaps = [b[2] - a[2] for a, b in zip(rows, rows[1:]) if a[:2] == b[:2] and 0 < b[2] - a[2] < 40]
sp = statistics.median(gaps)
P = []; prev = None
for r in rows:
    p, col, y, dx, t = r
    if not re.search(r'[က-႟]', t): prev = r; continue       # English lines
    if re.fullmatch(r'[၀-၉]{1,2}', t): continue                       # page numbers
    head = dx > 40 or re.match(os.environ.get('HEAD', r'^$^'), t) is not None
    item = re.match(r'^\([၀-၉]{1,2}\)', t) is not None
    gap = prev is not None and prev[:2] == r[:2] and y - prev[2] > 1.6 * sp
    indent = 10 < dx <= 40
    if not P or head or P[-1][1] or item or indent or gap: P.append([t, head])
    else: P[-1][0] += ' ' + t
    prev = r
open(outp, 'w').write('\n'.join(t for t, _ in P) + '\n')
print(len(P), 'paragraphs', sum(h for _, h in P), 'headings; line spacing', sp)
