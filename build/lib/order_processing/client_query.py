import asyncio
import sys

from temporalio.client import Client

from order_processing.workflows import OrderProcessingWorkflow


async def main():
    order_id = sys.argv[1] if len(sys.argv) > 1 else "order-001"

    client = await Client.connect("localhost:7233")
    handle = client.get_workflow_handle(f"order-{order_id}")
    status = await handle.query(OrderProcessingWorkflow.get_status)
    print(f"Order {order_id} status: {status}")


if __name__ == "__main__":
    asyncio.run(main())
