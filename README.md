# SmartLogi — Smart Delivery Management System (SDMS)

## 1. Project Description

SmartLogi SDMS is a centralized REST API backend built with **FastAPI**, **SQLAlchemy 2**, and **PostgreSQL** to manage parcel deliveries, clients, recipients, drivers, delivery zones, chronological delivery history, public parcel tracking, and customer support via an external LLM chatbot API.

## 2. Business Context

SmartLogi is a Moroccan parcel delivery company replacing manual Excel spreadsheets and paper registers with a reliable, traceable backend platform. It enforces strict parcel lifecycle rules (`créé → collecté → en stock → en transit → livré`), driver-zone consistency, mandatory proof of delivery, and real-time tracking.

## 3. Features

- Full CRUD management for **Sender Clients**, **Recipients**, **Drivers**, **Delivery Zones**, and **Parcels**
- Safe deletion checks preventing removal of referenced entities
- Strict parcel lifecycle transitions with atomic **Delivery History** recording
- Mandatory delivery proof (`preuve_livraison`) before marking a parcel as `livré`
- Driver assignment with **zone consistency validation**
- Public parcel tracking by unique `tracking_number`
- Parcel **filtering** (`statut`, `zone_id`, `ville_destination`, `priorite`), **search** (tracking number, description, sender/recipient info), **sorting** (`date_creation`, `priorite`, `statut`), and **pagination**
- Isolated **Chatbot** module integrating with an external LLM REST API via **HTTPX**
- Global exception handling, structured logging, and OpenAPI/Swagger documentation

## 4. Technologies

| Purpose | Technology |
|---|---|
| Backend API | FastAPI |
| Validation | Pydantic 2 |
| ORM | SQLAlchemy 2 |
| Database | PostgreSQL |
| Migrations | Alembic |
| Configuration | pydantic-settings |
| Dependency Injection | FastAPI `Depends()` |
| HTTP Client for LLM | HTTPX |
| API Documentation | Swagger / OpenAPI |
| Testing | Pytest |
| Containerization | Docker & Docker Compose |
| Version Control | Git & GitHub |
| UML | PlantUML |

## 5. Architecture

**Modular Monolith — Feature-Based Architecture — Light Clean Architecture**

Each business module follows:
`Router → Service → Repository → Database`

- `router.py`: HTTP endpoints and Pydantic validation
- `service.py`: Business rules, lifecycle transitions, zone validation, transactions
- `repository.py`: SQLAlchemy database queries
- `models.py`: SQLAlchemy 2 ORM models
- `schemas.py`: Pydantic 2 request/response schemas
- `mapper.py`: Explicit ORM-to-schema mapping functions

## 6. Project Structure

```text
smartlogi-delivery-management-system/
├── alembic/
│   ├── versions/0001_initial_schema.py
│   ├── env.py
│   └── script.py.mako
├── app/
│   ├── api/router.py
│   ├── core/
│   │   ├── config.py
│   │   ├── database.py
│   │   ├── dependencies.py
│   │   ├── exceptions.py
│   │   └── logging.py
│   ├── modules/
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
│   └── integration/
├── .env.example
├── alembic.ini
├── Dockerfile
├── docker-compose.yml
└── requirements.txt
```

## 7. Database Model

Six core PostgreSQL tables managed via Alembic:

- `clients_expediteurs` (`ClientExpediteur`)
- `destinataires` (`Destinataire`)
- `zones` (`Zone`)
- `livreurs` (`Livreur`, FK → `zones.id`)
- `colis` (`Colis`, FKs → `clients_expediteurs.id`, `destinataires.id`, `zones.id`, nullable `livreurs.id`)
- `historique_livraisons` (`HistoriqueLivraison`, FK → `colis.id`)

