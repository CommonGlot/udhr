"""CommonGlot/udhr website (2026-12-06): static HTML pages in the repository itself, served by GitHub Pages at
commonglot.github.io/udhr/ next to the data files they link to. Run after commonglot_udhr.py.
Usage (needs markdown): python commonglot_udhr_site.py OUT_DIR
Writes OUT_DIR/index.html (all translations: search, filters, sortable table), html/<id>.html (the text, files,
corrections of one translation), compare.html (two translations side by side, unit by unit, read from jsonl/ in the
browser), assets/udhr.css, assets/udhr.js, assets/translations.json, sitemap.xml, .nojekyll. Style: the CommonGlot
site's stylesheet (commonglot.github.io/assets/css/style.css) plus assets/udhr.css."""
import csv, glob, html, json, os, re, sys
import markdown as MD
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

OUT = sys.argv[1]
SITE = "https://commonglot.github.io/udhr/"
REPO = "https://github.com/CommonGlot/udhr"
MAIN = "https://commonglot.github.io/"
from udhr_scripts import SCRIPTS
e = lambda s: html.escape(str(s if s is not None else ""), quote=True)

idx = list(csv.DictReader(open(f"{OUT}/index.tsv", encoding="utf-8"), delimiter="\t"))
pdfidx = list(csv.DictReader(open(f"{OUT}/pdf/index.tsv", encoding="utf-8"), delimiter="\t"))
pdf_of = {}
for r in pdfidx:
    if r["file_here"].startswith("pdf/") and not r["file_here"].startswith("pdf/unmatched/"):
        for p in r["file_here"].split(";"):
            s = re.sub(r"(\.\d+)?\.pdf$", "", os.path.basename(p)); pdf_of.setdefault(s, []).append((p, r))
assert len(SCRIPTS) >= len({r["iso15924"] for r in idx}), {r["iso15924"] for r in idx} - set(SCRIPTS)
for r in idx: assert r["iso15924"] in SCRIPTS, r


def page(title, desc, path, body, depth=0, extra_head="", scripts=""):
    b = "../" * depth
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{e(title)}</title>
  <meta name="description" content="{e(desc)}">
  <link rel="canonical" href="{SITE}{path}">
  <meta property="og:title" content="{e(title)}">
  <meta property="og:description" content="{e(desc)}">
  <meta property="og:type" content="website">
  <meta property="og:url" content="{SITE}{path}">
  <meta name="theme-color" content="#faf8f4" media="(prefers-color-scheme: light)">
  <meta name="theme-color" content="#161616" media="(prefers-color-scheme: dark)">
  <link rel="icon" href="{MAIN}assets/img/glotsuite-mark.svg" type="image/svg+xml">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap" rel="stylesheet">
  <link rel="stylesheet" href="{MAIN}assets/css/style.css">
  <link rel="stylesheet" href="{b}assets/udhr.css">
  <script>try{{var t=localStorage.getItem('theme');if(t==='dark'||t==='light')document.documentElement.setAttribute('data-theme',t);}}catch(e){{}}</script>
{extra_head}</head>
<body>
<header class="site-header">
  <div class="wrap">
    <a href="{MAIN}" class="site-logo"><img src="{MAIN}assets/img/glotsuite-mark.svg" alt="" width="28" height="28"><span>CommonGlot</span></a>
    <ul class="nav-links" id="nav-links">
      <li><a href="{b}index.html"{' class="active"' if path in ("", "index.html") or path.startswith("html/") else ""}>UDHR+</a></li>
      <li><a href="{b}compare.html"{' class="active"' if path == "compare.html" else ""}>Compare</a></li>
      <li><a href="{b}index.html#data">Data</a></li>
      <li><a href="{REPO}" target="_blank" rel="noopener">GitHub</a></li>
    </ul>
    <div class="nav-actions">
      <button class="theme-btn" id="theme-toggle" type="button" aria-label="Toggle dark mode"></button>
      <button class="hamburger" id="nav-hamburger" type="button" aria-label="Toggle menu" aria-expanded="false"><span></span><span></span><span></span></button>
    </div>
  </div>
</header>
{body}
<footer class="site-footer"><div class="wrap">CommonGlot &middot; UDHR collection, CC0 &middot;
  <a href="{REPO}">github.com/CommonGlot/udhr</a> &middot; <a href="https://huggingface.co/datasets/CommonGlot/udhr_plus">Hugging Face</a></div></footer>
