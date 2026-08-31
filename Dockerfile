FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# fonts-noto-core provides the Arabic-capable TrueType fonts report-card
# PDF generation needs (see SMARTSCHOOL_REPORT_FONT_PATH below).
RUN apt-get update \
    && apt-get install -y --no-install-recommends fonts-noto-core \
    && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml README.md alembic.ini ./
COPY app ./app
COPY migrations ./migrations

RUN pip install --retries 5 --default-timeout 120 .

RUN useradd --create-home --uid 1000 appuser \
    && mkdir -p /app/private_uploads \
    && chown -R appuser:appuser /app

COPY --chown=appuser:appuser docker/entrypoint.sh /entrypoint.sh
RUN sed -i 's/\r$//' /entrypoint.sh && chmod +x /entrypoint.sh

USER appuser

ENV SMARTSCHOOL_ATTACHMENT_STORAGE_DIR=/app/private_uploads \
    SMARTSCHOOL_REPORT_FONT_PATH=/usr/share/fonts/truetype/noto/NotoSansArabic-Regular.ttf \
    SMARTSCHOOL_REPORT_LATIN_FONT_PATH=/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf

EXPOSE 8000

ENTRYPOINT ["/entrypoint.sh"]
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
