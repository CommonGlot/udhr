"""UDHR, README front matter of cis-lmu/udhr (2026-12-06): regenerate `configs` (all, translations, one per subset in
data-xml/ and data-pdf/) and `dataset_info` (the column types of `all` and `translations`) from the files on disk. JSON Lines carry no schema:
without declared types a column that is null in every row of one file (e.g. `relabel`) is typed null there and loading
`all` fails. A one-subset config infers its own types (such a column is then null, which datasets aligns with string);
types for every config are not possible, the Hub refuses a card that large (even with YAML aliases).
Usage: python udhr_card_yaml.py REPO_DIR"""
import glob, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

R = sys.argv[1]
from udhr_io import UNIT, TRANS
feat = lambda cols: "".join(f"  - name: {n}\n    dtype: {t}\n" for n, t in cols)
subs = sorted((os.path.basename(f)[:-6], f.split("/")[-2]) for f in glob.glob(f"{R}/data-*/*.jsonl"))
cfg = ("configs:\n- config_name: all\n  default: true\n  data_files:\n  - split: test\n    path:\n"
       "    - data-xml/*.jsonl\n    - data-pdf/*.jsonl\n"
       "- config_name: translations\n  data_files:\n  - split: test\n    path: translations.jsonl\n"
       + "".join(f"- config_name: {s}\n  data_files:\n  - split: test\n    path: {d}/{s}.jsonl\n" for s, d in subs))
info = ("dataset_info:\n- config_name: all\n  features:\n" + feat(UNIT).replace("\n  ", "\n    ").replace("  - ", "    - ", 1)
        + "- config_name: translations\n  features:\n" + feat(TRANS).replace("\n  ", "\n    ").replace("  - ", "    - ", 1)
        )
r = open(f"{R}/README.md", encoding="utf-8").read()
assert r.startswith("---\n"); end = r.index("\n---\n", 4)
head, rest = r[4:end] + "\n", r[end + 5:]
head = re.sub(r"(?ms)^(configs|dataset_info):\n(?:[ -].*?\n)*(?=^\S|\Z)", "", head)
open(f"{R}/README.md", "w", encoding="utf-8").write("---\n" + head + cfg + info + "---\n" + rest)
print("configs", len(subs) + 2)
