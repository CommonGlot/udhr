# Legacy-font text layers

Some OHCHR PDFs have a text layer in a legacy font. These scripts convert it to Unicode.

- `preeti.py PDF OUT`: Preeti (Devanagari) spans to Unicode with npttf2utf. Hayu, Raji, Kusunda.
- `kruti.py PDF OUT`: Kruti Dev (Devanagari) spans to Unicode with krutidev-unicode (`keep_english=False`). Kharia.
- `paras.py IN OUT [xmin xmax]`: lines of the two scripts above to one paragraph per line.
- `karen.py PDF MSTT31c4 OUT`: legacy Karen font (Win Innwa layout) to Unicode, S'gaw Karen map. Then `kparas.py IN OUT 36 266` (three columns) with `HEAD='^နီၢ်ဂံၢ် \('`, and `karen_front.py` for the title and the preamble.
- `mandaic.py raw.txt bb.html OUT`: Arabic letters in a Mandaic font to Unicode Mandaic, paragraphs from the PDF's text blocks.

Each Devanagari result was checked against tesseract on the page images (word agreement in `status/<id>.md`).
