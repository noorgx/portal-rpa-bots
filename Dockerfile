# Bot worker: Playwright's Chromium image + the bot code, serving Prefect deployments.
FROM mcr.microsoft.com/playwright/python:v1.66.0-noble
COPY --from=ghcr.io/astral-sh/uv:0.9 /uv /usr/local/bin/uv
WORKDIR /app
ENV UV_PROJECT_ENVIRONMENT=/opt/venv UV_LINK_MODE=copy PATH="/opt/venv/bin:$PATH" PYTHONUNBUFFERED=1
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen
COPY bots bots
COPY flows flows
COPY tests tests
RUN useradd --create-home --uid 10001 bot && mkdir -p artifacts data && chown -R bot artifacts data
USER bot
CMD ["python", "-m", "flows.serve"]
