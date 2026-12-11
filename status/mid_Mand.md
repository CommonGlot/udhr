---
id: "mid_Mand"
name: "Mandaic"
title: "ࡀࡋࡌࡉࡀ ࡊࡀࡋࡅࡆࡀ ࡋࡊࡅࡔࡈࡀࡉࡀ ࡖ ࡀࡍࡀࡔࡀ"
lang: "mid_Mand"
iso639_3: "mid"
iso15924: "Mand"
script: "Mandaic"
bcp47: "mid"
direction: "rtl"
source: "OHCHR PDF, processed by Amir Hossein Kargaran"
source_file: "https://www.ohchr.org/sites/default/files/udhr/documents/udhrtranslations/2022-12-05/mid.pdf"
stage: 0
articles: "30 / 30"
units: 92
units_without_text: 0
aligned_with_english: "93%"
pdf: "pdf/mid_Mand.pdf"
jsonl: "jsonl/mid_Mand.jsonl"
latitude: "31.34"
longitude: "48.81"
location_from: "Glottolog 5.4 (nucl1706)"
glottocode: "nucl1706"
glottolog_name: "Neo-Mandaic"
glottolog_level: "language"
family: "Afro-Asiatic"
macroarea: "Eurasia"
countries: "AU, IQ, IR, US"
endangerment: "moribund"
ohchr_name: "Mandaic"
ohchr_page: "https://www.ohchr.org/en/human-rights/universal-declaration/translations/mandaic"
ohchr_pdf_url: "https://www.ohchr.org/sites/default/files/udhr/documents/udhrtranslations/2022-12-05/mid.pdf"
ohchr_publisher: "Human Rights Office, United Nations Assistance Mission for Iraq"
ohchr_pdf_pages: 15
ohchr_text_layer: "garbled"
---

## Source

The text is from the PDF's text layer, in the legacy Mandaic font that draws Arabic letters as Mandaic, converted to Unicode (`pdf/mid_Mand.ocr.txt`).

Source note: text layer with Arabic letters drawn by a Mandaic font, mapped one to one to Unicode Mandaic (ا ب ج د ه و ز ح ط ي ك ل م ن س ع ف ص ق ر ش ت in abjad order to U+0840–U+0855, ى to U+0856); the map was checked against the glyph shapes on the page and against Aramaic words in the text. Paragraphs follow the PDF's text blocks; a full stop that the right-to-left extraction put at the start of a line is moved back to its end, and item numbers are written "N.". The motto and "United Nations" lines above the title are left out; the preface before the preamble is `note.1`; its footnote on resolution 217 A (III) is left out (its numbers are out of order in the text layer).

Transcription confidence: high.

PDF note: Arabic code points drawn with a Mandaic font.

## Contributors and history

- 2026-12-11: Text from OHCHR's PDF (its text layer converted from the Mandaic font that draws Arabic letters as Mandaic), its units and language code: Amir Hossein Kargaran.
- 2026-12-11: Published in UDHR+ by CommonGlot.
- 2022-12-12: OHCHR's PDF `pdf/mid_Mand.pdf`, translation by Human Rights Office, United Nations Assistance Mission for Iraq (as named by OHCHR).

## Language code and name

Why this code: OHCHR: Mandaic.

## Changes to the text

The units were cut from the text by one script for all translations from PDFs: article headings found by their numbers, the title and the preamble before article 1, line-end hyphens joined when the joined word occurs elsewhere in the text, page numbers and web addresses dropped, no other change to the words (no normalization).

Settings for this translation:

- the 1 line(s) after the title are a note (`note.1`), not preamble text
- the line after the title is the preamble's heading
- article headings: lines matching `^ࡁࡀࡁࡀ\s*(?P<n>\d{1,2})$`

## Alignment with English

Not aligned with the English paragraphs and list items (the translation merges or splits them here, or the parts could not be told apart): `article.2`, `article.12`, `article.24`.
