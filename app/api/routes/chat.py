import asyncio
import base64
import json

from fastapi import (
    APIRouter,
    Depends,
    Header,
    HTTPException,
    Query,
)

from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

# from app.api.dependencies import get_current_client

from app.api.dependencies import (
    get_current_client,
    get_web_chat_client,
)


from app.database.session import get_db

from app.schemas.chat import (
    ChatRequest,
    ChatResponse,
    MessageHistoryItem,
    ConversationHistoryResponse,
    ConversationListResponse,
)

from app.services.conversation.client_conversation_service import (
    process_authenticated_client_message,
)

from app.services.conversation.conversation_history_service import (
    get_conversation_history,
)

from app.services.identity.identity_service import (
    resolve_identity_and_conversation,
)

from app.services.tts.tts_service import TTSService
from app.services.tts.text_chunker import chunk_text



# Add the imports below near the top of app/api/routes/chat.py.
import asyncio
import base64
from pydantic import BaseModel, Field

# Use the same browser/server-side client dependency used by your
# existing POST /api/v1/chat/voice endpoint.
from app.api.dependencies import get_web_chat_client

# Existing imports in chat.py should already include:
# from fastapi.responses import StreamingResponse
# from app.services.tts.tts_service import TTSService
# from app.services.tts.text_chunker import chunk_text



# Browser-facing conversation history routes.
# These use the same server-side client authentication as /api/v1/chat/voice.
from app.api.dependencies import get_web_chat_client
from app.services.conversation.conversation_history_service import (
    get_conversation_history,
)
from app.services.conversation.user_history_service import (
    list_user_conversations,
    resolve_history_owner,
)




router = APIRouter(prefix="/api/v1", tags=["Chat"])


def format_sse(event: str, data: dict) -> str:
    """Format one Server-Sent Event."""
    payload = json.dumps(data, ensure_ascii=False, default=str)
    return f"event: {event}\ndata: {payload}\n\n"


@router.post("/chat", response_model=ChatResponse)
def chat(
    request: ChatRequest,
    authenticated_client: dict = Depends(get_current_client),
    db: Session = Depends(get_db),
):
    try:
        result = process_authenticated_client_message(
            authenticated_client=authenticated_client,
            conversation_id=request.conversation_id,
            user_message=request.message,
            db=db,
            external_user_id=request.external_user_id,
            visitor_session_token=request.visitor_session_token,
        )

        return result

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from exc


