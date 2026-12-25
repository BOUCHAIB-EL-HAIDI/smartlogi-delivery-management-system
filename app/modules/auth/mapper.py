from app.modules.auth.models import Utilisateur
from app.modules.auth.schemas import UserResponse


def to_user_response(user: Utilisateur) -> UserResponse:
    """Map a Utilisateur ORM instance to a public UserResponse schema."""
    return UserResponse(
        id=user.id,
        email=user.email,
        role=user.role,  # type: ignore[arg-type]
        actif=user.actif,
        date_creation=user.date_creation,
        id_client_expediteur=user.id_client_expediteur,
        id_livreur=user.id_livreur,
    )
