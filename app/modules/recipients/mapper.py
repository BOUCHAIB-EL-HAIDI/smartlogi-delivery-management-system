from app.modules.recipients.models import Destinataire
from app.modules.recipients.schemas import RecipientResponse


def to_recipient_response(recipient: Destinataire) -> RecipientResponse:
    """Convert a Destinataire ORM model into a RecipientResponse schema."""
    return RecipientResponse.model_validate(recipient)
