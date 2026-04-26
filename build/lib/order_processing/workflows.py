from datetime import timedelta

from temporalio import workflow
from temporalio.common import RetryPolicy

with workflow.unsafe.imports_passed_through():
    from order_processing.activities import (
        charge_customer,
        notify_customer,
        refund_customer,
        ship_order,
        validate_order,
    )
    from order_processing.models import OrderInput, OrderResult, OrderStatus


@workflow.defn
class OrderProcessingWorkflow:
    def __init__(self):
        self._status: OrderStatus = OrderStatus.RECEIVED
        self._cancel_requested: bool = False
        self._tracking_number: str | None = None
        self._transaction_id: str | None = None

    @workflow.run
    async def run(self, order: OrderInput) -> OrderResult:
        retry_policy = RetryPolicy(
            initial_interval=timedelta(seconds=1),
            maximum_attempts=3,
            backoff_coefficient=2.0,
        )

        try:
            # Step 1: Validate
            self._status = OrderStatus.VALIDATING
            await workflow.execute_activity(
                validate_order,
                order,
                start_to_close_timeout=timedelta(seconds=10),
                retry_policy=retry_policy,
            )

            if self._cancel_requested:
                self._status = OrderStatus.CANCELLED
                return OrderResult(order_id=order.order_id, status=OrderStatus.CANCELLED)

            # Step 2: Charge
            self._status = OrderStatus.CHARGING
            self._transaction_id = await workflow.execute_activity(
                charge_customer,
                order,
                start_to_close_timeout=timedelta(seconds=15),
                retry_policy=retry_policy,
            )

            # If cancelled after charge, issue refund
            if self._cancel_requested:
                await workflow.execute_activity(
                    refund_customer,
                    args=[order.order_id, self._transaction_id],
                    start_to_close_timeout=timedelta(seconds=10),
                )
                self._status = OrderStatus.CANCELLED
                return OrderResult(order_id=order.order_id, status=OrderStatus.CANCELLED)

            # Step 3: Ship
            self._status = OrderStatus.SHIPPING
            self._tracking_number = await workflow.execute_activity(
                ship_order,
                order,
                start_to_close_timeout=timedelta(seconds=30),
                retry_policy=retry_policy,
            )

            # Step 4: Notify
            self._status = OrderStatus.NOTIFYING
            await workflow.execute_activity(
                notify_customer,
                args=[order.customer_email, order.order_id, self._tracking_number],
                start_to_close_timeout=timedelta(seconds=10),
                retry_policy=retry_policy,
            )

            self._status = OrderStatus.COMPLETED
            return OrderResult(
                order_id=order.order_id,
                status=OrderStatus.COMPLETED,
                tracking_number=self._tracking_number,
            )

        except Exception as e:
            self._status = OrderStatus.FAILED
            return OrderResult(
                order_id=order.order_id,
                status=OrderStatus.FAILED,
                failure_reason=str(e),
            )

    @workflow.signal
    async def cancel_order(self) -> None:
        """Signal handler: request cancellation."""
        self._cancel_requested = True

    @workflow.query
    def get_status(self) -> str:
        """Query handler: return current order status."""
        return self._status.value
