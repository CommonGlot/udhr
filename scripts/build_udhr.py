#!/usr/bin/env python3
"""Build the cis-lmu/udhr dataset from the UDHR XML collection formerly at unicode.org/udhr.

Every translation in data/udhr/ is kept (all stages, all languages, scripts and versions), except
the byte-identical duplicate in DROP. Each XML
file is split into units with structural ids, the same for every language, so the texts are
parallel with English (udhr_eng.xml):

  title                     the title of the declaration
  note.N.pM                 paragraph M of the N-th translator's note (no English counterpart)
  preamble.title            the preamble's heading
  preamble.recital.M        the M-th of the seven recitals ("Whereas ...")
  preamble.proclamation     the rest of the preamble ("Now, therefore, The General Assembly Proclaims
                            ..."), its paragraphs joined with a space: translations split it into 1-6
                            paragraphs
  preamble.pM               paragraph M of the preamble, when the recitals cannot be told apart (fewer
                            than 8 paragraphs, or the first seven do not start with the same word, as
                            the recitals do in nearly every translation); then not aligned
  article.K.title           the heading of article K
  article.K.pM              paragraph M of article K
  article.K.iM              item M of the numbered list of article K
                            (paragraphs inside a list item: article.K.iM.pJ for J > 1)

Columns: unit, lang (iso639-3_iso15924; corrected where the collection's code is shown to be wrong, see
RELABEL), legacy_lang (the code as in the collection), relabel (why lang differs from legacy_lang), key
(the collection's file key; several translations of a language have different keys), name (as in the
collection), iso639_3 (corrected), iso15924, bcp47 (as in the collection), dir, stage (1-4, the collection's
completeness stage),
ohchr (the OHCHR id), text, missing (no text for the unit; text is then empty), issue (why: placeholder,
the source has "[missing]", "?", "@", an empty paragraph or only an editor's note in square brackets;
english, the source has English in place of the translation; absent, the whole article is not in the
file, so there is one empty row per English unit of it), english (the English text of the same unit), aligned (the unit has an English counterpart
and its section, the preamble or one article, has the same paragraphs and list items as in English;
when a translation merges or splits paragraphs, e.g. the two paragraphs of article 2, the units of that
section are kept but marked False; headings are aligned whenever English has the same heading).

  python scripts/build_udhr.py /path/to/udhr-collection --out udhr.parquet
"""
import argparse
import collections
import re
import unicodedata
import xml.etree.ElementTree as ET

NS = ""  # the XML namespace, read from each file (see units)
PLACEHOLDER = re.compile(r"^\W*(?:missing\W*|\?+|@+|)$|^\s*\[[^\]]*\]\s*$", re.I)  # "[missing]", "?", "@", "", or
# a unit that is only an editor's note in square brackets ("[Missing 15.2]", "[Art. 29.3 is not available]")

# Units in English in place of the translation: key -> units. Found by running GlotLID over every unit of
# the collection (English with p >= 0.9) and reading the hits; these are the only ones (Scots and the
# English-based pidgins are not). Headings identical to English ("Article 1") are kept: they are right in
# French, Catalan and Occitan and natural in the pidgins.
ENGLISH = {"njo": {f"note.1.p{k}" for k in range(2, 8)}}

