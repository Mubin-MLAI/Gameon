import logging
from dataclasses import dataclass
from datetime import timedelta
from decimal import Decimal

from django.db import transaction
from django.utils import timezone

from .models import AuditLog, Booking, BookingRefund, Payment
from .payment_gateway import PaymentGatewayError, PaymentGatewayOutcomeUnknown, create_refund


logger = logging.getLogger(__name__)
CANCELLATION_REFUND_WINDOW = timedelta(hours=24)


class CancellationError(Exception):
    pass


@dataclass(frozen=True)
class CancellationOutcome:
    booking_id: str
    refund_eligible: bool
    refundable_amount: Decimal
    offline_refund_pending: Decimal
    online_refund_pending: Decimal
    online_refund_attention: Decimal
    online_refund_processed: Decimal
    online_refund_failed: Decimal


def record_completed_refund(refund, *, processed_by=None):
    with transaction.atomic():
        refund = BookingRefund.objects.select_for_update().get(pk=refund.pk)
        if refund.status != BookingRefund.Status.PROCESSED:
            raise CancellationError("Only processed refunds can be added to the payment ledger.")
        if refund.ledger_payment_id:
            return refund.ledger_payment

        reference = refund.reference or refund.gateway_refund_id
        if not reference:
            raise CancellationError("A refund reference is required before recording it.")
        payment = Payment.objects.create(
            booking=refund.booking,
            customer=refund.booking.customer,
            direction=Payment.Direction.REFUNDED,
            purpose=Payment.Purpose.BOOKING,
            amount=refund.amount,
            method=refund.method,
            reference=reference,
            recorded_by=processed_by or refund.processed_by,
        )
        refund.ledger_payment = payment
        refund.processed_at = refund.processed_at or timezone.now()
        if processed_by:
            refund.processed_by = processed_by
        refund.save(update_fields=["ledger_payment", "processed_at", "processed_by"])
        return payment


@transaction.atomic
def record_gateway_refund_event(*, refund_id, payment_id, amount_paise, status):
    if status not in {"pending", "processed", "failed"}:
        raise PaymentGatewayError("Razorpay refund status is invalid.")
    refund = (
        BookingRefund.objects.select_for_update()
        .filter(gateway_refund_id=refund_id)
        .first()
    )
    if refund is None:
        refund = (
            BookingRefund.objects.select_for_update()
            .filter(original_payment__reference=payment_id, method=Booking.PaymentMethod.ONLINE)
            .first()
        )
    if refund is None:
        raise PaymentGatewayError("Razorpay refund is not associated with a booking.")

    expected_amount_paise = int(refund.amount * 100)
    if refund.original_payment.reference != payment_id or expected_amount_paise != amount_paise:
        raise PaymentGatewayError("Razorpay refund details do not match the refund request.")
    if refund.gateway_refund_id and refund.gateway_refund_id != refund_id:
        raise PaymentGatewayError("Razorpay refund ID does not match the recorded refund.")
    if refund.status in {BookingRefund.Status.PROCESSED, BookingRefund.Status.FAILED}:
        return refund
    refund.gateway_refund_id = refund_id
    refund.reference = refund_id
    refund.status = status
    refund.failure_reason = "Razorpay reported that the refund failed." if status == "failed" else ""
    if status == BookingRefund.Status.PROCESSED:
        refund.processed_at = refund.processed_at or timezone.now()
    refund.save(update_fields=[
        "gateway_refund_id",
        "reference",
        "status",
        "failure_reason",
        "processed_at",
    ])
    if refund.status == BookingRefund.Status.PROCESSED:
        record_completed_refund(refund)
    return refund


