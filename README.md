# SmartLogi — Smart Delivery Management System (SDMS)

## 1. Project Description

SmartLogi SDMS is a centralized REST API backend built with **FastAPI**, **SQLAlchemy 2**, and **PostgreSQL** to manage parcel deliveries, clients, recipients, drivers, delivery zones, chronological delivery history, JWT authentication with role-based access control (RBAC), public parcel tracking, and customer support via an external LLM chatbot API.

## 2. Business Context

SmartLogi is a Moroccan parcel delivery company replacing manual Excel spreadsheets and paper registers with a reliable, traceable backend platform. It enforces strict parcel lifecycle rules (`créé → collecté → en stock → en transit → livré`), driver-zone consistency, mandatory proof of delivery, secure role-based access, and real-time tracking.

## 3. Features

- **JWT Authentication & RBAC** (`GESTIONNAIRE`, `LIVREUR`, `CLIENT_EXPEDITEUR`) with `bcrypt` password hashing and ownership isolation
- Full CRUD management for **Sender Clients**, **Recipients**, **Drivers**, **Delivery Zones**, and **Parcels**
- Safe deletion checks preventing removal of referenced entities
- Strict parcel lifecycle transitions with atomic **Delivery History** recording
- Mandatory delivery proof (`preuve_livraison`) before marking a parcel as `livré`
- Driver assignment with **zone consistency validation**
- Public parcel status endpoint (`GET /public/colis/{id}/statut`) requiring no authentication
- Authenticated parcel tracking by unique `tracking_number` (`GET /parcels/track/{tracking_number}`)
- Parcel **filtering** (`statut`, `zone_id`, `ville_destination`, `priorite`), **search** (tracking number, description, sender/recipient info), **sorting** (`date_creation`, `priorite`, `statut`), and **pagination**
- Isolated **Chatbot** module integrating with an OpenAI-compatible or custom LLM REST API via **HTTPX** (including local vLLM `customer-support`)
- Global exception handling, structured logging, and OpenAPI/Swagger documentation

## 4. Technologies

| Purpose | Technology |
|---|---|
| Backend API | FastAPI |
| Validation | Pydantic 2 |
| ORM | SQLAlchemy 2 |
| Database | PostgreSQL |
| Migrations | Alembic |
| Authentication | PyJWT & bcrypt |
| Configuration | pydantic-settings |
| Dependency Injection | FastAPI `Depends()` |
| HTTP Client for LLM | HTTPX |
| API Documentation | Swagger / OpenAPI |
| Testing & Coverage | Pytest & pytest-cov |
| Containerization | Docker & Docker Compose |
| Version Control | Git & GitHub |
| UML | PlantUML |

## 5. Architecture

**Modular Monolith — Feature-Based Architecture — Light Clean Architecture**

Each business module follows:
`Router → Service → Repository → Database`

- `router.py`: HTTP endpoints, role checks (`require_roles`), and Pydantic validation
- `service.py`: Business rules, lifecycle transitions, ownership checks, zone validation, transactions
- `repository.py`: SQLAlchemy database queries
- `models.py`: SQLAlchemy 2 ORM models
- `schemas.py`: Pydantic 2 request/response schemas
- `mapper.py`: Explicit ORM-to-schema mapping functions

## 6. Project Structure

