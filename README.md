# FastAPI Template

Template dự án FastAPI production-ready với kiến trúc Layered, JWT auth, phân quyền theo role, và Alembic migrations.

> Xem chi tiết thiết kế từng thành phần tại [ARCHITECTURE.md](ARCHITECTURE.md).

---

## Tech stack

| Thành phần | Công nghệ |
|---|---|
| Framework | FastAPI 0.115+ |
| Database | PostgreSQL (asyncpg driver) |
| ORM | SQLAlchemy 2.0 async |
| Migration | Alembic |
| Auth | JWT (python-jose) + Argon2 (passlib) |
| Config | pydantic-settings |
| Logging | structlog |
| Package manager | uv |
| Linting | Ruff |
| Testing | pytest + pytest-asyncio |

---

## Cấu trúc thư mục

```
fastapi-template/
├── app/
│   ├── api/v1/endpoints/    # Auth, Users, Health endpoints
│   ├── core/                # Config, Security, Database, Dependencies
│   ├── models/              # SQLAlchemy ORM models
│   ├── repositories/        # Data Access Layer
│   ├── schemas/             # Pydantic request/response schemas
│   ├── services/            # Business logic
│   ├── exceptions/          # Custom exception hierarchy
│   ├── middleware/          # Request logging middleware
│   └── main.py              # FastAPI app entry point
├── migrations/              # Alembic migration files
├── scripts/
│   └── seed.py              # Seed dữ liệu mặc định
├── tests/
│   ├── unit/
│   └── integration/
├── .env.example
├── pyproject.toml
├── Dockerfile
└── docker-compose.yml
```

---

## Cài đặt và chạy lần đầu

