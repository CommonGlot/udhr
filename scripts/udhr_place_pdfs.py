"""UDHR, place the OHCHR PDFs of cis-lmu/udhr (2026-12-06): a PDF whose translation is a subset of the dataset (column
`subset` of the index) goes next to that subset's data, under the subset's name: data-xml/<subset>.pdf or
data-pdf/<subset>.pdf, and its transcription, if any, <subset>.ocr.txt. A PDF that matches two subsets ("a+b") is
copied to both names (git LFS stores the content once); a further PDF of the same subset gets the first free
name, <subset>.2.pdf, <subset>.3.pdf (placed files keep their names). PDFs
without a subset stay in pdf/ (transcriptions in pdf/ocr/). The index (pdf/index.tsv, then pdfs.tsv at the root)
keeps `file` = OHCHR's file name and gets `path` = where the PDF is now; `ocr_file` becomes a path from the root
(";" between several). Idempotent; run it after adding subsets (udhr_add_new.py does).
Usage: python udhr_place_pdfs.py REPO_DIR"""
import csv, os, shutil, subprocess, sys

R = sys.argv[1]
IDX = f"{R}/pdfs.tsv" if os.path.exists(f"{R}/pdfs.tsv") else f"{R}/pdf/index.tsv"
rows = list(csv.DictReader(open(IDX, encoding="utf-8"), delimiter="\t"))
cols = list(rows[0])
if "path" not in cols: cols.insert(1, "path")
git = lambda *a: subprocess.run(["git", "-C", R, *a], check=True)
folder = lambda s: "data-pdf" if os.path.exists(f"{R}/data-pdf/{s}.jsonl") else "data-xml"


def place(cur, targets):
    """move cur to targets[0], copy to the rest; returns the new paths (repo-relative)"""
    if not cur or not os.path.exists(f"{R}/{cur}"): return cur.split(";") if cur else []
    if cur not in targets: assert not os.path.exists(f"{R}/{targets[0]}"), targets[0]; git("mv", cur, targets[0])
    for t in targets[1:]:
        if not os.path.exists(f"{R}/{t}"): shutil.copyfile(f"{R}/{targets[0]}", f"{R}/{t}"); git("add", t)
    return targets


for r in rows:
    cur = (r.get("path") or (f"pdf/{r['file']}" if r["file"] else "")).split(";")[0]
    ocr = r["ocr_file"].split(";")[0]
    if ocr.startswith("ocr/"): ocr = "pdf/" + ocr
    subs = [s for s in r["subset"].split("+") if s]
    if not r["file"] or not subs or cur.startswith("data-"):    # no file, no subset, or already placed: keep
        r["path"] = r.get("path") or cur; r["ocr_file"] = r["ocr_file"] if cur.startswith("data-") else ocr
        continue
    k = 1                                                        # first free name: <subset>.pdf, <subset>.2.pdf, ...
    while any(os.path.exists(f"{R}/{folder(s)}/{s}{'' if k == 1 else f'.{k}'}.pdf") for s in subs): k += 1
    sfx = "" if k == 1 else f".{k}"
    r["path"] = ";".join(place(cur, [f"{folder(s)}/{s}{sfx}.pdf" for s in subs]))
    r["ocr_file"] = ";".join(place(ocr, [f"{folder(s)}/{s}{sfx}.ocr.txt" for s in subs])) if ocr else ""
with open(f"{R}/pdfs.tsv", "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=cols, delimiter="\t", lineterminator="\n"); w.writeheader()
    w.writerows({c: r.get(c, "") for c in cols} for r in rows)
if IDX != f"{R}/pdfs.tsv": git("rm", "-q", IDX[len(R) + 1:])
git("add", "pdfs.tsv")
print("pdfs with a subset", sum(1 for r in rows if r["path"].startswith("data-")),
      "left in pdf/", sum(1 for r in rows if r["path"].startswith("pdf/")))
