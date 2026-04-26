---
marp: true
theme: default
paginate: true
backgroundColor: #fff
style: |
  section {
    font-family: 'Segoe UI', Arial, sans-serif;
  }
  h1 {
    color: #1a1a2e;
  }
  h2 {
    color: #16213e;
  }
  code {
    background-color: #f0f0f0;
    border-radius: 4px;
  }
  table {
    font-size: 0.85em;
  }
  pre {
    font-size: 0.75em;
  }
---

<!-- _paginate: false -->
<!-- _backgroundColor: #1a1a2e -->
<!-- _color: #fff -->

# Temporal
## Durable Execution for the Rest of Us

An Introduction with Python

---

# The Problem: Distributed Systems Are Hard

What happens when your order processing service **crashes mid-payment**?

- Did the payment go through?
- Do we retry? What about **double-charging**?
- How do we resume from where we left off?

### Traditional Solutions

- State machines + database flags
- Message queues + dead letter queues
- Cron jobs to reconcile inconsistencies
- Lots of custom retry/recovery code

> "80% of distributed systems code is error handling"

---

# What About Airflow?

Airflow solves orchestration... **for data pipelines**.

```
  +-----------+      +------------+      +--------+
  |  Extract  | ---> | Transform  | ---> |  Load  |
  +-----------+      +------------+      +--------+
              DAG-based, schedule-driven
```

### Limitations for general-purpose orchestration

- **DAG-based** -- must define a static graph upfront, no dynamic branching
- **Batch-oriented** -- minute-level scheduling granularity
- **No durable state** -- tasks restart from scratch on failure
- **Scheduler-dependent** -- single point of failure
- **No interaction** -- cannot signal or query running workflows
- **Python-only** DAG definitions (operators abstract away code)

---

# Enter Temporal

Open-source **durable execution** platform.
Born at Uber (Cadence), now its own company.

**Write normal code. Temporal makes it fault-tolerant.**

| Feature           | Airflow             | Temporal                |
|-------------------|---------------------|-------------------------|
| Model             | Declarative DAGs    | Imperative code         |
| Trigger           | Schedule / manual   | Any (API, event, cron)  |
| Latency           | Minutes             | Milliseconds            |
| State             | DB flags            | Durable execution       |
| Failure handling  | Restart task        | Resume from exact line  |
| Long-running      | Hours (max)         | Years                   |
| Interaction       | None                | Signals + Queries       |
| Languages         | Python (DAGs)       | Python, Go, Java, TS    |

---

# How Temporal Works

```
  +---------+             +-------------------+
  |  Client |  ---------> |  Temporal Server  |
  +---------+             | (manages state,   |
       |                  |  queues, timers)  |
       |                  +--------+----------+
       |                           |
       |                  +--------v----------+
       |                  |    Task Queue     |
       |                  | "order-processing"|
       |                  +--------+----------+
       |                           |
       |                  +--------v----------+
       +                  |      Worker       |
                          | (YOUR code runs   |
                          |  here)            |
                          +-------------------+
```

### Key Insight

Your workflow code runs on **Workers**, but its **state** lives on the **Temporal Server**.
If a worker crashes, another worker picks up **exactly where it left off**.

---

# Core Concepts

### Workflow
The orchestration function. Must be **deterministic** (no I/O, no random).
Maintains durable state automatically.

### Activity
A single unit of work. **CAN** do I/O, API calls, database writes.
Automatically retried on failure.

### Worker
A process that executes your code. Polls a Task Queue for work.
**Stateless** -- scale horizontally by adding more workers.

### Signal
Send data **INTO** a running workflow.
Example: "cancel this order"

### Query
Read data **FROM** a running workflow (read-only).
Example: "what's the order status?"

---

# Our Demo: Order Processing Pipeline

```
  +----------+     +--------+     +------+     +--------+
  | Validate | --> | Charge | --> | Ship | --> | Notify |
  +----------+     +--------+     +------+     +--------+
       |               |              |             |
    Activity        Activity       Activity      Activity
```

**Features demonstrated:**
- Sequential activity execution with retry policies
- Signals -- cancel an order mid-flight
- Queries -- check order status while it's running
- Failure handling -- payment decline with automatic retries
- Compensation -- refund if cancelled after payment

---

# Code: Activities (the actual work)