def cancel_booking_record(*, booking_id, cancelled_by=None):
    online_refund_ids = []
    with transaction.atomic():
        booking = (
            Booking.objects.select_for_update()
            .select_related("customer", "facility")
            .get(booking_id=booking_id)
        )
        if booking.status == Booking.Status.CANCELLED:
            raise CancellationError("This booking has already been cancelled.")
        if booking.status not in {Booking.Status.CONFIRMED, Booking.Status.PENDING_PAYMENT}:
            raise CancellationError("This booking cannot be cancelled.")

        previous_status = booking.status
        now = timezone.now()
        if booking.start_at <= now:
            raise CancellationError("Bookings can only be cancelled before their scheduled start time.")
        refund_eligible = booking.start_at - now >= CANCELLATION_REFUND_WINDOW
        received_payments = list(
            Payment.objects.select_for_update().filter(
                booking=booking,
                direction=Payment.Direction.RECEIVED,
                purpose=Payment.Purpose.BOOKING,
            ).order_by("pk")
        )

        if refund_eligible:
            for payment in received_payments:
                if payment.method != Booking.PaymentMethod.ONLINE:
                    continue
                refund, _ = BookingRefund.objects.get_or_create(
                    original_payment=payment,
                    defaults={
                        "booking": booking,
                        "amount": payment.amount,
                        "method": payment.method,
                    },
                )
                if refund.status == BookingRefund.Status.PENDING and not refund.gateway_refund_id:
                    online_refund_ids.append(refund.pk)

            for payment in received_payments:
                if payment.method == Booking.PaymentMethod.ONLINE:
                    continue
                BookingRefund.objects.get_or_create(
                    original_payment=payment,
                    defaults={
                        "booking": booking,
                        "amount": payment.amount,
                        "method": payment.method,
                    },
                )

        booking.status = Booking.Status.CANCELLED
        booking.cancelled_at = now
        booking.refund_eligible = refund_eligible
        booking.save(update_fields=["status", "cancelled_at", "refund_eligible"])
        AuditLog.objects.create(
            user=cancelled_by,
            action="booking.cancelled",
            entity="booking",
            record_id=booking.booking_id,
            previous_value={"status": previous_status},
            new_value={
                "status": Booking.Status.CANCELLED,
                "refund_eligible": refund_eligible,
            },
        )


    for refund_id in online_refund_ids:
        refund = BookingRefund.objects.select_related("original_payment").get(pk=refund_id)
        try:
            gateway_refund_id, gateway_status = create_refund(
                payment_id=refund.original_payment.reference,
                amount_paise=int(refund.amount * 100),
                booking_id=refund.booking.booking_id,
            )
        except PaymentGatewayOutcomeUnknown as error:
            logger.error("Razorpay refund outcome is unknown for booking %s: %s", booking_id, error)
            with transaction.atomic():
                pending_refund = BookingRefund.objects.select_for_update().get(pk=refund_id)
                if pending_refund.status == BookingRefund.Status.PENDING and not pending_refund.gateway_refund_id:
                    pending_refund.failure_reason = str(error)
                    pending_refund.save(update_fields=["failure_reason"])
        except PaymentGatewayError as error:
            logger.error("Online refund failed for booking %s: %s", booking_id, error)
            with transaction.atomic():
                failed_refund = BookingRefund.objects.select_for_update().get(pk=refund_id)
                if failed_refund.status == BookingRefund.Status.PENDING and not failed_refund.gateway_refund_id:
                    failed_refund.status = BookingRefund.Status.FAILED
                    failed_refund.failure_reason = str(error)
                    failed_refund.save(update_fields=["status", "failure_reason"])
        else:
            with transaction.atomic():
                pending_refund = BookingRefund.objects.select_for_update().get(pk=refund_id)
                if pending_refund.status != BookingRefund.Status.PENDING or pending_refund.gateway_refund_id:
                    continue
                pending_refund.gateway_refund_id = gateway_refund_id
                pending_refund.reference = gateway_refund_id
                pending_refund.status = gateway_status
                pending_refund.failure_reason = (
                    "Razorpay reported that the refund failed."
                    if gateway_status == BookingRefund.Status.FAILED
                    else ""
                )
                if gateway_status == BookingRefund.Status.PROCESSED:
                    pending_refund.processed_at = timezone.now()
                pending_refund.save(update_fields=[
                    "gateway_refund_id",
                    "reference",
                    "status",
                    "failure_reason",
                    "processed_at",
                ])
                if gateway_status == BookingRefund.Status.PROCESSED:
                    record_completed_refund(pending_refund)

    refund_rows = list(BookingRefund.objects.filter(booking=booking))
    refundable_amount = sum((refund.amount for refund in refund_rows), Decimal("0.00"))
    offline_refund_pending = sum(
        (
            refund.amount for refund in refund_rows
            if refund.method != Booking.PaymentMethod.ONLINE
            and refund.status == BookingRefund.Status.PENDING
        ),
        Decimal("0.00"),
    )
    online_refund_pending = sum(
        (
            refund.amount for refund in refund_rows
            if refund.method == Booking.PaymentMethod.ONLINE
            and refund.status == BookingRefund.Status.PENDING
        ),
        Decimal("0.00"),
    )
    online_refund_attention = sum(
        (
            refund.amount for refund in refund_rows
            if refund.method == Booking.PaymentMethod.ONLINE
            and refund.status == BookingRefund.Status.PENDING
            and refund.failure_reason
        ),
        Decimal("0.00"),
    )
    online_refund_processed = sum(
        (
            refund.amount for refund in refund_rows
            if refund.method == Booking.PaymentMethod.ONLINE
            and refund.status == BookingRefund.Status.PROCESSED
        ),
        Decimal("0.00"),
    )
    online_refund_failed = sum(
        (
            refund.amount for refund in refund_rows
            if refund.method == Booking.PaymentMethod.ONLINE
            and refund.status == BookingRefund.Status.FAILED
        ),
        Decimal("0.00"),
    )
    return CancellationOutcome(
        booking_id=booking.booking_id,
        refund_eligible=refund_eligible,
        refundable_amount=refundable_amount,
        offline_refund_pending=offline_refund_pending,
        online_refund_pending=online_refund_pending,
        online_refund_attention=online_refund_attention,
        online_refund_processed=online_refund_processed,
        online_refund_failed=online_refund_failed,
    )
