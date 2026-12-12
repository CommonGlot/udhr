"""CommonGlot/udhr (2026-12-06): the UDHR collection as JSON Lines with one file name per translation, plus a
corrections report per translation, built from cis-lmu/udhr (Hugging Face) and the UDHR XML collection
(unicode.org/udhr; read from a copy of its files) it is built from.
Usage (needs lxml): python commonglot_udhr.py HF_DIR XML_REPO_DIR OUT_DIR NEW_CONFIG.json NOTES.json GLOTTOLOG_CLDF_DIR
  GLOTTOLOG_CLDF_DIR: languages.csv, values.csv of glottolog/glottolog-cldf (CC BY 4.0)
  HF_DIR: clone of cis-lmu/udhr; XML_REPO_DIR: clone of eric-muller/udhr; OUT_DIR: clone of CommonGlot/udhr.
Writes, for every translation <id> (the subset name of cis-lmu/udhr):
  jsonl/<id>.jsonl       the units: unit, text, issue (why there is no text), aligned (with English); nothing about
                         the translation (that is in index.tsv and corrections/<id>.md)
  (xml/ and markdown/ were dropped on 2026-12-06 at the user's request: every change rippled through three formats;
   WRITE_XML_MD = True writes them again, the code is kept)
  pdf/<id>.pdf           OHCHR's PDF of the same translation, when there is one (<id>.2.pdf, ... further ones), and
                         pdf/<id>.ocr.txt our transcription of it where the PDF has no usable text layer;
                         pdf/unmatched/ the OHCHR PDFs without a translation here
  corrections/<id>.md    where the text comes from, its code and name history, every change to the source text
                         (unit, before, after, why), what is missing and what is not aligned with English
  index.tsv              one row per translation"""
import collections, csv, difflib, glob, json, os, re, shutil, subprocess, sys
from lxml import etree

HF, XR, OUT, NEWCONF, NOTES, GLOTTO = sys.argv[1:7]
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # build_udhr.py next to this file also works
import build_udhr as B
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from udhr_scripts import SCRIPTS

E = f"{XR}/data/udhr"
XML_COMMIT = os.popen(f"git -C {XR} log -1 --format='%h %ad' --date=short").read().split()
NS = etree.QName(etree.parse(f"{E}/udhr_eng.xml").getroot()).namespace   # the namespace of the copy we read
HOST = re.escape(NS.split("//")[1].split(".")[0])                        # its host name: kept out of all credits
NS_OUT = "http://www.unhchr.ch/udhr"  # the namespace of the unicode.org/udhr files, written to xml/
WRITE_XML_MD = False
q = lambda t: f"{{{NS}}}{t}"

# --- the collection's units, exactly as build_udhr.py makes them ---------------------------------------------------
_, eng = B.units(f"{E}/udhr_eng.xml")
eng = [x for u, t in eng for x in (B.preamble_units(t) if u == "__preamble__" else [(u, t)])]
ENGLISH = dict(eng); ER = [len(ENGLISH[f"preamble.recital.{k}"]) for k in range(1, 8)]


# --- the collection's own history: its news and contributors pages name the translations by key, [kan], [071] ----------
import datetime, html as _html
MONTHS = {m: i for i, m in enumerate(["January", "February", "March", "April", "May", "June", "July", "August",
                                      "September", "October", "November", "December"], 1)}
KEY_ALIAS = {"mal_chillu": "mal_chillus", "char_uppercase": "chr_uppercase"}   # typos on those pages


def _plain(x):
    x = re.sub(r"<ulink\s+url=['\"]([^'\"]*)['\"]\s*/>", lambda m: re.sub(r"^https?://(www\.)?", "", m.group(1)).rstrip("/"), x)
    x = re.sub(r"<ulink[^>]*>(.*?)</ulink>", r"\1", x, flags=re.S)
    return re.sub(r"\s+", " ", _html.unescape(re.sub(r"<[^>]+>", "", x))).strip()


def _no_mirror(t):
    """the user's rule: the collection is credited to unicode.org/udhr; its maintainer is not named"""
    t = re.sub(r"\s*(?:;|,)?\s*thanks(?: to)? (?:the OHCHR and )?Eric Muller", lambda m: "; thanks to the OHCHR" if "OHCHR" in m.group(0) else "", t)
    t = re.sub(r",? by Eric Muller", "", t)
    return re.sub(r"\s+\.", ".", t)


def _keys(x): return {KEY_ALIAS.get(k, k) for k in re.findall(r"\[([^\]\s]+)\]", x)}


NEWS = collections.defaultdict(list)       # key -> [(iso date, text)]
for p in re.findall(r"<para>(.*?)</para>", open(f"{XR}/website/news.xml", encoding="utf-8").read(), re.S):
    m = re.match(r"\s*<emphasis>\s*([A-Z][a-z]+) (\d{1,2}), (\d{4}):?\s*</emphasis>:?\s*(.*)", p, re.S)
    if not m or m.group(1) not in MONTHS: continue
    d = datetime.date(int(m.group(3)), MONTHS[m.group(1)], int(m.group(2))).isoformat(); t = _plain(m.group(4))
    for k in _keys(t): NEWS[k].append((d, t))
def _date(x):
    m = re.match(r"\s*([A-Z][a-z]+)\s+(\d{1,2}),\s*(\d{4})\s*$", x)
    return datetime.date(int(m.group(3)), MONTHS[m.group(1)], int(m.group(2))).isoformat() if m and m.group(1) in MONTHS else x.strip()


STATUS = collections.defaultdict(list)     # key -> [(iso date, text)]: the collection's status_<key>.xml history
for f in glob.glob(f"{XR}/data/status/status_*.xml"):
    k = os.path.basename(f)[7:-4]
    for d, x in re.findall(r"<history-entry\s+date='([^']*)'\s*>(.*?)</history-entry>", open(f, encoding="utf-8").read(), re.S):
        STATUS[k].append((_date(d), _plain(x)))
_NAME = re.compile(r"(?:thanks to|provided by|contributed by|reported by|courtesy of|by)\s+([A-Z][^.;:()]*?)(?=[.;:()]|,? (?:via|from|for|at|in|who)\b|$)")


def names_in(t):
    out = []
    for m in _NAME.finditer(t):
        for n in re.split(r",? and |, ", m.group(1)):
            n = n.strip()
            if not n or re.search(r"\d|^U\+|^ISO\b|^Table\b|^the\b", n) or len(n) < 3 or len(n.split()) > 5: continue
            out.append(n)
    return out


def history(key):
    """news and status entries of one translation, newest first; an entry in both (same date, nearly the same words) once"""
    norm = lambda t: re.sub(r"\W+", " ", re.sub(r"\[[^\]]*\]", "", t)).lower().strip()
    out = list(dict.fromkeys(STATUS.get(key, [])))
    for d, t in dict.fromkeys(NEWS.get(key, [])):
        if any(d == d2 and difflib.SequenceMatcher(None, norm(t), norm(t2)).ratio() > 0.5 for d2, t2 in out): continue
        out.append((d, t))
    return sorted(out, key=lambda x: x[0], reverse=True)


CREDITS = collections.defaultdict(list)    # key -> [(iso date or "", text)]
for p in re.findall(r"<listitem>\s*<para>(.*?)</para>", open(f"{XR}/website/contributors.xml", encoding="utf-8").read(), re.S):
    t = _plain(p); who = re.split(r",| for | for$", t)[0].strip()
    for k in _keys(t):
        ds = sorted(d for d, n in NEWS[k] if who and who in n)
        CREDITS[k].append((ds[0] if ds else "", t))
