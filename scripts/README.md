# Scripts

The scripts that make this repository and its site. They read a working copy that is not public (the Unicode collection's XML with our fixes, and the texts made from PDFs), so they document the method but cannot rebuild the repository alone.

- `commonglot_udhr.py`: writes `jsonl/`, `status/`, `pdf/` and `index.tsv`; hand corrections and their reasons are in its constants (`HAND`, `MOVE`, `SRC_ERR`, `UNVERIFIED`).
- `commonglot_udhr_site.py`: writes the site (`index.html`, `html/`, `compare.html`, `assets/translations.json`, `sitemap.xml`).
- `build_udhr.py`, `udhr_io.py`, `udhr_scripts.py`: units, file format, script names.
- `udhr_from_pdf.py`, `udhr_add_new.py`, `udhr_place_pdfs.py`, `udhr_card_yaml.py`, `udhr_new_config.json`, `udhr_new_notes.json`: texts from PDFs, cut into the units of English.
- `ocr_dots.py`, `ocr_vote.py`, `ocr_calib.py`, `ocr_compare.py`: OCR of page images with open models, and word agreement between two readers.
- `avestan/`: an attempt to decipher the Avestan PDF (withdrawn; see its README).
