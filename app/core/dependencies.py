from collections.abc import Callable, Generator

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.database import SessionLocal
from app.core.exceptions import ForbiddenException, UnauthorizedException
from app.core.security import decode_access_token
from app.modules.auth.models import Utilisateur
from app.modules.auth.repository import AuthRepository

bearer_scheme = HTTPBearer(auto_error=False)
_auth_repository = AuthRepository()


def get_db() -> Generator[Session, None, None]:
    """Provide a transactional database session per request."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> Utilisateur:
    """Resolve and validate the authenticated user from the Bearer JWT token."""
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise UnauthorizedException("Authentication required")

    payload = decode_access_token(credentials.credentials)
    raw_user_id = payload.get("sub")
    if not isinstance(raw_user_id, str) or not raw_user_id.isdigit():
        raise UnauthorizedException("Invalid token subject")

    user = _auth_repository.get_by_id(db, int(raw_user_id))
    if not user or not user.actif:
        raise UnauthorizedException("User not found or inactive")

    return user


def require_roles(*allowed_roles: str) -> Callable[..., Utilisateur]:
    """Dependency factory enforcing that the current user has one of allowed_roles."""

    def _role_checker(
        current_user: Utilisateur = Depends(get_current_user),
    ) -> Utilisateur:
        if current_user.role not in allowed_roles:
            raise ForbiddenException("Insufficient permissions for this action")
        return current_user

    return _role_checker
