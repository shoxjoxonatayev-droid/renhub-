from django.test import SimpleTestCase
from django.urls import reverse


class NavigationPageTests(SimpleTestCase):
    def test_navigation_uses_required_hash_routes_and_has_no_admin_link(self):
        response = self.client.get("/")
        self.assertContains(response, 'href="/#bosh-sahifa"')
        self.assertContains(response, 'href="/uylar/#uylar"')
        self.assertContains(response, 'href="/mashinalar/#avtomobillar"')
        self.assertContains(response, 'href="/#how-it-works"')
        self.assertContains(response, 'href="/buyurtma-holati/"')
        self.assertContains(response, 'href="/aloqa/"')
        self.assertContains(response, 'class="skip-link"')
        self.assertContains(response, 'prefers-reduced-motion')
        self.assertContains(response, 'href="/aloqa/"')
        self.assertNotContains(response, "Egalar uchun")
        self.assertNotContains(response, "Aloqa")
        self.assertNotContains(response, "Admin panel")

    def test_homepage_has_navigation_without_top_phone_link(self):
        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'href="/uylar/#uylar"')
        self.assertContains(response, 'href="/mashinalar/#avtomobillar"')
        self.assertContains(response, "Ijara uch qadamda.")
        self.assertContains(response, "Nega RentHub")
        self.assertContains(response, "Savolingiz bormi?")
        self.assertContains(response, 'href="/buyurtma-holati/"')
        self.assertContains(response, "sectionAura")
        self.assertContains(response, "renthub.booking.")
        self.assertNotContains(response, 'class="hero-actions"')
        self.assertNotContains(response, 'class="visual-section"')
        self.assertNotContains(response, 'class="gallery"')
        self.assertNotContains(response, 'class="grid"')
        self.assertNotContains(response, 'id="tel"')
        self.assertNotContains(response, 'href="tel:')
        self.assertNotContains(response, 'id="lookup-form"')

    def test_house_catalog_has_its_own_route_and_filter(self):
        response = self.client.get(reverse("houses"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'id="uylar"')
        self.assertContains(response, 'Uylar va dala hovlilar')
        self.assertEqual(response.context["catalog_kind"], "house")
        self.assertContains(response, "Ijaraga beriladigan uylar")
        self.assertContains(response, 'const pageKind="house"')
        self.assertContains(response, 'id="catalog-city"')
        self.assertContains(response, 'id="catalog-region"')
        self.assertContains(response, 'id="catalog-sort"')
        self.assertContains(response, 'catalog-skeleton')
        self.assertContains(response, "Karta orqali to'lov")
        self.assertContains(response, 'data-listing-id')
        self.assertNotContains(response, '<header class="hero">')

    def test_car_catalog_has_its_own_route_and_filter(self):
        response = self.client.get(reverse("cars"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'id="avtomobillar"')
        self.assertContains(response, 'Avtomobil ijarasi')
        self.assertEqual(response.context["catalog_kind"], "car")
        self.assertContains(response, "Ijaraga beriladigan avtomobillar")
        self.assertContains(response, 'const pageKind="car"')
        self.assertContains(response, 'id="catalog-sort"')
        self.assertContains(response, 'catalog-skeleton')
        self.assertNotContains(response, '<header class="hero">')

    def test_contact_page_renders_form_and_contact_details(self):
        response = self.client.get(reverse("contact"))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "contact.html")
        self.assertContains(response, 'id="client-form"')
        self.assertContains(response, 'name="website"')
        self.assertContains(response, 'id="client-consent"')
        self.assertContains(response, "Xabar yuborish limiti")
        self.assertContains(response, 'id="contact-phone"')
        self.assertContains(response, 'id="contact-telegram"')
        self.assertContains(response, "+998 90 434 33 35")
        self.assertContains(response, "https://t.me/otoboyev_sh")
        self.assertContains(response, "https://instagram.com/otoboyev_sh")
        self.assertContains(response, "Xorazm viloyati, Xiva shahri")
        self.assertContains(response, "8:00 dan 23:00 gacha")
        self.assertContains(response, 'href="/buyurtma-holati/"')
        self.assertContains(response, "renthub.contact-draft")
        self.assertContains(response, 'class="skip-link"')
        self.assertContains(response, 'prefers-reduced-motion')

    def test_order_status_is_a_separate_page(self):
        response = self.client.get(reverse("order-status"))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "order_status.html")
        self.assertContains(response, "Buyurtma holatini tekshirish")
        self.assertContains(response, 'id="lookup-form"')
        self.assertContains(response, "renthub.order-lookup-draft")
        self.assertContains(response, 'href="/uylar/"')
        self.assertContains(response, 'href="/mashinalar/"')