@router.post("/chat/voice")
def chat_voice(
    request: ChatRequest,
    authenticated_client: dict = Depends(get_web_chat_client),
    db: Session = Depends(get_db),
):
    """
    Process a chat message and stream its speech audio.

    SSE events:
      response - chatbot response and conversation metadata
      audio    - Base64-encoded MP3 chunk
      done     - stream completed
      error    - TTS generation failed
    """

    try:
        # Process and persist the conversation before streaming.
        result = process_authenticated_client_message(
            authenticated_client=authenticated_client,
            conversation_id=request.conversation_id,
            user_message=request.message,
            db=db,
            external_user_id=request.external_user_id,
            visitor_session_token=request.visitor_session_token,
            source_channel="VOICE",
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from exc

    async def generate_events():
        # Send the text response before generating speech.
        yield format_sse("response", result)

        response_text = result.get("message", "")

        if not response_text or not response_text.strip():
            yield format_sse(
                "done",
                {"status": "completed", "audio_chunks": 0},
            )
            return

        try:
            tts_service = TTSService()

            language = tts_service.detect_language(response_text)

            text_chunks = chunk_text(
                response_text,
                max_length=200,
            )

            total_chunks = len(text_chunks)

            for index, text_chunk in enumerate(text_chunks):
                # gTTS performs network I/O. Run it outside the event loop.
                audio_bytes = await asyncio.to_thread(
                    tts_service.generate_audio,
                    text_chunk,
                    language,
                )

                audio_base64 = base64.b64encode(
                    audio_bytes
                ).decode("ascii")

                yield format_sse(
                    "audio",
                    {
                        "index": index,
                        "total": total_chunks,
                        "language": language,
                        "text": text_chunk,
                        "audio_format": "mp3",
                        "encoding": "base64",
                        "audio": audio_base64,
                    },
                )

            yield format_sse(
                "done",
                {
                    "status": "completed",
                    "audio_chunks": total_chunks,
                    "language": language,
                },
            )

        except Exception:
            # The text response has already been delivered.
            # A TTS failure must not erase the chatbot response.
            yield format_sse(
                "error",
                {
                    "status": "tts_failed",
                    "message": (
                        "The text response was generated, "
                        "but speech generation failed."
                    ),
                },
            )

    return StreamingResponse(
        generate_events(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
            "Connection": "keep-alive",
        },
    )


@router.get(
    "/conversations/{conversation_id}/messages",
    response_model=ConversationHistoryResponse,
)
def conversation_history(
    conversation_id: str,
    external_user_id: str | None = Query(
        default=None,
        min_length=1,
        max_length=255,
    ),
    visitor_session_token: str | None = Header(
        default=None,
        alias="X-Visitor-Session-Token",
        min_length=1,
        max_length=512,
    ),
    limit: int = Query(default=50, ge=1, le=100),
    authenticated_client: dict = Depends(get_current_client),
    db: Session = Depends(get_db),
):
    try:
        identity = resolve_identity_and_conversation(
            db=db,
            authenticated_client=authenticated_client,
            conversation_id=conversation_id,
            external_user_id=external_user_id,
            visitor_session_token=visitor_session_token,
            allow_closed_conversation=True,
        )

        messages = get_conversation_history(
            db=db,
            client_id=identity["client_id"],
            conversation_id=conversation_id,
            user_id=identity["user_id"],
            visitor_id=identity["visitor_id"],
            limit=limit,
        )

        db.commit()

        return ConversationHistoryResponse(
            conversation_id=conversation_id,
            messages=[
                MessageHistoryItem(
                    message_id=str(message.messageId),
                    role=message.role,
                    message_type=message.messageType,
                    content=message.content,
                    created_at=message.createdAt,
                )
                for message in messages
            ],
        )

    except ValueError as exc:
        db.rollback()

        error_message = str(exc)

        if (
            "Conversation not found" in error_message
            or "Conversation not found for this identity" in error_message
        ):
            status_code = 404
        elif (
            "visitor session" in error_message.lower()
            or "visitor is inactive" in error_message.lower()
        ):
            status_code = 401
        else:
            status_code = 400

        raise HTTPException(
            status_code=status_code,
            detail=error_message,
        ) from exc

    except Exception:
        db.rollback()
        raise






class DirectTTSRequest(BaseModel):
    text: str = Field(min_length=1, max_length=5000)
    lang: str | None = None


@router.post("/tts")
def direct_text_to_speech(
    request: DirectTTSRequest,
    authenticated_client: dict = Depends(get_web_chat_client),
):
    """Direct text-to-speech; does not invoke chatbot or conversation logic."""
    text = request.text.strip()
    if not text:
        raise HTTPException(status_code=400, detail="Text is required.")

    async def generate_events():
        try:
            tts_service = TTSService()
            language = request.lang or tts_service.detect_language(text)
            chunks = chunk_text(text, max_length=200)
            total_chunks = len(chunks)

            for index, chunk in enumerate(chunks):
                audio_bytes = await asyncio.to_thread(
                    tts_service.generate_audio,
                    chunk,
                    language,
                )
                audio_base64 = base64.b64encode(audio_bytes).decode("ascii")
                yield format_sse(
                    "audio",
                    {
                        "index": index,
                        "total": total_chunks,
                        "language": language,
                        "text": chunk,
                        "audio_format": "mp3",
                        "encoding": "base64",
                        "audio": audio_base64,
                    },
                )

            yield format_sse(
                "done",
                {
                    "status": "completed",
                    "audio_chunks": total_chunks,
                    "language": language,
                },
            )
        except ValueError as exc:
            yield format_sse(
                "error",
                {"status": "tts_failed", "message": str(exc)},
            )
        except Exception:
            yield format_sse(
                "error",
                {
                    "status": "tts_failed",
                    "message": "Direct TTS generation failed.",
                },
            )

    return StreamingResponse(
        generate_events(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
            "Connection": "keep-alive",
        },
    )






@router.get(
    "/web/conversations",
    response_model=ConversationListResponse,
)
def web_conversation_list(
    external_user_id: str | None = Query(default=None, min_length=1, max_length=255),
    visitor_session_token: str | None = Header(
        default=None,
        alias="X-Visitor-Session-Token",
        min_length=1,
        max_length=512,
    ),
    limit: int = Query(default=50, ge=1, le=100),
    authenticated_client: dict = Depends(get_web_chat_client),
    db: Session = Depends(get_db),
):
    try:
        owner = resolve_history_owner(
            db=db,
            client_id=authenticated_client["client_id"],
            external_user_id=external_user_id,
            visitor_session_token=visitor_session_token,
        )
        conversations = list_user_conversations(db, owner, limit=limit)
        db.commit()
        return ConversationListResponse(conversations=conversations)
    except ValueError as exc:
        db.rollback()
        status = 401 if "visitor session" in str(exc).lower() else 400
        raise HTTPException(status_code=status, detail=str(exc)) from exc


@router.get(
    "/web/conversations/{conversation_id}/messages",
    response_model=ConversationHistoryResponse,
)
def web_conversation_messages(
    conversation_id: str,
    external_user_id: str | None = Query(default=None, min_length=1, max_length=255),
    visitor_session_token: str | None = Header(
        default=None,
        alias="X-Visitor-Session-Token",
        min_length=1,
        max_length=512,
    ),
    limit: int = Query(default=100, ge=1, le=100),
    authenticated_client: dict = Depends(get_web_chat_client),
    db: Session = Depends(get_db),
):
    try:
        owner = resolve_history_owner(
            db=db,
            client_id=authenticated_client["client_id"],
            external_user_id=external_user_id,
            visitor_session_token=visitor_session_token,
        )
        if owner["user_id"] is None and owner["visitor_id"] is None:
            raise ValueError("No conversation history exists for this user.")

        messages = get_conversation_history(
            db=db,
            client_id=owner["client_id"],
            conversation_id=conversation_id,
            user_id=owner["user_id"],
            visitor_id=owner["visitor_id"],
            limit=limit,
        )
        db.commit()
        return ConversationHistoryResponse(
            conversation_id=conversation_id,
            messages=[
                MessageHistoryItem(
                    message_id=str(message.messageId),
                    role=message.role,
                    message_type=message.messageType,
                    content=message.content,
                    created_at=message.createdAt,
                )
                for message in messages
            ],
        )
    except ValueError as exc:
        db.rollback()
        message = str(exc)
        if "not found" in message.lower():
            status = 404
        elif "visitor session" in message.lower():
            status = 401
        else:
            status = 400
        raise HTTPException(status_code=status, detail=message) from exc
