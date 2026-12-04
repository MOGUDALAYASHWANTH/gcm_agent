
import re
import unicodedata


def normalize_text(text: str) -> str:
    """
    Normalize user input before keyword matching.

    Operations:
    1. Validate input.
    2. Normalize Unicode characters.
    3. Convert text to lowercase.
    4. Remove unnecessary punctuation.
    5. Normalize whitespace.
    """

    if not isinstance(text, str):
        raise TypeError("Input must be a string")

    # Normalize Unicode representation
    text = unicodedata.normalize("NFKC", text)

    # Convert to lowercase
    text = text.lower()

    # Replace punctuation with spaces
    text = re.sub(r"[^\w\s]", " ", text)

    # Normalize multiple spaces
    text = re.sub(r"\s+", " ", text)

    return text.strip()
