from datetime import datetime, timedelta, timezone

import pytest

from app.core.exceptions import UnauthorizedException
from app.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)
from app.modules.auth.mapper import to_user_response
from app.modules.auth.models import Utilisateur


def test_password_hashing_and_verification() -> None:
    hashed = hash_password("StrongPass123!")
    assert hashed != "StrongPass123!"
    assert verify_password("StrongPass123!", hashed) is True
    assert verify_password("WrongPassword", hashed) is False


def test_create_and_decode_valid_jwt() -> None:
    token = create_access_token(subject="42", role="CLIENT_EXPEDITEUR")
    payload = decode_access_token(token)
    assert payload["sub"] == "42"
    assert payload["role"] == "CLIENT_EXPEDITEUR"
    assert "exp" in payload


def test_expired_jwt_raises_unauthorized() -> None:
    token = create_access_token(
        subject="42",
        role="CLIENT_EXPEDITEUR",
        expires_delta=timedelta(seconds=-5),
    )
    with pytest.raises(UnauthorizedException, match="expired"):
        decode_access_token(token)


def test_tampered_jwt_raises_unauthorized() -> None:
    token = create_access_token(subject="42", role="CLIENT_EXPEDITEUR")
    tampered = token[:-4] + "XXXX"
    with pytest.raises(UnauthorizedException, match="Invalid"):
        decode_access_token(tampered)


def test_user_mapper_excludes_password_hash() -> None:
    now = datetime.now(timezone.utc)
    user = Utilisateur(
        id=7,
        email="user@example.com",
        mot_de_passe_hash="secret-hash",
        role="CLIENT_EXPEDITEUR",
        actif=True,
        date_creation=now,
        id_client_expediteur=10,
        id_livreur=None,
    )
    dto = to_user_response(user)
    assert dto.id == 7
    assert dto.email == "user@example.com"
    assert dto.role == "CLIENT_EXPEDITEUR"
    assert dto.id_client_expediteur == 10
    assert not hasattr(dto, "mot_de_passe_hash")
