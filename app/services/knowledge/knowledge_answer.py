
def build_knowledge_answer(
    results: list[dict],
    min_score: int = 1,
    max_sources: int = 3,
) -> dict:
    """
    Build a grounded response using retrieved document chunks.

    This version does not generate new factual content.
    It returns relevant passages from the source documents.
    """

    if min_score < 1:
        raise ValueError("min_score must be at least 1")

    if not 1 <= max_sources <= 10:
        raise ValueError("max_sources must be between 1 and 10")

    if not results:
        return {
            "status": "knowledge_not_found",
            "message": (
                "I couldn't find relevant information "
                "in the available knowledge documents."
            ),
            "sources": [],
        }

    relevant_results = [
        item for item in results
        if item.get("score", 0) >= min_score
        and item.get("content", "").strip()
    ]

    # Remove duplicate passages.
    unique_results = []
    seen_content = set()

    for item in relevant_results:
        content = item["content"].strip()

        if content not in seen_content:
            seen_content.add(content)
            unique_results.append(item)

    selected = unique_results[:max_sources]

    if not selected:
        return {
            "status": "knowledge_not_found",
            "message": (
                "I couldn't find relevant information "
                "in the available knowledge documents."
            ),
            "sources": [],
        }

    passages = []
    sources = []

    for item in selected:
        document_name = item.get("document_name", "Knowledge document")
        content = item["content"].strip()

        passages.append(f"According to {document_name}: {content}")

        sources.append({
            "document_name": document_name,
            "document_id": item.get("document_id"),
            "chunk_index": item.get("chunk_index"),
        })

    return {
        "status": "knowledge_found",
        "message": "\n\n".join(passages),
        "sources": sources,
    }
