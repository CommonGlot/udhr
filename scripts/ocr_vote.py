"""UDHR OHCHR PDFs, agreement of several OCR systems (2026-12-06).
Usage: python ocr_vote.py OUT_DIR SYSTEM... (each a folder OUT_DIR/<system>/<slug>.txt; e.g. dots qwen paddle gemma
lighton tess)
For each PDF: pairwise word agreement between the systems (difflib over word sequences, matched words / longer side),
and a word vote: the pivot is the system that agrees most with the others; each pivot word gets one vote per other
system that has the same word at the aligned place. Writes OUT_DIR/vote/<slug>.tsv (page, pivot word, votes, the
other systems' words) and OUT_DIR/vote.tsv (per PDF: pivot, mean pairwise agreement, share of pivot words with a
majority of the systems behind them, and the pairwise table)."""
import difflib, itertools, os, re, sys, unicodedata

OUT = sys.argv[1]; SYS = sys.argv[2:]


def toks(p):
    out, page = [], 0
    if not os.path.exists(p): return out
    for ln in open(p, encoding="utf-8", errors="replace"):
        m = re.match(r"=== page (\d+)", ln)
        if m: page = int(m.group(1)); continue
        t = unicodedata.normalize("NFC", ln).replace("‌", "").replace("‍", "")
        t = "".join(c if unicodedata.category(c)[0] in "LM" else " " for c in t)
        out += [(w, page) for w in t.split()]
    return out


def agree(a, b):
    sm = difflib.SequenceMatcher(None, [w for w, _ in a], [w for w, _ in b], autojunk=False)
    return sm, sum(x.size for x in sm.get_matching_blocks()) / max(len(a), len(b), 1)


slugs = sorted({f[:-4] for s in SYS if os.path.isdir(f"{OUT}/{s}") for f in os.listdir(f"{OUT}/{s}")})
os.makedirs(f"{OUT}/vote", exist_ok=True)
rows = []
for slug in slugs:
    T = {s: toks(f"{OUT}/{s}/{slug}.txt") for s in SYS}
    T = {s: t for s, t in T.items() if len(t) > 20}
    if len(T) < 2: continue
    pair = {}
    for x, y in itertools.combinations(T, 2): pair[(x, y)] = pair[(y, x)] = agree(T[x], T[y])[1]
    piv = max(T, key=lambda s: sum(pair[(s, o)] for o in T if o != s))
    votes = [[1, {}] for _ in T[piv]]
    for o in T:
        if o == piv: continue
        sm, _ = agree(T[piv], T[o])
        for op, i1, i2, j1, j2 in sm.get_opcodes():
            for k in range(i1, i2):
                if op == "equal": votes[k][0] += 1
                else: votes[k][1][o] = " ".join(w for w, _ in T[o][j1:j2])[:60]
    n = len(T); maj = sum(v[0] > n / 2 for v in votes) / max(len(votes), 1)
    with open(f"{OUT}/vote/{slug}.tsv", "w", encoding="utf-8") as f:
        f.write("page\tword\tvotes\t" + "\t".join(o for o in T if o != piv) + "\n")
        for (w, pg), (v, alt) in zip(T[piv], votes):
            f.write(f"{pg}\t{w}\t{v}/{n}\t" + "\t".join(alt.get(o, "=") for o in T if o != piv) + "\n")
    mean = sum(pair[(x, y)] for x, y in itertools.combinations(T, 2)) / (n * (n - 1) / 2)
    rows.append((slug, piv, n, round(mean, 3), round(maj, 3),
                 " ".join(f"{x}-{y}:{pair[(x, y)]:.2f}" for x, y in itertools.combinations(T, 2))))
with open(f"{OUT}/vote.tsv", "w") as f:
    f.write("slug\tpivot\tsystems\tmean_pair\tmajority_share\tpairs\n")
    for r in sorted(rows, key=lambda r: -r[4]): f.write("\t".join(map(str, r)) + "\n"); print(*r[:5], sep="\t")