for k in list(NEWS) + list(CREDITS):
    for _, t in NEWS[k] + CREDITS[k]: assert not re.search(HOST, t, re.I), t


AUTHOR = "Amir Hossein Kargaran"            # credited for what this edition adds (the user's request, 2026-12-06)


# --- location and Glottolog -----------------------------------------------------------------------------------------
LOC = {k: v for k, v in re.findall(r"<udhr f='([^']*)'[^>]*?loc='([^']*)'", open(f"{XR}/data/udhr/index.xml", encoding="utf-8").read())}
GL = {r["ID"]: r for r in csv.DictReader(open(f"{GLOTTO}/languages.csv", encoding="utf-8"))}
GL_ISO = {}
for lvl in ("dialect", "language"):          # a language-level languoid wins over a dialect with the same code
    for r in GL.values():
        if r["ISO639P3code"] and r["Level"] == lvl: GL_ISO[r["ISO639P3code"]] = r["ID"]
AES = {r["Language_ID"]: r["Code_ID"].replace("aes-", "").replace("_", " ")
       for r in csv.DictReader(open(f"{GLOTTO}/values.csv", encoding="utf-8")) if r["Parameter_ID"] == "aes"}
GL_VERSION = "5.4"


GL_FIX = {"que_Latn": "colo1257"}   # Unified Quichua, Ecuador's standard Kichwa: no languoid of its own; Colombia-Ecuador Quechua
CODE_NOTE = {"que_Latn": "`que`, not `qud`: the collection's file is `udhr_qud.xml`, but `qud` is Calderón Highland Quichua, "
             "one variety. The text is Unified Quichua, the standard written Kichwa of Ecuador (OHCHR: \"Quichua\", "
             "published in Ecuador). It has no ISO 639-3 code of its own, so it takes the macrolanguage code `que`; "
             "Glottolog has no languoid for it, so the closest group is given (Colombia-Ecuador Quechua)."}


DUP_OF = {                           # kept subset -> (removed duplicate, note); udhr_drop_dups.py
    "ktu_Latn": ("kng_Latn", "CommonGlot/udhr_plus also had this translation as `kng_Latn`, labelled Koongo: OHCHR's PDF of it is "
                 "\"Kikongo ya L'Etat (Kikongo/Kituba)\", and 60 of its 90 units were identical to this one, the collection's "
                 "corrected copy. That duplicate was removed on 2026-12-06; its PDF is `pdf/ktu_Latn.pdf`."),
    "kab_Latn_2": ("kab_Latn_3", "CommonGlot/udhr_plus also had this translation as `kab_Latn_3`, transcribed from OHCHR's 2025 PDF; "
                   "the differences were transcription errors. That duplicate was removed on 2026-12-06; its PDF and "
                   "transcription are `pdf/kab_Latn_2.pdf` and `pdf/kab_Latn_2.ocr.txt`.")}


def glottolog(sid, iso):
    """the languoid of a translation: the glottocode in its id, else the language of its ISO 639-3 code"""
    m = re.search(r"_([a-z]{4}\d{4})(?:_\d+)?$", sid)
    g = GL_FIX.get(sid) or (m.group(1) if m and m.group(1) in GL else GL_ISO.get(iso))
    if not g: return {}
    r = GL[g]; lang = GL.get(r["Language_ID"]) or r
    lat, lon = (r["Latitude"], r["Longitude"]) if r["Latitude"] else (lang["Latitude"], lang["Longitude"])
    fam = GL[r["Family_ID"]]["Name"] if r["Family_ID"] in GL else ("isolate" if lang.get("Is_Isolate") == "true" else "")
    return dict(glottocode=g, glottolog_name=r["Name"], glottolog_level=r["Level"], family=fam, macroarea=lang["Macroarea"],
                countries=lang["Countries"].replace(";", ", "), endangerment=AES.get(lang["ID"], ""),
                lat=f"{float(lat):.2f}" if lat else "", lon=f"{float(lon):.2f}" if lon else "")


def geo(s, meta, from_xml, relab):
    g = glottolog(s, meta["iso639_3"])
    loc = LOC.get(meta["key"], "") if from_xml and not relab and meta["key"] not in LOC_WRONG else ""
    if loc: lat, lon, src = *[x.strip() for x in loc.split(",")], "Unicode"
    elif g.get("lat"): lat, lon, src = g["lat"], g["lon"], f"Glottolog {GL_VERSION} ({g['glottocode']})"
    else: lat = lon = src = ""
    GEO[s] = dict(latitude=lat, longitude=lon, glottocode=g.get("glottocode", ""), family=g.get("family", ""),
                  macroarea=g.get("macroarea", ""), endangerment=g.get("endangerment", ""))
    return [("latitude", lat), ("longitude", lon), ("location_from", src), ("glottocode", g.get("glottocode", "")),
            ("glottolog_name", g.get("glottolog_name", "")), ("glottolog_level", g.get("glottolog_level", "")),
            ("family", g.get("family", "")), ("macroarea", g.get("macroarea", "")), ("countries", g.get("countries", "")),
            ("endangerment", g.get("endangerment", ""))]


GEO = {}
LOC_WRONG = {"pes_2"}                         # Dari: the collection copied Farsi's location in Iran


def _git(*a): return os.popen("git -C " + XR + " " + " ".join(a)).read()


_nfiles = collections.Counter()
for blk in _git("log --no-merges --format='C %h' --name-only -- data/udhr").split("C ")[1:]:
    h, *fs = blk.split("\n"); _nfiles[h.strip()] = sum(1 for f in fs if f.strip())
GITLOG = {}                                # key -> [(iso date, author, subject)] of commits that change a few files only


PDFDATE = {}
def pdf_date(name):
    """creation date of an OHCHR PDF (pdfinfo), or """""
    if name not in PDFDATE:
        f = next((x for x in [f"{OUT}/pdf/{name}", f"{HF}/data-xml/{name}", f"{HF}/data-pdf/{name}"] if os.path.exists(x)), None)
        out = subprocess.run(["pdfinfo", "-isodates", f], capture_output=True, text=True).stdout if f else ""
        m = re.search(r"^CreationDate:\s+(\d{4}-\d\d-\d\d)", out, re.M)
        PDFDATE[name] = m.group(1) if m and m.group(1) > "1995" else ""
    return PDFDATE[name]


def git_history(key):
    if key not in GITLOG:
        out = []
        for l in _git(f"log --no-merges --follow --format='%h%x09%ad%x09%an%x09%s' --date=short -- data/udhr/udhr_{key}.xml").splitlines():
            h, d, a, sub = l.split("\t", 3)
            if _nfiles[h] > 15 or re.search(HOST + r"|switch to Git|line endings|namespace", sub, re.I): continue
            out.append((d, re.sub(r"\s*\u2744\s*", "", a).strip(), sub.strip()))
        GITLOG[key] = out
    return GITLOG[key]


