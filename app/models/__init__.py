# Register existing dbo.Clients table first.
from app.models.client_reference import clients_table

from app.models.user import User
from app.models.visitor import Visitor
from app.models.visitor_session import VisitorSession
from app.models.conversation import Conversation
from app.models.message import Message
from app.models.voice_interaction import VoiceInteraction
from app.models.conversation_context import ConversationContext

__all__ = [
    "clients_table",
    "User",
    "Visitor",
    "VisitorSession",
    "Conversation",
    "Message",
    "VoiceInteraction",
    "ConversationContext",
]