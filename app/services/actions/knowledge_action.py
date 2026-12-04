
from app.services.knowledge.knowledge_service import retrieve_knowledge
from app.services.knowledge.knowledge_answer import build_knowledge_answer


def handle_knowledge(payload: dict) -> dict:
    """
    Retrieve client-specific knowledge and build a grounded answer.
    """

    db = payload["db"]
    client_id = payload["client_id"]
    query = payload["query"]

    results = retrieve_knowledge(
        db=db,
        client_id=client_id,
        query=query,
        limit=5,
    )

    answer = build_knowledge_answer(results)

    return {
        **answer,
        "action": "answer_from_knowledge",
        "entity": "company_information",
        "intent": "KNOWLEDGE",
    }
