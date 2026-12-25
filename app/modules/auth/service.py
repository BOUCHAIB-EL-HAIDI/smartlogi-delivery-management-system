from sqlalchemy.orm import Session

from app.core.exceptions import DuplicateResourceException, UnauthorizedException
from app.core.security import create_access_token, hash_password, verify_password
from app.modules.auth.mapper import to_user_response
from app.modules.auth.models import Utilisateur
from app.modules.auth.repository import AuthRepository
from app.modules.auth.schemas import (
    LoginRequest,
    RegisterRequest,
    TokenResponse,
    UserResponse,
)
from app.modules.clients.models import ClientExpediteur
from app.modules.clients.repository import ClientRepository


class AuthService:
    """Business logic for user registration, login, and JWT issuance."""

    def __init__(
        self,
        repository: AuthRepository | None = None,
        client_repository: ClientRepository | None = None,
    ):
        self.repository = repository or AuthRepository()
        self.client_repository = client_repository or ClientRepository()

    def register_client(self, db: Session, payload: RegisterRequest) -> UserResponse:
        email = payload.email.strip().lower()
        if self.repository.get_by_email(db, email) or self.client_repository.get_by_email(
            db, email
        ):
            raise DuplicateResourceException(
                f"An account with email '{email}' already exists"
            )

        client = ClientExpediteur(
            nom=payload.nom.strip(),
            prenom=payload.prenom.strip(),
            email=email,
            telephone=payload.telephone.strip(),
            adresse=payload.adresse.strip(),
        )
        try:
            db.add(client)
            db.flush()

            user = Utilisateur(
                email=email,
                mot_de_passe_hash=hash_password(payload.password),
                role="CLIENT_EXPEDITEUR",
                actif=True,
                id_client_expediteur=client.id,
            )
            self.repository.create(db, user, commit=False)
            db.commit()
            db.refresh(user)
        except Exception:
            db.rollback()
            raise

        return to_user_response(user)

    def login(self, db: Session, payload: LoginRequest) -> TokenResponse:
        email = payload.email.strip().lower()
        user = self.repository.get_by_email(db, email)
        if not user or not verify_password(payload.password, user.mot_de_passe_hash):
            raise UnauthorizedException("Invalid email or password")
        if not user.actif:
            raise UnauthorizedException("User account is inactive")

        token = create_access_token(subject=str(user.id), role=user.role)
        return TokenResponse(access_token=token)