```python
from temporalio import activity
from order_processing.models import OrderInput

@activity.defn
async def charge_customer(order: OrderInput) -> str:
    """Charge customer. Returns transaction ID."""
    # This is a normal async function.
    # It CAN fail -- Temporal will RETRY it automatically.
    activity.logger.info(f"Charging ${order.total_amount}...")
    await asyncio.sleep(2)  # Simulate payment API

    if order.total_amount > 10000:
        raise RuntimeError("Payment declined: amount exceeds limit")

    return f"txn-{order.order_id}-{random.randint(1000, 9999)}"
```

Activities can: make API calls, write to databases, send emails, do **anything**.
Temporal handles retries, timeouts, and heartbeats for you.

---

# Code: The Workflow (orchestration)

```python
@workflow.defn
class OrderProcessingWorkflow:

    @workflow.run
    async def run(self, order: OrderInput) -> OrderResult:
        retry = RetryPolicy(maximum_attempts=3, backoff_coefficient=2.0)

        # Step 1: Validate
        await workflow.execute_activity(
            validate_order, order,
            start_to_close_timeout=timedelta(seconds=10),
            retry_policy=retry)

        # Step 2: Charge
        txn_id = await workflow.execute_activity(
            charge_customer, order, ...)

        # Step 3: Ship
        tracking = await workflow.execute_activity(
            ship_order, order, ...)

        # Step 4: Notify
        await workflow.execute_activity(
            notify_customer, args=[email, order_id, tracking], ...)

        return OrderResult(status=COMPLETED, tracking_number=tracking)
```

This looks like **normal Python**. But if the worker crashes after Step 2,
Temporal **replays and resumes at Step 3**. No data loss. No double-charging.

---

# Code: Signals & Queries

```python
@workflow.defn
class OrderProcessingWorkflow:
    def __init__(self):
        self._status = "RECEIVED"
        self._cancel_requested = False

    @workflow.signal
    async def cancel_order(self):
        self._cancel_requested = True

    @workflow.query
    def get_status(self) -> str:
        return self._status
```

### From outside the workflow:
```python
handle = client.get_workflow_handle("order-123")

# Send a signal to cancel
await handle.signal(OrderProcessingWorkflow.cancel_order)

# Query current status
status = await handle.query(OrderProcessingWorkflow.get_status)
# >>> "CHARGING"
```

**Try doing THIS with Airflow!**

---

# Live Demo

```bash
# 1. Start Temporal Server + Worker
docker compose up -d

# 2. Run a successful order
python -m order_processing.client_start order-001

# 3. Query status mid-flight
python -m order_processing.client_start order-002 &
sleep 2
python -m order_processing.client_query order-002

# 4. Cancel an order mid-flight
python -m order_processing.client_start order-003 &
sleep 3
python -m order_processing.client_signal order-003

# 5. Demonstrate failure + retries
python -m order_processing.client_demo_failure
```

### Open http://localhost:8233 -- Temporal UI

See event history, retries, workflow state, and full audit trail.

---

# Why Temporal?

### 1. Durable Execution
Your code survives any failure. Process crash, network outage, machine restart.
Temporal replays and resumes exactly where you left off.

### 2. Code-First
Write Python, Go, Java, or TypeScript. No YAML. No DAG definitions.
Your workflow IS your code.

### 3. Visibility
Every workflow execution is fully inspectable in the Temporal UI.
Every event is recorded. Full audit trail out of the box.

### 4. Scale
Workers are stateless -- just add more. Temporal server handles millions
of concurrent workflows.

### 5. Long-Running
Workflows can run for **years** (subscriptions, SLAs, human-in-the-loop).
Durable timers survive restarts.

---

# When Should You Use Temporal?

### Great Fit
- Order / payment processing
- Microservice orchestration
- Long-running business processes (onboarding, subscriptions)
- Distributed transactions (saga pattern)
- Reliable scheduled jobs (better cron)
- Human-in-the-loop workflows

### Probably Not
- Simple cron jobs (use cron)
- Pure data pipelines with no complex logic (Airflow is fine)
- Sub-millisecond latency requirements
- Stateless request/response APIs

---

<!-- _backgroundColor: #1a1a2e -->
<!-- _color: #fff -->

# Recap

```
  Write normal code
  + Temporal makes it fault-tolerant
  = Durable Execution
```

### Resources
- **Docs:** docs.temporal.io
- **Learn:** learn.temporal.io
- **Python SDK:** github.com/temporalio/sdk-python
- **Samples:** github.com/temporalio/samples-python

### This Tutorial
All code from this presentation is in the `order_processing/` directory.
Run `docker compose up -d` and try it yourself!