### Yêu cầu
- Python 3.11+
- PostgreSQL đang chạy
- [uv](https://docs.astral.sh/uv/) (hoặc pip)

### Các bước

**1. Clone và tạo môi trường**

```bash
git clone <repo-url>
cd fastapi-template

# Dùng uv (khuyến nghị)
uv sync --extra dev

# Hoặc dùng pip
python -m venv .venv
.venv\Scripts\activate        # Windows
source .venv/bin/activate     # Linux/macOS
pip install -e ".[dev]"
```

**2. Tạo file cấu hình**

```bash
cp .env.example .env
```

Mở `.env` và chỉnh các giá trị:

```env
DATABASE_URL="postgresql+asyncpg://postgres:postgres@localhost:5432/fastapi_template"
SECRET_KEY="your-secret-key"   # openssl rand -hex 32
ADMIN_EMAIL="admin@example.com"
ADMIN_PASSWORD="Admin@123456"
```

**3. Tạo database PostgreSQL**

```bash
# Dùng psql
psql -U postgres -c "CREATE DATABASE fastapi_template;"
```

**4. Chạy migrations**

```bash
alembic upgrade head
```

**5. Seed dữ liệu mặc định** (roles + tài khoản admin)

```bash
python scripts/seed.py
```

**6. Khởi động server**

```bash
fastapi dev app/main.py
```

Mở trình duyệt: http://localhost:8000/docs

---

## Workflow hàng ngày

### Chạy server

```bash
fastapi dev app/main.py          # Dev mode (auto-reload)
fastapi run app/main.py          # Production mode
uvicorn app.main:app --reload    # Dùng uvicorn trực tiếp
```

### Chạy tests

```bash
pytest                           # Chạy toàn bộ
pytest tests/unit/               # Chỉ unit tests
pytest tests/integration/        # Chỉ integration tests
pytest --cov=app tests/          # Kèm coverage report
```

### Kiểm tra code quality

```bash
ruff check app/                  # Lint
ruff check app/ --fix            # Tự sửa lỗi đơn giản
ruff format app/                 # Format code
```

---

## Quản lý database với Alembic

### Tạo migration mới (sau khi thay đổi model)

```bash
alembic revision --autogenerate -m "ten_migration"
```

Alembic sẽ tự so sánh model hiện tại với schema DB và sinh file migration. **Luôn kiểm tra file sinh ra** trước khi chạy — autogenerate không handle 100% mọi trường hợp (rename column, data migration, v.v.).

### Áp dụng migration

```bash
alembic upgrade head             # Lên phiên bản mới nhất
alembic upgrade +1               # Lên 1 bước
```

### Rollback migration

```bash
alembic downgrade -1             # Lùi 1 bước
alembic downgrade base           # Về trạng thái ban đầu (xoá hết tables)
```

### Xem trạng thái migration

```bash
alembic current                  # Revision hiện tại của DB
alembic history                  # Danh sách tất cả migration
alembic heads                    # Revision mới nhất
```

### Khi clear database (xoá data nhưng giữ schema)

```bash
# 1. Stamp lại revision để Alembic biết DB đang ở đâu
alembic stamp head

# 2. Seed lại dữ liệu mặc định
python scripts/seed.py
```

### Khi drop toàn bộ database và làm lại từ đầu

```bash
# 1. Tạo lại database
psql -U postgres -c "DROP DATABASE fastapi_template;"
psql -U postgres -c "CREATE DATABASE fastapi_template;"

# 2. Chạy toàn bộ migrations
alembic upgrade head

# 3. Seed
python scripts/seed.py
```

---

## API Endpoints

Base URL: `http://localhost:8000/api/v1`

### Auth

| Method | Endpoint | Mô tả | Auth |
|--------|----------|--------|------|
| POST | `/auth/register` | Đăng ký tài khoản mới | — |
| POST | `/auth/login` | Đăng nhập, nhận access + refresh token | — |
| POST | `/auth/refresh` | Làm mới access token | — |
| POST | `/auth/logout` | Đăng xuất (revoke refresh token) | Bearer |
| POST | `/auth/change-password` | Đổi mật khẩu | Bearer |

### Users

| Method | Endpoint | Mô tả | Auth |
|--------|----------|--------|------|
| GET | `/users/me` | Xem profile của mình | Bearer |
| PATCH | `/users/me` | Cập nhật profile | Bearer |
| GET | `/users/` | Danh sách users (có phân trang) | Admin |
| GET | `/users/{id}` | Xem user theo ID | Admin |
| PATCH | `/users/{id}` | Cập nhật user (role, is_active) | Admin |
| DELETE | `/users/{id}` | Xoá user | Admin |

### Health

| Method | Endpoint | Mô tả |
|--------|----------|--------|
| GET | `/health` | Kiểm tra trạng thái server + DB |

**Swagger UI**: http://localhost:8000/docs — Dùng nút **Authorize** để đăng nhập và test trực tiếp.

---

## Phân quyền

Hệ thống dùng bảng `roles` với 2 role mặc định:

| key | Tên | Mô tả |
|-----|-----|-------|
| `admin` | Administrator | Toàn quyền hệ thống |
| `member` | Member | Thành viên thường |

- Đăng ký mới → tự động gán role `member`
- Admin nâng cấp role: `PATCH /users/{id}` với body `{"role_key": "admin"}`
- Permission check thực hiện ở tầng API (dependency injection), không chỉ ở frontend

---

## Docker

### Chạy toàn bộ stack (app + PostgreSQL)

```bash
docker-compose up --build
```

### Chỉ chạy PostgreSQL (dev local)

```bash
docker-compose up -d db
```

### Biến môi trường khi dùng Docker

Tạo file `.env` từ `.env.example` — Docker Compose sẽ tự đọc.

---

## Tài khoản admin mặc định

Sau khi chạy `python scripts/seed.py`:

| Field | Giá trị mặc định |
|-------|-----------------|
| Email | Theo `ADMIN_EMAIL` trong `.env` |
| Password | Theo `ADMIN_PASSWORD` trong `.env` |

Nhớ thay đổi giá trị trong `.env` trước khi deploy production.
