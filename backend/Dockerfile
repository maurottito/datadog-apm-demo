# ── Build stage ───────────────────────────────────────────────────────────────
FROM python:3.12-slim

WORKDIR /app

# Install dependencies first (better layer caching)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY app.py .

# Expose the port Flask listens on
EXPOSE 5001

# ddtrace-run wraps the Python process and auto-instruments Flask,
# the requests library, and any other supported integration — no code changes needed.
CMD ["ddtrace-run", "python", "app.py"]