PlantUML diagrams are available in `docs/uml/`.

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
CHATBOT_API_URL=
CHATBOT_API_KEY=
CHATBOT_TIMEOUT=15.0
```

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

Start PostgreSQL and the FastAPI backend:

```bash
docker compose up --build
```

Run Alembic migrations inside the running API container:

```bash
docker compose exec api alembic upgrade head
```

## 14. Swagger Documentation

Once running, open:

- Swagger UI: `http://localhost:8000/docs`
- OpenAPI JSON: `http://localhost:8000/openapi.json`

## 15. API Endpoint Examples

- `POST /clients/` — Create a sender client
- `POST /recipients/` — Create a recipient
- `POST /zones/` — Create a delivery zone
- `POST /drivers/` — Create a driver
- `POST /parcels/` — Create a parcel (auto-generates `tracking_number` and initial `créé` history)
- `PATCH /parcels/{parcel_id}/assign-driver` — Assign driver (validates matching zone)
- `PATCH /parcels/{parcel_id}/collect` — Transition to `collecté`
- `PATCH /parcels/{parcel_id}/in-stock` — Transition to `en stock`
- `PATCH /parcels/{parcel_id}/in-transit` — Transition to `en transit`
- `PATCH /parcels/{parcel_id}/deliver` — Transition to `livré` (requires `preuve_livraison`)
- `GET /parcels/?statut=en%20transit&page=1&page_size=20&sort_by=date_creation` — Filter, search, sort, paginate
- `GET /parcels/track/{tracking_number}` — Authenticated parcel tracking (with ownership checks)
- `GET /public/colis/{id}/statut` — Public parcel status (no auth required: returns `statut`, `derniere_mise_a_jour`, `ville_destination`)
- `POST /auth/register` — Register a sender client account (`CLIENT_EXPEDITEUR`)
- `POST /auth/login` — Authenticate and receive a JWT access token
- `GET /auth/me` — Get current authenticated user info
- `POST /chatbot/ask` — Public customer support chatbot

## 16. Authentication & RBAC

JWT authentication (`PyJWT` + `bcrypt`) is configured via `.env`:

- `JWT_SECRET_KEY`: Random secret key used to sign tokens
- `JWT_ALGORITHM`: Signing algorithm (default `HS256`)
- `ACCESS_TOKEN_EXPIRE_MINUTES`: Token lifetime in minutes (default `30`)

Roles enforced via `get_current_user` and `require_roles(...)`:

- `GESTIONNAIRE`: Full access to all resources
- `LIVREUR`: Access to assigned parcels and status updates
- `CLIENT_EXPEDITEUR`: Create and view their own parcels
- Public (no token): `POST /auth/register`, `POST /auth/login`, `GET /public/colis/{id}/statut`, `POST /chatbot/ask`, `/health`

## 17. Testing & Coverage

Run the Pytest suite with terminal and HTML coverage reports:

```powershell
.\.venv\Scripts\python.exe -m pytest -v --cov=app/modules --cov=app/core/security --cov-report=term-missing --cov-report=html
```

## 18. Chatbot Configuration

Configure the external LLM REST endpoint in `.env`:

- `CHATBOT_API_URL`: Full URL of the deployed LLM chat endpoint (e.g. `http://localhost:8001/v1/chat/completions`)
- `CHATBOT_MODEL`: Model name for OpenAI-compatible endpoints (e.g. `customer-support`)
- `CHATBOT_API_KEY`: Optional bearer token if required by the endpoint
- `CHATBOT_TIMEOUT`: Request timeout in seconds (default `15.0`)

If `tracking_number` is supplied in `POST /chatbot/ask`, SmartLogi retrieves the parcel's tracking context via `ParcelService.track_parcel()` and forwards it with the user's question.

## 18. Screenshots

> Placeholders — add screenshots once captured from your local/Docker environment:
>
> - `[Screenshot: Swagger UI (/docs)]`
> - `[Screenshot: Parcel Tracking Response]`
> - `[Screenshot: Docker Compose Running]`

## 19. Jira Project Link

> `[Insert Jira Project URL here]`
