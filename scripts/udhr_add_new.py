"""UDHR, add new translations (2026-12-05; JSON Lines since 2026-12-06): write the subsets built by udhr_from_pdf.py
(BUILD_DIR/*.parquet) to data-pdf/<subset>.jsonl of a clone of cis-lmu/udhr, add their rows to translations.jsonl, the
subset to the PDF index (pdfs.tsv), its PDF and transcription next to its data (udhr_place_pdfs.py), the language list to the README front matter, and regenerate its configs and column types
(udhr_card_yaml.py).
Usage (needs pandas, pyarrow): python udhr_add_new.py REPO_DIR BUILD_DIR CONFIG.json [--replace]
  --replace: a subset that is already in the repository is overwritten, if it is one of these (stage 0)."""
import csv, glob, os, re, subprocess, sys
import pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import udhr_io as U
R, BD, CONF = sys.argv[1:4]
t = U.read(f"{R}/translations.jsonl")
sub_of = {}
for f in sorted(glob.glob(f"{BD}/*.parquet")):
    d = pd.read_parquet(f); s = d.subset[0]
    if os.path.exists(f"{R}/data-pdf/{s}.jsonl") or os.path.exists(f"{R}/data-xml/{s}.jsonl"):
        assert "--replace" in sys.argv and all(r["stage"] == 0 for r in t if r["subset"] == s), s
        t = [r for r in t if r["subset"] != s]
    U.write(f"{R}/data-pdf/{s}.jsonl", d.to_dict("records"), U.UNIT)
    sub_of[d.key[0]] = s
    arts = {u.split(".")[1] for u, m in zip(d.unit, d.missing) if u.startswith("article.") and not m}
    row = {c: d[c][0] for c in ["subset", "key", "lang", "legacy_lang", "relabel", "name", "iso639_3", "iso15924", "bcp47", "dir", "stage", "ohchr"]}
    row.update(units=len(d), missing=int(d.missing.sum()), aligned=round(float(d.aligned.mean()), 3),
               recitals="preamble.recital.1" in set(d.unit), articles=len(arts))
    t.append(row)
t.sort(key=lambda r: r["subset"])
U.write(f"{R}/translations.jsonl", t, U.TRANS)
rows = list(csv.DictReader(open((f"{R}/pdfs.tsv" if os.path.exists(f"{R}/pdfs.tsv") else f"{R}/pdf/index.tsv")), delimiter="\t"))
for r in rows:
    k = r["file"][:-4]
    if k in sub_of: assert r["subset"] in ("", sub_of[k]), k; r["subset"] = sub_of[k]
with open((f"{R}/pdfs.tsv" if os.path.exists(f"{R}/pdfs.tsv") else f"{R}/pdf/index.tsv"), "w", newline="") as fo:
    w = csv.DictWriter(fo, fieldnames=list(rows[0]), delimiter="\t", lineterminator="\n"); w.writeheader(); w.writerows(rows)
txt = open(f"{R}/README.md").read()
langs = sorted({r["iso639_3"] for r in t} - {"und"})
txt = re.sub(r"\nlanguage:\n(?:- \S+\n)+", "\nlanguage:\n" + "".join(f"- {l}\n" for l in langs), txt, count=1)
open(f"{R}/README.md", "w").write(txt)
for tool in ["udhr_place_pdfs.py", "udhr_card_yaml.py"]:
    subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), tool), R], check=True)
print("added", len(sub_of), "subsets; total", len(t))
