
import json
import re

from pathlib import Path
from functools import lru_cache

from app.core.logging_config import logger
from app.services.intelligence.config_validator import validate_client_config


CONFIG_DIR = Path(__file__).resolve().parent / "configs"

# Only allow safe client configuration names.
CLIENT_NAME_PATTERN = re.compile(r"^[a-z0-9][a-z0-9_-]{0,63}$")


@lru_cache(maxsize=20)
def load_client_config(client_name: str) -> dict:
    """
    Load and validate a client's JSON configuration.

    client_name must come from trusted backend authentication,
    not directly from a browser request.
    """

    if not isinstance(client_name, str) or not client_name.strip():
        raise ValueError("Invalid client name")

    # normalized_name = client_name.strip().lower()

    normalized_name = (
    client_name.strip()
    .lower()
    .removeprefix("https://")
    .removeprefix("http://")
    .removeprefix("www.")
    .split(".")[0]
)

    # print("normalized client name==", normalized_name)

    if not CLIENT_NAME_PATTERN.fullmatch(normalized_name):
        raise ValueError("Invalid client name format")

    config_file = (CONFIG_DIR / f"{normalized_name}.json").resolve()

    # Prevent access outside the configuration directory.
    if config_file.parent != CONFIG_DIR.resolve():
        raise ValueError("Invalid configuration path")

    if not config_file.is_file():
        logger.error(
            "Configuration not found for client: %s",
            normalized_name
        )
        raise FileNotFoundError(
            f"Configuration not found: {normalized_name}"
        )

    try:
        with config_file.open("r", encoding="utf-8") as file:
            config = json.load(file)

        # Load large FAQ catalogues separately from the main intent config.
        knowledge_base = config.setdefault("knowledge_base", {})
        catalog_name = knowledge_base.get("catalog_file")
        if catalog_name:
            if (
                not isinstance(catalog_name, str)
                or Path(catalog_name).name != catalog_name
                or not catalog_name.lower().endswith(".json")
            ):
                raise ValueError("Invalid FAQ catalogue filename")
            catalog_path = (CONFIG_DIR / catalog_name).resolve()
            if catalog_path.parent != CONFIG_DIR.resolve() or not catalog_path.is_file():
                raise FileNotFoundError("FAQ catalogue not found")
            with catalog_path.open("r", encoding="utf-8") as catalog_file:
                catalog = json.load(catalog_file)
            if not isinstance(catalog, dict) or not isinstance(catalog.get("faqs"), list):
                raise ValueError("Invalid FAQ catalogue format")
            knowledge_base["faqs"] = catalog["faqs"]
            knowledge_base["source_documents"] = catalog.get("source_documents", [])
            knowledge_base["minimum_score"] = catalog.get("matching", {}).get("minimum_score", 0.43)
            knowledge_base["ambiguity_margin"] = catalog.get("matching", {}).get("ambiguity_margin", 0.07)

        validate_client_config(
            config,
            expected_client=normalized_name
        )

        logger.info(
            "Configuration loaded successfully for client: %s",
            normalized_name
        )

        return config

    except json.JSONDecodeError as exc:
        logger.exception(
            "Invalid JSON configuration for client: %s",
            normalized_name
        )
        raise ValueError(
            f"Invalid JSON configuration: {normalized_name}"
        ) from exc
