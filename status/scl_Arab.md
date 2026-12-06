---
id: "scl_Arab"
name: "Shina"
lang: "scl_Arab"
iso639_3: "scl"
iso15924: "Arab"
script: "Arabic"
bcp47: "scl"
direction: "rtl"
source: "FLI PDF, processed by Amir Hossein Kargaran"
source_file: "https://www.fli-online.org/site/wp-content/uploads/2018/01/Shina.pdf"
stage: 0
articles: "29 / 30"
units: 87
units_without_text: 3
aligned_with_english: "86%"
pdf: "pdf/scl_Arab.pdf"
jsonl: "jsonl/scl_Arab.jsonl"
latitude: "34.65"
longitude: "75.29"
location_from: "Glottolog 5.4 (shin1264)"
glottocode: "shin1264"
glottolog_name: "Shina"
glottolog_level: "language"
family: "Indo-European"
macroarea: "Eurasia"
countries: "IN, PK"
endangerment: "not endangered"
---

## Source

The text is from a transcription of the PDF's page images (`pdf/scl_Arab.ocr.txt`).

Source note: the PDF's text layer has its letters out of order, but it has the Shina letters ݜ, ڙ and ڇ that the OCR models do not know (they write a common letter instead); a word was given its letter back where only that spelling is in the text layer (12 words); the articles are numbered in words (دفعہ اکھ, دفعہ دو, ...); article 9 is not in the PDF; the first item of articles 11, 13, 14, 16, 17, 20, 21, 23, 25, 26, 27, 29 was read as a plain paragraph, so the items after it were numbered one too low; they now carry the units of English (2026-12-06, no words changed).

Transcription confidence: high. Note: dots.ocr (open model) from the page images at 200 dpi; its words agree with dots.mocr's at 0.89; where the two differ, dots.mocr's word was taken when only it occurs in the PDF's text layer (33 words).

PDF note: translated by Amir Haider; https://www.fli-online.org/site/wp-content/uploads/2017/08/UN-HR-Translation-Shina.pdf has the same text.

`pdf/scl_Arab.ocr.txt` is dots.ocr's output after removing its Markdown marks (`#`, `**`, `* `) and repeated lines, and putting each article heading on its own line (it printed some inline, after the previous article); the word changes are the ones in the source note above.

## Contributors and history

- 2026-12-06: Text from FLI's PDF (transcription of the page images), its units and language code: Amir Hossein Kargaran.
- 2026-12-06: Published in GlotUDHR by CommonGlot.
- 2018-01-30: PDF of the Forum for Language Initiatives (FLI), Islamabad, `pdf/scl_Arab.pdf` (https://www.fli-online.org/site/wp-content/uploads/2018/01/Shina.pdf), translation by Amir Haider (as printed in the PDF).

## Changes to the text

The units were cut from the text by one script for all translations from PDFs: article headings found by their numbers, the title and the preamble before article 1, line-end hyphens joined when the joined word occurs elsewhere in the text, page numbers and web addresses dropped, no other change to the words (no normalization).

Settings for this translation:

- the 1 line(s) after the title are a note (`note.1`), not preamble text
- the line after the title is the preamble's heading
- article headings: lines matching `^\W*دفعہ(?:\s+[^\s:۔]+){1,3}\s*:`

## Missing text

Not in the source (whole sections): `title`, `article.9`.

## Alignment with English

Not aligned with the English paragraphs and list items (the translation merges or splits them here, or the parts could not be told apart): `preamble`, `article.2`, `article.15`.
