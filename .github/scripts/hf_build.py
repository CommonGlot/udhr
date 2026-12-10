"""Build the Hugging Face copy of this repository (CommonGlot/udhr_plus) in OUT: the data files as they are here, and a
dataset card (README.md) with one config per translation and an `index` config.
Usage: python .github/scripts/hf_build.py OUT"""
import csv, json, os, re, shutil, sys

OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
for d in ["jsonl", "status", "pdf"]:
    shutil.copytree(d, f"{OUT}/{d}", dirs_exist_ok=True)
for f in ["index.tsv", "LICENSE", "CITATION.cff"]:
    shutil.copy(f, f"{OUT}/{f}")
rows = list(csv.DictReader(open("index.tsv", encoding="utf-8"), delimiter="\t"))
num = {"units", "missing", "articles", "stage"}
with open(f"{OUT}/index.jsonl", "w", encoding="utf-8") as fo:        # the index as JSON Lines, for the `index` config
    for r in rows:
        fo.write(json.dumps({k: (int(v) if k in num and v.isdigit() else float(v) if k in ("latitude", "longitude", "aligned") and v
                                 else v if v != "" else None) for k, v in r.items()}, ensure_ascii=False) + "\n")
langs = sorted({r["iso639_3"] for r in rows} - {"und", ""})
y = ["---", "license: cc0-1.0", "pretty_name: UDHR+", "language:"] + [f"- {l}" for l in langs]
y += ["multilinguality: multilingual", "task_categories:", "- translation", "- text-classification",
      "size_categories:", "- 10K<n<100K", "configs:", "- config_name: index", "  default: true", "  data_files:",
      "  - split: train", "    path: index.jsonl"]
for r in rows:
    y += [f"- config_name: {r['id']}", "  data_files:", "  - split: test", f"    path: jsonl/{r['id']}.jsonl"]
y += ["---", ""]
body = open("README.md", encoding="utf-8").read()
use = """## Load

```python
from datasets import load_dataset
fra = load_dataset("CommonGlot/udhr_plus", "fra_Latn", split="test")   # one translation, by id
index = load_dataset("CommonGlot/udhr_plus", "index", split="train")   # one row per translation
```

- Source and issues: https://github.com/CommonGlot/udhr (this copy is updated from it).

"""
body = re.sub(r"\n## Files\n", "\n" + use + "## Files\n", body, count=1)
assert "## Load" in body
open(f"{OUT}/README.md", "w", encoding="utf-8").write("\n".join(y) + body)
open(f"{OUT}/.gitattributes", "w").write("*.pdf filter=lfs diff=lfs merge=lfs -text\n*.jsonl filter=lfs diff=lfs merge=lfs -text\n"
                                          "*.tsv filter=lfs diff=lfs merge=lfs -text\n")
print("configs", len(rows) + 1, "languages", len(langs))
