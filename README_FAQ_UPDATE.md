# BizWorldUSA Natural-Language FAQ Update

## What this update changes

This update imports the 11 team-provided FAQ documents into a client-specific catalogue and upgrades the existing FAQ matcher. It does not replace the listing search, listing-detail, clarification, voice, or RAG systems.

### Processing order

1. Browser-side voice commands and greetings remain local in `chat.js`.
2. The backend first preserves pending clarification and listing-detail context.
3. Explicit listing searches are sent to the existing action matcher.
4. Informational questions are checked against the FAQ catalogue before broad action matching.
5. If no FAQ is confidently matched, the existing action and document-knowledge flow continues.

### Natural-language matching

FAQ matching does not require the visitor to repeat the stored question. It uses:

- normalized words and phrases;
- common synonyms and alternate terms;
- manually added question examples for important paraphrases;
- weighted keyword overlap and question similarity;
- category context such as buyer, seller, broker, franchise, intermediary, and banner advertising;
- ambiguity detection when two close answers materially differ.

The matcher runs locally without an LLM or external network call. It returns the original answer text from the source FAQ catalogue.

## Files included

- `app/services/knowledge/faq_matcher.py` — natural-language FAQ matching and ambiguity handling.
- `app/services/intelligence/config_loader.py` — safely loads the external FAQ catalogue.
- `app/services/intelligence/config_validator.py` — validates the expanded FAQ structure once per configuration load.
- `app/services/intelligence/configs/bizworldusa.json` — points BizWorldUSA to the FAQ catalogue.
- `app/services/intelligence/configs/bizworldusa_faqs.json` — imported FAQ records, examples, categories, source documents and enabled flags.
- `app/services/conversation/conversation_service.py` — checks informational FAQs before broad action matching while preserving listing-search and listing-detail priority.
- `app/services/actions/faq_action.py` — returns FAQ source and match metadata.
- `app/schemas/chat.py` — optional FAQ metadata fields in the API response.
- `tests/unit/test_faq_natural_language.py` — tests for paraphrases, ambiguity, disabled records and action priority.
- `FAQ_IMPORT_AUDIT.md` — source counts, duplicate groups and items requiring team review.

## Installation

1. Back up the current `app` folder.
2. Extract this ZIP into the project root and allow the `app` folder to merge, replacing only the files included in this update.
3. Restart FastAPI. No database migration and no frontend file replacement are required.

The FAQ catalogue must remain at:

`app/services/intelligence/configs/bizworldusa_faqs.json`

The client config refers to it by filename. Keep both JSON files together in the `configs` directory.

## Test

Run from the project root:

```powershell
python -m pytest -q tests/unit/test_faq_natural_language.py
```

Also run the existing focused tests if present:

```powershell
python -m pytest -q tests/unit/test_faq_matcher.py tests/unit/test_conversation_knowledge_integration.py
```

## Important source-content review

- Password-recovery FAQs that say passwords are emailed are disabled until the current secure reset procedure is confirmed.
- Package-policy Q&As derived from `Pacakge-clean copy.doc` are disabled until the team confirms the current package prices and terms.
- Some identical questions have different answers by category. The matcher keeps those versions separate and asks a clarifying question when needed.
- Review `FAQ_IMPORT_AUDIT.md` before enabling disabled records or publishing legal, privacy, pricing, refund, or marketing claims.