```text
smartlogi-delivery-management-system/
├── alembic/
│   ├── versions/
│   │   ├── 0001_initial_schema.py
│   │   └── 0002_add_utilisateurs_table.py
│   ├── env.py
│   └── script.py.mako
├── app/
│   ├── api/router.py
│   ├── core/
│   │   ├── config.py
│   │   ├── database.py
│   │   ├── dependencies.py
│   │   ├── exceptions.py
│   │   ├── logging.py
│   │   └── security.py
│   ├── modules/
│   │   ├── auth/
│   │   ├── chatbot/
│   │   ├── clients/
│   │   ├── delivery_history/
│   │   ├── drivers/
│   │   ├── parcels/
│   │   ├── recipients/
│   │   └── zones/
│   └── main.py
├── docs/
│   ├── postman/SmartLogi_SDMS.postman_collection.json
│   └── uml/*.puml
├── tests/
│   ├── conftest.py
│   ├── unit/
│   │   ├── test_auth_security.py
│   │   ├── test_models.py
│   │   └── test_parcel_service.py
│   └── integration/
│       ├── test_auth.py
│       ├── test_chatbot.py
│       ├── test_crud_entities.py
│       ├── test_parcels.py
│       └── test_rbac.py
├── .env.example
├── alembic.ini
├── Dockerfile
├── docker-compose.yml
└── requirements.txt
```

## 7. Database Model

Seven PostgreSQL tables managed via Alembic:

- `clients_expediteurs` (`ClientExpediteur`)
- `destinataires` (`Destinataire`)
- `zones` (`Zone`)
- `livreurs` (`Livreur`, FK → `zones.id`)
- `colis` (`Colis`, FKs → `clients_expediteurs.id`, `destinataires.id`, `zones.id`, nullable `livreurs.id`)
- `historique_livraisons` (`HistoriqueLivraison`, FK → `colis.id`)
- `utilisateurs` (`Utilisateur`, nullable unique FKs → `clients_expediteurs.id`, `livreurs.id`)

PlantUML diagrams (including `Utilisateur`) are available in `docs/uml/`.

## 8. Installation

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## 9. Environment Configuration

Copy `.env.example` to `.env` and fill in your values:

```env
APP_NAME=SmartLogi API
DEBUG=True
DATABASE_URL=postgresql+psycopg://user:password@localhost:5432/smartlogi
JWT_SECRET_KEY=replace-with-a-long-random-secret
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
CHATBOT_API_URL=http://localhost:8001/v1/chat/completions
CHATBOT_API_KEY=
CHATBOT_MODEL=customer-support
CHATBOT_TIMEOUT=15.0
```

> When running SmartLogi inside Docker and calling a vLLM server on the host machine, use `http://host.docker.internal:8001/v1/chat/completions`.

## 10. PostgreSQL Setup

Create a PostgreSQL database (for example `smartlogi`) and ensure `DATABASE_URL` in `.env` points to it.

## 11. Alembic Migrations

```powershell
alembic upgrade head
```

To generate a new migration after model changes:

```powershell
alembic revision --autogenerate -m "describe change"
```

## 12. Running Locally

```powershell
uvicorn app.main:app --reload
```

## 13. Running with Docker

Start PostgreSQL, pgAdmin, and the FastAPI backend:

```bash
docker compose up -d --build
```

Run Alembic migrations inside the running API container:

```bash
docker compose exec api alembic upgrade head
```

## 14. Swagger Documentation

Once running, open:

- Swagger UI: `http://localhost:8000/docs`
- OpenAPI JSON: `http://localhost:8000/openapi.json`

Use the **Authorize** button in Swagger UI and paste your JWT token (`access_token` from `POST /auth/login`) to test protected endpoints.

## 15. API Endpoints

### Public (no authentication required)
- `GET /` — Welcome message
- `GET /health` — Health check
- `POST /auth/register` — Register a sender client account (`CLIENT_EXPEDITEUR`)
- `POST /auth/login` — Authenticate and receive a JWT access token
- `GET /public/colis/{id}/statut` — Returns only `statut`, `derniere_mise_a_jour`, and `ville_destination`
- `POST /chatbot/ask` — Customer support chatbot (optional `tracking_number` adds live tracking context)

