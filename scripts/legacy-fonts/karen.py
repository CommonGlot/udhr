"""Legacy Karen (Win Innwa-style) text layer -> Unicode Myanmar (S'gaw Karen). Usage: karen.py PDF FONT OUT"""
import sys, re, pymupdf as fitz
C = dict(zip("uc*Cipq Znwx'\"eyzAbr&vo[t{<", "ကခဂဃငစဆ ဇညတထဒဓနပဖဗဘမရလသဟအဧယ"))
C.pop(' ')
V = {"d": "ိ", "D": "ီ", "k": "ု", "K": "ု", "l": "ူ", "J": "ဲ", ";": "း", ":": "ၤ", "U": "ၢ", "I": "ၢ်", "O": "ၣ်", "P": "ၥ်",
     "g": "ါ", "f": "်", "H": "ံ", "G": "ွ", "S": "ှ", "s": "ျ", "h": "့", ">": "့", "@": "ျ့", "E": "ၠ", "V": "ၠ"}
PRE = {"M": "ြ", "j": "ြ", "a": "ေ"}              # typed before the consonant, stored after it
Q = {"]]": "“", "==": "“", "}}": "”", "++": "”"}
DIG = "၀၁၂၃၄၅၆၇၈၉"
def conv(t):
    for a, b in Q.items(): t = t.replace(a, b)
    out = []; pre = ''; i = 0
    while i < len(t):
        ch = t[i]; nxt = t[i + 1] if i + 1 < len(t) else ''; prv = t[i - 1] if i else ''
        if ch in PRE: pre += PRE[ch]
        elif ch == ',' and nxt and nxt not in ' .,)': out.append('ယ' + pre); pre = ''   # "," inside a word is ယ
        elif ch == '0' and ((prv and (prv in C or prv in V or prv == ',')) or (nxt and (nxt in V or nxt in C))): out.append('ဝ' + pre); pre = ''
        elif ch in C: out.append(C[ch] + pre); pre = ''
        elif ch in V: out.append(V[ch])
        elif ch.isdigit(): out.append(DIG[int(ch)])
        else: out.append(ch)
        i += 1
    return ''.join(out)
pdf, font, outf = sys.argv[1:4]
doc = fitz.open(pdf); out = open(outf, 'w')
for pno, page in enumerate(doc):
    out.write(f'=== page {pno+1}\n')
    for b in page.get_text('dict')['blocks']:
        for l in b.get('lines', []):
            t = ''.join(conv(s['text']) if font in s['font'] else s['text'] for s in l['spans'])
            if t.strip(): out.write(f"{round(l['bbox'][1])}\t{round(l['bbox'][0])}\t{t}\n")
