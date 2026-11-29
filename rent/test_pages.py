from django.test import SimpleTestCase
from django.urls import reverse


class NavigationPageTests(SimpleTestCase):
    def test_homepage_has_navigation_without_top_phone_link(self):
        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'href="/uylar/"')
        self.assertContains(response, 'href="/mashinalar/"')
        self.assertContains(response, 'href="/buyurtma-holati/"')
        self.assertNotContains(response, 'id="tel"')
        self.assertNotContains(response, 'href="tel:')
        self.assertNotContains(response, 'id="lookup-form"')

    def test_house_catalog_has_its_own_route_and_filter(self):
        response = self.client.get(reverse("houses"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["catalog_kind"], "house")
        self.assertContains(response, "Ijaraga beriladigan uylar")
        self.assertContains(response, 'const pageKind="house"')
        self.assertNotContains(response, '<header class="hero">')

    def test_car_catalog_has_its_own_route_and_filter(self):
        response = self.client.get(reverse("cars"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["catalog_kind"], "car")
        self.assertContains(response, "Ijaraga beriladigan avtomobillar")
        self.assertContains(response, 'const pageKind="car"')
        self.assertNotContains(response, '<header class="hero">')

    def test_order_status_is_a_separate_page(self):
        response = self.client.get(reverse("order-status"))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "order_status.html")
        self.assertContains(response, "Buyurtma holatini tekshirish")
        self.assertContains(response, 'id="lookup-form"')
        self.assertContains(response, 'href="/uylar/"')
        self.assertContains(response, 'href="/mashinalar/"')
