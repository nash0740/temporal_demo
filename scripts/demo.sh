#!/bin/bash
# demo.sh -- End-to-end demonstration of the Temporal order processing pipeline
# Usage: Run this from the project root after `docker compose up -d`

set -e

echo "============================================"
echo "  Temporal Order Processing Demo"
echo "============================================"
echo ""

echo "--- Step 1: Start a normal order (happy path) ---"
python -m order_processing.client_start order-001
echo ""

echo "--- Step 2: Start an order and query its status mid-flight ---"
python -m order_processing.client_start order-002 &
PID=$!
sleep 2
python -m order_processing.client_query order-002
wait $PID
echo ""

echo "--- Step 3: Start an order and cancel it mid-flight ---"
python -m order_processing.client_start order-003 &
PID=$!
sleep 3
python -m order_processing.client_signal order-003
wait $PID
echo ""

echo "--- Step 4: Demonstrate failure handling (payment decline) ---"
python -m order_processing.client_demo_failure
echo ""

echo "============================================"
echo "  Demo Complete!"
echo "  Visit http://localhost:8233 to explore"
echo "  workflow history in the Temporal UI"
echo "============================================"
