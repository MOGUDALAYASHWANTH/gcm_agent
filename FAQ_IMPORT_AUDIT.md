# BizWorldUSA FAQ import and review report

## Import summary

- **FAQ source documents processed:** 11
- **Total FAQ catalogue records:** 469
- **Enabled records:** 452
- **Disabled pending-review records:** 17
- **Original Q&A records extracted from the nine question-and-answer documents:** 456
- **Additional records:** one FAQ directory overview, ten draft package-policy Q&As, and two pre-existing BizWorldUSA FAQ entries retained from the application configuration.

## Source documents

- `Broker FAQ-clean copy.doc` — 56 catalogue records
- `Business Banner ADD Faq-clean copy.doc` — 44 catalogue records
- `Buyer faq-clean copy.doc` — 49 catalogue records
- `Buying a business faq- clean copy.doc` — 34 catalogue records
- `FAQ MAIN PAGE- clean copy.doc` — 1 catalogue records
- `Franchise FAQ-clean copy.doc` — 48 catalogue records
- `General User FAQ-clean copy.doc` — 39 catalogue records
- `Intermediary FAQ-clean copy.doc` — 53 catalogue records
- `Pacakge-clean copy.doc` — 10 catalogue records
- `SFAQ-clean copy.doc` — 70 catalogue records
- `selling a business faq-clean copy.doc` — 63 catalogue records

## Duplicate and conflicting questions

- **66** exact question groups are repeated across source documents.
- **30** groups contain materially different answer wording/content and must remain category-aware.
- The implementation does not merge source answers just because their question wording is identical. It uses buyer/seller/franchise/broker/intermediary/banner context when present, and asks a clarification when close candidates contain materially different answers.

### Examples requiring context

- **Do I need to register?** — Browsing/contacting advertisers may not require registration, while posting business, service or banner advertisements does.
- **How do I renew my advertisement?** — A buyer business request may not expire, while paid advertisements have a renewal process.
- **How long will my advertisements be active?** — Business-for-sale ads and professional-service/banner ads have different timeframes in the source documents.
- **What is the refund policy?** — General advertisement FAQs refer users to the website terms; the package sheet gives a specific no-refund term, so package policy remains disabled.

## Records intentionally disabled

- **Seven password-recovery FAQs:** their source answer says BizWorldUSA will email the user their password. These are disabled until the team confirms the current secure password-reset procedure.
- **Ten subscription-package draft FAQs:** the package document is a policy sheet, not a Q&A document. Draft questions were created from its table and clauses, but all remain disabled until current package prices, billing period, cancellation and refund terms are confirmed.

## Important source-content review items

- Banner-advertisement FAQs describe a 6–36 month term; seller/business-advertisement FAQs describe a 2–6 month term. The matcher keeps these product categories separate.
- The package sheet lists five subscription levels with specific prices, while other FAQs mention Standard/Premier/Platinum tiers. Confirm whether these describe different products or whether one source is outdated.
- The package sheet states a 30-day calendar billing period, prorating, seven-business-day cancellation notice and no refunds. These terms are not enabled until approved.
- Privacy/security answers contain broad assurances alongside opt-in third-party sharing. Confirm wording against the current privacy policy.
- Several source answers contain promotional claims about search-engine ranking, success percentages and third-party endorsements. These remain verbatim source text and should be fact-checked before being used as current marketing claims.
- Password-recovery content should be updated to the current secure account recovery flow before enabling.

## Matching behavior

- Matching is local and fast: no LLM/network call is required for FAQ lookup.
- Uses normalized tokens, synonyms, phrase normalization, question examples, weighted keyword overlap and question similarity.
- The prepared FAQ index is cached after first use; subsequent matching avoids re-tokenizing the full catalogue.
- Category hints distinguish buyer, seller, franchise, broker, intermediary and banner-advertising FAQs.
- High-confidence informational FAQ questions are checked before broad action matching.
- Explicit listing searches and listing-detail follow-ups keep priority over FAQ matching.
- If close FAQ candidates have materially different answers, the assistant asks a focused clarification rather than guessing.
- Answers are returned from the approved source text; the matcher does not generate unsupported facts.

## Installation note

No database migration or frontend change is required. The catalogue is loaded from `app/services/intelligence/configs/bizworldusa_faqs.json` through the existing client configuration loader.