# Translations whose language code in the collection is wrong: key -> (iso639-3, why). Same changes as
# in cis-lmu/udhr-lid.
RELABEL = {
    "nbl": ("nde", "North (Zimbabwean) Ndebele, not South Ndebele. OHCHR's page for this text (LangID nel, 'AMALUNGELO OMUNTU "
                   "WONKE EMHLABENI WONKE JIKELELE') gives the source as the United Nations Information Centre, Zimbabwe, and "
                   "its library links the recording as udhr.audio ...?lng=nde; the collection names it only 'Ndebele'. The text "
                   "has the North Ndebele words njalo and kumbe (about 100 per 10,000 words) and none of the South Ndebele "
                   "begodu, ngombana, kodwana, namkha."),
    "krl": ("olo", "Livvi (Olonets Karelian), not Karelian Proper. OHCHR lists the text (LangID krl, 'Ristikanzan oigevuksien "
                   "yhtehine deklaratsii', OHCHR Russian Federation, 2009) only as 'Karelian' and notes that there is no standard "
                   "Karelian, each writer using his own dialect; English Wikipedia's Karelian article quotes its article 1 as the "
                   "sample of Olonets Karelian. Livvi words (oigevus, ristikanzu, as in Pyöli's Livvi grammar), -zen forms, and "
                   "š at 4 per 1,000 words against about 250 in Karelian Proper text."),
    "pcd": ("wln", "Walloon, not Picard. OHCHR names this text Picard (LangID frn2, from Diffusion Multilingue des Droits de "
                   "l'Homme, Belgium), and the collection follows it, but the text is Walloon: Walloon spelling (å, dj) as in "
                   "OHCHR's Walloon translation (frn1), and Walloon words (cisse, djins, todi, k'dûhance, cwèri; todi and cisse "
                   "are entries of the DTW Walloon dictionary), with none of the Picard ech, ed, chés. A second Walloon "
                   "translation next to udhr_wln.xml."),
    "tzm": ("kab", "Kabyle, not Central Atlas Tamazight. OHCHR's page for this text (LangID tzm, 'TIṢERRIḤT TAGRAGHLANT IZERFAN "
                   "N WEMDAN') gives the source as the Observatoire National des Droits de l'Homme, Algeria (Central Atlas "
                   "Tamazight is spoken in Morocco), and its article 1 is almost word for word the collection's Kabyle "
                   "translation (udhr_071.xml): 'Imdanen, akken ma llan ttlalen d ilelliyen ... d yizerfan'. Also changed in "
                   "cis-lmu/udhr-lid on a trusted suggestion."),
}
# Translations left out: key -> why. ckb (Latin) has the same text as kmr, byte for byte; the only such pair.
DROP = {"ckb": "the same text as udhr_kmr.xml (Northern Kurdish), byte for byte"}


def clean(text):
    return re.sub(r"\s+", " ", text).strip()


def inline(el):
    """Text of an element with its <sup> children, joined as written."""
    return clean("".join(el.itertext()))


def opening(t):
    """The opening of a paragraph: its first three words (or, without spaces, its first six
    characters as two-character pieces), lower-cased, without combining marks or punctuation."""
    t = "".join(c for c in unicodedata.normalize("NFD", t) if unicodedata.category(c) != "Mn").lower()
    words = [w.strip(",.:;\"'«»“”„()") for w in t.split()]
    if len(words) > 2:
        return {w for w in words[:3] if w}
    t = re.sub(r"\W", "", t)[:6]
    return {t[i:i + 2] for i in range(len(t) - 1)}


def preamble_units(pre, eng_lengths=None, scale=1.0):
    """Recitals 1-7 and the proclamation when the first seven of 8+ paragraphs are the recitals:
    they share an opening word that the 8th does not open with ("Whereas ...", "Considérant ...",
    "鉴于 ...") and each is 0.4-2.5 times as long as the English recital, or each is 0.6-1.7 times as
    long; lengths are scaled by how long the translation's articles are compared with English."""
    if len(pre) >= 8:
        counts = collections.Counter(w for t in pre[:7] for w in opening(t))
        shared = {w for w, n in counts.items() if n >= 6 and len(w) > 1}
        ratio = [len(t) / (scale * n) for t, n in zip(pre[:7], eng_lengths)] if eng_lengths else []
        by_word = bool(shared - opening(pre[7])) and all(0.4 <= r <= 2.5 for r in ratio)
        by_length = bool(ratio) and all(0.6 <= r <= 1.7 for r in ratio)
        if by_word or by_length:
            return [(f"preamble.recital.{k}", t) for k, t in enumerate(pre[:7], 1)] + \
                   [("preamble.proclamation", " ".join(t for t in pre[7:] if t))]
    return [(f"preamble.p{k}", t) for k, t in enumerate(pre, 1)]


