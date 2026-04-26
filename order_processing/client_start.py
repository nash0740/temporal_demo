import asyncio
import sys

from temporalio.client import Client

from order_processing.models import OrderInput
from order_processing.workflows import OrderProcessingWorkflow

TASK_QUEUE = "order-processing"


async def main():
    order_id = sys.argv[1] if len(sys.argv) > 1 else "order-001"

    client = await Client.connect("localhost:7233")

    order = OrderInput(
        order_id=order_id,
        customer_email="customer@example.com",
        items=["widget-a", "gadget-b"],
        total_amount=99.99,
        shipping_address="123 Main St, Springfield",
    )

    print(f"Starting order workflow: {order_id}")
    result = await client.execute_workflow(
        OrderProcessingWorkflow.run,
        order,
        id=f"order-{order_id}",
        task_queue=TASK_QUEUE,
    )
    print(f"Order completed: {result}")


if __name__ == "__main__":
    asyncio.run(main())
