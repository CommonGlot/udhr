"""UDHR OHCHR PDFs, Devanagari: calibrate OCR systems on PDFs whose transcription was checked, then score new PDFs
(2026-12-06).
Usage: python ocr_calib.py VLM_DIR REF_DIR CALIB.txt NEW.txt SYSTEM...
  VLM_DIR/<system>/<slug>.txt: OCR outputs; REF_DIR/<slug>.txt: our checked transcription (cis-lmu/udhr pdf/ocr/).
Prints, for the calibration PDFs, each system's word agreement with the reference and dots.ocr's agreement with each
other system (to relate system-vs-system agreement to accuracy); for the new PDFs, dots.ocr's agreement with each
other system. Agreement = matched words (difflib over word sequences) / longer side; ZWNJ/ZWJ ignored; # and ===
lines and Markdown marks removed."""
import difflib, os, re, sys, unicodedata

V, REF, CAL, NEW = sys.argv[1:5]; SYS = sys.argv[5:]


def words(p):
    if not os.path.exists(p): return []
    t = unicodedata.normalize("NFC", open(p, encoding="utf-8", errors="replace").read())
    t = re.sub(r"^(===|# ).*$", "", t, flags=re.M).replace("‌", "").replace("‍", "")
    return unloop("".join(c if unicodedata.category(c)[0] in "LM" else " " for c in t).split())


def unloop(w, keep=2):
    """Collapse decoding loops: an n-gram (n=1..12) repeated back to back more than `keep` times is kept `keep` times."""
    for n in range(1, 13):
        out, i = [], 0
        while i < len(w):
            g, j = w[i:i + n], i + n
            while w[j:j + n] == g: j += n
            if (j - i) // n > keep: out += g * keep; i = j
            else: out.append(w[i]); i += 1
        w = out
    return w


def ag(a, b):
    if not a or not b: return float("nan")
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    return sum(x.size for x in sm.get_matching_blocks()) / max(len(a), len(b))


rd = lambda f: [l.strip()[:-4] for l in open(f) if l.strip()]
print("CALIBRATION (vs checked transcription) | dots vs other")
print("slug".ljust(16), " ".join(s.rjust(8) for s in SYS), " | ", " ".join(("d-" + s).rjust(9) for s in SYS[1:]))
for s in rd(CAL):
    r = words(f"{REF}/{s}.txt"); W = {x: words(f"{V}/{x}/{s}.txt") for x in SYS}
    print(s[:16].ljust(16), " ".join(f"{ag(W[x], r):8.3f}" for x in SYS), " | ",
          " ".join(f"{ag(W['dots'], W[x]):9.3f}" for x in SYS[1:]))
print("\nNEW PDFs: dots vs other")
for s in rd(NEW):
    W = {x: words(f"{V}/{x}/{s}.txt") for x in SYS}
    print(s[:16].ljust(16), f"words {len(W['dots']):5d}", " ".join(f"d-{x} {ag(W['dots'], W[x]):.3f}" for x in SYS[1:]))
