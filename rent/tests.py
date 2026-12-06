from datetime import date, timedelta
from unittest.mock import patch

from django.contrib import admin
from django.contrib.auth import get_user_model
from django.conf import settings
from django.core.management import call_command
from django.template.loader import render_to_string
from django.test import RequestFactory, TestCase
from django.urls import reverse
from django.utils import timezone

from .admin import dashboard_callback, unseen_booking_count
from .models import Booking, Listing, NewBooking, PaymentMethod, SiteSettings


class BookingAdminAndPaymentTests(TestCase):
    def setUp(self):
        self.listing = Listing.objects.create(
            kind="house",
            title="Demo uy",
            price_per_day=100_000,
        )
        self.start = date.today() + timedelta(days=10)
        self.superuser = get_user_model().objects.create_superuser(
            username="admin-test",
            email="admin@example.com",
            password="test-password",
        )

    def make_booking(self, **overrides):
        values = {
            "listing": self.listing,
            "name": "Demo mijoz",
            "phone": "+998900000000",
            "date_from": self.start,
            "date_to": self.start + timedelta(days=2),
            "total": 200_000,
        }
        values.update(overrides)
        return Booking.objects.create(**values)

    def test_booking_generates_unique_public_number_and_secret_token(self):
        first = self.make_booking()
        second = self.make_booking()

        self.assertRegex(first.number, r"^RH-\d{6,}$")
        self.assertNotEqual(first.number, second.number)
        self.assertGreaterEqual(len(first.access_token), 32)
        self.assertNotEqual(first.access_token, second.access_token)

    def test_booking_conflict_allows_adjacent_dates(self):
        confirmed = self.make_booking(status="confirmed")
        adjacent = self.make_booking(
            date_from=confirmed.date_to,
            date_to=confirmed.date_to + timedelta(days=2),
        )
        self.assertFalse(adjacent.conflicts())

    def test_booking_conflict_detects_overlapping_confirmed_booking(self):
        self.make_booking(status="confirmed")
        overlap = self.make_booking(date_from=self.start + timedelta(days=1))
        self.assertTrue(overlap.conflicts())

    def test_payment_method_can_be_managed_without_code_changes(self):
        method = PaymentMethod.objects.create(
            type="card",
            label="TEST - Bank karta",
            card_number="TEST-0000",
            is_active=True,
        )
        self.assertEqual(str(method), "TEST - Bank karta")
        self.assertEqual(PaymentMethod.objects.filter(is_active=True).count(), 1)

    def test_new_booking_admin_shows_new_and_unseen_orders(self):
        new_booking = self.make_booking(status="new", is_seen=True)
        unseen_old_booking = self.make_booking(status="completed", is_seen=False)
        self.make_booking(status="completed", is_seen=True)

        self.assertCountEqual(
            NewBooking.objects.values_list("pk", flat=True),
            [new_booking.pk, unseen_old_booking.pk],
        )

    def test_opening_new_order_marks_it_seen(self):
        booking = self.make_booking(status="new", is_seen=False)
        self.client.force_login(self.superuser)

        response = self.client.get(reverse("admin:rent_newbooking_change", args=[booking.pk]))

        self.assertEqual(response.status_code, 200)
        booking.refresh_from_db()
        self.assertTrue(booking.is_seen)

    def test_opening_unseen_completed_order_still_renders_and_marks_seen(self):
        booking = self.make_booking(status="completed", is_seen=False)
        self.client.force_login(self.superuser)

        response = self.client.get(reverse("admin:rent_newbooking_change", args=[booking.pk]))

        self.assertEqual(response.status_code, 200)
        booking.refresh_from_db()
        self.assertTrue(booking.is_seen)

    def test_admin_dashboard_renders_booking_cards_and_sidebar(self):
        self.client.force_login(self.superuser)

        response = self.client.get(reverse("admin:index"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Bugungi yangi buyurtmalar")
        self.assertContains(response, "Yangi buyurtmalar")

    def test_admin_list_and_form_use_renthub_summary_templates(self):
        self.make_booking(status="new")
        self.client.force_login(self.superuser)

        list_response = self.client.get(reverse("admin:rent_booking_changelist"))
        form_response = self.client.get(reverse("admin:rent_house_add"))

        self.assertEqual(list_response.status_code, 200)
        self.assertContains(list_response, "renthub-list-summary")
        self.assertContains(list_response, "ta yozuv")
        self.assertEqual(form_response.status_code, 200)
        self.assertContains(form_response, "renthub-change-summary")
        self.assertContains(form_response, "Bekor qilish")

    def test_admin_order_labels_and_favorites_visibility(self):
        self.make_booking(payment_status="awaiting_confirmation")
        self.client.force_login(self.superuser)

        response = self.client.get(reverse("admin:rent_newbooking_changelist"))

        self.assertContains(response, "Ishga tushirish")
        self.assertContains(response, "Tasdiqlang")
        self.assertNotContains(response, ">Run<")

        app_response = self.client.get(reverse("admin:app_list", kwargs={"app_label": "rent"}))

        self.assertEqual(app_response.status_code, 200)
        self.assertNotContains(app_response, "Sevimlilar")

    def test_all_applications_menu_hides_users_and_groups(self):
        request = RequestFactory().get(reverse("admin:index"))
        request.user = self.superuser
        html = render_to_string(
            "unfold/helpers/app_list_all.html",
            {
                "sidebar_show_all_applications": True,
                "app_list": admin.site.get_app_list(request),
            },
        )

        self.assertNotIn(reverse("admin:auth_group_changelist"), html)
        self.assertNotIn(reverse("admin:auth_user_changelist"), html)

    def test_contact_settings_api_returns_requested_details(self):
        response = self.client.get("/api/settings/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["phone"], "+998 90 434 33 35")
        self.assertEqual(response.data["telegram"], "otoboyev_sh")
        self.assertEqual(response.data["instagram"], "otoboyev_sh")
        self.assertEqual(response.data["address"], "Xorazm viloyati, Xiva shahri")
        self.assertEqual(response.data["work_hours"], "8:00 dan 23:00 gacha")

    def test_robots_txt_disallows_configured_admin_route(self):
        response = self.client.get(reverse("robots"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, f"Disallow: /{settings.ADMIN_URL}")

    def test_unseen_booking_badge_counts_unseen_orders(self):
        self.make_booking(is_seen=False)
        self.make_booking(is_seen=True)
        self.assertEqual(unseen_booking_count(None), 1)

    def test_mark_paid_admin_action_sets_paid_amount(self):
        booking = self.make_booking()
        request = RequestFactory().post("/admin/")
        request.user = self.superuser
        booking_admin = admin.site._registry[Booking]

        with patch.object(booking_admin, "message_user"):
            booking_admin.mark_paid(request, Booking.objects.filter(pk=booking.pk))

        booking.refresh_from_db()
        self.assertEqual(booking.payment_status, "paid")
        self.assertEqual(booking.paid_amount, booking.total)

    def test_confirm_action_skips_conflicting_booking(self):
        self.make_booking(status="confirmed")
        booking = self.make_booking(status="new")
        request = RequestFactory().post("/admin/")
        request.user = self.superuser
        booking_admin = admin.site._registry[Booking]

        with patch.object(booking_admin, "message_user"):
            booking_admin.confirm(request, Booking.objects.filter(pk=booking.pk))

        booking.refresh_from_db()
        self.assertEqual(booking.status, "new")

    def test_csv_export_contains_order_reference(self):
        booking = self.make_booking()
        request = RequestFactory().post("/admin/")
        request.user = self.superuser
        booking_admin = admin.site._registry[Booking]

        response = booking_admin.export_csv(request, Booking.objects.filter(pk=booking.pk))

        self.assertEqual(response.status_code, 200)
        self.assertIn(booking.number.encode(), response.content)

    def test_dashboard_counts_today_pending_payment_and_paid_revenue(self):
        SiteSettings.objects.create(prepayment_percent=30)
        paid = self.make_booking(payment_status="paid", paid_amount=120_000)
        paid.created = timezone.now()
        paid.save(update_fields=["created"])
        self.make_booking(payment_status="awaiting_confirmation")

        context = dashboard_callback(None, {})

        self.assertEqual(context["booking_dashboard"]["new_today"], 2)
        self.assertEqual(context["booking_dashboard"]["waiting_payment"], 1)
        self.assertEqual(context["booking_dashboard"]["monthly_revenue"], 120_000)

    @patch("rent.notifications.urlopen")
    def test_telegram_notification_skips_when_token_is_not_configured(self, mocked_urlopen):
        with patch.dict("os.environ", {"TELEGRAM_BOT_TOKEN": "", "TELEGRAM_CHAT_ID": ""}):
            from .notifications import send_booking_notification

            send_booking_notification(self.make_booking())
        mocked_urlopen.assert_not_called()

    def test_expire_orders_only_cancels_old_unpaid_online_orders(self):
        SiteSettings.objects.create(payment_deadline_hours=24)
        old_online = self.make_booking(payment_method="card")
        old_online.created = timezone.now() - timedelta(hours=25)
        old_online.save(update_fields=["created"])
        old_cash = self.make_booking(payment_method="cash")
        old_cash.created = timezone.now() - timedelta(hours=25)
        old_cash.save(update_fields=["created"])
        old_paid = self.make_booking(payment_method="click", payment_status="paid")
        old_paid.created = timezone.now() - timedelta(hours=25)
        old_paid.save(update_fields=["created"])
        fresh_online = self.make_booking(payment_method="payme")

        call_command("expire_orders")

        old_online.refresh_from_db()
        old_cash.refresh_from_db()
        old_paid.refresh_from_db()
        fresh_online.refresh_from_db()
        self.assertEqual(old_online.status, "cancelled")
        self.assertEqual(old_cash.status, "new")
        self.assertEqual(old_paid.status, "new")
        self.assertEqual(fresh_online.status, "new")