<script src="{b}assets/udhr.js"></script>
{scripts}</body>
</html>
"""


def units(s):
    return [json.loads(l) for l in open(f"{OUT}/jsonl/{s}.jsonl", encoding="utf-8")]


def render_text(rows, lang, d):
    """the declaration as HTML: title, notes, preamble, articles; units without text are shown as a gap"""
    a = f' lang="{e(lang)}" dir="{e(d)}"'
    U = {r["unit"]: r for r in rows}
    out = [f'<article class="udhr-text"{a}>']
    t = U.get("title")
    if t and t["text"]: out.append(f'<h1 class="udhr-title">{e(t["text"])}</h1>')
    notes = [r for r in rows if r["unit"].startswith("note.") and r["text"]]
    if notes: out.append('<div class="udhr-notes">' + "".join(f'<p>{e(r["text"])}</p>' for r in notes) + "</div>")
    sec = None
    for r in rows:
        u = r["unit"]
        if u == "title" or u.startswith("note."): continue
        m = re.match(r"article\.(\d+)\.", u); cur = f"article.{m.group(1)}" if m else "preamble"
        if cur != sec:
            if sec: out.append("</section>")
            sec = cur
            if cur == "preamble": out.append('<section class="udhr-sec" id="preamble">')
            else:
                k = m.group(1); tt = U.get(f"article.{k}.title")
                out.append(f'<section class="udhr-sec" id="article-{k}"><h3><span class="anum" lang="en" dir="ltr">{k}</span>'
                           + (e(tt["text"]) if tt and tt["text"] else "") + "</h3>")
        if u.endswith(".title") and u.startswith("article."): continue
        if not r["text"]:
            out.append(f'<p class="gap" lang="en" dir="ltr" title="{e(u)}">[{e(r["issue"] or "no text")}: <code>{e(u)}</code>]</p>')
        elif u == "preamble.title": out.append(f'<h2>{e(r["text"])}</h2>')
        elif re.search(r"\.i\d+$", u):
            out.append(f'<p class="item"><span class="inum" lang="en" dir="ltr">{u.rsplit(".i", 1)[1]}</span>{e(r["text"])}</p>')
        else: out.append(f'<p>{e(r["text"])}</p>')
    if sec: out.append("</section>")
    out.append("</article>")
    return "\n".join(out)


def status_html(s):
    t = open(f"{OUT}/status/{s}.md", encoding="utf-8").read()
    t = re.sub(r"\A---\n.*?\n---\n+", "", t, flags=re.S)       # front matter: shown as the facts box
    t = re.sub(r"\A# .*\n", "", t)
    h = MD.markdown(t, extensions=["tables"])
    h = re.sub(r"<h2>", '<h3 class="corr-h">', h).replace("</h2>", "</h3>")
    h = re.sub(r"<h3>(?!</)", "<h4>", h)
    h = h.replace("<table>", '<div class="table-wrap"><table>').replace("</table>", "</table></div>")
    return h


def label_source(r): return {"unicode": "Unicode", "fli": "FLI", "omniglot": "Omniglot"}.get(r["source"], "OHCHR")


# --- per translation ----------------------------------------------------------------------------------------------
os.makedirs(f"{OUT}/html", exist_ok=True); os.makedirs(f"{OUT}/assets", exist_ok=True)
for old in glob.glob(f"{OUT}/html/*.html"): os.remove(old)
by_id = {r["id"]: r for r in idx}
data = []
for r in idx:
    s = r["id"]; rows = units(s)
    d = r["dir"] or "ltr"
    lang = r["bcp47"] or r["iso639_3"]
    title = next((x["text"] for x in rows if x["unit"] == "title" and x["text"]), "")
    pdfs = sorted(pdf_of.get(s, []))
    ocr = sorted(os.path.basename(p) for p in glob.glob(f"{OUT}/pdf/{s}.ocr.txt") + glob.glob(f"{OUT}/pdf/{s}.*.ocr.txt"))
    files = [("JSONL", f"../jsonl/{s}.jsonl")]
    files += [(f"PDF{'' if i == 0 else ' ' + str(i + 1)}", f"../{p}") for i, (p, _) in enumerate(pdfs)]
    files += [("OCR text", f"../pdf/{o}") for o in ocr]
    files += [("Status (md)", f"../status/{s}.md")]
    tags = [f'<span class="tag">{e(label_source(r))}</span>']
    if r["relabelled"] == "yes": tags.append('<span class="tag tag--accent">code corrected</span>')
    if r["changed"] not in ("", "0"): tags.append(f'<span class="tag tag--yellow">{e(r["changed"])} units corrected</span>')
    facts = [("Code", f'<code>{e(r["lang"])}</code>'), ("ISO 639-3", f'<code>{e(r["iso639_3"])}</code>'),
             ("Script", f'{e(SCRIPTS[r["iso15924"]])} <code>{e(r["iso15924"])}</code>'),
             ("BCP 47", f'<code>{e(r["bcp47"])}</code>' if r["bcp47"] else "&mdash;"),
             ("Articles", f'{e(r["articles"])} / 30'), ("Units", f'{e(r["units"])} ({e(r["missing"])} without text)'),
             ("Aligned with English", f'{float(r["aligned"]) * 100:.0f}%'),
             ("Source", f'Unicode: {e(r["source_file"])}' if r["source"] == "unicode" else f'<a href="{e(r["source_file"])}">{label_source(r)}{"" if r["source"] == "omniglot" else " PDF"}</a>, processed by Amir Hossein Kargaran')]
    if r["glottocode"]:
        facts += [("Glottolog", f'<a href="https://glottolog.org/resource/languoid/id/{e(r["glottocode"])}"><code>{e(r["glottocode"])}</code></a>')]
    facts += [(k, e(r[c])) for k, c in [("Family", "family"), ("Macroarea", "macroarea"), ("Endangerment", "endangerment")] if r[c]]
    if r["latitude"]:
        facts += [("Location", f'<a href="https://www.openstreetmap.org/?mlat={e(r["latitude"])}&amp;mlon={e(r["longitude"])}#map=6/{e(r["latitude"])}/{e(r["longitude"])}">{e(r["latitude"])}, {e(r["longitude"])}</a>')]
    body = f"""<main class="wrap wide">
  <div class="page-header">
    <a class="back-link" href="../index.html">&larr; All translations</a>
    <h1>{e(r["name"])}</h1>
    <div class="tags">{"".join(tags)}</div>
  </div>
  <div class="read-grid">
    <div class="read-main">{render_text(rows, lang, d)}</div>
    <aside class="read-side">
      <dl class="facts">{"".join(f"<dt>{k}</dt><dd>{v}</dd>" for k, v in facts)}</dl>
      <h4>Files</h4>
      <div class="files">{"".join(f'<a class="pill" href="{e(h)}">{e(n)}</a>' for n, h in files)}</div>
      <h4>Compare</h4>
      <p><a class="pill" href="../compare.html?a={e(s)}&amp;b=eng_Latn">with English</a></p>
      <h4>On this page</h4>
      <p class="toc"><a href="#preamble">Preamble</a> &middot; {" ".join(f'<a href="#article-{k}">{k}</a>' for k in range(1, 31))} &middot; <a href="#status">Status</a></p>
    </aside>
  </div>
  <section class="corrections" id="status">
    <h2>Status: source, contributors, history and corrections</h2>
    {status_html(s)}
  </section>
