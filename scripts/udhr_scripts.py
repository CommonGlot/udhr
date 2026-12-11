"""ISO 15924 codes of the UDHR translations and their names (CommonGlot/udhr, 2026-12-06)."""
SCRIPTS = {"Adlm": "Adlam", "Arab": "Arabic", "Armn": "Armenian", "Beng": "Bengali", "Cakm": "Chakma",
           "Cans": "Canadian Syllabics", "Cher": "Cherokee", "Cyrl": "Cyrillic", "Deva": "Devanagari", "Ethi": "Ethiopic",
           "Geor": "Georgian", "Gran": "Grantha", "Grek": "Greek", "Gujr": "Gujarati", "Guru": "Gurmukhi",
           "Hang": "Hangul", "Hani": "Han", "Hans": "Han (Simplified)", "Hant": "Han (Traditional)", "Hebr": "Hebrew",
           "Java": "Javanese", "Jpan": "Japanese", "Khmr": "Khmer", "Knda": "Kannada", "Kore": "Korean",
           "Lana": "Tai Tham", "Laoo": "Lao", "Latn": "Latin", "Mlym": "Malayalam", "Mong": "Mongolian",
           "Mymr": "Myanmar", "Sinh": "Sinhala", "Syrc": "Syriac", "Taml": "Tamil", "Tavt": "Tai Viet", "Telu": "Telugu",
           "Tfng": "Tifinagh", "Tglg": "Tagalog (Baybayin)", "Thaa": "Thaana", "Thai": "Thai", "Tibt": "Tibetan",
           "Vaii": "Vai", "Yiii": "Yi"}
SCRIPTS.update({"Avst": "Avestan", "Bali": "Balinese", "Bamu": "Bamum", "Bhks": "Bhaiksuki", "Bugi": "Buginese", "Copt": "Coptic",
                "Dogr": "Dogra", "Geok": "Georgian (Khutsuri)", "Glag": "Glagolitic", "Goth": "Gothic",
                "Hmng": "Pahawh Hmong", "Hmnp": "Nyiakeng Puachue Hmong", "Mand": "Mandaic", "Mtei": "Meitei Mayek", "Newa": "Newa",
                "Nkoo": "N'Ko", "Orya": "Odia", "Osma": "Osmanya", "Phnx": "Phoenician", "Rohg": "Hanifi Rohingya",
                "Runr": "Runic", "Shaw": "Shavian", "Sund": "Sundanese", "Sylo": "Syloti Nagri", "Wcho": "Wancho"})  # Omniglot, 2026-12-11
SCRIPTS = dict(sorted(SCRIPTS.items()))
