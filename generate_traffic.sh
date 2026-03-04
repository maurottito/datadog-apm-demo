#!/bin/bash
# generate_traffic.sh — Send 100 rounds of traffic to the demo app
# Usage: ./generate_traffic.sh [rounds] [base_url]

ROUNDS=${1:-100}
BASE_URL=${2:-http://localhost:5000}

echo "Sending $ROUNDS rounds of traffic to $BASE_URL"
echo "────────────────────────────────────────"

for i in $(seq 1 $ROUNDS); do
  # Normal product list
  curl -s "$BASE_URL/products"      > /dev/null
  # Single product lookup
  curl -s "$BASE_URL/products/$((RANDOM % 5 + 1))" > /dev/null
  # Slow endpoint (latency demo)
  curl -s "$BASE_URL/slow"          > /dev/null
  # Error endpoint (random exception types)
  curl -s "$BASE_URL/error"         > /dev/null

  echo "Round $i / $ROUNDS done"
done

echo "────────────────────────────────────────"
echo "Done! Check traces at https://app.datadoghq.com/apm/traces"
