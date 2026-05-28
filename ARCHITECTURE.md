# Kiến trúc dự án FastAPI Template

## Tổng quan

Template này áp dụng **Layered Architecture** (kiến trúc phân tầng) — mỗi tầng có trách nhiệm riêng biệt, không tầng nào "nhảy cóc" qua tầng khác.

```
Request → API Layer → Service Layer → Repository Layer → Database
```

---

## Sơ đồ thư mục

```
app/
├── main.py          # Entry point
├── core/            # Cấu hình và tiện ích cốt lõi
├── api/v1/          # HTTP layer: nhận request, trả response
├── services/        # Business logic
├── repositories/    # Data access
├── models/          # Database schema (SQLAlchemy ORM)
├── schemas/         # Request/Response DTOs (Pydantic)
├── exceptions/      # Custom exceptions và handlers
└── middleware/      # Cross-cutting concerns (logging, v.v.)
```

---

## Chi tiết từng tầng

### 1. `core/` — Cấu hình cốt lõi

| File | Nhiệm vụ |
|------|----------|
| `config.py` | Đọc biến môi trường từ `.env` qua `pydantic-settings`. Singleton qua `@lru_cache`. |
| `security.py` | Hash password (Argon2), tạo/decode JWT access token, tạo/hash refresh token. |
| `database.py` | Khởi tạo SQLAlchemy async engine và `get_db()` dependency. |
| `dependencies.py` | FastAPI dependencies tái sử dụng: `get_current_user`, `require_admin`. |
| `logging.py` | Cấu hình `structlog` — JSON output (production) hoặc colored console (dev). |

### 2. `api/v1/` — HTTP Layer

Chỉ làm 3 việc: nhận request, gọi service, trả response. **Không** chứa business logic hay SQL.

```
api/v1/
├── router.py              # Gom tất cả sub-router
└── endpoints/
    ├── health.py          # GET /health
    ├── auth.py            # register, login, refresh, logout, change-password
    └── users.py           # CRUD users + /me endpoints
```

**Prefix:** tất cả routes đều có prefix `/api/v1` — dễ ship version mới mà không breaking.

### 3. `services/` — Business Logic Layer

Nơi đặt **business rules**. Service không biết về HTTP, không biết về SQL — chỉ làm việc với objects.

- `UserService`: tạo user, cập nhật, xóa, đổi password
- `AuthService`: đăng ký, đăng nhập, refresh token, logout

**Dependency injection:** Service nhận `AsyncSession` qua constructor, không import trực tiếp. Điều này cho phép mock dễ dàng trong unit test.

### 4. `repositories/` — Data Access Layer

Tầng duy nhất được phép viết SQL. Tất cả query tập trung ở đây.

- `BaseRepository[T]`: CRUD generic — `get`, `get_by`, `get_multi`, `create`, `update`, `delete`
- `UserRepository`: thêm `get_by_email`, `email_exists`
- `RefreshTokenRepository`: thêm `get_valid_by_hash`, `revoke`, `revoke_all_for_user`

### 5. `models/` — Database Schema

SQLAlchemy 2.0 ORM với typed `Mapped` columns.

**Bảng `users`:**
- `id` (UUID v4) — không dùng int để tránh lộ số lượng record
- `email`, `hashed_password`, `full_name`
- `is_active`, `role` (user/admin) — quản lý quyền
- `last_login_at`, `last_login_ip` — audit trail
- `created_at`, `updated_at` — tự động qua `TimestampMixin`

**Bảng `refresh_tokens`:**
- `token_hash` (SHA-256) — **không** lưu token thô; nếu DB bị breach, attacker không thể dùng hash để xác thực
- `expires_at` — TTL 7 ngày
- `revoked_at` — NULL = còn hiệu lực; NOT NULL = đã logout

### 6. `schemas/` — Pydantic DTOs

Tách biệt hoàn toàn với ORM models:
- `UserCreate` / `UserRead` / `UserUpdate` — không bao giờ expose `hashed_password`
- `LoginRequest` / `TokenResponse` / `RefreshRequest`
- `PaginatedResponse[T]` — generic response cho list endpoints

### 7. `exceptions/` — Error Handling

Custom exception hierarchy kế thừa `HTTPException` của FastAPI:

```
AppException
├── NotFoundError (404)
├── UnauthorizedError (401)
├── ForbiddenError (403)
├── ConflictError (409)
└── BadRequestError (400)
```

