import asyncio
import random

from temporalio import activity

from order_processing.models import OrderInput


@activity.defn
async def validate_order(order: OrderInput) -> bool:
    """Validate inventory and shipping address."""
    activity.logger.info(f"Validating order {order.order_id}...")
    await asyncio.sleep(1)  # Simulate API call
    if "invalid-item" in order.items:
        raise ValueError("Item not found in inventory")
    activity.logger.info(f"Order {order.order_id} validated successfully")
    return True


@activity.defn
async def charge_customer(order: OrderInput) -> str:
    """Charge customer payment method. Returns transaction ID."""
    activity.logger.info(f"Charging ${order.total_amount} for order {order.order_id}...")
    await asyncio.sleep(2)  # Simulate payment processing
    if order.total_amount > 10000:
        raise RuntimeError("Payment declined: amount exceeds limit")
    transaction_id = f"txn-{order.order_id}-{random.randint(1000, 9999)}"
    activity.logger.info(f"Payment successful: {transaction_id}")
    return transaction_id


@activity.defn
async def ship_order(order: OrderInput) -> str:
    """Create shipment and return tracking number."""
    activity.logger.info(f"Shipping order {order.order_id} to {order.shipping_address}...")
    await asyncio.sleep(2)  # Simulate shipping API
    tracking = f"TRACK-{order.order_id}-{random.randint(10000, 99999)}"
    activity.logger.info(f"Shipment created: {tracking}")
    return tracking


@activity.defn
async def notify_customer(email: str, order_id: str, tracking: str) -> None:
    """Send order confirmation email."""
    activity.logger.info(f"Sending confirmation to {email} for order {order_id}")
    await asyncio.sleep(1)  # Simulate email API
    activity.logger.info(f"Email sent to {email} with tracking {tracking}")


@activity.defn
async def refund_customer(order_id: str, transaction_id: str) -> None:
    """Refund a charged order (used when order is cancelled after payment)."""
    activity.logger.info(f"Refunding transaction {transaction_id} for order {order_id}")
    await asyncio.sleep(1)
    activity.logger.info(f"Refund processed for {transaction_id}")
