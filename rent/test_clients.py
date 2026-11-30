from django.core.cache import cache
from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse

from .models import Client


@override_settings(CACHES={"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}})
class ClientApiTests(TestCase):
    def setUp(self):
        cache.clear()
        self.url = reverse("client-create")

    def payload(self, **overrides):
        data = {
            "name": "Dilshod",
            "phone": "+998 90 123-45-67",
            "email": "dilshod@example.com",
            "interest": "house",
            "message": "Uy haqida ma'lumot bering",
        }
        data.update(overrides)
        return data

    def test_valid_client_request_is_created(self):
        response = self.client.post(self.url, self.payload(), content_type="application/json")
        self.assertEqual(response.status_code, 201)
        client = Client.objects.get()
        self.assertEqual(client.phone, "+998901234567")

    def test_local_phone_formats_are_normalized(self):
        for phone in ("90 123 45 67", "998901234567", "+998 90 123-45-67"):
            with self.subTest(phone=phone):
                cache.clear()
                response = self.client.post(self.url, self.payload(phone=phone), content_type="application/json")
                self.assertEqual(response.status_code, 201)
        self.assertEqual(Client.objects.latest("pk").phone, "+998901234567")

    def test_invalid_phone_is_rejected(self):
        response = self.client.post(self.url, self.payload(phone="123"), content_type="application/json")
        self.assertEqual(response.status_code, 400)
        self.assertFalse(Client.objects.exists())

    def test_honeypot_is_silent_success_and_not_saved(self):
        response = self.client.post(self.url, self.payload(honeypot="spam"), content_type="application/json")
        self.assertEqual(response.status_code, 201)
        self.assertFalse(Client.objects.exists())

    def test_duplicate_phone_and_message_is_rejected_for_ten_minutes(self):
        first = self.client.post(self.url, self.payload(), content_type="application/json")
        second = self.client.post(self.url, self.payload(), content_type="application/json")
        self.assertEqual(first.status_code, 201)
        self.assertEqual(second.status_code, 429)
        self.assertEqual(Client.objects.count(), 1)

    def test_hourly_throttling(self):
        for index in range(5):
            cache.delete(f"test") if False else None
            response = self.client.post(
                self.url,
                self.payload(phone=f"+99890{index:07d}", message=f"Xabar raqami {index}"),
                content_type="application/json",
            )
            self.assertEqual(response.status_code, 201)
        response = self.client.post(
            self.url,
            self.payload(phone="+998907000000", message="Bitta qo'shimcha xabar"),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 429)
        self.assertIn("limit", response.data["detail"].lower())
        self.assertNotIn("request was throttled", response.data["detail"].lower())

    def test_api_list_is_not_available(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 405)

    def test_short_name_is_rejected(self):
        response = self.client.post(self.url, self.payload(name="A"), content_type="application/json")
        self.assertEqual(response.status_code, 400)

    def test_long_message_is_rejected(self):
        response = self.client.post(self.url, self.payload(message="x" * 1001), content_type="application/json")
        self.assertEqual(response.status_code, 400)


class ClientAdminTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_superuser(
            username="client-admin", email="admin@example.com", password="test-password"
        )
        self.client.force_login(self.user)
        self.client_obj = Client.objects.create(
            name="Aziza",
            phone="+998901112233",
            interest="car",
            message="Mashina haqida",
        )

    def test_admin_change_marks_client_seen(self):
        response = self.client.get(reverse("admin:rent_client_change", args=[self.client_obj.pk]))
        self.assertEqual(response.status_code, 200)
        self.client_obj.refresh_from_db()
        self.assertTrue(self.client_obj.is_seen)

    def test_admin_actions_update_status_and_export_csv(self):
        queryset = Client.objects.filter(pk=self.client_obj.pk)
        from .admin import ClientAdmin
        from django.contrib import admin
        from django.test import RequestFactory

        request = RequestFactory().post("/admin/")
        request.user = self.user
        client_admin = admin.site._registry[Client]
        client_admin.mark_contacted(request, queryset)
        self.client_obj.refresh_from_db()
        self.assertEqual(self.client_obj.status, "contacted")

        response = client_admin.export_clients(request, queryset)
        self.assertEqual(response.status_code, 200)
        self.assertIn("text/csv", response["Content-Type"])
