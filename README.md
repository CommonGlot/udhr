# UDHR+

The most complete parallel text collection of the Universal Declaration of Human Rights (UDHR).

- 685 translations.
- 567 languages, 56 scripts.
- 531 translations from the Unicode UDHR collection (unicode.org/udhr).
- 65 translations from the PDFs of the UN Office of the High Commissioner for Human Rights (OHCHR).
- 6 translations from the PDFs of the Forum for Language Initiatives (FLI), Islamabad.
- 83 texts of Article 1 only, from Omniglot (omniglot.com/udhr), for languages and scripts the other sources lack.
- Texts are checked against OHCHR's PDFs. Errors are corrected.
- Every translation is cut into the same units as English: title, preamble, articles.

## Read and compare

- Browse: https://commonglot.github.io/udhr/
- Compare two translations, unit by unit: https://commonglot.github.io/udhr/compare.html?a=eng_Latn&b=fra_Latn
  (change `a` and `b` to any two ids).
- Hugging Face: https://huggingface.co/datasets/CommonGlot/udhr_plus (one config per id).

## Files

Each translation has one id, e.g. `fra_Latn`. The id is the file name everywhere.

- `jsonl/<id>.jsonl`: the text, one unit per line: `unit`, `text`, `issue`, `aligned`.
- `status/<id>.md`: metadata, source, contributors, history, every change to the text.
- `pdf/<id>.pdf`: the PDF of the translation (OHCHR or FLI), where there is one. `pdf/<id>.2.pdf`: a second PDF, possibly from another publisher.
- `pdf/unmatched/`: OHCHR PDFs that match no translation here (scripts not read yet, other editions).
- `index.tsv`: one row per translation.
- `scripts/`: the scripts that make this repository and its site.

## Contributing

Contributions are welcome, as issues or pull requests.

- Found a typo or a missing text? Open an issue, or fix `jsonl/<id>.jsonl` in a pull request.
- Wrong language code or name? Open an issue with your evidence.
- Have a translation that is not here? Open an issue with its source.
- The compare page is a quick way to spot problems: a missing unit, a shifted paragraph, the wrong language.

## Credits and license

- Contributors of each translation are listed in `status/<id>.md`.
- Unicode UDHR collection: initiated and coordinated by Eric Muller.
- Language metadata: [Glottolog](https://glottolog.org) 5.4, CC BY 4.0.
- This collection: CC0 1.0 (see `LICENSE`). The translations belong to their translators and publishers.

## Citation

```bibtex
@misc{kargaran2026udhr_plus,
  title        = {{UDHR+}: The Most Complete Parallel Text Collection of the Universal Declaration of Human Rights},
  author       = {Kargaran, Amir Hossein},
  year         = {2026},
  howpublished = {\url{https://github.com/CommonGlot/udhr}}
}
```
