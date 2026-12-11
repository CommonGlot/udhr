"""OHCHR Mandaic PDF -> one paragraph per line in Unicode Mandaic.
The text layer has Arabic letters drawn by a Mandaic font; they map one to one (abjad order) to U+0840-U+0855, ى to U+0856.
Usage: pdftotext PDF raw.txt; pdftotext -bbox-layout PDF bb.html; python mandaic.py raw.txt bb.html out.txt"""
import sys, re, html, unicodedata as ud
raw, bb, out = sys.argv[1:4]
MAP = {a: chr(0x0840 + i) for i, a in enumerate('ابجدهوزحطيكلمنسعفصقرشت')}; MAP['ى'] = 'ࡖ'
md = lambda t: ''.join(MAP.get(c, c) for c in t)
rule = lambda l: re.fullmatch(r'[ـ\s]+', l)
fixdot = lambda l: l[1:].strip() + '.' if l.startswith('.') and not l.endswith('.') else l   # RTL extraction moved the final stop
r = ud.normalize('NFKC', re.sub('[‪-‮‎‏]', '', open(raw).read()))
L = [' '.join(l.split()) for l in r.split('\n')]; L = [l for l in L if l and not rule(l)]       # logical-order lines
n = []                                                                                           # lines per text block
for b in re.findall(r'<block[^>]*>(.*?)</block>', open(bb).read(), re.S):
    ls = [ud.normalize('NFKC', ' '.join(html.unescape(x) for x in re.findall(r'<word[^>]*>(.*?)</word>', l)))
          for l in re.findall(r'<line[^>]*>(.*?)</line>', b, re.S)]
    k = sum(1 for l in ls if l.strip() and not rule(l))
    if k: n.append(k)
assert sum(n) == len(L)
B = []; i = 0
for k in n: B.append(L[i:i + k]); i += k
it = next(j for j, b in enumerate(B) if b[0].startswith('الميا كالوزا'))     # title; the motto and "United Nations" above it are left out
ip = next(j for j, b in enumerate(B) if b == ['فتاها'])                      # preamble heading
front = [l for b in B[it + 1:ip] for l in b]
P = [md(' '.join(B[it])), md(' '.join(fixdot(l) for l in front if not re.search(r'[0-9]|^رهص ', l))), md('فتاها')]  # footnote left out
P += [md(' '.join(fixdot(l) for l in b)) for b in B[ip + 1:]]
H = lambda l: re.fullmatch('ࡁࡀࡁࡀ\\s*(\\d+)', l)
res = P[:3]; inart = numbered = False
for l in P[3:]:                                   # blocks split at page ends are joined again
    if H(l): res.append(l); inart = True; numbered = False; continue
    prev = res[-1]
    if inart:
        isnum = bool(re.match(r'\.?\d', l)); numbered |= isnum
        if numbered and not isnum and not H(prev): res[-1] = prev + ' ' + l; continue
    elif not H(prev) and len(res) > 3 and not prev.rstrip().endswith('.'): res[-1] = prev + ' ' + l; continue
    res.append(l)
res = [l if H(l) else re.sub(r'^\.?\s?(\d{1,2})\s?(?=[ࡀ-࡟])', r'\1. ', l) for l in res]   # item numbers as "N."
open(out, 'w').write('\n'.join(res) + '\n')
