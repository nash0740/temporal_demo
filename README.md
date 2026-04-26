# Temporal Tutorial: Order Processing Pipeline

An introductory tutorial demonstrating Temporal's core concepts using a Python order processing pipeline.

## What You'll Learn

- **Workflows and Activities** -- the building blocks of Temporal
- **Durable execution** -- fault tolerance without custom recovery code
- **Retry policies** -- automatic retries with exponential backoff
- **Signals** -- cancel a running workflow mid-flight
- **Queries** -- inspect workflow state while it's running
- **Temporal UI** -- visual debugging and audit trail

## Prerequisites

- Docker and Docker Compose
- Python 3.10+ (for running client scripts locally)

## Quick Start

### 1. Start Temporal Server + Worker

```bash
docker compose up -d
```

This starts four services:
- **PostgreSQL** -- persistence layer
- **Temporal Server** -- manages workflow state (port 7233)
- **Temporal UI** -- web interface (http://localhost:8233)
- **Worker** -- runs your workflow and activity code

### 2. Install client dependencies (local)

```bash
pip install temporalio
```

### 3. Run the demos

**Start a successful order:**
```bash
python -m order_processing.client_start order-001
```

**Query order status mid-flight:**
```bash
python -m order_processing.client_start order-002 &
sleep 2
python -m order_processing.client_query order-002
```

**Cancel an order mid-flight:**
```bash
python -m order_processing.client_start order-003 &
sleep 3
python -m order_processing.client_signal order-003
```

**Demonstrate failure + retries:**
```bash
python -m order_processing.client_demo_failure
```

**Or run all demos at once:**
```bash
./scripts/demo.sh
```

### 4. Explore the Temporal UI

Open http://localhost:8233 to see workflow executions, event history, retries, and state.

### 5. View the presentation

```bash
npx @marp-team/marp-cli presentation/slides.md --html --preview
```

## Project Structure

```
temporal/
├── docker-compose.yml           # Temporal server + UI + PostgreSQL + worker
├── Dockerfile                   # Worker container image
├── requirements.txt             # Python dependencies
├── pyproject.toml               # Project configuration
├── order_processing/            # Sample project
│   ├── models.py                # Data models (OrderInput, OrderResult, OrderStatus)
│   ├── activities.py            # Activities (validate, charge, ship, notify, refund)
│   ├── workflows.py             # OrderProcessingWorkflow (signals, queries, retries)
│   ├── worker.py                # Worker entrypoint
│   ├── client_start.py          # Start an order workflow
│   ├── client_query.py          # Query order status
│   ├── client_signal.py         # Send cancel signal
│   └── client_demo_failure.py   # Demo payment failure + retries
├── presentation/
│   └── slides.md                # Marp slide deck (~15 min)
└── scripts/
    └── demo.sh                  # End-to-end demo script
```

## Cleanup

```bash
docker compose down -v
```
