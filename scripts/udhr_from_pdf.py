"""UDHR, new translations from OHCHR's PDFs (2026-12-05): turn the text of an OHCHR UDHR PDF (pdftotext output of the
text layer, or our transcription (pdf/ocr/, or <subset>.ocr.txt once placed) for image-only PDFs) into the units of cis-lmu/udhr.
Usage (needs pyarrow, pandas): python udhr_from_pdf.py REPO_DIR CONFIG.json OUT_DIR [--check]
  --check: print what was found per PDF (articles, preamble paragraphs, first/last text) and write nothing.
Steps per PDF:
  - lines: page markers, "#" lines of our transcriptions, page numbers, bidi control marks dropped; the config can cut
    the text to a start / end line (regex) and drop lines (regex);
  - article headings: the most frequent line template "<words> N <words>" (N = 1..30 in any digit system) whose
    numbers run 1, 2, 3, ...; or the config's own regex; a heading line's text is the article title;
  - title = first line, preamble.title = the next line when it is short (or the config's choice), preamble = the
    rest up to article 1;
  - paragraphs: a line ends a paragraph when it ends in sentence punctuation and is shorter than 85% of the text's
    long lines (pdftotext); in our transcriptions every line is a paragraph; items start at "1." "(1)" "1)" "a)";
  - line-end hyphens: dropped when the joined word occurs elsewhere in the text, else kept;
  - units, recitals, alignment with English and empty rows for absent articles as in build_udhr.py.
"""
import collections, json, os, re, sys, unicodedata
sys.path.insert(0, __file__.rsplit("/", 3)[0] + "/scripts")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # build_udhr.py next to this file also works
import build_udhr as B

DIG = "𐴰-𐴹0-9०-९০-৯੦-੯૦-૯୦-୯௦-௯٠-٩۰-۹၀-၉០-៩༠-༩"
BIDI = dict.fromkeys(map(ord, "‎‏‪‫‬‭‮⁦⁧⁨⁩﻿"), None)


def num(s):
    return int("".join(str(unicodedata.digit(c)) for c in s))


def load(R, r, cfg):
    slug = r["file"][:-4]
    src = "ohchr-pdf-text" if r["text_layer"] in ("good", "unverified") else "ohchr-pdf-ocr"
    path = f"{os.environ.get('UDHR_TXT_DIR', 'txt')}/{slug}.txt" if src == "ohchr-pdf-text" else (f"{R}/pdf/{r['ocr_file']}" if r['ocr_file'].startswith("ocr/") else f"{R}/{r['ocr_file'].split(';')[0]}")
    if cfg.get("path"): path = cfg["path"]
    if cfg.get("source"): src = cfg["source"]
    raw = open(path, encoding="utf-8").read()
    if cfg.get("strip_zwnj"): raw = raw.replace("\u200c", "")      # Gemini puts ZWNJ inside Devanagari conjuncts
    for x, y in cfg.get("replace", []): raw = raw.replace(x, y)
    if src != "ohchr-pdf-text" or cfg.get("path"):
        # a paragraph that goes on over a page break: the line before "=== page" has no closing punctuation
        def join(m):
            prev, nxt = m.group(1).rsplit("\n", 1)[-1], m.group(2)
            if len(prev) < 60 or len(nxt) < 60: return m.group(0)        # a short line is a heading
            return m.group(1) + " " + nxt
        raw = re.sub(r"([^\n]*[^\s.;:!?।॥။።؟۔])[ \t]*\n=== page \d+[^\n]*\n(?!#|===)([^\n]*)", join, raw)
    lines = []
    for l in raw.translate(BIDI).replace("\f", "\n").splitlines():
        l = l.strip()
        if l.startswith(("===", "# ")) and (src != "ohchr-pdf-text" or cfg.get("path")): l = ""
        if re.fullmatch(rf"[{DIG}\s\-–—./]*", l) and l: continue           # page numbers
        if any(re.search(p, l) for p in cfg.get("drop", [])): continue
        if re.search(r"www\.|https?://|@\w+\.\w", l): continue                     # web/e-mail lines (publisher)
        if re.fullmatch(r"\[(script not transcribed|illegible block|contact details omitted)[^\]]*\]", l): continue
        lines.append(l)
    if cfg.get("start_line"): lines = lines[cfg["start_line"]:]
    if cfg.get("cut"):          # [start regex, end regex): front-page matter between the title and the preamble
        a = next(i for i, l in enumerate(lines) if re.search(cfg["cut"][0], l))
        b = next(i for i, l in enumerate(lines) if i > a and re.search(cfg["cut"][1], l))
        lines = lines[:a] + lines[b:]
    if cfg.get("start"):
        i = next(i for i, l in enumerate(lines) if re.search(cfg["start"], l)); lines = lines[i:]
    if cfg.get("end"):
        i = next((i for i, l in enumerate(lines) if re.search(cfg["end"], l)), len(lines)); lines = lines[:i]
    return src, lines


