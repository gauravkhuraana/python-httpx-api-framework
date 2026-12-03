# Small image: Python + uv. No browsers needed for API tests.
FROM python:3.12-slim

COPY --from=ghcr.io/astral-sh/uv:0.13.12 /uv /uvx /bin/

ENV PYTHONUNBUFFERED=1 \
    UV_LINK_MODE=copy \
    UV_COMPILE_BYTECODE=1 \
    APP_ENV=dev

WORKDIR /app

# Install dependencies first (cached until pyproject.toml / uv.lock change)
COPY pyproject.toml uv.lock .python-version ./
RUN uv sync --locked --no-install-project --no-dev

# Then the project itself
COPY . .
RUN uv sync --locked --no-dev

CMD ["uv", "run", "--no-dev", "pytest", "-m", "smoke", "-n", "auto"]