</main>"""
    desc = f"The Universal Declaration of Human Rights in {r['name']} ({r['lang']}): text, source and corrections."
    open(f"{OUT}/html/{s}.html", "w", encoding="utf-8").write(page(f"UDHR in {r['name']} ({s}) | UDHR+", desc, f"html/{s}.html", body, depth=1))
    data.append(dict(id=s, name=r["name"], lang=r["lang"], iso=r["iso639_3"], script=r["iso15924"], sname=SCRIPTS[r["iso15924"]],
                     bcp47=r["bcp47"], src={"unicode": "xml", "fli": "fli", "omniglot": "web"}.get(r["source"], "pdf"), art=int(r["articles"]),
                     al=float(r["aligned"]), rel=r["relabelled"] == "yes", ch=int(r["changed"] or 0), pdf=len(pdfs),
                     dir=d, title=title))
json.dump(data, open(f"{OUT}/assets/translations.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))

# --- index ----------------------------------------------------------------------------------------------------------
n = len(idx); langs = len({r["iso639_3"] for r in idx} - {"und"}); scr = len({r["iso15924"] for r in idx})
nx = sum(r["source"] == "unicode" for r in idx); nfli = sum(r["source"] == "fli" for r in idx); nweb = sum(r["source"] == "omniglot" for r in idx); npdf = n - nx - nfli - nweb
nrel = sum(r["relabelled"] == "yes" for r in idx); nch = sum(r["changed"] not in ("", "0") for r in idx)
full = sum(r["articles"] == "30" for r in idx); withpdf = sum(1 for r in idx if pdf_of.get(r["id"]))
unmatched = sum(1 for r in pdfidx if r["file_here"].startswith("pdf/unmatched/"))
script_opts = "".join(f'<option value="{k}">{e(v)} ({c})</option>' for k, v, c in
                      sorted(((k, SCRIPTS[k], sum(r["iso15924"] == k for r in idx)) for k in {r["iso15924"] for r in idx}), key=lambda x: (-x[2], x[1])))
body = f"""<section class="hero">
  <div class="wrap">
    <h1>UDHR+</h1>
    <p class="tagline">The most complete parallel text collection of the Universal Declaration of Human Rights.</p>
    <p class="sub">{n} translations in {langs} languages and {scr} scripts, checked, corrected and parallel with English.</p>
    <div class="stats">
      <div><b>{n}</b><span>translations</span></div><div><b>{langs}</b><span>languages</span></div>
      <div><b>{scr}</b><span>scripts</span></div><div><b>{full}</b><span>with all 30 articles</span></div>
    </div>
  </div>
