import asyncio
import os

from temporalio.client import Client
from temporalio.worker import Worker

from order_processing.activities import (
    charge_customer,
    notify_customer,
    refund_customer,
    ship_order,
    validate_order,
)
from order_processing.workflows import OrderProcessingWorkflow

TASK_QUEUE = "order-processing"
TEMPORAL_ADDRESS = os.environ.get("TEMPORAL_ADDRESS", "localhost:7233")


async def main():
    client = await Client.connect(TEMPORAL_ADDRESS)
    worker = Worker(
        client,
        task_queue=TASK_QUEUE,
        workflows=[OrderProcessingWorkflow],
        activities=[
            validate_order,
            charge_customer,
            ship_order,
            notify_customer,
            refund_customer,
        ],
    )
    print(f"Worker started, listening on task queue: {TASK_QUEUE}")
    await worker.run()


if __name__ == "__main__":
    asyncio.run(main())
