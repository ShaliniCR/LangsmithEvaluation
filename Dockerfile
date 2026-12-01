FROM python:3.12-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
COPY pyproject.toml ./
COPY restaurant_agent ./restaurant_agent
COPY evals ./evals
COPY scripts ./scripts
COPY targets.yaml ./
RUN pip install .
# Keys come from the host's environment (Render dashboard, docker -e), never the image.
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s CMD python -c "import urllib.request;urllib.request.urlopen('http://localhost:8000/health')"
CMD ["sh", "-c", "uvicorn restaurant_agent.api:app --host 0.0.0.0 --port ${PORT:-8000}"]
