# Asset Management System

A production-grade Asset Management System built with **FastAPI**, **PostgreSQL** (JSONB), **SQLAlchemy 2.0 (async)**, **Alembic**, **Pydantic v2**, **JWT Authentication**, and **Docker**.

## Architecture & Design Patterns

The application follows the **Clean Architecture / Service Layer** pattern to isolate database schemas, repositories, and business workflows:

```
app/
├── api/             # HTTP controller routes & dependencies
├── core/            # App configuration, security settings & centralized exceptions
├── models/          # SQLAlchemy ORM declarative database models
├── repositories/    # Async database access operations (CRUD, search, graphs)
├── schemas/         # Pydantic validation schemas (data input/output/aliases)
├── services/        # Domain business logic (deduplication, merges, stale lifecycle)
└── main.py          # Application lifespan, CORS, and exception handler bootstrap
```

### Key Technical Implementations
1. **Deduplication Engine**: Sighting entries are identified by type + value. Merges incoming metadata keys recursively (deep dictionary updates), combines tags list, and sets status back to active if the asset was stale.
2. **Asset Relationship Graph**: BFS traversal compiler fetching nodes and edges up to a specified depth limit.
3. **Pydantic Model Aliases**: Resolves naming overlaps on model namespaces (e.g. SQLAlchemy `Base.metadata`) cleanly using Pydantic validation mappers.
4. **JWT Security Guard**: All mutating write operations (POST, PUT, DELETE, bulk import, relationship updates) are protected by Bearer token authorization. Read queries are public.

---

## Getting Started

### 1. Run using Docker Compose (Recommended)
This launches the database container, performs migrations automatically on startup, seeds the default admin credentials, and starts the FastAPI server.

1. Configure environment variables in `.env` (you can copy `.env.example`).
2. Run:
   ```bash
   docker-compose up --build
   ```
3. The API will be available at `http://localhost:8000`.
4. Open your browser and visit `http://localhost:8000/docs` to view the interactive OpenAPI documentation.

### 2. Running Locally (Alternative)

#### Prerequisites
- Python 3.11+
- Virtual Environment tool (`venv`)
- SQLite or PostgreSQL database server running locally.

#### Step-by-Step Setup
1. **Activate virtual environment**:
   ```bash
   # Windows (PowerShell)
   .\venv\Scripts\activate

   # macOS/Linux
   source venv/bin/activate
   ```
2. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```
3. **Configure environment**:
   Copy `.env.example` to `.env` and adjust the variables:
   ```bash
   # Use SQLite (default local development configuration)
   DATABASE_URL=sqlite+aiosqlite:///assets_db.sqlite

   # Or configure PostgreSQL connection
   # DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/assets_db
   ```
4. **Apply database migrations**:
   ```bash
   alembic upgrade head
   ```
5. **Run FastAPI Server**:
   ```bash
   uvicorn app.main:app --reload
   ```

---

## API Usage Guide

### Authentication
Interactive Swagger UI authorize button requires logging in with standard OAuth2 credentials.
- **POST `/api/v1/auth/signup`**: Sign up a new user.
- **POST `/api/v1/auth/login`**: Retrieve a JWT token (returns `access_token` and `token_type`).
  - *Default seeded credentials on startup (change via `.env`):* `admin` / `adminpass`

### Assets
- **POST `/api/v1/assets`**: Create a new asset (requires JWT).
- **GET `/api/v1/assets`**: List assets with pagination, sorting, and filters:
  - `type` (exact enum match: domain, subdomain, ip_address, service, certificate, technology)
  - `status` (exact enum match: active, stale, archived)
  - `tag` (associated tag name)
  - `value_contains` (case-insensitive substring filter)
- **GET `/api/v1/assets/{id}`**: Get single asset details.
- **PUT `/api/v1/assets/{id}`**: Update an asset (merges metadata, overwrites tags, requires JWT).
- **DELETE `/api/v1/assets/{id}`**: Delete an asset (requires JWT).
- **POST `/api/v1/assets/{id}/stale`**: Explicitly mark an asset as stale (requires JWT).
- **POST `/api/v1/assets/bulk`**: Ingest multiple assets in batch, performing deduplication and lifecycle transitions (requires JWT).
- **GET `/api/v1/assets/search`**: General text search across values, sources, and tag names.

### Relationships
- **POST `/api/v1/relationships`**: Create a relationship (requires JWT).
- **GET `/api/v1/relationships`**: List all relationships.
- **GET `/api/v1/relationships/graph/{asset_id}`**: Fetch the connection graph starting at a root asset, up to a parameterized depth (`depth` query param: 1 to 3 hops).

---

## Running the Tests

The test suite runs against a fast in-memory SQLite backend using async transactions:

```bash
python -m pytest -v
```
To run tests with code coverage output:
```bash
pytest --cov=app tests/
```