Response format nhất quán:
```json
{
  "error_code": "NOT_FOUND",
  "message": "User 123 not found"
}
```

---

## Danh sách API Endpoints

Tất cả endpoints đều có prefix `/api/v1`.

### Auth — `/api/v1/auth`

| Method | Endpoint | Auth? | Mô tả |
|--------|----------|-------|-------|
| POST | `/auth/register` | Không | Đăng ký tài khoản mới |
| POST | `/auth/login` | Không | Đăng nhập, trả về access + refresh token |
| POST | `/auth/refresh` | Không | Đổi refresh token lấy access token mới |
| POST | `/auth/logout` | Không | Thu hồi refresh token (đăng xuất) |
| POST | `/auth/change-password` | Có | Đổi mật khẩu (cần xác thực password cũ) |

### Users — `/api/v1/users`

| Method | Endpoint | Auth? | Quyền | Mô tả |
|--------|----------|-------|-------|-------|
| GET | `/users/me` | Có | User | Xem profile của mình |
| PATCH | `/users/me` | Có | User | Cập nhật profile (full_name) |
| GET | `/users/` | Có | Admin | Danh sách tất cả users (có phân trang) |
| GET | `/users/{id}` | Có | Admin | Xem thông tin một user |
| PATCH | `/users/{id}` | Có | Admin | Cập nhật user (role, is_active, ...) |
| DELETE | `/users/{id}` | Có | Admin | Xoá user vĩnh viễn |

### Health — `/api/v1`

| Method | Endpoint | Auth? | Mô tả |
|--------|----------|-------|-------|
| GET | `/health` | Không | Kiểm tra trạng thái app + database |

> **Swagger UI** tại `http://localhost:8000/docs` cho phép test trực tiếp tất cả endpoints trên trình duyệt. Chỉ bật ở môi trường `development` và `staging`, tắt ở `production`.

---

## Authentication Flow

```
┌─────────┐     POST /auth/login      ┌──────────┐
│  Client │ ─────────────────────────▶│  Server  │
│         │ ◀──── access_token ────── │          │
│         │ ◀──── refresh_token ───── │ (lưu hash│
│         │                           │  vào DB) │
│         │                           └──────────┘
│         │
│         │  GET /users/me (Bearer access_token)
│         │ ────────────────────────────────────▶
│         │ ◀──── user data ─────────────────────
│         │
│         │  POST /auth/refresh (refresh_token)
│         │ ────────────────────────────────────▶
│         │ ◀──── new access_token ──────────────  (token rotation)
│         │ ◀──── new refresh_token ─────────────  (cũ bị revoke)
│         │
│         │  POST /auth/logout (refresh_token)
│         │ ────────────────────────────────────▶
│         │ ◀──── 204 No Content ────────────────  (token revoked)
└─────────┘
```

**Token rotation:** mỗi lần gọi `/refresh`, refresh token cũ bị thu hồi và token mới được cấp. Nếu phát hiện token cũ đang được dùng lại → reject (có thể là replay attack).

---

## Quản lý Database với Alembic

Alembic là công cụ migration chính thức của SQLAlchemy — theo dõi thay đổi schema như `git` theo dõi code.

### Cấu trúc file

```
migrations/
├── env.py              # Cấu hình Alembic: kết nối DB, import models
├── script.py.mako      # Template để tạo file migration mới
└── versions/           # Lịch sử migration (commit vào git)
    ├── 0001_initial.py
    ├── 0002_add_posts.py
    └── ...
alembic.ini             # Config file (script_location, log settings)
```

> **Quan trọng:** Thư mục `migrations/versions/` phải được commit vào git — đây là lịch sử thay đổi schema của dự án.

---

### Lần đầu thiết lập (chạy một lần)

```bash
# Khởi động PostgreSQL trước
docker-compose up -d db

# Tạo migration đầu tiên từ toàn bộ models hiện có
alembic revision --autogenerate -m "initial schema"

# Áp dụng vào database
alembic upgrade head
```

Sau lệnh này, DB sẽ có bảng `users`, `refresh_tokens`, và bảng `alembic_version` (Alembic dùng để track version hiện tại).

---

### Workflow hàng ngày

#### 1. Thêm / sửa model → tạo migration

Sau khi chỉnh sửa file trong `app/models/`, chạy:

```bash
alembic revision --autogenerate -m "mô tả thay đổi"
```

Ví dụ:
```bash
alembic revision --autogenerate -m "add avatar_url to users"
alembic revision --autogenerate -m "add posts table"
alembic revision --autogenerate -m "rename column full_name to display_name"
```

