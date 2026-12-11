# Avestan decipherment attempt (2026-12-11, withdrawn)

Run from a folder holding `work/` (scratch), `udhr/` (clone of CommonGlot/udhr) and `build/` (the build source). Into `work/`: `pdfimages -png` of OHCHR's ave.pdf as `img/p`, Noto Sans Avestan (google/fonts) as `font/`, the TITUS Avesta pages avest001..248.htm as `web/titus/` (used only for letter statistics, not redistributed).

Order: seg/match.py (lines, glyphs, clusters, Noto templates) -> recluster.py (size/baseline limits, state_rc.pkl)
-> corpus.py + lm.py (TITUS transliteration -> Avestan code points) -> solve2.py (coordinate-ascent solver, synthetic test)
-> real2_sp.py SEED 24 full|half RESTARTS [TAU] (specks <=4px = word separators; CRIB=c fixes the heading word farman)
-> heads.py, sections.py (31 headings, DP alignment to English lengths) -> units.py (parquet + ocr.txt) -> udhr_add_new.py.

Results: synthetic clean 100%, noise 20% -> 32%; real runs agree 78-89% (top-100 clusters); Noto top-3 for 43% of glyphs (chance 6%);
only ~25% of words (len>=3) in the Avesta vocabulary.

Second reader: the Kraken models of huggingface.co/Nikyek/avestan-ocr-kraken-v1 (manuscripts, CAB transliteration, mirrored input) on mirrored line crops, votes pooled per cluster (consistency 0.70; 0.75-0.77 with 3x upscaling or thicker strokes). Used as a prior in the solver, they improve the fit, but every decode stays ~1.4 log-prob per letter worse than real text.

Language: the word structure (8.6% one-letter words, Avesta 0.8%, Persian 8.4%; four one-letter words in Article 1, as Persian has four و) points to Persian written in Avestan letters, but a Persian letter model (Tajik text) does not give a readable text either.

Result: no reliable text. The translation was withdrawn on 2026-12-11; the PDF is in `pdf/unmatched/avestan.pdf`, with the Kraken OCR (lines mirrored, strokes thickened, 2x; transliteration converted to Avestan letters) as `avestan.ocr.txt`.
Next if revisited: a reader of Avestan script transcribes some lines, then fine-tune the Kraken model on them.