def preamble_units(pre, eng_lengths, scale, recitals=None):
    """recitals (config): the English recital numbers of the first paragraphs, for a source that leaves one out
    (the others are empty rows; the paragraphs after them are the proclamation). Otherwise build_udhr's rule, plus: the first 7 of 8+ paragraphs share a closing word (verb-final languages: "...
    ओरसे", since), or there are exactly 8 paragraphs; in both cases each recital 0.4-2.5 times the English one."""
    if recitals:
        got = dict(zip(recitals, pre))
        return [(f"preamble.recital.{k}", got.get(k)) for k in range(1, 8)] + \
               [("preamble.proclamation", " ".join(t for t in pre[len(recitals):] if t))]
    if len(pre) >= 8:
        ratio = [len(t) / (scale * n) for t, n in zip(pre[:7], eng_lengths)]
        last = lambda t: (re.findall(r"[^\W\d_][^\s,.;:!?।]*", t) or [""])[-1]
        ends = collections.Counter(last(t) for t in pre[:7])
        shared = [w for w, n in ends.items() if n >= 6 and len(w) > 1]
        if all(0.4 <= r <= 2.5 for r in ratio) and (shared or len(pre) == 8):
            return [(f"preamble.recital.{k}", t) for k, t in enumerate(pre[:7], 1)] + \
                   [("preamble.proclamation", " ".join(t for t in pre[7:] if t))]
    return B.preamble_units(pre, eng_lengths, scale)


KURD = {"ئێک": 1, "یەک": 1, "دوو": 2, "سێ": 3, "سە": 3, "چوار": 4, "چار": 4, "پێنج": 5, "پەن": 5, "شەش": 6, "شش": 6,
        "هەفت": 7, "حەوت": 7, "هەشت": 8, "نەه": 9, "نۆ": 9, "دەه": 10, "دە": 10, "یازد": 11, "یانزە": 11,
        "دوازد": 12, "دوانزە": 12, "سێزد": 13, "سیانزە": 13, "چارد": 14, "چواردە": 14, "پازد": 15, "پانزە": 15,
        "شازد": 16, "شانزە": 16, "هەڤد": 17, "حەڤد": 17, "هەژد": 18, "نۆزد": 19, "بیست": 20, "سیه": 30, "سی": 30}


def numwords(w, table):
    """'بیست و سێ' -> 23: parts joined by ' و ', each matched by its longest prefix in the table"""
    total = 0
    for part in w.split(" و "):
        part = part.strip(" .:")
        best = max((k for k in table if part.startswith(k)), key=len, default=None)
        if best is None: return None
        total += table[best]
    return total


def headings(lines, cfg):
    """[(line index, article number)]; with the config's regex (group n = number; text after the match on the same
    line is the article's first line: the line is split in two)"""
    if cfg.get("heading"):
        pat = re.compile(cfg["heading"]); out = []
        for i, l in enumerate(list(lines)):
            m = pat.search(l)
            if not m: continue
            if cfg.get("numbers") and len(out) >= len(cfg["numbers"]): continue
            if "w" in pat.groupindex: n = numwords(m.group("w"), KURD)
            elif "n" in pat.groupindex: n = num(m.group("n"))
            elif cfg.get("numbers"): n = cfg["numbers"][len(out)]          # the article numbers of the headings, in order
            else: n = len(out) + 1
            if n is None: continue
            out.append((i, n))
        return out
    best = []
    tmpl = collections.defaultdict(list)
    for i, l in enumerate(lines):
        if not l or len(l.split()) > 6: continue
        m = re.search(rf"(?<![{DIG}])([{DIG}]{{1,2}})(?![{DIG}])", l)
        if not m: continue
        t = (re.sub(r"[\s\-–—.:()]+", "", l[:m.start()]).lower(), re.sub(r"[\s\-–—.:()]+", "", l[m.end():]).lower()[:3])
        tmpl[t].append((i, num(m.group(1))))
    for t, hs in tmpl.items():
        seq, want = [], 1
        for i, n in hs:
            if want <= n <= want + 2 and n <= 30: seq.append((i, n)); want = n + 1   # an article may be absent
        if len(seq) > len(best): best = seq
    return best


