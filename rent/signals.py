from django.db import transaction
from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver

from .models import Booking
from .notifications import send_booking_notification


@receiver(pre_save, sender=Booking)
def track_receipt_upload(sender, instance, **kwargs):
    if not instance.pk:
        instance._receipt_uploaded_now = bool(instance.receipt)
        return
    previous_receipt = sender.objects.filter(pk=instance.pk).values_list("receipt", flat=True).first()
    instance._receipt_uploaded_now = bool(instance.receipt) and (
        previous_receipt != instance.receipt.name
    )


@receiver(post_save, sender=Booking)
def notify_booking_changes(sender, instance, created, **kwargs):
    if created or getattr(instance, "_receipt_uploaded_now", False):
        receipt_uploaded = not created and getattr(instance, "_receipt_uploaded_now", False)
        transaction.on_commit(
            lambda booking_id=instance.pk, receipt=receipt_uploaded: _send_notification(booking_id, receipt)
        )


def _send_notification(booking_id, receipt_uploaded):
    booking = Booking.objects.select_related("listing").get(pk=booking_id)
    send_booking_notification(booking, receipt_uploaded=receipt_uploaded)
