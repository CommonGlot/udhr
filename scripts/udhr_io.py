"""UDHR, file format of cis-lmu/udhr (2026-12-06): JSON Lines, one row per line, columns in this order, UTF-8 as is.
UNIT: data-xml/<subset>.jsonl and data-pdf/<subset>.jsonl (one row per unit; since 2026-12-06 only what belongs to the unit,
no text means `issue` is set); TRANS: translations.jsonl (everything about a translation, once)."""
import json, math

UNIT = [("subset", "string"), ("unit", "string"), ("text", "string"), ("issue", "string"), ("english", "string"),
        ("aligned", "bool")]
TRANS = [("subset", "string"), ("key", "string"), ("lang", "string"), ("legacy_lang", "string"), ("relabel", "string"),
         ("name", "string"), ("iso639_3", "string"), ("iso15924", "string"), ("bcp47", "string"), ("dir", "string"),
         ("stage", "int64"), ("ohchr", "string"), ("units", "int64"), ("missing", "int64"), ("aligned", "float64"),
         ("recitals", "bool"), ("articles", "int64")]
CAST = {"string": str, "int64": int, "bool": bool, "float64": float}


def read(path):
    with open(path, encoding="utf-8") as f: return [json.loads(l) for l in f if l.strip()]


def write(path, rows, cols):
    """rows: dicts (pandas/numpy values allowed); None/NaN -> null; other values cast to the column's type."""
    def val(v, t):
        if v is None or (isinstance(v, float) and math.isnan(v)): return None
        if hasattr(v, "item"): v = v.item()
        return CAST[t](v)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        for r in rows: f.write(json.dumps({c: val(r.get(c), t) for c, t in cols}, ensure_ascii=False) + "\n")
