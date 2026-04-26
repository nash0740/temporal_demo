import asyncio

from temporalio.client import Client

from order_processing.models import OrderInput
from order_processing.workflows import OrderProcessingWorkflow

TASK_QUEUE = "order-processing"


async def main():
    client = await Client.connect("localhost:7233")

    # This order has amount > 10000, which triggers payment failure
    order = OrderInput(
        order_id="failing-order",
        customer_email="customer@example.com",
        items=["expensive-item"],
        total_amount=15000.00,
        shipping_address="456 Oak Ave, Shelbyville",
    )

    print("Starting order with amount > $10,000 (will trigger payment failure)...")
    print("Watch the Temporal UI at http://localhost:8233 to see retries!")
    print()

    result = await client.execute_workflow(
        OrderProcessingWorkflow.run,
        order,
        id="order-failing-order",
        task_queue=TASK_QUEUE,
    )
    print(f"Order result: {result}")


if __name__ == "__main__":
    asyncio.run(main())