> **Lưu ý:** `--autogenerate` so sánh models Python với schema thực tế trong DB rồi tự sinh code. Luôn **đọc kỹ file migration vừa tạo** trước khi chạy — Alembic không detect được mọi thứ (đổi tên cột, thay đổi constraint phức tạp).

File migration được tạo trong `migrations/versions/`, ví dụ:
```python
# migrations/versions/20250520_123456_add_avatar_url_to_users.py

def upgrade() -> None:
    op.add_column("users", sa.Column("avatar_url", sa.String(500), nullable=True))

def downgrade() -> None:
    op.drop_column("users", "avatar_url")
```

#### 2. Áp dụng migration

```bash
# Áp dụng TẤT CẢ migration chưa chạy (lên đến version mới nhất)
alembic upgrade head

# Áp dụng thêm N bước
alembic upgrade +1
alembic upgrade +2
```

#### 3. Rollback (hoàn tác)

```bash
# Rollback 1 bước
alembic downgrade -1

# Rollback về một version cụ thể (lấy revision ID từ tên file)
alembic downgrade 0001abc

# Rollback về trạng thái ban đầu (xoá tất cả bảng do Alembic quản lý)
alembic downgrade base
```

> **Cảnh báo:** Rollback trên production cần thận trọng — nếu đã có dữ liệu trong cột/bảng mới, `downgrade` sẽ xoá dữ liệu đó.

---

### Xem trạng thái hiện tại

```bash
# Version đang áp dụng trong DB
alembic current

# Lịch sử tất cả migration (có đánh dấu cái đang active)
alembic history

# Lịch sử dạng đầy đủ
alembic history --verbose

# Những migration chưa được áp dụng
alembic history -r current:head
```

Ví dụ output của `alembic history`:
```
ef3c4d12 -> a1b2c3d4 (head), add posts table
0001abcd -> ef3c4d12, add avatar_url to users
<base> -> 0001abcd, initial schema
```

---

### Tạo migration thủ công (khi autogenerate không đủ)

Một số trường hợp cần viết tay:
- Đổi tên bảng hoặc cột (autogenerate sẽ nghĩ là drop + create mới → mất data)
- Thêm data migration (seed dữ liệu, convert giá trị)
- Tạo partial index, custom constraint

```bash
# Tạo file trống, tự viết upgrade/downgrade
alembic revision -m "rename users email to username"
```

Ví dụ migration đổi tên cột an toàn:
```python
def upgrade() -> None:
    op.alter_column("users", "email", new_column_name="username")

def downgrade() -> None:
    op.alter_column("users", "username", new_column_name="email")
```

---

### Thêm model mới — checklist đầy đủ

Ví dụ thêm bảng `posts`:

**Bước 1:** Tạo `app/models/post.py`
```python
from app.models.base import Base, TimestampMixin, UUIDMixin

class Post(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "posts"
    title: Mapped[str] = mapped_column(String(255))
    # ...
```

**Bước 2:** Import model trong `migrations/env.py`
```python
from app.models.post import Post  # noqa: F401  ← PHẢI có dòng này
```
> Nếu không import, Alembic sẽ không biết model tồn tại và không sinh migration.

**Bước 3:** Tạo và áp dụng migration
```bash
alembic revision --autogenerate -m "add posts table"
alembic upgrade head
```

---

### Troubleshooting thường gặp

#### `Target database is not up to date`
```bash
alembic upgrade head   # áp dụng các migration còn thiếu
```

#### `Can't locate revision identified by 'xyz'`
File migration bị xóa khỏi `versions/` nhưng DB vẫn còn record. Fix:
```bash
# Xem version hiện tại trong DB
alembic current

# Xoá thủ công trong DB nếu cần reset
# DELETE FROM alembic_version;
# alembic upgrade head
```

#### Autogenerate không detect thay đổi
Kiểm tra:
1. Model đã được import trong `migrations/env.py` chưa?
2. `target_metadata = Base.metadata` trong `env.py` đúng chưa?
3. Đã kết nối đúng DB chưa (`alembic current` thành công)?

#### Migration chạy thành công nhưng bảng không có trong DB
```bash
# Kiểm tra DB thực sự connect đúng
alembic current --verbose
```

---

### Quy ước đặt tên migration

Dùng mô tả ngắn gọn, rõ ràng bằng tiếng Anh:

```bash
# Tốt
alembic revision --autogenerate -m "add posts table"
alembic revision --autogenerate -m "add index on users email"
alembic revision --autogenerate -m "add avatar_url to users"
alembic revision --autogenerate -m "drop unused sessions table"

# Tránh
alembic revision --autogenerate -m "fix"
alembic revision --autogenerate -m "update"
alembic revision --autogenerate -m "changes"
```

---

## Thêm tính năng mới

### Thêm một resource mới (ví dụ: `Post`)

1. **Model:** tạo `app/models/post.py`, kế thừa `UUIDMixin + TimestampMixin + Base`
2. **Import model** trong `migrations/env.py` để Alembic nhận diện
3. **Repository:** tạo `app/repositories/post.py`, kế thừa `BaseRepository[Post]`
4. **Schemas:** tạo `app/schemas/post.py`
5. **Service:** tạo `app/services/post.py`
6. **Endpoints:** tạo `app/api/v1/endpoints/posts.py`
7. **Router:** include router mới vào `app/api/v1/router.py`
8. **Migration:** chạy `alembic revision --autogenerate -m "add posts table"`

---

## Development workflow

### Yêu cầu
- Python 3.11+
- PostgreSQL đang chạy (local hoặc Docker)

---

### Bước 1 — Clone và cấu hình môi trường

```bash
git clone <repo-url>
cd fastapi-template

# Copy file biến môi trường
cp .env.example .env
# Mở .env, chỉnh DATABASE_URL và SECRET_KEY
```

---

### Bước 2 — Tạo virtualenv và cài packages

```bash
# Tạo virtualenv trong thư mục .venv/
python -m venv .venv

# Kích hoạt (Windows)
.venv\Scripts\activate

# Kích hoạt (macOS/Linux)
source .venv/bin/activate

# Cài tất cả dependencies (production + dev/test)
pip install -r requirements-dev.txt
```

> **Lần sau** khi mở lại terminal, chỉ cần activate lại là dùng được:
> ```bash
> .venv\Scripts\activate      # Windows
> source .venv/bin/activate   # macOS/Linux
> ```

**Hai file requirements:**
| File | Dùng khi nào |
|------|-------------|
| `requirements.txt` | Deploy production — chỉ gồm package chạy app |
| `requirements-dev.txt` | Local development — bao gồm pytest, ruff, aiosqlite |

---

### Bước 3 — Khởi động database và chạy migrations

Đảm bảo PostgreSQL đang chạy và `DATABASE_URL` trong `.env` đúng, sau đó:

```bash
# Tạo migration đầu tiên từ toàn bộ models (chỉ chạy lần đầu)
alembic revision --autogenerate -m "initial schema"

# Áp dụng migration vào database
alembic upgrade head
```

Xem chi tiết tại mục **Quản lý Database với Alembic** bên dưới.

---

### Bước 4 — Chạy server

```bash
# Hot-reload: tự động restart khi thay đổi code
uvicorn app.main:app --reload

# Swagger UI: http://localhost:8000/docs
# ReDoc:      http://localhost:8000/redoc
```

---

### Lệnh hàng ngày

```bash
# Chạy tests + coverage
pytest --cov=app tests/

# Lint (kiểm tra lỗi)
ruff check app/ tests/

# Format code
ruff format app/ tests/

# Tạo migration sau khi sửa model
alembic revision --autogenerate -m "mô tả thay đổi"
alembic upgrade head
```

---

### Thêm package mới

```bash
# Cài package
pip install <tên-package>

# Cập nhật requirements.txt (production)
pip freeze | grep <tên-package> >> requirements.txt

# Hoặc thêm thủ công vào requirements.txt / requirements-dev.txt
# rồi các thành viên khác chạy:
pip install -r requirements-dev.txt
```

---

## Environment variables quan trọng

| Biến | Mô tả | Ví dụ |
|------|-------|-------|
| `DATABASE_URL` | PostgreSQL connection string | `postgresql+asyncpg://user:pass@localhost:5432/db` |
| `SECRET_KEY` | JWT signing key (tạo bằng `openssl rand -hex 32`) | `a1b2c3...` |
| `ENVIRONMENT` | `development` / `staging` / `production` | `production` |
| `DEBUG` | Bật SQL logging, tắt docs trong production | `false` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | JWT access token TTL | `30` |
| `REFRESH_TOKEN_EXPIRE_DAYS` | Refresh token TTL | `7` |
| `ALLOWED_ORIGINS` | CORS whitelist, phân cách bằng dấu phẩy | `https://app.example.com` |