def units(path):
    global NS
    root = ET.parse(path).getroot()
    NS = root.tag[:root.tag.index("}") + 1] if root.tag.startswith("{") else ""
    out = []
    n_note = 0

    def paras(el, prefix):
        k = 0
        for c in el:
            if c.tag == NS + "para":
                k += 1
                out.append((f"{prefix}p{k}", inline(c)))

    for el in root:
        tag = el.tag[len(NS):]
        if tag == "title":
            out.append(("title", inline(el)))
        elif tag == "note":
            n_note += 1
            paras(el, f"note.{n_note}.")
        elif tag == "preamble":
            pre = []
            for c in el:
                ct = c.tag[len(NS):]
                if ct == "title":
                    out.append(("preamble.title", inline(c)))
                elif ct == "para":
                    pre.append(inline(c))
                elif ct in ("recital", "proclamation"):
                    pre += [inline(p) for p in c.findall(NS + "para")]
            out.append(("__preamble__", pre))
        elif tag == "article":
            a = el.get("number")
            p = i = 0
            for c in el:
                ct = c.tag[len(NS):]
                if ct == "title":
                    out.append((f"article.{a}.title", inline(c)))
                elif ct == "para":
                    p += 1
                    out.append((f"article.{a}.p{p}", inline(c)))
                elif ct == "orderedlist":
                    for li in c.findall(NS + "listitem"):
                        i += 1
                        for j, lp in enumerate(li.findall(NS + "para"), 1):
                            out.append((f"article.{a}.i{i}" + (f".p{j}" if j > 1 else ""), inline(lp)))
    return root, out


def section(unit):
    return "preamble" if unit.startswith("preamble") else ".".join(unit.split(".")[:2]) if unit.startswith("article") else unit.split(".")[0]


def body(units_of_section):
    return [u for u in units_of_section if not u.endswith("title")]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("repo", help="the UDHR XML collection (formerly unicode.org/udhr), with data/udhr/")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    import pandas as pd

    d = a.repo.rstrip("/") + "/data/udhr/"
    index = {u.get("f"): u.attrib for u in ET.parse(d + "index.xml").getroot()}
    _, eng = units(d + "udhr_eng.xml")
    eng = [x for u, t in eng for x in (preamble_units(t) if u == "__preamble__" else [(u, t)])]
    english = dict(eng)
    eng_recitals = [len(english[f"preamble.recital.{k}"]) for k in range(1, 8)]
    eng_sections = collections.defaultdict(list)
    for u, _ in eng:
        eng_sections[section(u)].append(u)
    rows, skipped = [], []
    for f, meta in index.items():
        if f in DROP:
            continue
        try:
            root, us = units(d + f"udhr_{f}.xml")
        except FileNotFoundError:
            skipped.append((f, meta.get("stage"), meta.get("n")))
            continue
        ratios = sorted(len(t) / len(english[u]) for u, t in us if u.startswith("article") and u in english and t and english[u])
        scale = ratios[len(ratios) // 2] if ratios else 1.0
        us = [x for u, t in us for x in (preamble_units(t, eng_recitals, scale) if u == "__preamble__" else [(u, t)])]
        secs = collections.defaultdict(list)
        for u, _ in us:
            secs[section(u)].append(u)
        same = {s: body(secs[s]) == body(eng_sections.get(s, [])) for s in secs}
        # articles the file does not have at all: one empty row per English unit, in English order
        have = {section(u) for u, _ in us}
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
        us = filled
        legacy, scr = meta["iso639-3"], meta["iso15924"]
        iso, why = RELABEL.get(f, (legacy, None))
        for u, t in us:
            issue = "absent" if t is None else "placeholder" if PLACEHOLDER.match(t) else \
                "english" if u in ENGLISH.get(f, ()) else None
            miss = issue is not None
            rows.append(dict(unit=u, lang=f"{iso}_{scr}", legacy_lang=f"{legacy}_{scr}", relabel=why, key=f, name=meta.get("n"), iso639_3=iso, iso15924=scr,
                             bcp47=meta.get("bcp47"), dir=meta.get("dir"), stage=int(meta.get("stage", 0)),
                             ohchr=meta.get("ohchr") or None, text=None if miss else t, missing=miss, issue=issue,
                             english=english.get(u), aligned=not miss and u in english and (u.endswith("title") or bool(same.get(section(u))))))
    df = pd.DataFrame(rows)
    df.to_parquet(a.out, index=False)
    print(f"{len(df)} units from {df.key.nunique()} translations ({df.lang.nunique()} language_script codes); "
          f"index entries without a file: {len(skipped)} (stages {collections.Counter(s for _, s, _ in skipped)})")
    print(f"missing units: {dict(df.issue.value_counts())}; aligned units: {df.aligned.mean():.1%}")
    print("stages:", dict(collections.Counter(df.drop_duplicates('key').stage)))


if __name__ == "__main__":
    main()
