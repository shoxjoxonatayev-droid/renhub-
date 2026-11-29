import io
import tempfile
from datetime import date, timedelta
from unittest.mock import patch

from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image
from rest_framework.test import APIClient

from .models import Booking, Listing, PaymentMethod, SiteSettings


class PaymentFlowAPITests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.listing = Listing.objects.create(
            kind="house",
            title="Test villa",
            price_per_day=100_000,
            is_active=True,
        )
        self.card_method = PaymentMethod.objects.create(
            type="card",
            label="TEST - Humo",
            card_number="TEST-0000-0000-0001",
            holder_name="TEST USER",
            bank_name="TEST BANK",
            payment_link="",
            instructions="Faqat sinov uchun.",
        )
        self.payme_method = PaymentMethod.objects.create(
            type="payme",
            label="TEST - Payme",
            payment_link="https://example.invalid/pay",
        )
        self.start = date.today() + timedelta(days=14)
        self.settings = SiteSettings.objects.create(prepayment_percent=30, payment_deadline_hours=24)

    def booking_payload(self, **overrides):
        payload = {
            "listing": self.listing.pk,
            "name": "Test Customer",
            "phone": "+998 90 111 22 33",
            "email": "customer@example.com",
            "date_from": str(self.start),
            "date_to": str(self.start + timedelta(days=2)),
            "note": "",
        }
        payload.update(overrides)
        return payload

    def create_order(self, **overrides):
        payload = self.booking_payload(**overrides)
        response = self.client.post(reverse("booking-create"), payload, format="json")
        self.assertEqual(response.status_code, 201, response.data)
        return response

    def create_booking(self, **overrides):
        values = {
            "listing": self.listing,
            "name": "Test Customer",
            "phone": "+998 90 111 22 33",
            "date_from": self.start,
            "date_to": self.start + timedelta(days=2),
            "total": 200_000,
        }
        values.update(overrides)
        return Booking.objects.create(**values)

    def make_jpeg(self):
        buffer = io.BytesIO()
        Image.new("RGB", (20, 20), color=(20, 120, 110)).save(buffer, format="JPEG")
        return SimpleUploadedFile("receipt.jpg", buffer.getvalue(), content_type="image/jpeg")

    def receipt_url(self, booking, token):
        return f"{reverse('order-receipt', kwargs={'number': booking.number})}?token={token}"

    def test_payment_methods_returns_only_active_public_details(self):
        PaymentMethod.objects.create(type="click", label="Inactive", is_active=False)

        response = self.client.get(reverse("payment-methods"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 2)
        self.assertIn("card_number", response.data[0])
        self.assertNotIn("is_active", response.data[0])

    def test_cash_booking_creates_order_with_full_cash_amount_due(self):
        response = self.create_order(payment_method="cash")

        self.assertEqual(response.data["total"], 200_000)
        self.assertEqual(response.data["amount_due"], 200_000)
        self.assertEqual(response.data["payment_details"], None)
        self.assertRegex(response.data["number"], r"^RH-\d{6,}$")
        self.assertTrue(response.data["access_token"])
        self.assertIsNone(response.data["deadline_at"])

    def test_online_payment_requires_active_payment_method(self):
        response = self.client.post(
            reverse("booking-create"),
            self.booking_payload(payment_method="card"),
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("payment_method_id", response.data)

    def test_payment_method_id_must_match_requested_type(self):
        response = self.client.post(
            reverse("booking-create"),
            self.booking_payload(payment_method="card", payment_method_id=self.payme_method.pk),
            format="json",
        )

        self.assertEqual(response.status_code, 400)

    def test_card_booking_returns_owner_requisites_and_30_percent_amount(self):
        response = self.create_order(
            payment_method="card",
            payment_method_id=self.card_method.pk,
        )

        self.assertEqual(response.data["amount_due"], 60_000)
        self.assertEqual(response.data["payment_details"]["card_number"], "TEST-0000-0000-0001")
        self.assertEqual(response.data["payment_details"]["holder_name"], "TEST USER")
        self.assertEqual(response.data["payment_status"], "unpaid")
        self.assertIsNotNone(response.data["deadline_at"])
        booking = Booking.objects.get(number=response.data["number"])
        self.assertEqual(booking.payment_account, self.card_method)

    def test_zero_prepayment_setting_means_full_amount_due(self):
        self.settings.prepayment_percent = 0
        self.settings.save()

        response = self.create_order(payment_method="cash")

        self.assertEqual(response.data["amount_due"], response.data["total"])

    def test_order_status_requires_token(self):
        booking = self.create_booking()

        response = self.client.get(reverse("order-detail", kwargs={"number": booking.number}))

        self.assertEqual(response.status_code, 404)

    def test_order_status_rejects_wrong_token(self):
        booking = self.create_booking()
        url = f"{reverse('order-detail', kwargs={'number': booking.number})}?token=wrong-token"

        response = self.client.get(url)

        self.assertEqual(response.status_code, 404)

    def test_order_status_returns_safe_status_for_valid_token(self):
        booking = self.create_booking(payment_method="card", payment_account=self.card_method)
        url = f"{reverse('order-detail', kwargs={'number': booking.number})}?token={booking.access_token}"

        response = self.client.get(url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["number"], booking.number)
        self.assertEqual(response.data["payment_details"]["card_number"], self.card_method.card_number)
        self.assertNotIn("access_token", response.data)
        self.assertNotIn("phone", response.data)

    def test_order_lookup_with_matching_number_and_phone_returns_status(self):
        booking = self.create_booking()

        response = self.client.post(
            reverse("order-lookup"),
            {"number": booking.number, "phone": "998901112233"},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["number"], booking.number)
        self.assertNotIn("access_token", response.data)

    def test_order_lookup_does_not_disclose_orders_for_wrong_phone(self):
        booking = self.create_booking()

        response = self.client.post(
            reverse("order-lookup"),
            {"number": booking.number, "phone": "+998 90 000 00 00"},
            format="json",
        )

        self.assertEqual(response.status_code, 404)

    def test_receipt_rejects_request_without_token(self):
        booking = self.create_booking(payment_method="card")

        response = self.client.post(
            reverse("order-receipt", kwargs={"number": booking.number}),
            {"receipt": self.make_jpeg()},
            format="multipart",
        )

        self.assertEqual(response.status_code, 404)

    def test_receipt_rejects_unsupported_extension(self):
        booking = self.create_booking(payment_method="card")
        url = self.receipt_url(booking, booking.access_token)
        upload = SimpleUploadedFile("receipt.gif", b"gif data", content_type="image/gif")

        response = self.client.post(url, {"receipt": upload}, format="multipart")

        self.assertEqual(response.status_code, 400)

    def test_receipt_rejects_invalid_image_contents(self):
        booking = self.create_booking(payment_method="card")
        url = self.receipt_url(booking, booking.access_token)
        upload = SimpleUploadedFile("receipt.jpg", b"not an image", content_type="image/jpeg")

        response = self.client.post(url, {"receipt": upload}, format="multipart")

        self.assertEqual(response.status_code, 400)

    def test_receipt_rejects_files_over_five_megabytes(self):
        booking = self.create_booking(payment_method="card")
        url = self.receipt_url(booking, booking.access_token)
        upload = SimpleUploadedFile("receipt.jpg", b"x" * (5 * 1024 * 1024 + 1), content_type="image/jpeg")

        response = self.client.post(url, {"receipt": upload}, format="multipart")

        self.assertEqual(response.status_code, 400)

    def test_receipt_requires_extension_to_match_real_image_format(self):
        booking = self.create_booking(payment_method="card")
        url = self.receipt_url(booking, booking.access_token)
        buffer = io.BytesIO()
        Image.new("RGB", (20, 20)).save(buffer, format="PNG")
        upload = SimpleUploadedFile("receipt.jpg", buffer.getvalue(), content_type="image/jpeg")

        response = self.client.post(url, {"receipt": upload}, format="multipart")

        self.assertEqual(response.status_code, 400)

    def test_valid_receipt_sets_payment_status_awaiting_confirmation(self):
        booking = self.create_booking(payment_method="card")
        media = tempfile.TemporaryDirectory()
        self.addCleanup(media.cleanup)
        with patch("rent.signals.send_booking_notification") as notification:
            with override_settings(MEDIA_ROOT=media.name):
                with self.captureOnCommitCallbacks(execute=True):
                    response = self.client.post(
                        self.receipt_url(booking, booking.access_token),
                        {"receipt": self.make_jpeg()},
                        format="multipart",
                    )

        self.assertEqual(response.status_code, 200, response.data)
        booking.refresh_from_db()
        self.assertEqual(booking.payment_status, "awaiting_confirmation")
        self.assertTrue(booking.receipt.name)
        notification.assert_called_once()
        self.assertTrue(notification.call_args.kwargs["receipt_uploaded"])

    def test_order_creation_rejects_conflicting_confirmed_dates(self):
        self.create_booking(status="confirmed")

        response = self.client.post(
            reverse("booking-create"),
            self.booking_payload(payment_method="cash"),
            format="json",
        )

        self.assertEqual(response.status_code, 400)

    def test_order_status_endpoint_is_throttled(self):
        booking = self.create_booking()
        url = f"{reverse('order-detail', kwargs={'number': booking.number})}?token={booking.access_token}"
        cache.clear()
        self.addCleanup(cache.clear)

        responses = [self.client.get(url) for _ in range(31)]

        self.assertEqual(responses[-1].status_code, 429)