def orig_units(key):
    root, us = B.units(f"{E}/udhr_{key}.xml")
    ratios = sorted(len(t) / len(ENGLISH[u]) for u, t in us if u.startswith("article") and u in ENGLISH and t and ENGLISH[u])
    scale = ratios[len(ratios) // 2] if ratios else 1.0
    return dict(x for u, t in us for x in (B.preamble_units(t, ER, scale) if u == "__preamble__" else [(u, t)]))


def elements(root, ounits):
    """unit -> list of XML elements holding its text (the proclamation can be several paragraphs)"""
    m = {}; n_note = 0
    for el in root:
        tag = etree.QName(el).localname if isinstance(el.tag, str) else None
        if tag == "title": m["title"] = [el]
        elif tag == "note":
            n_note += 1
            for k, p in enumerate(el.findall(q("para")), 1): m[f"note.{n_note}.p{k}"] = [p]
        elif tag == "preamble":
            paras = []
            for c in el:
                ct = etree.QName(c).localname if isinstance(c.tag, str) else None
                if ct == "title": m["preamble.title"] = [c]
                elif ct == "para": paras.append(c)
                elif ct in ("recital", "proclamation"): paras += c.findall(q("para"))
            if "preamble.recital.1" in ounits:
                for k in range(7): m[f"preamble.recital.{k + 1}"] = [paras[k]]
                m["preamble.proclamation"] = paras[7:]
            else:
                for k, p in enumerate(paras, 1): m[f"preamble.p{k}"] = [p]
        elif tag == "article":
            a = el.get("number"); p = i = 0
            for c in el:
                ct = etree.QName(c).localname if isinstance(c.tag, str) else None
                if ct == "title": m[f"article.{a}.title"] = [c]
                elif ct == "para": p += 1; m[f"article.{a}.p{p}"] = [c]
                elif ct == "orderedlist":
                    for li in c.findall(q("listitem")):
                        i += 1
                        for j, lp in enumerate(li.findall(q("para")), 1):
                            m[f"article.{a}.i{i}" + (f".p{j}" if j > 1 else "")] = [lp]
    return m


def set_text(el, t):
    for c in list(el): el.remove(c)
    el.text = t or None


def article_element(num, rows):
    art = etree.Element(q("article"), number=str(num)); ol = None
    for r in rows:
        u, t = r["unit"], r["text"] or ""
        if u.endswith(".title"): etree.SubElement(art, q("title")).text = t; continue
        if re.search(r"\.i\d+$", u):
            if ol is None: ol = etree.SubElement(art, q("orderedlist"))
            etree.SubElement(etree.SubElement(ol, q("listitem")), q("para")).text = t
        else: ol = None; etree.SubElement(art, q("para")).text = t
    return art


def xml_from_collection(key, rows, ounits, changed, attrs):
    """attrs: the root attributes to set (the corrected iso639-3; for relabelled translations also n and xml:lang)."""
    raw = open(f"{E}/udhr_{key}.xml", "rb").read()
    if not changed:          # unchanged text: the collection's bytes, with the corrected attributes
        for a, v in attrs.items():
            raw = re.sub(rb"(<udhr\b[^>]*?\s" + re.escape(a.encode()) + rb"=)(['\"])[^'\"]*\2",
                         lambda m: m.group(1) + m.group(2) + v.replace("&", "&amp;").encode() + m.group(2), raw, count=1)
        return raw
    root = etree.fromstring(raw, etree.XMLParser(remove_blank_text=False))
    for a, v in attrs.items(): root.set("{http://www.w3.org/XML/1998/namespace}lang" if a == "xml:lang" else a, v)
    for art in root.findall(q("article")):          # a heading printed twice, the second time empty: drop the empty one
        ts = art.findall(q("title"))
        if len(ts) > 1 and any((t.text or "").strip() for t in ts):
            for t in ts:
                if not (t.text or "").strip() and not len(t):
                    prev = t.getprevious(); (prev if prev is not None else art).tail = t.tail if prev is not None else None
                    art.remove(t)
    m = elements(root, ounits)
    by_art = collections.defaultdict(list)
    for r in rows:
        if r["unit"].startswith("article."): by_art[int(r["unit"].split(".")[1])].append(r)
    new_articles = set()
    for r in rows:
        u = r["unit"]
        if u not in changed: continue
        if u in m:
            els = m[u]; set_text(els[0], r["text"])
            for extra in els[1:]: extra.getparent().remove(extra)
        elif u.endswith(".title") and u.startswith("article.") and root.find(f"{q('article')}[@number='{u.split('.')[1]}']") is not None:
            art = root.find(f"{q('article')}[@number='{u.split('.')[1]}']")      # the article is there, its heading is not
            t = etree.Element(q("title")); t.text = r["text"]; t.tail = art.text; art.insert(0, t)
        else:                 # an article the file did not have at all
            k = int(u.split(".")[1])
            if k in new_articles: continue
            new_articles.add(k)
            art = article_element(k, by_art[k])
            later = [a for a in root.findall(q("article")) if int(a.get("number")) > k]
            if later: later[0].addprevious(art)
            else: root.append(art)
            etree.indent(art, space="   ", level=1); art.tail = "\n   "
    return etree.tostring(root, xml_declaration=True, encoding="UTF-8") + b"\n"


def xml_from_units(meta, rows):
    """translations from OHCHR's PDFs: the collection's schema, from the units"""
    root = etree.Element(q("udhr"), nsmap={None: NS})
    for a, v in [("iso639-3", meta["iso639_3"]), ("{http://www.w3.org/XML/1998/namespace}lang", meta["bcp47"] or meta["iso639_3"]),
                 ("key", meta["key"]), ("n", meta["name"]), ("dir", meta["dir"] or "ltr"), ("iso15924", meta["iso15924"])]:
        root.set(a, v)
    U = [r for r in rows if not r["missing"]]
    get = lambda pre: [r for r in U if r["unit"].startswith(pre)]
    for r in get("title"): etree.SubElement(root, q("title")).text = r["text"]
    notes = collections.defaultdict(list)
    for r in get("note."): notes[r["unit"].split(".")[1]].append(r)
    closing = []
    for n, rs in notes.items():   # a note after the articles (the adoption note) goes at the end
        if rows.index(rs[0]) > max((rows.index(r) for r in rows if r["unit"].startswith("article.")), default=0): closing.append(rs); continue
        el = etree.SubElement(root, q("note"))
        for r in rs: etree.SubElement(el, q("para")).text = r["text"]
    pre = etree.SubElement(root, q("preamble"))
    for r in get("preamble."):
        etree.SubElement(pre, q("title" if r["unit"] == "preamble.title" else "para")).text = r["text"]
    arts = collections.OrderedDict()
    for r in get("article."): arts.setdefault(int(r["unit"].split(".")[1]), []).append(r)
    for k, rs in arts.items(): root.append(article_element(k, rs))
    for rs in closing:
        el = etree.SubElement(root, q("note"))
        for r in rs: etree.SubElement(el, q("para")).text = r["text"]
    etree.indent(root, space="   ")
    return etree.tostring(root, xml_declaration=True, encoding="UTF-8") + b"\n"


def markdown(meta, rows, src):
    yv = lambda v: "null" if v is None or v == "" else json.dumps(v, ensure_ascii=False) if isinstance(v, str) and (
        re.search(r"[:#\[\]{}&*!|>'\"%@`,]", v) or v.strip() != v or v in ("yes", "no", "true", "false") or re.fullmatch(r"[\d.]+", v)) else str(v).lower() if isinstance(v, bool) else str(v)
    U = {r["unit"]: r["text"] for r in rows if not r["missing"]}
    fm = [("id", meta["subset"]), ("name", meta["name"]), ("title", U.get("title")), ("lang", meta["lang"]),
          ("iso639_3", meta["iso639_3"]), ("iso15924", meta["iso15924"]), ("bcp47", meta["bcp47"]),
          ("direction", meta["dir"] or "ltr"), ("stage", meta["stage"]), ("source", src),
          ("articles", len({r["unit"].split(".")[1] for r in rows if r["unit"].startswith("article.") and not r["missing"]})),
          ("corrections", f"corrections/{meta['subset']}.md")]
    out = ["---"] + [f"{k}: {yv(v)}" for k, v in fm] + ["---", ""]
    cur_sec = None
    for r in rows:
        if r["missing"]: continue
        u, t = r["unit"], r["text"]
        sec = B.section(u)
        if u == "title": out += [f"# {t}", ""]; continue
        if u.startswith("note."):
            out += [f"> {t}", ""]; continue
        if u.endswith(".title"): out += [f"## {t}", ""]; cur_sec = sec; continue
        if sec != cur_sec:      # a section without a printed heading
            if sec.startswith("article."): out += [f"## {sec.split('.')[1]}", ""]
            cur_sec = sec
        m = re.search(r"\.i(\d+)(\.p\d+)?$", u)
        if m and not m.group(2): out += [f"{m.group(1)}. {t}"]
        elif m: out += [f"   {t}"]
        else:
            if out and re.match(r"\d+\. ", out[-1]): out.append("")
            out += [t, ""]
    while out and out[-1] == "": out.pop()
    return "\n".join(out) + "\n"


# --- provenance texts from the cis-lmu/udhr card ----------------------------------------------------------------------
card = open(f"{HF}/README.md", encoding="utf-8").read()
fixes = card[card.index("## Fixes from the OHCHR PDFs"):card.index("## PDFs")]
bullet = lambda head: re.search(r"- \*\*" + re.escape(head) + r"\*\*.*?(?=\n- \*\*|\n\n|\Z)", fixes, re.S).group(0)
WHY = {"filled": bullet("Absent units filled"), "word": bullet("Words corrected"),
       "bfa_Latn": bullet("Bari"), "qug_Latn": bullet("Chimborazo Quichua and North Bolivian Quechua")}
WHY["qul_Latn"] = WHY["qug_Latn"]
FLI = "Forum for Language Initiatives (FLI), Islamabad"
PUB = {FLI: ("FLI", "fli", "2026-12-06")}       # publisher of a translation's own PDF -> (short name, index source, date added)
TRANSLATOR = {"scl_Arab": "Amir Haider", "khw_Arab": "Farid Ahmad Raza, Booni, Chitral, president of the Mother Tongue "
              "Institute for Education and Research",
              "efi_Latn": "Eno Blankson Ikpe, into Efik-Ibibio",
              "rji_Deva": "Jiban Raji and Krishna Prasad Raji",
              "khr_Deva": "Nerius Kullu and Remis Kandulna, St. Xavier's College, Ranchi"}       # as printed in the PDF
RELAB_DATE = {"efi_Latn": "2026-12-08", "ewo_Latn": "2026-12-08", "tur_Latn_2": "2026-12-11", "kru_Deva": "2026-12-12"}      # relabels after the first edition (default 2026-12-05)
HAND = {"kab_Latn_2": ("2026-12-06", "The collection's file comes from the text layer of the United Nations in Algeria's PDF "
        "(`pdf/kab_Latn_2.2.pdf`), which splits some words and moves or doubles some dots under letters. Each word was "
        "checked by hand against that PDF's page images and OHCHR's 2025 PDF (`pdf/kab_Latn_2.pdf`, transcription "
        "`pdf/kab_Latn_2.ocr.txt`); both print the form in the `after` column. Kept as in the collection: `tmurt-is` in "
        "article 21 (both PDFs print `tmurt is`, a typo)."),
        "pan_Guru": ("2026-12-06", "OHCHR's PDF (`pdf/pan_Guru.pdf`) numbers article 17 with one item and puts its second "
        "item, on not being deprived of property, under article 18 as item 1, before the text of article 18; the "
        "collection's file follows the print, so 17(1) read as missing. The three texts are "
        "moved to the units of English (17.i1, 17.i2, 18.p1); no word is changed. Read with dots.ocr and dots.mocr from the "
        "PDF's page images, as its text layer uses a legacy Gurmukhi font encoding.", "Text moved to the units of English"),
        "yad_Latn": ("2026-12-06", "The collection's file is a poor reading of the Ministry of Education of Peru's 1988 print "
        "(`pdf/yad_Latn.2.pdf`): `rv` for `ry`, `jau` for `aju`, capital letters inside words, `½` and `£` for letters. The print was read from its page images with dots.ocr and dots.mocr "
        "(`pdf/yad_Latn.2.ocr.txt`); a word was changed where both read the same word, and by hand where they differ. "
        "The print marks some vowels with a line below (U+0331, e.g. `tu̱choda`); the models do not read these marks "
        "reliably, so the vowels are left unmarked, as in OHCHR's copy."),
        "boa_Latn": ("2026-12-06", "Words checked against the Ministry of Education of Peru's 1988 print "
        "(`pdf/boa_Latn.2.pdf`), read from its page images with dots.ocr and dots.mocr (`pdf/boa_Latn.2.ocr.txt`). "
        "A word was changed where both read the same word; the models read `ɨ` as `i`, so `ɨ` is kept as in the "
        "collection's file (OHCHR's web page lost it). `Á;` at the start of a sentence "
        "is `Á` (30 places).")}
MOVE = ("2026-12-11", "Text moved to the units of English")
HAND.update({
    "hun_Latn": ("2026-12-11", "OHCHR's PDF (`pdf/hun_Latn.pdf`), the collection's file and Hungarian Wikisource print, as "
        "23(4), the right to rest and leisure (another wording of article 24) and leave out the item on trade unions. The "
        "same translation on https://hu.humanrights.com/what-are-human-rights/universal-declaration-of-human-rights/articles-21-30.html "
        "(23(1) to 23(3) word for word as here) prints the trade-union item as 23(4) and that wording of rest and leisure as "
        "article 24; its 23(4) is put in 23.i4. Article 24 is kept as in the source. Found by the UDHR+ audit against English "
        "(LaBSE: 23.i4 was closer to English 24 than to 23.4).", "Text filled from another copy of the same translation"),
    "npi_Deva": ("2026-12-11", "The collection's file has, as 13(2), the text of 14(2) (non-political crimes and the purposes of the "
        "United Nations), so 13(2) was printed twice in the wrong place. OHCHR's PDF (`pdf/npi_Deva.pdf`, transcription "
        "`pdf/npi_Deva.ocr.txt`) prints the right 13(2) (leaving any country and returning); its text is put in 13.i2. "
        "Found by the UDHR+ audit against English (LaBSE: the unit was closer to English 14.2 than to 13.2).",
        "Text corrected from OHCHR's PDF of the same edition"),
    "hat_Latn_popular": ("2026-12-11", "The source prints the fifth recital of the preamble as two paragraphs, so every later "
        "recital was one unit too far down and the proclamation unit began with the seventh recital. The paragraphs are "
        "moved to the units of English: recital 5 = the two paragraphs joined, recitals 6 and 7 one unit up, the "
        "proclamation from \"Asanble Jeneral la pwoklarme\". No word is changed. Found by the UDHR+ audit against English.", MOVE[1]),
    "mag_Deva": ("2026-12-11", "OHCHR's PDF (`pdf/mag_Deva.pdf`, legacy Kruti Dev font) prints the text of article 16 "
        "(marriage and the family) under the heading of article 15, and article 16 empty; article 15 (nationality) is "
        "not printed. The text is moved to article 16 and its first paragraph split at its sentences into 16(1) and 16(2); "
        "article 15 is marked absent. Article 29: the print splits 29(2) into two items and has no 29(3); the two items are "
        "joined into 29.i2. No word is changed. Found by the UDHR+ audit against English.", MOVE[1]),
    "bho_Deva": ("2026-12-11", "Article 29: the source splits 29(2) into two items and has no 29(3) (on the purposes of "
        "the United Nations); the two items are joined into 29.i2 and 29.i3 is marked absent. No word is changed. "
        "Found by the UDHR+ audit against English.", MOVE[1]),
    "tur_Latn_2": ("2026-12-11", "Article 29: the source prints 29(2) first and 29(1) second; the two items are swapped "
        "into the units of English. No word is changed (29(1) ends in `gör.`, cut short in the source). Found by the UDHR+ "
        "audit against English.", MOVE[1]),
    "smo_Latn": ("2026-12-11", "Article 26: OHCHR's PDF (`pdf/smo_Latn.pdf`) and the collection's file split 26(1) into "
        "two items and have no 26(3) (parents' choice of education); the two items are joined into 26.i1, the third item "
        "moved to 26.i2, and 26.i3 is marked absent. No word is changed. Found by the UDHR+ audit against English.", MOVE[1]),
    "lvs_Latn": ("2026-12-11", "Article 26: the collection's file splits 26(2) into two items and has no 26(3) (parents' "
        "choice of education; OHCHR's PDF of another edition, `pdf/lvs_Latn.pdf`, has no 26(3) either); the two items are "
        "joined into 26.i2 and 26.i3 is marked absent. No word is changed. Found by the UDHR+ audit against English.", MOVE[1]),
})
ADDED = {k: "2026-12-11" for k in ("vay_Deva", "rji_Deva", "kgg_Deva", "khr_Deva", "mid_Mand", "ksw_Mymr")}   # translations added after the first edition (date)
CONVERTED = {**{k: "Preeti font" for k in ("vay_Deva", "rji_Deva", "kgg_Deva")}, "khr_Deva": "Kruti Dev font",
             "mid_Mand": "Mandaic font that draws Arabic letters as Mandaic",
             "ksw_Mymr": "Karen font laid out like the Win Innwa Burmese font"}  # text layer in a legacy font, converted to Unicode (font name)
UNVERIFIED = {  # texts made without a reader of the language: every unit marked not aligned, with this note
}
SRC_ERR = {   # errors of the print itself, kept: the unit is marked not aligned, with this note (2026-12-11 audit)
    "mnw_Mymr": ("2026-12-11", "Article 23(4) of the source is the text of article 24 (rest and leisure), printed twice; "
        "the item on trade unions is not printed. Kept as printed; 23.i4 is marked not aligned with English."),
    "kra_Deva": ("2026-12-11", "Article 13(2) of the print (`pdf/kra_Deva.ocr.txt`) is the text of 14(2) (non-political "
        "crimes), printed twice; the right to leave and return is not printed. Kept as printed; 13.i2 is marked not "
        "aligned with English."),
    "ykg_Cyrl": ("2026-12-11", "The print (`pdf/ykg_Cyrl.ocr.txt`) gives articles 22 and 23 the same heading, "
        "`Кингуниль кии-бурисчэ истачийаа`. Kept as printed."),
}
WHY_ENGLISH = ("The collection's file has English in place of the translation here (a translator's or publisher's "
               "note, a heading or a leaflet in English); the unit is left empty (`issue` english).")
corr = card[card.index("## Corrections"):card.index("## Usage")]
OLD = collections.defaultdict(list)          # new subset -> old subset names
for old, new in re.findall(r"\| `[^`]+`(?:, `[^`]+`)? \| ((?:`\w+`(?:, )?)+) \| ((?:`\w+`(?: \([^)]*\))?(?:, )?)+) \|", corr):
    for o, n in zip(re.findall(r"`(\w+)`", old), re.findall(r"`(\w+)`", new)): OLD[n].append(o)
ren = corr[corr.index("Renamed only"):corr.index("Doubtful")]
for o, n in re.findall(r"`(\w+)` → `(\w+)`", ren): OLD[n].append(o)
lose = ren[:ren.index("lose the number")]
for o in re.findall(r"`(\w+?_\d{3})`", lose): OLD[o.rsplit("_", 1)[0]].append(o)
for o in re.findall(r"`(\w+?_\d{3})`", ren[ren.index("`_2` for"):]): OLD[o.rsplit("_", 1)[0] + "_2"].append(o)
for n in list(OLD):                           # a relabel of a renamed subset: keep the names before the rename too
    OLD[n] = [x for o in OLD[n] for x in OLD.get(o, []) + [o] if x != n]
    OLD[n] = list(dict.fromkeys(OLD[n]))
CARD_NEW = {}                                 # subset -> row of the "New translations" table
for line in card.split("\n"):
    m = re.match(r"\| `(\w+)` \| ([^|]*) \| ([^|]*) \| ([^|]*) \| (\d+) \| ([\d.]+) \|$", line)
    if m: CARD_NEW[m.group(1)] = m.groups()
newconf = json.load(open(NEWCONF)); notes = json.load(open(NOTES))
conf_of = {v.get("subset", v["lang"]): (k, v) for k, v in newconf.items()}
pdfs = list(csv.DictReader(open(f"{HF}/pdfs.tsv", encoding="utf-8"), delimiter="\t"))
pdf_of = collections.defaultdict(list)
for r in pdfs:
    for s in filter(None, r["subset"].split("+")): pdf_of[s].append(r)


def conf_words(cfg):
    """the build settings of a translation from a PDF, in words"""
    out = []
    for a, b in cfg.get("replace", []): out.append(f"replaced `{a}` with `{b}`".replace("\n", "⏎"))
    for p in cfg.get("drop", []): out.append(f"dropped the lines matching `{p}`")
    if cfg.get("cut"): out.append(f"dropped the front-page lines from `{cfg['cut'][0]}` up to `{cfg['cut'][1]}`")
    if cfg.get("start"): out.append(f"the text starts at the line matching `{cfg['start']}`")
    if cfg.get("start_line"): out.append(f"the first {cfg['start_line']} lines are not part of the text")
    if cfg.get("end"): out.append(f"the text ends before the line matching `{cfg['end']}` (publisher and translator details)")
    if cfg.get("note"): out.append(f"the {cfg['note']} line(s) after the title are a note (`note.1`), not preamble text")
    if cfg.get("preamble_title") is True: out.append("the line after the title is the preamble's heading")
    if cfg.get("recitals"): out.append("preamble paragraphs are English recitals " + ", ".join(map(str, cfg["recitals"])) + " (the source has no recital " + ", ".join(str(k) for k in range(1, 8) if k not in cfg["recitals"]) + "); the rest is the proclamation")
    if cfg.get("heading"): out.append(f"article headings: lines matching `{cfg['heading']}`")
    if cfg.get("strip_zwnj"): out.append("zero-width non-joiners removed (put inside conjuncts by the transcriber)")
    for u, e in cfg.get("english_units", {}).items(): out.append(f"`{u}` aligned with English `{e}`")
    return out


def table(rows3, words=False):
    """before/after per unit; for corrected words only the changed words (the whole texts are in jsonl/)"""
    esc = lambda t: (t or "∅").replace("|", "\\|").replace("\n", " ")
    if not words:
        return ["| unit | before | after |", "|---|---|---|"] + [f"| `{u}` | {esc(a)} | {esc(b)} |" for u, a, b in rows3]
    import difflib
    out = ["| unit | before | after |", "|---|---|---|"]
    for u, a, b in rows3:
        x, y = a.split(), b.split()
        for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, x, y, autojunk=False).get_opcodes():
            if op != "equal": out.append(f"| `{u}` | {esc(' '.join(x[i1:i2]))} | {esc(' '.join(y[j1:j2]))} |")
    return out


