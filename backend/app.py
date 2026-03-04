import time
import random
import logging
from flask import Flask, jsonify, abort

# ddtrace injects trace/span IDs automatically when DD_LOGS_INJECTION=true
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)

# Fake product catalogue
PRODUCTS = [
    {"id": 1, "name": "Laptop Pro",     "price": 1299.99, "stock": 42},
    {"id": 2, "name": "Wireless Mouse", "price":   29.99, "stock": 180},
    {"id": 3, "name": "Mechanical Kbd", "price":   89.99, "stock": 75},
    {"id": 4, "name": "4K Monitor",     "price":  499.99, "stock": 20},
    {"id": 5, "name": "USB-C Hub",      "price":   39.99, "stock": 200},
]


# Routes

@app.route("/health")
def health():
    """Simple liveness probe."""
    logger.info("Health check called")
    return jsonify({"status": "ok", "service": "backend"})


@app.route("/products")
def list_products():
    """Return the full product catalogue. Has a ~15% chance of a flaky error."""
    logger.info("Listing all products")
    # Simulate a flaky upstream dependency (e.g. DB connection pool exhausted)
    if random.random() < 0.15:
        logger.error("Flaky error: simulated DB connection timeout on /products")
        raise ConnectionError("DB connection pool exhausted — transient failure")
    return jsonify({"products": PRODUCTS, "count": len(PRODUCTS)})


@app.route("/products/<int:product_id>")
def get_product(product_id):
    """Return a single product or 404."""
    logger.info("Fetching product id=%s", product_id)
    product = next((p for p in PRODUCTS if p["id"] == product_id), None)
    if product is None:
        logger.warning("Product id=%s not found", product_id)
        abort(404, description=f"Product {product_id} not found")
    return jsonify(product)


@app.route("/slow")
def slow_endpoint():
    """
    Simulates a slow database query with variable latency.
    20% chance of a very slow spike (4-6 s) to show P99 outliers in APM.
    """
    if random.random() < 0.20:
        # Occasional spike — great for showing P99 vs P50 difference
        delay = random.uniform(4.0, 6.0)
        logger.warning("Slow query SPIKE: %.2fs", delay)
    else:
        delay = random.uniform(0.5, 2.5)
        logger.info("Simulating slow query, sleeping %.2fs", delay)
    time.sleep(delay)
    return jsonify(
        {"message": "Slow query complete", "delay_seconds": round(delay, 2)}
        )


# Different error types to make APM traces more interesting
ERROR_SCENARIOS = [
    (ValueError,      "Invalid product ID supplied to the catalogue service"),
    (KeyError,        "'price_usd' — missing field in pricing service response"),
    (TimeoutError,    "Upstream inventory service timed out after 30s"),
    (RuntimeError,    "Unexpected state: cart session expired mid-checkout"),
    (ZeroDivisionError, "discount_rate cannot be zero in promo engine"),
]

@app.route("/error")
def error_endpoint():
    """
    Randomly raises one of several exception types — or occasionally succeeds.
    Great for showing varied error spans and different stack traces in APM.
    30% chance it succeeds (shows realistic flaky service behaviour).
    """
    if random.random() < 0.30:
        # Occasionally recovers — shows not every call fails
        logger.info("Error endpoint: recovered successfully this time")
        return jsonify({"message": "Recovered! No error this time (30% chance)", "status": "ok"})

    exc_class, message = random.choice(ERROR_SCENARIOS)
    logger.error("Raising %s: %s", exc_class.__name__, message)
    raise exc_class(message)


# Error handlers
@app.errorhandler(404)
def not_found(e):
    return jsonify({"error": str(e)}), 404


@app.errorhandler(500)
def internal_error(e):
    return jsonify({"error": "Internal server error", "detail": str(e)}), 500


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5001, debug=False)
