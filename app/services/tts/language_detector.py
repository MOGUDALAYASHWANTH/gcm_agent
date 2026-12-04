
LANGUAGE_RANGES = {
    "te": [(0x0C00, 0x0C7F)],  # Telugu
    "hi": [(0x0900, 0x097F)],  # Hindi / Devanagari
    "ta": [(0x0B80, 0x0BFF)],  # Tamil
    "kn": [(0x0C80, 0x0CFF)],  # Kannada
    "ml": [(0x0D00, 0x0D7F)],  # Malayalam
    "bn": [(0x0980, 0x09FF)],  # Bengali
}

LANGUAGE_NAMES = {
    "en": "English",
    "te": "Telugu",
    "hi": "Hindi",
    "ta": "Tamil",
    "kn": "Kannada",
    "ml": "Malayalam",
    "bn": "Bengali",
}


def detect_language(text: str) -> str:
    if not text:
        return "en"

    counts = {}

    for char in text:
        code = ord(char)

        for language, ranges in LANGUAGE_RANGES.items():
            if any(start <= code <= end for start, end in ranges):
                counts[language] = counts.get(language, 0) + 1
                break

    if not counts:
        return "en"

    return max(counts, key=counts.get)


def get_language_name(language_code: str) -> str:
    return LANGUAGE_NAMES.get(language_code, language_code)