# --- build ----------------------------------------------------------------------------------------------------------
for d in ["jsonl", "pdf", "pdf/unmatched", "status"] + (["xml", "markdown"] if WRITE_XML_MD else []):
    shutil.rmtree(f"{OUT}/{d}", ignore_errors=True) if d != "pdf/unmatched" else None
    os.makedirs(f"{OUT}/{d}", exist_ok=True)
index = []
TR = {r["subset"]: r for r in map(json.loads, open(f"{HF}/translations.jsonl", encoding="utf-8"))}
WEB = json.load(open(f"{HF}/web.json", encoding="utf-8")) if os.path.exists(f"{HF}/web.json") else {}
WEB_PUB = ("Omniglot", "omniglot")             # texts from a web page (data-web/): Omniglot's Article 1 pages (2026-12-11)
for f in sorted(glob.glob(f"{HF}/data-xml/*.jsonl") + glob.glob(f"{HF}/data-pdf/*.jsonl") + glob.glob(f"{HF}/data-web/*.jsonl"), key=os.path.basename):
    rows = [json.loads(l) for l in open(f, encoding="utf-8")]
    s = rows[0]["subset"]; meta = TR[s]; from_xml = "/data-xml/" in f; web = WEB.get(s) if "/data-web/" in f else None
    for r in rows: r["missing"] = r["issue"] is not None
    with open(f"{OUT}/jsonl/{s}.jsonl", "w", encoding="utf-8", newline="\n") as fo:
        for r in rows: fo.write(json.dumps({c: r[c] for c in ("unit", "text", "issue", "aligned")}, ensure_ascii=False) + "\n")
    relab = bool(meta["legacy_lang"] and meta["legacy_lang"] != meta["lang"]) or (not from_xml and bool(meta["relabel"]))
    # PDFs and transcriptions
    pdf_files = []
    for r in pdf_of.get(s, []):
        for p in r["path"].split(";"):
            if os.path.basename(p).startswith(s + ".") and p.endswith(".pdf"):
                shutil.copyfile(f"{HF}/{p}", f"{OUT}/pdf/{os.path.basename(p)}"); pdf_files.append((os.path.basename(p), r))
        for p in r["ocr_file"].split(";"):
            if p and os.path.basename(p).startswith(s + "."):
                shutil.copyfile(f"{HF}/{p}", f"{OUT}/pdf/{os.path.basename(p)}")
    pdf_files.sort(key=lambda x: (x[0] != f"{s}.pdf", x[0]))      # <id>.pdf (the text's own PDF) first, then .2, .3
    # corrections report
    C = []; src = []
    if web:
        src += [f"Article 1 is from Omniglot's page of UDHR Article 1 translations, {web['url']}, entry \"{web['entry']}\""
                + (f" (its paragraph {web['paragraph']})" if web["paragraph"] > 1 else "") + ". Omniglot has Article 1 only; the other units are absent."]
        if web["credit"]: src += ["Omniglot's credit: " + " ".join(c.rstrip(".") + "." for c in web["credit"])]
    elif not from_xml:
        r0 = pdf_files[0][1] if pdf_files else None
        how = "the PDF's text layer (pdftotext)" if r0 and r0["text_layer"] in ("good", "unverified") and not r0["ocr_file"] else \
              f"the PDF's text layer, in the legacy {CONVERTED[s]}, converted to Unicode (`pdf/{s}.ocr.txt`)" if s in CONVERTED else \
              f"a transcription of the PDF's page images (`pdf/{s}.ocr.txt`)"
        src += [f"The text is from {how}."]
        if s in notes and notes[s].get("source"): src += [f"Source note: {notes[s]['source']}."]
        if r0 and r0["ocr_file"]:
            src += [f"Transcription confidence: {r0['ocr_confidence'] or 'not given'}." + (f" Note: {r0['ocr_note']}." if r0["ocr_note"] else "")]
        if r0 and r0["note"]: src += [f"PDF note: {r0['note']}."]
        if r0 and r0["ocr_note"].startswith("dots.ocr"):
            src += [f"`pdf/{s}.ocr.txt` is dots.ocr's output after removing its Markdown marks (`#`, `**`, `* `) and repeated "
                    "lines, and putting each article heading on its own line (it printed some inline, after the previous "
                    "article); " + ("the words are as read." if r0["source"] not in PUB else "the word changes are the ones in the source note above.")]
    else:
        src += [f"`pdf/{n}`: {r['note']}." for n, r in pdf_files if r["note"]]
    if s in DUP_OF: src += [DUP_OF[s][1]]
    if src: C += ["## Source", ""] + sum(([x, ""] for x in src), [])[:-1]
    ev = []                                    # (date or "", what): one dated list of contributors and history
    for n, r in pdf_files:
        who = r["source"] if r["source"] and not r["source"].startswith("OHCHR, old site") else ""
        if "ohchr.org" not in r["pdf_url"]:      # a PDF from another publisher (e.g. the UN in Algeria)
            ev.append((pdf_date(n), f"PDF of the {r['source']}, `pdf/{n}` ({r['pdf_url']})" +
                       (f", translation by {TRANSLATOR[s]} (as printed in the PDF)" if s in TRANSLATOR else "") + "."))
        else: ev.append((pdf_date(n), f"OHCHR's PDF `pdf/{n}`" + (f", translation by {who} (as named by OHCHR)" if who else "") +
                        (f"; translator printed in the PDF: {TRANSLATOR[s]}" if s in TRANSLATOR else "") + "."))
    if from_xml:
        hist = history(meta["key"]); ev += hist
        for d, t in CREDITS.get(meta["key"], []):
            who = re.split(r",| for ", t)[0].strip()
            if who and any(who in t2 for _, t2 in hist): continue      # already in the history entry
            ev.append((d, f"credited by the collection: {t}"))
        ev += [(d, f"file changed by {a}: {sub}") for d, a, sub in git_history(meta["key"])]
    C += ["@@HIST@@"]
    L = []
    if from_xml and relab:
        h = etree.parse(f"{E}/udhr_{meta['key']}.xml").getroot()
        L += ["", f"Relabelled: the collection has code `{meta['legacy_lang']}` (`iso639-3='{h.get('iso639-3')}'`), "
              f"name \"{h.get('n')}\" and BCP 47 `{h.get('{http://www.w3.org/XML/1998/namespace}lang')}`; the code, name and tag "
              f"above are the corrected ones. Why: {meta['relabel']}"]
    elif meta["relabel"]:
        L += ["", (f"OHCHR's name: \"{pdf_files[0][1]['name']}\". " if pdf_files else "") + f"Note on the code: {meta['relabel']}"]
    if OLD.get(s): L += ["", "Earlier subset name(s) in CommonGlot/udhr_plus: " + ", ".join(f"`{o}`" for o in OLD[s]) + "."]
    if not from_xml and s in notes and notes[s].get("code"): L += ["", f"Why this code: {notes[s]['code']}."]
    if s in CODE_NOTE: L += ["", CODE_NOTE[s]]
    if L: C += ["", "## Language code and name"] + L
    T = []
    if from_xml:
        ou = orig_units(meta["key"]); changed = {}
        _r = etree.parse(f"{E}/udhr_{meta['key']}.xml").getroot()
        dup_titles = {f"article.{a.get('number')}.title" for a in _r.findall(q("article")) if len(a.findall(q("title"))) > 1}
        for r in rows:
            a = ou.get(r["unit"]) or None; b = r["text"] or None
            if a == b or (not b and r["issue"] == "placeholder"): continue
            kind = "english" if not b and (r["issue"] == "english" or s not in HAND) else "duptitle" if r["unit"] in dup_titles else "hand" if s in HAND else "filled" if not a or B.PLACEHOLDER.match(a) else \
                   ("bari" if s == "bfa_Latn" else "quechua" if s in ("qug_Latn", "qul_Latn") else "hand" if s in HAND else "word")
            changed[r["unit"]] = (kind, a, b)
        for kind, why in [("duptitle", "The collection's file has this heading twice, the second time empty (`<title></title>`), so "
                           "the heading read as missing; the empty one is dropped."), ("filled", WHY["filled"]), ("word", WHY["word"]), ("bari", WHY.get("bfa_Latn")),
                          ("quechua", WHY.get("qug_Latn")), ("hand", HAND.get(s, ("", ""))[1]), ("english", WHY_ENGLISH)]:
            us = [(u, a, b) for u, (k, a, b) in changed.items() if k == kind]
            if not us: continue
            title = {"duptitle": "Heading printed twice in the collection's file", "filled": "Text the collection's file does not have, filled from OHCHR's PDF of the same edition",
                     "word": "Words corrected from OHCHR's PDF of the same edition", "bari": "Bari implosives and OCR errors",
                     "quechua": "OCR errors of the collection's source, corrected from the leaflet",
                     "hand": "Words corrected by hand from the PDFs of the same edition",
                     "english": "English text in place of the translation, emptied"}[kind]
            if kind == "hand" and len(HAND[s]) > 2: title = HAND[s][2]
            T += [f"### {title} ({len(us)} units)", "", "Why: " + re.sub(r"^- ", "", why).replace("\n  ", " "), ""] + table(us, words=kind in ("word", "bari", "quechua") or (kind == "hand" and all(a and b for _, a, b in us) and HAND[s][2:3] != (MOVE[1],))) + [""]
        xml = xml_from_collection(meta["key"], rows, ou, set(changed), {"iso639-3": meta["iso639_3"]} if not relab else
                                  {"iso639-3": meta["iso639_3"], "n": meta["name"], "xml:lang": meta["bcp47"]})
    elif web:
        T += ["The text is as on the page" + ("; removed: " + "; ".join(web["removed"]) if web["removed"] else "") + "."]
        xml = xml_from_units(meta, rows)
    else:
        k, cfg = conf_of.get(s, (None, {}))
        if s not in UNVERIFIED: T += ["The units were cut from the text by one script for all translations from PDFs: article "
              "headings found by their numbers, the title and the preamble before article 1, line-end hyphens joined when "
              "the joined word occurs elsewhere in the text, page numbers and web addresses dropped, no other change to the "
              "words (no normalization)."]
        cw = conf_words(cfg)
        if cw: T += ["", "Settings for this translation:", ""] + [f"- {x}" for x in cw]
        if s in CARD_NEW and CARD_NEW[s][3].strip() and CARD_NEW[s][3].strip() != (notes.get(s, {}).get("source") or "").strip():
            T += ["", f"Also: {CARD_NEW[s][3].strip()}."]
        xml = xml_from_units(meta, rows)
    xml = xml.replace(f'xmlns="{NS}"'.encode(), f'xmlns="{NS_OUT}"'.encode()).replace(f"xmlns='{NS}'".encode(), f"xmlns='{NS_OUT}'".encode())
    assert NS.encode() not in xml, s
    if WRITE_XML_MD: open(f"{OUT}/xml/{s}.xml", "wb").write(xml)
    etree.fromstring(xml)                                      # well-formed
    if s in SRC_ERR: T += (["", ""] if T and T[-1] != "" else []) + ["### Error of the source, kept", "", SRC_ERR[s][1]]
    if s in UNVERIFIED: T += (["", ""] if T and T[-1] != "" else []) + ["### Machine decipherment, not verified", "", UNVERIFIED[s][1]]
    if T: C += ["", "## Changes to the text", ""] + (T[:-1] if T[-1] == "" else T)
    miss = collections.Counter(r["issue"] for r in rows if r["missing"])
    M = []
    secu = collections.defaultdict(list)
    for r in rows: secu[B.section(r["unit"])].append(r)
    ab = [x for x, rs in secu.items() if all(r["issue"] == "absent" for r in rs)]
    au = [r["unit"] for r in rows if r["issue"] == "absent" and B.section(r["unit"]) not in ab]
    if ab: M += ["", "Not in the source (whole sections): " + ", ".join(f"`{x}`" for x in ab) + "."]
    if au: M += ["", "Not in the source: " + ", ".join(f"`{u}`" for u in au) + "."]
    ph = [r["unit"] for r in rows if r["issue"] == "placeholder"]
    if ph: M += ["", "A placeholder such as `[missing]` in the source: " + ", ".join(f"`{u}`" for u in ph) + "."]
    en = [r["unit"] for r in rows if r["issue"] == "english"]
    if en: M += ["", "English in the source, emptied: " + ", ".join(f"`{u}`" for u in en) + "."]
    if M: C += ["", "## Missing text"] + M
    na = list(dict.fromkeys(B.section(r["unit"]) for r in rows if not r["aligned"] and not r["missing"] and not r["unit"].startswith("note")))
    if na: C += ["", "## Alignment with English", "",
                 "Not aligned with the English paragraphs and list items (the translation merges or splits them here, or "
                 "the parts could not be told apart): " + ", ".join(f"`{x}`" for x in na) + "."]
    pub = PUB.get(pdf_files[0][1]["source"]) if pdf_files and not from_xml else None
    if web:
        ev.append((web["added"], f"Article 1 from Omniglot ({web['url']}), its unit and language code: {AUTHOR}."))
    elif not from_xml:                           # what this edition added that the collection does not have
        ev.append((pub[2] if pub else UNVERIFIED[s][0] if s in UNVERIFIED else ADDED.get(s, "2026-12-05"), f"text from {pub[0] if pub else 'OHCHR'}'s PDF{(' (its text layer converted from the ' + CONVERTED[s] + ')') if s in CONVERTED else ' (transcription of the page images)' if any(r['ocr_file'] for _, r in pdf_files) else ''}, "
                                 f"its units and language code: {AUTHOR}."))
    if relab: ev.append((RELAB_DATE.get(s, "2026-12-05"), f"language code, name and tag corrected (see Language code and name): {AUTHOR}."))
    if s in UNVERIFIED: ev.append((UNVERIFIED[s][0], f"text made by machine decipherment of the page images, not verified (see Changes to the text): {AUTHOR}."))
    if s in SRC_ERR: ev.append((SRC_ERR[s][0], f"units checked against English; an error of the source noted (see Changes to the text): {AUTHOR}."))
    if from_xml and changed: ev.append((HAND[s][0] if s in HAND else "2026-12-05", f"text corrected in {len(changed)} units (see Changes to the text): {AUTHOR}."))
    if s in DUP_OF: ev.append(("2026-12-06", f"duplicate `{DUP_OF[s][0]}` removed, its OHCHR PDF moved here: {AUTHOR}."))
    ev.append((web["added"] if web else UNVERIFIED[s][0] if s in UNVERIFIED else ADDED.get(s, "2026-12-06"), "published in UDHR+ by CommonGlot."))
    ev = list(dict.fromkeys(ev)); ev.sort(key=lambda x: x[0] or "0", reverse=True)
    seen = False                               # name Eric Muller once: in the oldest entry that has him
    for i in range(len(ev) - 1, -1, -1):
        d, t = ev[i]
        if "Eric Muller" not in t: continue
        if seen:
            t = re.sub(r"\s+and Eric Muller\b|\bEric Muller and\s+", "", t)
            t = re.sub(r"^\[Eric Muller\]\s*", "", t)
            t = re.sub(r",?\s*\b(?:thanks to|by|via) Eric Muller\b", "", t)
            ev[i] = (d, t)
        seen = True
    H = ["", "## Contributors and history", ""]
    H += [f"- {d or 'Undated'}: {t[0].upper() + t[1:]}" for d, t in ev]
    i = C.index("@@HIST@@"); C[i:i + 1] = H
    if C and C[0] == "": C = C[1:]
    title = next((r["text"] for r in rows if r["unit"] == "title" and r["text"]), "")
    art_n = len({r["unit"].split(".")[1] for r in rows if r["unit"].startswith("article.") and not r["missing"]})
    fm = [("id", s), ("name", meta["name"]), ("title", title), ("lang", meta["lang"]), ("iso639_3", meta["iso639_3"]),
          ("iso15924", meta["iso15924"]), ("script", SCRIPTS.get(meta["iso15924"], "")), ("bcp47", meta["bcp47"] or ""),
          ("direction", meta["dir"] or "ltr"), ("source", "Unicode (unicode.org/udhr)" if from_xml else f"Omniglot (omniglot.com/udhr), processed by {AUTHOR}" if web else f"{pub[0] if pub else 'OHCHR'} PDF, processed by {AUTHOR}"),
          ("source_file", f"udhr_{meta['key']}.xml" if from_xml else web["url"] if web else (pdf_files[0][1]["pdf_url"] if pdf_files else "")),
          ("stage", meta["stage"]), ("ohchr", meta["ohchr"] or "")]
    prev = [meta["legacy_lang"]] if relab and meta["legacy_lang"] else \
           [f"{meta['ohchr']}_{meta['iso15924']}"] if relab and meta["ohchr"] else []      # wrong codes it had before
    if prev: fm.append(("previous_labels", prev))
    fm += [("articles", f"{art_n} / 30"), ("units", len(rows)), ("units_without_text", sum(r["missing"] for r in rows)),
           ("aligned_with_english", f"{sum(r['aligned'] for r in rows) / len(rows) * 100:.0f}%"),
           ("pdf", ", ".join(f"pdf/{n}" for n, _ in pdf_files)), ("jsonl", f"jsonl/{s}.jsonl")]
    fm += geo(s, meta, from_xml, relab)
    real = [(n, r) for n, r in pdf_files if "ohchr.org" in r["pdf_url"]]
    fm += [("other_pdf_url", [r["pdf_url"] for _, r in pdf_files if "ohchr.org" not in r["pdf_url"] and (from_xml or r is not pdf_files[0][1])])]
    fm += [("ohchr_name", [r["name"] for _, r in real]), ("ohchr_page", [r["ohchr_page"] for _, r in real if r["ohchr_page"]]),
           ("ohchr_pdf_url", [r["pdf_url"] for _, r in real]), ("ohchr_publisher", [r["source"] for _, r in real if r["source"]]),
           ("ohchr_pdf_pages", [int(r["pages"]) if str(r["pages"]).isdigit() else r["pages"] for _, r in real]),
           ("ohchr_text_layer", [r["text_layer"] for _, r in real])]
    fm = [(k, v[0] if isinstance(v, list) and len(v) == 1 and k != "previous_labels" else v) for k, v in fm if v not in ([], "")] 
    C = ["---"] + [f"{k}: {v if isinstance(v, int) else json.dumps(v, ensure_ascii=False) if isinstance(v, list) else json.dumps(str(v), ensure_ascii=False) if v != '' else chr(39) * 2}" for k, v in fm] + ["---", ""] + C
    txt = re.sub(r"`data-(?:xml|pdf)/([^`/]+\.(?:ocr\.txt|pdf))`", r"`pdf/\1`", "\n".join(C).rstrip() + "\n")   # HF paths -> here
    open(f"{OUT}/status/{s}.md", "w", encoding="utf-8").write(txt)
    if WRITE_XML_MD: open(f"{OUT}/markdown/{s}.md", "w", encoding="utf-8").write(markdown(meta, rows, "udhr-xml" if from_xml else "ohchr-pdf"))
    art = len({r["unit"].split(".")[1] for r in rows if r["unit"].startswith("article.") and not r["missing"]})
    index.append(dict(id=s, name=meta["name"], lang=meta["lang"], iso639_3=meta["iso639_3"], iso15924=meta["iso15924"],
                      bcp47=meta["bcp47"] or "", dir=meta["dir"] or "ltr", source="unicode" if from_xml else WEB_PUB[1] if web else pub[1] if pub else "ohchr",
                      source_file=f"udhr_{meta['key']}.xml" if from_xml else web["url"] if web else (pdf_files[0][1]["pdf_url"] if pdf_files else ""),
                      stage=meta["stage"], units=len(rows), missing=sum(miss.values()), articles=art,
                      aligned=round(sum(r["aligned"] for r in rows) / len(rows), 3),
                      relabelled="yes" if relab else "",
                      changed=(len(changed) if from_xml else ""), pdf=";".join(n for n, _ in pdf_files), **GEO[s]))
