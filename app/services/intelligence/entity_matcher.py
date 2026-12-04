
import re


def contains_keyword(text: str, keyword: str) -> bool:
    """
    Check whether a keyword or phrase exists
    as a complete word/phrase in the text.
    """

    pattern = (
        r"(?<!\w)"
        + re.escape(keyword.lower())
        + r"(?!\w)"
    )

    return re.search(pattern, text) is not None


def match_entities(
    normalized_text: str,
    config: dict
) -> list[str]:
    """
    Identify entities mentioned in user input.

    Reads entity keywords from the client JSON configuration.
    """

    matched_entities = []

    entities = config.get("entities", {})

    for entity_name, entity_config in entities.items():

        keywords = entity_config.get("keywords", [])

        for keyword in keywords:

            if contains_keyword(normalized_text, keyword):
                matched_entities.append(entity_name)
                break

    return matched_entities