def paragraphs(block, src, items_ok, perline=False):
    """Lines of one section -> list of (kind, text), kind 'p' or 'i' (numbered item)."""
    out = []; cur = []; kind = "p"
    long = sorted(len(l) for l in block if l)
    width = long[int(len(long) * 0.8)] if long else 0
    words = collections.Counter(w.lower() for l in block for w in re.findall(r"[^\W\d_]+", l))
    item = re.compile(rf"^([{DIG}]{{1,2}}\s?ـ|[{DIG}]{{1,2}}\s?[-–](?=\s?\S)|-\s?[{DIG}]{{1,2}}(?=\S)|\.\s?[{DIG}]{{1,2}}(?=\S)|\(?[{DIG}]{{1,2}}[.)]|\([{DIG}]{{1,2}}\)|\(?[a-h]\)|\([कखगघङचछज]\)|[{DIG}]{{1,2}}\s?۔(?=\s?\S)|\((?:الف|[ابپتٹثجچ])\))\s*")

    def flush():
        nonlocal cur
        if cur:
            t = ""
            for l in cur:
                if t.endswith("-") and not t.endswith(" -"):
                    w1 = re.findall(r"[^\W\d_]+-$", t); w2 = re.findall(r"^[^\W\d_]+", l)
                    if w1 and w2 and (w1[0][:-1] + w2[0]).lower() in words: t = t[:-1] + l
                    else: t = t + l
                else: t = (t + " " + l).strip()
            t = B.clean(t)
            t = re.sub(r"^[.\-–—]+\s*(?=[^\W\d_])", "", t)      # a stray "." or "-" left of an item number
            out.append((kind, t))
        cur = []
    for l in block:
        if not l: flush(); kind = "p"; continue
        m = item.match(l) if items_ok else None
        if m: flush(); kind = "i"; cur = [l[m.end():]]; continue
        cur.append(l)
        if perline or (re.search(r"[.;:!?।။።؟۔]$", l) and len(l) < 0.85 * width): flush(); kind = "p"
    flush()
    # a numbered item's continuation lines that came after a flush stay their own paragraph only if not items
    return [(k, t) for k, t in out if t]


def build(R, r, cfg, eng_sections):
    src, lines = load(R, r, cfg)
    if cfg.get("heading"):        # split "HEADING text" lines
        pat = re.compile(cfg["heading"]); new = []
        for l in lines:
            m = pat.search(l)
            if m and len(l[m.end():].strip()) > 25: new += [l[:m.end()].strip(), l[m.end():].strip()]
            else: new.append(l)
        lines = new
    pl = src != "ohchr-pdf-text" or cfg.get("perline", False)
    hs = headings(lines, cfg)
    first = hs[0][0] if hs else len(lines)
    front = [l for l in lines[:first] if l]
    us = []
    PRE = r"^(प्रस्तावना|प्रतावना|प्रस्तावना:|Preamble|PREAMBLE)\W*$"
    if front:
        if re.match(PRE, front[0]) or cfg.get("no_title"): front = [None] + front     # no title printed (or the config says so)
        if front[0] is not None: us.append(("title", front[0]))
        rest = [l for l in front[1:] if l != front[0]]          # the title printed again (cover page, header)
        nf = cfg.get("note", 0)                                  # lines after the title that are a note (adoption note, subtitle)
        for k, l in enumerate(rest[:nf], 1): us.append((f"note.1.p{k}", l))
        rest = rest[nf:]
        pt = cfg.get("preamble_title", "auto")
        if rest and (pt is True or (pt == "auto" and len(rest[0].split()) <= 3 and not re.search(r"[.,;:]$", rest[0]))):
            us.append(("preamble.title", rest[0])); rest = rest[1:]
        pre = [t for _, t in paragraphs(lines[lines.index(rest[0]) if rest else first:first] if rest else [], src, False, pl)]
        us.append(("__preamble__", pre))
    for k, (i, n) in enumerate(hs):
        j = hs[k + 1][0] if k + 1 < len(hs) else len(lines)
        us.append((f"article.{n}.title", lines[i]))
        eng_items = any(".i" in u for u in eng_sections.get(f"article.{n}", []))
        p = it = 0
        for kind, t in paragraphs(lines[i + 1:j], src, eng_items, pl):
            if kind == "i": it += 1; us.append((f"article.{n}.i{it}", t))
            elif it and eng_items: us[-1] = (us[-1][0], us[-1][1] + " " + t)    # continuation of an item
            else: p += 1; us.append((f"article.{n}.p{p}", t))
    # the adoption note after the last article ("(10 December 1948 ... adopted)") is a note, not article text
    k = 0
    while us and us[-1][0].startswith("article.") and not us[-1][0].endswith("title"):
        t = us[-1][1]
        if (re.fullmatch(r"\(.*\)\W*", t.strip()) or "217" in t) and re.search(rf"(1948|१९४८|১৯৪৮)", t) and len(t) < 300:
            k += 1; us.insert(len(us), ("__note__", t)); us.pop(-2)
        else: break
    nn = 2 if any(u.startswith("note.1.") for u, _ in us) else 1   # the front note is note 1, the closing one then note 2
    us = [(f"note.{nn}.p{j}" if u == "__note__" else u, t) for j, (u, t) in enumerate(us, 1 - len(us) + k) if True]
    n = 0; out = []
    for u, t in us:
        if u.startswith("note.1.p"): n += 1; u = f"note.1.p{n}"
        out.append((u, t))
    return src, out, hs