for r in pdfs:
    if r["path"].startswith("pdf/") and r["file"]:
        shutil.copyfile(f"{HF}/{r['path']}", f"{OUT}/pdf/unmatched/{r['file']}")
        if r["ocr_file"]: shutil.copyfile(f"{HF}/{r['ocr_file']}", f"{OUT}/pdf/unmatched/{r['file'][:-4]}.ocr.txt")
with open(f"{OUT}/index.tsv", "w", encoding="utf-8", newline="") as fo:
    w = csv.DictWriter(fo, fieldnames=list(index[0]), delimiter="\t", lineterminator="\n"); w.writeheader(); w.writerows(index)
with open(f"{OUT}/pdf/index.tsv", "w", encoding="utf-8", newline="") as fo:   # every OHCHR page, where its PDF is here
    cols = [c for c in pdfs[0] if c != "path"]
    w = csv.DictWriter(fo, fieldnames=["file_here"] + cols, delimiter="\t", lineterminator="\n"); w.writeheader()
    for r in pdfs:
        here = ";".join("pdf/" + os.path.basename(p) for p in r["path"].split(";") if p.startswith("data-")) if r["path"].startswith("data-") \
            else (f"pdf/unmatched/{r['file']}" if r["file"] else "")
        ocr = ";".join(("pdf/" if p.startswith("data-") else "pdf/unmatched/") + (os.path.basename(p) if p.startswith("data-") else r["file"][:-4] + ".ocr.txt")
                       for p in r["ocr_file"].split(";") if p)
        w.writerow({"file_here": here, **{c: r[c] for c in cols}, "ocr_file": ocr})
print("translations", len(index), "from xml", sum(r["source"] == "unicode" for r in index),
      "changed", sum(1 for r in index if r["changed"]), "pdfs", len(glob.glob(f"{OUT}/pdf/*.pdf")),
      "unmatched", len(glob.glob(f"{OUT}/pdf/unmatched/*.pdf")))
