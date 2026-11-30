import json
import logging
import os
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from django.conf import settings


logger = logging.getLogger(__name__)


def send_client_notification(client):
    token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = os.getenv("TELEGRAM_CHAT_ID", "").strip()
    if not token or not chat_id:
        return
    text = (
        "Yangi mijoz so'rovi\n"
        f"Ism: {client.name}\n"
        f"Telefon: {client.phone}\n"
        f"Email: {client.email or '-'}\n"
        f"Qiziqish: {client.get_interest_display()}\n"
        f"Xabar: {client.message}"
    )
    payload = urlencode({"chat_id": chat_id, "text": text}).encode("utf-8")
    request = Request(
        f"https://api.telegram.org/bot{token}/sendMessage",
        data=payload,
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        method="POST",
    )
    try:
        with urlopen(request, timeout=5) as response:
            if response.status >= 400:
                logger.warning("Telegram client notification returned HTTP %s", response.status)
    except Exception as error:
        logger.warning("Telegram client notification failed (%s)", error.__class__.__name__)


def send_booking_notification(booking, receipt_uploaded=False):
    token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = os.getenv("TELEGRAM_CHAT_ID", "").strip()
    if not token or not chat_id:
        return

    base_url = os.getenv("PUBLIC_BASE_URL", "http://127.0.0.1:8000").rstrip("/")
    admin_url = f"{base_url}/{settings.ADMIN_URL}rent/booking/{booking.pk}/change/"
    message_type = "Chek yuklandi" if receipt_uploaded else "Yangi buyurtma"
    text = (
        f"{message_type}\n"
        f"Buyurtma: {booking.number}\n"
        f"Mijoz: {booking.name}\n"
        f"Telefon: {booking.phone}\n"
        f"E'lon: {booking.listing.title}\n"
        f"Jami: {booking.total:,} so'm\n"
        f"Admin: {admin_url}"
    )
    payload = urlencode({"chat_id": chat_id, "text": text}).encode("utf-8")
    request = Request(
        f"https://api.telegram.org/bot{token}/sendMessage",
        data=payload,
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        method="POST",
    )
    try:
        with urlopen(request, timeout=5) as response:
            if response.status >= 400:
                logger.warning("Telegram notification returned HTTP %s", response.status)
    except Exception as error:
        logger.warning("Telegram notification failed (%s)", error.__class__.__name__)
