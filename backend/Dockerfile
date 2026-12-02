FROM python:3.12-slim AS dependencies

ENV VIRTUAL_ENV=/opt/venv
COPY requirements.txt /tmp/requirements.txt
RUN python -m venv "$VIRTUAL_ENV" \
    && "$VIRTUAL_ENV/bin/pip" install --no-cache-dir -r /tmp/requirements.txt

FROM python:3.12-slim

ENV PATH="/opt/venv/bin:$PATH" \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app
RUN groupadd --system arth && useradd --system --gid arth --no-create-home arth
COPY --from=dependencies /opt/venv /opt/venv
COPY alembic.ini container_start.py ./
COPY alembic ./alembic
COPY app ./app

USER arth
EXPOSE 8000
ENTRYPOINT ["python", "container_start.py"]
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
