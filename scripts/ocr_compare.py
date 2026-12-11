"""UDHR, compare two transcriptions of one OHCHR PDF (2026-12-05): ours (pdf/ocr/<slug>.txt or the text layer) and
Gemini's. Prints the word agreement and the disagreeing word groups with counts.
Usage: python ocr_compare.py OURS.txt GEMINI.txt [N]"""
import collections, difflib, re, sys
import unicodedata


def words(p):
    """Words = runs of letters and combining marks (Indic vowel signs, viramas, nuktas), apostrophes inside."""
    t = re.sub(r"^(===|#).*$", "", open(p, encoding="utf-8").read(), flags=re.M)
    t = "".join(c if unicodedata.category(c)[0] in "LM" or c in "'’ʼ\u200c\u200d" else " " for c in t)
    return [w.strip("'’ʼ") for w in t.split() if w.strip("'’ʼ")]


a, b = words(sys.argv[1]), words(sys.argv[2])
sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
same = sum(m.size for m in sm.get_matching_blocks())
print(f"ours {len(a)} gemini {len(b)} same {same} ({same / max(len(a), 1):.3f} of ours, {same / max(len(b), 1):.3f} of gemini)")
c = collections.Counter()
for o, i1, i2, j1, j2 in sm.get_opcodes():
    if o != "equal": c[(" ".join(a[i1:i2]), " ".join(b[j1:j2]))] += 1
for (x, y), v in c.most_common(int(sys.argv[3]) if len(sys.argv) > 3 else 40):
    print(f"{v}\t{x[:80]}\t=>\t{y[:80]}")
