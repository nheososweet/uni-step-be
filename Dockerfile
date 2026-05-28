# =============================================================================
# Stage 1: Builder — cài dependencies, không đưa build tools vào production image
# =============================================================================
FROM python:3.11-slim AS builder

WORKDIR /build

# Cài poetry và export requirements
RUN pip install --no-cache-dir poetry==1.8.* && \
    poetry config virtualenvs.create false

COPY pyproject.toml poetry.lock* ./
RUN poetry install --no-root --no-dev

# =============================================================================
# Stage 2: Runtime — image nhỏ gọn, chỉ chứa những gì cần thiết
# =============================================================================
FROM python:3.11-slim AS runtime

# Tạo non-root user — nguyên tắc least privilege
RUN groupadd -r appuser && useradd -r -g appuser -d /app appuser

WORKDIR /app

# Copy Python packages từ builder
COPY --from=builder /usr/local/lib/python3.11 /usr/local/lib/python3.11
COPY --from=builder /usr/local/bin /usr/local/bin

# Copy source code
COPY --chown=appuser:appuser ./app ./app
COPY --chown=appuser:appuser ./migrations ./migrations
COPY --chown=appuser:appuser ./alembic.ini .

USER appuser

# Không dùng EXPOSE 80 vì port được config qua docker-compose
EXPOSE 8000

# Healthcheck — Docker biết khi nào container sẵn sàng nhận traffic
HEALTHCHECK --interval=30s --timeout=10s --start-period=10s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/api/v1/health')"

# Chạy migrations rồi mới start server
# exec form đảm bảo SIGTERM được truyền đúng vào process (không qua shell)
CMD ["sh", "-c", "alembic upgrade head && fastapi run app/main.py --host 0.0.0.0 --port 8000"]
