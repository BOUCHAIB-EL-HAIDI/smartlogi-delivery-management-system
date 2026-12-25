from datetime import timedelta

from fastapi.testclient import TestClient

from app.core.dependencies import require_roles
from app.core.security import create_access_token, hash_password
from app.modules.auth.models import Utilisateur


def _register_payload(email: str = "sara@smartlogi.ma") -> dict:
    return {
        "nom": "Alami",
        "prenom": "Sara",
        "email": email,
        "password": "StrongPassword123!",
        "telephone": "0612345678",
        "adresse": "12 Rue Mohammed V, Casablanca",
    }


def test_register_login_and_me_flow(client: TestClient) -> None:
    reg = client.post("/auth/register", json=_register_payload())
    assert reg.status_code == 201
    user = reg.json()
    assert user["email"] == "sara@smartlogi.ma"
    assert user["role"] == "CLIENT_EXPEDITEUR"
    assert user["id_client_expediteur"] is not None
    assert "mot_de_passe_hash" not in user

    login = client.post(
        "/auth/login",
        json={"email": "sara@smartlogi.ma", "password": "StrongPassword123!"},
    )
    assert login.status_code == 200
    token_data = login.json()
    assert token_data["token_type"] == "bearer"
    token = token_data["access_token"]

    me = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["id"] == user["id"]


def test_register_duplicate_email_returns_409(client: TestClient) -> None:
    first = client.post("/auth/register", json=_register_payload())
    assert first.status_code == 201
    second = client.post("/auth/register", json=_register_payload())
    assert second.status_code == 409


def test_login_invalid_credentials_returns_401(client: TestClient) -> None:
    client.post("/auth/register", json=_register_payload())
    res = client.post(
        "/auth/login",
        json={"email": "sara@smartlogi.ma", "password": "wrong"},
    )
    assert res.status_code == 401


def test_me_unauthorized_cases(anon_client: TestClient) -> None:
    reg = anon_client.post("/auth/register", json=_register_payload()).json()

    no_header = anon_client.get("/auth/me")
    assert no_header.status_code == 401
    assert no_header.headers.get("www-authenticate") == "Bearer"

    expired = create_access_token(
        subject=str(reg["id"]),
        role="CLIENT_EXPEDITEUR",
        expires_delta=timedelta(seconds=-10),
    )
    res_expired = anon_client.get(
        "/auth/me", headers={"Authorization": f"Bearer {expired}"}
    )
    assert res_expired.status_code == 401

    res_bad = anon_client.get("/auth/me", headers={"Authorization": "Bearer not.a.jwt"})
    assert res_bad.status_code == 401


def test_inactive_user_cannot_login(client: TestClient, db_session) -> None:
    inactive = Utilisateur(
        email="inactive@smartlogi.ma",
        mot_de_passe_hash=hash_password("Secret123!"),
        role="CLIENT_EXPEDITEUR",
        actif=False,
    )
    db_session.add(inactive)
    db_session.commit()

    res = client.post(
        "/auth/login",
        json={"email": "inactive@smartlogi.ma", "password": "Secret123!"},
    )
    assert res.status_code == 401


def test_require_roles_returns_403_for_wrong_role() -> None:
    from app.core.exceptions import ForbiddenException

    checker = require_roles("GESTIONNAIRE")
    client_user = Utilisateur(
        id=1,
        email="c@smartlogi.ma",
        mot_de_passe_hash="x",
        role="CLIENT_EXPEDITEUR",
        actif=True,
    )
    manager_user = Utilisateur(
        id=2,
        email="m@smartlogi.ma",
        mot_de_passe_hash="x",
        role="GESTIONNAIRE",
        actif=True,
    )

    assert checker(current_user=manager_user) is manager_user
    try:
        checker(current_user=client_user)
        assert False, "Expected ForbiddenException"
    except ForbiddenException as exc:
        assert exc.status_code == 403
