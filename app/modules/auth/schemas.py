from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

UserRole = Literal["GESTIONNAIRE", "LIVREUR", "CLIENT_EXPEDITEUR"]


class RegisterRequest(BaseModel):
    """Payload to register a new sender client account."""

    nom: str = Field(..., min_length=1, max_length=100)
    prenom: str = Field(..., min_length=1, max_length=100)
    email: str = Field(..., min_length=5, max_length=255)
    password: str = Field(..., min_length=8, max_length=128)
    telephone: str = Field(..., min_length=6, max_length=30)
    adresse: str = Field(..., min_length=1, max_length=255)


class LoginRequest(BaseModel):
    """Payload to authenticate with email and password."""

    email: str = Field(..., min_length=5, max_length=255)
    password: str = Field(..., min_length=1, max_length=128)


class UserResponse(BaseModel):
    """Public representation of an authenticated user (never includes password hash)."""

    id: int
    email: str
    role: UserRole
    actif: bool
    date_creation: datetime
    id_client_expediteur: int | None = None
    id_livreur: int | None = None

    model_config = ConfigDict(from_attributes=True)


class TokenResponse(BaseModel):
    """JWT access token response."""

    access_token: str
    token_type: str = "bearer"
