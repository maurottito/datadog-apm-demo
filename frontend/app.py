import logging
import os
import requests as http
from flask import Flask, jsonify, abort

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)

# Backend base URL — resolved via Docker Compose service name
BACKEND_URL = os.environ.get("BACKEND_URL", "http://backend:5001")


# Helper

def call_backend(path: str):
    """
    Forward a GET request to the backend service.
    ddtrace automatically injects distributed-tracing headers (B3 / Datadog)
    so the backend span is linked to this frontend span in the APM UI.
    """
    url = f"{BACKEND_URL}{path}"
    logger.info("Calling backend: %s", url)
    resp = http.get(url, timeout=10)
    resp.raise_for_status()
    return resp.json()


# Routes

@app.route("/")
def index():
    """Health / welcome endpoint."""
    return jsonify({
        "service": "frontend",
        "message": "Datadog APM Demo — try /products, /slow, /error",
        "endpoints": ["/products", "/products/<id>", "/slow", "/error"],
    })


@app.route("/products")
def list_products():
    """Proxy to backend /products."""
    logger.info("Frontend: listing products")
    data = call_backend("/products")
    return jsonify(data)


@app.route("/products/<int:product_id>")
def get_product(product_id):
    """Proxy to backend /products/<id>."""
    logger.info("Frontend: fetching product id=%s", product_id)
    try:
        data = call_backend(f"/products/{product_id}")
    except http.exceptions.HTTPError as exc:
        if exc.response is not None and exc.response.status_code == 404:
            abort(404, description=f"Product {product_id} not found")
        raise
    return jsonify(data)


@app.route("/slow")
def slow():
    """
    Proxy to backend /slow.
    Demonstrates latency tracking and P99 in the APM Service page.
    """
    logger.info("Frontend: slow request")
    data = call_backend("/slow")
    return jsonify(data)


@app.route("/error")
def error():
    """
    Proxy to backend /error.
    Demonstrates error spans and stack-trace capture in APM Traces.
    """
    logger.info("Frontend: triggering error")
    data = call_backend("/error")   # backend raises 500 → HTTPError
    return jsonify(data)


# Error handlers

@app.errorhandler(404)
def not_found(e):
    return jsonify({"error": str(e)}), 404


@app.errorhandler(500)
def internal_error(e):
    return jsonify({"error": "Internal server error", "detail": str(e)}), 500


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)