</section>
<hr class="divider">
<main class="wrap wide">
  <div class="toolbar">
    <div class="search-box">
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="11" cy="11" r="7"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>
      <input id="q" type="search" placeholder="Search language, code or title" aria-label="Search translations">
    </div>
    <select id="script" aria-label="Script"><option value="">All scripts</option>{script_opts}</select>
    <div class="filter-tabs" id="src">
      <button class="filter-tab active" data-v="">All</button>
      <button class="filter-tab" data-v="xml">Unicode ({nx})</button>
      <button class="filter-tab" data-v="pdf">OHCHR ({npdf})</button>
      <button class="filter-tab" data-v="fli">FLI ({nfli})</button>
      <button class="filter-tab" data-v="web">Omniglot ({nweb})</button>
      <button class="filter-tab" data-v="corr">Corrected ({len({r['id'] for r in idx if r['relabelled'] == 'yes' or r['changed'] not in ('', '0')})})</button>
    </div>
  </div>
  <div class="result-count" id="count"></div>
  <div class="table-wrap">
    <table id="tbl">
      <thead><tr>
        <th data-k="name">Language <span class="sort-arrow">&#9650;</span></th>
        <th data-k="id">Id <span class="sort-arrow">&#9650;</span></th>
        <th data-k="sname" class="hide-md">Script <span class="sort-arrow">&#9650;</span></th>
        <th data-k="title" class="hide-sm">Title</th>
        <th data-k="art" data-num="1">Articles <span class="sort-arrow">&#9650;</span></th>
        <th data-k="al" data-num="1" class="hide-sm">Aligned <span class="sort-arrow">&#9650;</span></th>
        <th data-k="src">Source <span class="sort-arrow">&#9650;</span></th>
      </tr></thead>
      <tbody id="rows"><tr><td colspan="7" class="loading">Loading translations&hellip;</td></tr></tbody>
    </table>
  </div>

  <section class="about" id="about">
    <h2>What this is</h2>
    <p>The text of every translation of the UDHR XML collection (unicode.org/udhr, {nx} translations) and {npdf + nfli} more
    that the collection does not have, read from the PDFs of the UN Office of the High Commissioner for Human Rights
    (OHCHR, {npdf}) and of the Forum for Language Initiatives (FLI, Islamabad, {nfli}). For {nweb} more languages we have
    Article 1 only, from <a href="https://www.omniglot.com/udhr/">Omniglot</a>. Every text is cut into the same units as the English one (title, notes, the seven recitals and the
    proclamation of the preamble, the paragraphs and numbered items of the 30 articles), so any two translations can be
    read <a href="compare.html">side by side</a>.</p>
    <p>Texts are kept as written or printed. Where the collection's file was wrong, it was corrected against OHCHR's PDF
    of the same edition: words misread by OCR in the collection's source, text the file lacks, English in place of the
    translation. {nrel} translations had a wrong language code, now corrected with the evidence, and {nch} have
    corrected text. Each translation's page lists where its text comes from and every change, unit by unit.</p>
  </section>

  <section class="about" id="data">
    <h2>Data</h2>
    <p>Every translation has one id (its language code, e.g. <code>fra_Latn</code>; a third part tells several
    translations of one language apart) and the same file name in every folder of
    <a href="{REPO}">github.com/CommonGlot/udhr</a>:</p>
    <div class="table-wrap"><table>
      <tr><td><code>jsonl/&lt;id&gt;.jsonl</code></td><td>one unit per line: <code>unit</code>, <code>text</code>, <code>issue</code> (why there is no text), <code>aligned</code></td></tr>
      <tr><td><code>pdf/&lt;id&gt;.pdf</code></td><td>OHCHR's PDF of the same translation ({withpdf} translations); <code>.ocr.txt</code> our transcription where a PDF has no text layer; {unmatched} more PDFs in <code>pdf/unmatched/</code></td></tr>
      <tr><td><code>status/&lt;id&gt;.md</code></td><td>metadata, source, contributors, dated history, language code and why, every change, what is missing</td></tr>
      <tr><td><code>index.tsv</code></td><td>one row per translation</td></tr>
    </table></div>
  </section>

  <section class="about" id="cite">
    <h2>Citation</h2>
    <pre class="bib"><code>@misc{{kargaran2026udhr_plus,
  title        = {{{{UDHR+}}: The Most Complete Parallel Text Collection of the Universal Declaration of Human Rights}},
  author       = {{Kargaran, Amir Hossein}},
  year         = {{2026}},
  howpublished = {{\\url{{https://github.com/CommonGlot/udhr}}}}
}}</code></pre>
  </section>
  <section class="about">
    <p>All translations in one table: <a href="https://huggingface.co/datasets/CommonGlot/udhr_plus">CommonGlot/udhr_plus</a> on Hugging Face.
    The compilation is CC0; the translations are those of their translators and publishers named on each page.</p>
  </section>
</main>"""
open(f"{OUT}/index.html", "w", encoding="utf-8").write(page(
    "UDHR+: the most complete parallel text collection of the UDHR", f"The Universal Declaration of Human Rights in {n} translations and {langs} languages, "
    "checked, corrected and parallel with English: read, compare, download.", "", body, scripts='<script>UDHR.index("assets/translations.json")</script>'))

# --- compare ---------------------------------------------------------------------------------------------------------
body = """<main class="wrap wide">
  <div class="page-header">
    <h1>Compare translations</h1>
    <p>Two translations side by side, unit by unit. Units marked &#8224; are not aligned with English in that translation (it merges or splits paragraphs there).</p>
  </div>
  <div class="toolbar">
    <div class="pick"><label for="a-in">Left</label><div class="combo" id="a"><input id="a-in" type="search" role="combobox" aria-autocomplete="list" aria-expanded="false" aria-controls="a-list" autocomplete="off" spellcheck="false" placeholder="Search name or code" aria-label="Left translation"><ul id="a-list" role="listbox" hidden></ul></div></div>
    <div class="pick"><label for="b-in">Right</label><div class="combo" id="b"><input id="b-in" type="search" role="combobox" aria-autocomplete="list" aria-expanded="false" aria-controls="b-list" autocomplete="off" spellcheck="false" placeholder="Search name or code" aria-label="Right translation"><ul id="b-list" role="listbox" hidden></ul></div></div>
    <button class="filter-tab" id="swap" type="button">Swap</button>
  </div>
  <div id="cmp" class="cmp"><p class="loading">Loading&hellip;</p></div>
</main>"""
open(f"{OUT}/compare.html", "w", encoding="utf-8").write(page(
    "Compare UDHR translations | UDHR+", f"Read two of {len(idx)} translations of the Universal Declaration of Human Rights side by side.",
    "compare.html", body, scripts='<script>UDHR.compare("assets/translations.json")</script>'))

# --- sitemap, .nojekyll ------------------------------------------------------------------------------------------------
urls = [SITE, SITE + "compare.html"] + [f"{SITE}html/{r['id']}.html" for r in idx]
open(f"{OUT}/sitemap.xml", "w").write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                                      + "".join(f"  <url><loc>{u}</loc></url>\n" for u in urls) + "</urlset>\n")
open(f"{OUT}/.nojekyll", "w").close()
print("pages", len(idx) + 2)