def main():
    import csv, pandas as pd, pyarrow.parquet as pq
    R, CONF, OUT = sys.argv[1:4]; check = "--check" in sys.argv
    conf = json.load(open(CONF))
    eng = [{"unit": x["unit"], "text": x["text"]} for x in map(json.loads, open(f"{R}/data-xml/eng_Latn.jsonl", encoding="utf-8"))]
    english = {x["unit"]: x["text"] for x in eng}
    eng_sections = collections.defaultdict(list)
    for x in eng: eng_sections[B.section(x["unit"])].append(x["unit"])
    eng_rec = [len(english[f"preamble.recital.{k}"]) for k in range(1, 8)]
    idx = {r["file"][:-4]: r for r in csv.DictReader(open((f"{R}/pdfs.tsv" if os.path.exists(f"{R}/pdfs.tsv") else f"{R}/pdf/index.tsv")), delimiter="\t")}
    for slug, cfg in conf.items():
        r = idx[slug]
        src, us, hs = build(R, r, cfg, eng_sections)
        ratios = sorted(len(t) / len(english[u]) for u, t in us if u.startswith("article") and u in english and english[u] and isinstance(t, str))
        scale = ratios[len(ratios) // 2] if ratios else 1.0
        us = [x for u, t in us for x in (preamble_units(t, eng_rec, scale, cfg.get("recitals")) if u == "__preamble__" else [(u, t)])]
        secs = collections.defaultdict(list)
        for u, _ in us: secs[B.section(u)].append(u)
        same = {s: B.body(secs[s]) == B.body(eng_sections.get(s, [])) for s in secs}
        if check:
            arts = sorted({n for _, n in hs})
            print(f"== {slug} [{src}] articles {len(arts)} ({arts[:1]}..{arts[-1:]}) units {len(us)} "
                  f"aligned-sections {sum(same.values())}/{len(same)} recitals {'preamble.recital.1' in dict(us)}")
            d = dict(us)
            for u in ("title", "preamble.title"):
                if u in d: print(f"   {u}: {d[u][:90]}")
            pre = [u for u, _ in us if u.startswith("preamble.") and u != "preamble.title"]
            print(f"   preamble units {len(pre)}; first: {(d.get(pre[0]) or '')[:80] if pre else ''}")
            last = [u for u, _ in us if u.startswith("article.")][-1:] or ["-"]
            print(f"   last {last[0]}: ...{(d.get(last[0]) or '')[-120:]}")
            bad = [s for s, v in same.items() if not v and s.startswith("article")]
            print(f"   not aligned: {' '.join(bad[:12])}")
            continue
        if "title" not in dict(us): us = [("title", None)] + us
        have = {B.section(u) for u, _ in us}
        filled = []
        for u, t in us:
            if u.startswith("article."):
                k = int(u.split(".")[1])
                for j in range(1, k):
                    if f"article.{j}" not in have and not any(x[0].startswith(f"article.{j}.") for x in filled):
                        filled += [(e, None) for e in eng_sections[f"article.{j}"]]
            filled.append((u, t))
        for j in range(1, 31):
            if f"article.{j}" not in have and not any(x[0].startswith(f"article.{j}.") for x in filled):
                filled += [(e, None) for e in eng_sections[f"article.{j}"]]
        code = cfg["lang"]; iso, scr = code.split("_")[0], code.split("_")[1]
        sub = cfg.get("subset", code)
        rows = []
        for u, t in filled:
            eng_u = cfg.get("english_units", {}).get(u)
            issue = "absent" if t is None else "english" if eng_u else "placeholder" if B.PLACEHOLDER.match(t) else None
            miss = issue is not None
            rows.append(dict(subset=sub, unit=u, lang=code, legacy_lang=None, relabel=cfg.get("relabel"),
                             key=slug, name=cfg.get("name", r["name"]).strip(), iso639_3=cfg.get("iso639_3", iso), iso15924=scr,
                             bcp47=cfg.get("bcp47", iso if iso != "und" else None), dir=cfg.get("dir", "ltr"), stage=0,
                             ohchr=cfg.get("ohchr_code"),
                             text=None if miss else t, missing=miss, issue=issue, english=english.get(u),
                             aligned=not miss and u in english and (u.endswith("title") or bool(same.get(B.section(u))))))
        pd.DataFrame(rows).to_parquet(f"{OUT}/{sub}.parquet", index=False)
        print(sub, len(rows), "units", sum(not x["missing"] for x in rows), "with text")


if __name__ == "__main__":
    main()
