from app.schemas.chat import ChatRequest, ChatResponse


def test_first_message_does_not_require_identity_fields():
    request = ChatRequest(
        message="I want to buy a franchise"
    )

    assert request.conversation_id is None
    assert request.external_user_id is None
    assert request.visitor_session_token is None


def test_registered_user_request():
    request = ChatRequest(
        external_user_id="CLIENT-USER-123",
        message="Show me franchises",
    )

    assert request.external_user_id == "CLIENT-USER-123"


def test_anonymous_visitor_request():
    request = ChatRequest(
        conversation_id="12345678-1234-1234-1234-123456789012",
        visitor_session_token="sample-secure-token",
        message="Tell me more",
    )

    assert request.visitor_session_token == "sample-secure-token"


def test_chat_response_supports_identity_fields():
    response = ChatResponse(
        conversation_id="12345678-1234-1234-1234-123456789012",
        visitor_session_token="sample-secure-token",
        status="matched",
    )

    assert response.conversation_id is not None
    assert response.visitor_session_token is not None