### Protected (Bearer JWT required)
- `GET /auth/me` — Current authenticated user profile
- `/clients/*`, `/recipients/*`, `/zones/*`, `/drivers/*` — Full CRUD (`GESTIONNAIRE`)
- `GET /delivery-history/` — List all history records (`GESTIONNAIRE`)
- `GET /delivery-history/parcel/{parcel_id}` — Parcel history (`GESTIONNAIRE`, owner `CLIENT_EXPEDITEUR`, assigned `LIVREUR`)
- `POST /parcels/` — Create parcel with initial `créé` history (`GESTIONNAIRE`, `CLIENT_EXPEDITEUR` for own account)
- `GET /parcels/` — Filter, search, sort, paginate (`GESTIONNAIRE`)
- `GET /parcels/{parcel_id}` — Get parcel (`GESTIONNAIRE`, owner `CLIENT_EXPEDITEUR`, assigned `LIVREUR`)
- `GET /parcels/track/{tracking_number}` — Track parcel (`GESTIONNAIRE`, owner `CLIENT_EXPEDITEUR`, assigned `LIVREUR`)
- `GET /parcels/sender/{client_id}` — Sender's parcels (`GESTIONNAIRE`, matching `CLIENT_EXPEDITEUR`)
- `GET /parcels/driver/{driver_id}` — Driver's parcels (`GESTIONNAIRE`, matching `LIVREUR`)
- `PUT /parcels/{parcel_id}`, `DELETE /parcels/{parcel_id}` — Update / delete (`GESTIONNAIRE`)
- `PATCH /parcels/{parcel_id}/assign-driver` — Assign driver with zone check (`GESTIONNAIRE`)
- `PATCH /parcels/{parcel_id}/status`, `/collect`, `/in-stock`, `/in-transit`, `/deliver` — Lifecycle transitions (`GESTIONNAIRE`, assigned `LIVREUR`; `deliver` requires `preuve_livraison`)

## 16. Authentication & RBAC

JWT authentication (`PyJWT` + `bcrypt`) is configured via `.env`:

- `JWT_SECRET_KEY`: Random secret key used to sign tokens
- `JWT_ALGORITHM`: Signing algorithm (default `HS256`)
- `ACCESS_TOKEN_EXPIRE_MINUTES`: Token lifetime in minutes (default `30`)

Access tokens include `sub`, `role`, and `exp`. Invalid, expired, or missing tokens return `401 Unauthorized`; insufficient role or cross-user access returns `403 Forbidden`.

## 17. Testing & Coverage

Run the Pytest suite with terminal and HTML coverage reports:

```powershell
.\.venv\Scripts\python.exe -m pytest -v --cov=app/modules --cov-report=term-missing --cov-report=html
```

Current results: **35/35 tests passing**, **93% total coverage** across `app/modules`, and **≥ 80% on every service**:

| Service | Coverage |
|---|---|
| `chatbot/service.py` | 97% |
| `auth/service.py` | 92% |
| `clients/service.py` | 90% |
| `parcels/service.py` | 84% |
| `delivery_history/service.py` | 83% |
| `drivers/service.py` | 83% |
| `zones/service.py` | 82% |
| `recipients/service.py` | 80% |

HTML coverage report is generated in `htmlcov/index.html`.

## 18. Chatbot Configuration

Configure the external LLM REST endpoint in `.env`:

- `CHATBOT_API_URL`: Full URL of the deployed LLM chat endpoint (supports OpenAI-compatible `/v1/chat/completions` and generic `{message, context}` REST APIs)
- `CHATBOT_MODEL`: Model name for OpenAI-compatible endpoints (default `customer-support`)
- `CHATBOT_API_KEY`: Optional bearer token if required by the endpoint
- `CHATBOT_TIMEOUT`: Request timeout in seconds (default `15.0`)

If `tracking_number` is supplied in `POST /chatbot/ask`, SmartLogi validates and retrieves the parcel's tracking context (returning `404` if not found) before forwarding it to the LLM.

## 19. Screenshots

> Placeholders — add screenshots once captured from your local/Docker environment:
>
> - `[Screenshot: Swagger UI (/docs)]`
> - `[Screenshot: Parcel Tracking Response]`
> - `[Screenshot: Docker Compose Running]`

## 20. Jira Project Link

> `[Insert Jira Project URL here]`
