# syntax=docker/dockerfile:1
FROM ghcr.io/astral-sh/uv:python3.13-bookworm-slim

WORKDIR /app

# Byte-compile on install; copy (not hardlink) into the layer.
ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    PATH="/app/.venv/bin:$PATH"

# Install dependencies first so this layer is cached until the lockfile changes.
# --no-install-project: this repo is a set of scripts, not an installed package.
COPY pyproject.toml uv.lock ./
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-install-project --no-dev

# Application code (server.py, ledviz.py, corpus.py, index.html, README.md,
# docs/, fonts/ — the server reads README.md and serves docs/ at runtime).
COPY . .

EXPOSE 5000

# gunicorn imports `server:app` and binds its own socket, so server.py's
# 127.0.0.1 dev default is untouched. cwd (/app) is on sys.path for the import.
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "2", "server:app"]
