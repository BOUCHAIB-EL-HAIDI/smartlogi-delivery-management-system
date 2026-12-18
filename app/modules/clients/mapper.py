from app.modules.clients.models import ClientExpediteur
from app.modules.clients.schemas import ClientResponse


def to_client_response(client: ClientExpediteur) -> ClientResponse:
    """Convert a ClientExpediteur ORM model into a ClientResponse schema."""
    return ClientResponse.model_validate(client)
