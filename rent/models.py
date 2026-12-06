from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.db import models
from django.core.validators import MaxValueValidator, MinValueValidator
from PIL import Image
from io import BytesIO
from django.core.files.base import ContentFile
from datetime import date
import secrets
import uuid


def receipt_upload_path(instance, filename):
    extension = filename.rsplit(".", 1)[-1].lower() if "." in filename else "image"
    return f"orders/receipts/{uuid.uuid4().hex}.{extension}"


def generate_booking_token():
    return secrets.token_urlsafe(32)

class SiteSettings(models.Model):
    site_name = models.CharField("Sayt nomi", max_length=60, default="RentHub")
    hero_title = models.CharField("Bosh sarlavha", max_length=120, default="Uy va avtomobilni bir joyda ijaraga oling")
    hero_subtitle = models.CharField("Qisqa tavsif", max_length=200, default="Ichiga kirib ko'ring, keyin buyurtma bering")
    hero_image = models.ImageField("Orqa fon rasmi", upload_to="hero/", blank=True)
    hero_url = models.URLField("Orqa fon (havola)", blank=True, help_text="Rasm yuklanmasa, shu havola ishlatiladi")
    phone = models.CharField("Telefon", max_length=30, blank=True, default="+998 90 434 33 35")
    telegram = models.CharField("Telegram", max_length=60, blank=True, default="otoboyev_sh")
    instagram = models.CharField("Instagram", max_length=120, blank=True, default="otoboyev_sh")
    address = models.CharField("Manzil", max_length=200, blank=True, default="Xorazm viloyati, Xiva shahri")
    work_hours = models.CharField("Ish vaqti", max_length=120, blank=True, default="8:00 dan 23:00 gacha")
    page_background = models.ImageField("Umumiy sahifa foni", upload_to="backgrounds/", blank=True)
    page_background_url = models.URLField("Umumiy sahifa fon havolasi", blank=True)
    houses_banner = models.ImageField("Uylar banneri", upload_to="banners/", blank=True)
    houses_banner_url = models.URLField("Uylar banner havolasi", blank=True)
    cars_banner = models.ImageField("Avtomobillar banneri", upload_to="banners/", blank=True)
    cars_banner_url = models.URLField("Avtomobillar banner havolasi", blank=True)
    contact_banner = models.ImageField("Bog'lanish banneri", upload_to="banners/", blank=True)
    contact_banner_url = models.URLField("Bog'lanish banner havolasi", blank=True)
    prepayment_percent = models.PositiveSmallIntegerField(
        "Oldindan to'lov foizi",
        default=0,
        validators=[MaxValueValidator(100)],
        help_text="0 bo'lsa, to'liq summa to'lanadi.",
    )
    payment_deadline_hours = models.PositiveSmallIntegerField(
        "To'lov muddati (soat)",
        default=24,
        validators=[MinValueValidator(1)],
    )
    class Meta: verbose_name = verbose_name_plural = "Sayt sozlamalari"
    def save(self, *a, **k): self.pk = 1; super().save(*a, **k)
    @property
    def hero(self): return self.hero_image.url if self.hero_image else self.hero_url
    @property
    def page_background_src(self): return self.page_background.url if self.page_background else self.page_background_url
    @property
    def houses_banner_src(self): return self.houses_banner.url if self.houses_banner else self.houses_banner_url
    @property
    def cars_banner_src(self): return self.cars_banner.url if self.cars_banner else self.cars_banner_url
    @property
    def contact_banner_src(self): return self.contact_banner.url if self.contact_banner else self.contact_banner_url
    def __str__(self): return self.site_name

class Listing(models.Model):
    KINDS = [("house", "Uy / Dala hovli"), ("car", "Avtomobil")]
    kind = models.CharField("Turi", max_length=5, choices=KINDS)
    title = models.CharField("Nomi", max_length=120)
    city = models.ForeignKey("City", on_delete=models.PROTECT, verbose_name="Shahar / tuman", related_name="listings", null=True)
    region = models.ForeignKey("Region", on_delete=models.PROTECT, verbose_name="Viloyat", related_name="listings", null=True)
    category = models.ForeignKey("Category", on_delete=models.PROTECT, verbose_name="Kategoriya", related_name="listings", null=True)
    amenities = models.ManyToManyField("Amenity", blank=True, verbose_name="Qulayliklar", related_name="listings")
    price_per_day = models.PositiveIntegerField("Kunlik narx (so'm)")
    description = models.TextField("Tavsif", blank=True)
    details = models.TextField("Xususiyatlar", blank=True, help_text="Har qatorda bittadan: 'Xonalar: 3' yoki 'Yoqilg'i: Benzin'")
    panorama_360 = models.ImageField("360° panorama", upload_to="panorama/", blank=True)
    is_featured = models.BooleanField("Tanlangan", default=False)
    is_active = models.BooleanField("Saytda ko'rinsin", default=True)
    created = models.DateTimeField(auto_now_add=True)
    class Meta: ordering = ["-is_featured", "-created"]; verbose_name = "E'lon"; verbose_name_plural = "E'lonlar"
    def __str__(self): return self.title

class Photo(models.Model):
    AREAS = [("out", "Tashqi ko'rinish"), ("in", "Ichki makon (salon / xonalar)")]
    listing = models.ForeignKey(Listing, on_delete=models.CASCADE, related_name="photos")
    area = models.CharField("Qayerda", max_length=3, choices=AREAS, default="out")
    image = models.ImageField("Rasm", upload_to="listings/", blank=True)
    thumbnail = models.ImageField("Miniatura", upload_to="listings/thumbs/", blank=True, editable=False)
    url = models.URLField("Yoki havola", blank=True)
    caption = models.CharField("Izoh", max_length=80, blank=True)
    room_name = models.CharField("Xona nomi", max_length=80, blank=True)
    order = models.PositiveSmallIntegerField("Tartib", default=0)
    class Meta: ordering = ["order", "id"]; verbose_name = "Rasm"; verbose_name_plural = "Rasmlar"
    @property
    def src(self): return self.image.url if self.image else self.url
    def save(self, *args, **kwargs):
        if self.image and getattr(self.image, "name", ""):
            try:
                self.image.open("rb")
                source = Image.open(self.image)
                source.load()
                source = source.convert("RGB")
                webp = BytesIO()
                source.save(webp, format="WEBP", quality=82, method=6)
                name = self.image.name.rsplit("/", 1)[-1].rsplit(".", 1)[0] + ".webp"
                self.image.save(name, ContentFile(webp.getvalue()), save=False)

                thumb = source.copy()
                thumb.thumbnail((500, 500), Image.Resampling.LANCZOS)
                thumb_buffer = BytesIO()
                thumb.save(thumb_buffer, format="WEBP", quality=78, method=6)
                thumb_name = name.rsplit(".", 1)[0] + "-thumb.webp"
                self.thumbnail.save(thumb_name, ContentFile(thumb_buffer.getvalue()), save=False)
            except Exception:
                pass
        super().save(*args, **kwargs)

class Booking(models.Model):
    STATUS = [
        ("new", "Yangi"),
        ("confirmed", "Tasdiqlangan"),
        ("in_progress", "Jarayonda"),
        ("completed", "Yakunlangan"),
        ("cancelled", "Bekor qilingan"),
    ]
    PAYMENT_METHODS = [
        ("cash", "Naqd"),
        ("card", "Karta"),
        ("payme", "Payme"),
        ("click", "Click"),
        ("other", "Boshqa"),
    ]
    PAYMENT_STATUSES = [
        ("unpaid", "To'lanmagan"),
        ("awaiting_confirmation", "Tasdiq kutilmoqda"),
        ("paid", "To'langan"),
        ("refunded", "Qaytarilgan"),
    ]
    number = models.CharField("Buyurtma raqami", max_length=20, unique=True, blank=True)
    access_token = models.CharField("Kirish tokeni", max_length=64, default=generate_booking_token, editable=False)
    listing = models.ForeignKey(Listing, on_delete=models.CASCADE, verbose_name="E'lon")
    name = models.CharField("Ism", max_length=80)
    phone = models.CharField("Telefon", max_length=30)
    email = models.EmailField("Email", blank=True)
    date_from = models.DateField("Boshlanish")
    date_to = models.DateField("Tugash")
    note = models.TextField("Izoh", blank=True)
    status = models.CharField("Holat", max_length=20, choices=STATUS, default="new")
    payment_method = models.CharField("To'lov usuli", max_length=10, choices=PAYMENT_METHODS, default="cash")
    payment_deadline = models.DateTimeField("To'lov muddati", null=True, blank=True)
    payment_account = models.ForeignKey(
        "PaymentMethod",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="bookings",
        verbose_name="Tanlangan rekvizit",
    )
    payment_status = models.CharField("To'lov holati", max_length=24, choices=PAYMENT_STATUSES, default="unpaid")
    paid_amount = models.PositiveIntegerField("To'langan summa (so'm)", default=0)
    receipt = models.ImageField("To'lov cheki", upload_to=receipt_upload_path, blank=True)
    admin_note = models.TextField("Admin izohi", blank=True)
    is_seen = models.BooleanField("Ko'rildi", default=False)
    total = models.PositiveIntegerField("Jami (so'm)", default=0)
    created = models.DateTimeField(auto_now_add=True)
    class Meta:
        ordering = ["-created"]
        verbose_name = "Buyurtma"
        verbose_name_plural = "Buyurtmalar"
    def save(self, *args, **kwargs):
        if not self.access_token:
            self.access_token = secrets.token_urlsafe(32)
        if not self.number:
            self.number = f"RH-P-{secrets.token_hex(6)}"
            super().save(*args, **kwargs)
            self.number = f"RH-{self.pk:06d}"
            super().save(update_fields=["number"])
            return
        super().save(*args, **kwargs)
    def conflicts(self):
        return Booking.objects.filter(listing=self.listing, status__in=("confirmed", "in_progress"), date_from__lt=self.date_to,
                                      date_to__gt=self.date_from).exclude(pk=self.pk).exists()
    def __str__(self): return f"{self.number or 'Yangi'} - {self.name} - {self.listing}"


class Client(models.Model):
    INTERESTS = (
        ("house", "Uy"),
        ("car", "Avtomobil"),
        ("other", "Boshqa"),
    )
    STATUSES = (
        ("new", "Yangi"),
        ("contacted", "Bog'lanildi"),
        ("closed", "Yopildi"),
    )
    name = models.CharField("Ism", max_length=80)
    phone = models.CharField("Telefon", max_length=13)
    email = models.EmailField("Email", blank=True)
    interest = models.CharField("Qiziqish", max_length=10, choices=INTERESTS)
    message = models.CharField("Xabar", max_length=1000)
    status = models.CharField("Holat", max_length=20, choices=STATUSES, default="new")
    is_seen = models.BooleanField("Ko'rildi", default=False)
    admin_note = models.TextField("Admin izohi", blank=True)
    created = models.DateTimeField("Sana", auto_now_add=True)

    class Meta:
        ordering = ("-created",)
        verbose_name = "Mijoz"
        verbose_name_plural = "Mijozlar"

    def __str__(self):
        return f"{self.name} - {self.phone}"


class PaymentMethod(models.Model):
    TYPES = [
        ("card", "Bank kartasi"),
        ("payme", "Payme"),
        ("click", "Click"),
        ("uzum", "Uzum"),
        ("other", "Boshqa"),
    ]
    type = models.CharField("Turi", max_length=10, choices=TYPES)
    label = models.CharField("Nomi", max_length=100)
    card_number = models.CharField("Qabul qiluvchi karta raqami", max_length=32, blank=True)
    holder_name = models.CharField("Karta egasi", max_length=100, blank=True)
    bank_name = models.CharField("Bank", max_length=100, blank=True)
    payment_link = models.URLField("To'lov havolasi", blank=True)
    instructions = models.TextField("To'lov ko'rsatmasi", blank=True)
    is_active = models.BooleanField("Faol", default=True)
    order = models.PositiveSmallIntegerField("Tartib", default=0)
    class Meta:
        ordering = ["order", "label"]
        verbose_name = "To'lov usuli"
        verbose_name_plural = "To'lov usullari"
    def __str__(self):
        return self.label


class NewBookingManager(models.Manager):
    def get_queryset(self):
        return super().get_queryset().filter(models.Q(status="new") | models.Q(is_seen=False))


class NewBooking(Booking):
    objects = NewBookingManager()
    class Meta:
        proxy = True
        verbose_name = "Yangi buyurtma"
        verbose_name_plural = "Yangi buyurtmalar"


class Region(models.Model):
    name = models.CharField("Nomi", max_length=100, unique=True)
    image = models.ImageField("Rasm", upload_to="regions/", blank=True)
    is_active = models.BooleanField("Faol", default=True)
    class Meta:
        ordering = ["name"]
        verbose_name = "Viloyat"
        verbose_name_plural = "Viloyatlar"
    def __str__(self):
        return self.name


class City(models.Model):
    region = models.ForeignKey(Region, on_delete=models.CASCADE, related_name="cities", verbose_name="Viloyat")
    name = models.CharField("Nomi", max_length=100)
    image = models.ImageField("Rasm", upload_to="cities/", blank=True)
    is_active = models.BooleanField("Faol", default=True)
    class Meta:
        ordering = ["name"]
        unique_together = ("region", "name")
        verbose_name = "Shahar / tuman"
        verbose_name_plural = "Shaharlar / tumanlar"
    def __str__(self):
        return f"{self.name}, {self.region.name}"


class Category(models.Model):
    KIND_CHOICES = Listing.KINDS
    name_uz = models.CharField("Nomi (UZ)", max_length=100)
    name_ru = models.CharField("Nomi (RU)", max_length=100, blank=True)
    name_en = models.CharField("Nomi (EN)", max_length=100, blank=True)
    slug = models.SlugField("Slug", max_length=120, unique=True)
    kind = models.CharField("Turi", max_length=5, choices=KIND_CHOICES)
    icon = models.CharField("Ikonka", max_length=60, blank=True)
    image = models.ImageField("Rasm", upload_to="categories/", blank=True)
    is_active = models.BooleanField("Faol", default=True)
    class Meta:
        ordering = ["kind", "name_uz"]
        verbose_name = "Kategoriya"
        verbose_name_plural = "Kategoriyalar"
    def __str__(self):
        return self.name_uz


class Amenity(models.Model):
    KIND_CHOICES = (("house", "Uy"), ("car", "Avtomobil"), ("both", "Ikkalasi"))
    name_uz = models.CharField("Nomi (UZ)", max_length=100)
    name_ru = models.CharField("Nomi (RU)", max_length=100, blank=True)
    name_en = models.CharField("Nomi (EN)", max_length=100, blank=True)
    icon = models.CharField("Ikonka nomi", max_length=60, blank=True)
    kind = models.CharField("Turi", max_length=5, choices=KIND_CHOICES, default="both")
    image = models.ImageField("Rasm", upload_to="amenities/", blank=True)
    class Meta:
        ordering = ["kind", "name_uz"]
        verbose_name = "Qulaylik"
        verbose_name_plural = "Qulayliklar"
    def __str__(self):
        return self.name_uz


class CarBrand(models.Model):
    name = models.CharField("Nomi", max_length=100, unique=True)
    logo = models.ImageField("Logo", upload_to="brands/", blank=True)
    class Meta:
        ordering = ["name"]
        verbose_name = "Avto markasi"
        verbose_name_plural = "Avto markalari"
    def __str__(self):
        return self.name


class ListingAttribute(models.Model):
    listing = models.ForeignKey(Listing, on_delete=models.CASCADE, related_name="attributes", verbose_name="E'lon")
    name = models.CharField("Xususiyat", max_length=100)
    value = models.CharField("Qiymat", max_length=200)
    icon = models.CharField("Ikonka", max_length=60, blank=True)
    class Meta:
        ordering = ["id"]
        verbose_name = "Qo'shimcha xususiyat"
        verbose_name_plural = "Qo'shimcha xususiyatlar"
    def __str__(self):
        return f"{self.name}: {self.value}"


class HouseDetails(models.Model):
    listing = models.OneToOneField(Listing, on_delete=models.CASCADE, related_name="house_details", verbose_name="E'lon")
    rooms = models.PositiveSmallIntegerField("Xonalar", default=1)
    bathrooms = models.PositiveSmallIntegerField("Hammomlar", default=1)
    guests = models.PositiveSmallIntegerField("Mehmonlar", default=1)
    area = models.PositiveIntegerField("Maydon (m²)", default=1)
    floor = models.IntegerField("Qavat", default=1)
    check_in = models.TimeField("Kirish vaqti", null=True, blank=True)
    check_out = models.TimeField("Chiqish vaqti", null=True, blank=True)
    min_nights = models.PositiveSmallIntegerField("Minimal kun", default=1)
    max_nights = models.PositiveSmallIntegerField("Maksimal kun", null=True, blank=True)
    class Meta:
        verbose_name = "Uy tafsiloti"
        verbose_name_plural = "Uy tafsilotlari"
    def clean(self):
        if self.max_nights and self.max_nights < self.min_nights:
            raise ValidationError({"max_nights": "Maksimal kun minimal kundan kam bo'lmasligi kerak."})


class CarDetails(models.Model):
    TRANSMISSION_CHOICES = (("manual", "Mexanika"), ("automatic", "Avtomat"), ("robot", "Robot"), ("variator", "Variator"))
    FUEL_CHOICES = (("petrol", "Benzin"), ("diesel", "Dizel"), ("hybrid", "Gibrid"), ("electric", "Elektr"))
    listing = models.OneToOneField(Listing, on_delete=models.CASCADE, related_name="car_details", verbose_name="E'lon")
    brand = models.ForeignKey(CarBrand, on_delete=models.PROTECT, verbose_name="Marka")
    model = models.CharField("Model", max_length=100)
    year = models.PositiveSmallIntegerField("Yil")
    transmission = models.CharField("Transmissiya", max_length=20, choices=TRANSMISSION_CHOICES)
    fuel = models.CharField("Yoqilg'i", max_length=20, choices=FUEL_CHOICES)
    seats = models.PositiveSmallIntegerField("O'rindiqlar", default=5)
    doors = models.PositiveSmallIntegerField("Eshiklar", default=5)
    color = models.CharField("Rang", max_length=50, blank=True)
    engine = models.CharField("Dvigatel", max_length=100, blank=True)
    daily_distance_limit = models.PositiveIntegerField("Kunlik masofa limiti (km)", null=True, blank=True)
    with_driver = models.BooleanField("Haydovchi bilan", default=False)
    deposit = models.PositiveIntegerField("Depozit", default=0)
    min_age = models.PositiveSmallIntegerField("Minimal haydovchi yoshi", default=21)
    class Meta:
        verbose_name = "Avto tafsiloti"
        verbose_name_plural = "Avto tafsilotlari"


class HouseManager(models.Manager):
    def get_queryset(self):
        return super().get_queryset().filter(kind="house")


class CarManager(models.Manager):
    def get_queryset(self):
        return super().get_queryset().filter(kind="car")


class House(Listing):
    objects = HouseManager()
    class Meta:
        proxy = True
        verbose_name = "Uy"
        verbose_name_plural = "Uylar"


class Car(Listing):
    objects = CarManager()
    class Meta:
        proxy = True
        verbose_name = "Avtomobil"
        verbose_name_plural = "Avtomobillar"


class SeasonalPrice(models.Model):
    listing = models.ForeignKey(Listing, on_delete=models.CASCADE, related_name="seasonal_prices", verbose_name="E'lon")
    date_from = models.DateField("Boshlanish")
    date_to = models.DateField("Tugash")
    price_per_day = models.PositiveIntegerField("Kunlik narx")
    class Meta:
        ordering = ["date_from"]
        verbose_name = "Mavsumiy narx"
        verbose_name_plural = "Mavsumiy narxlar"
    def clean(self):
        if self.date_to < self.date_from:
            raise ValidationError({"date_to": "Tugash sanasi boshlanishdan oldin bo'lishi mumkin emas."})
    def __str__(self):
        return f"{self.listing.title}: {self.price_per_day}"


class Review(models.Model):
    listing = models.ForeignKey(Listing, on_delete=models.CASCADE, related_name="reviews", verbose_name="E'lon")
    booking = models.OneToOneField(Booking, on_delete=models.CASCADE, related_name="review", verbose_name="Buyurtma")
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="renthub_reviews", verbose_name="Foydalanuvchi")
    rating = models.PositiveSmallIntegerField("Baho")
    comment = models.TextField("Sharh", blank=True)
    created = models.DateTimeField(auto_now_add=True)
    class Meta:
        ordering = ["-created"]
        verbose_name = "Sharh"
        verbose_name_plural = "Sharhlar"
    def clean(self):
        if not 1 <= self.rating <= 5:
            raise ValidationError({"rating": "Baho 1 dan 5 gacha bo'lishi kerak."})
        if self.booking.status != "confirmed" or self.booking.date_to >= date.today():
            raise ValidationError("Sharh faqat tugagan tasdiqlangan buyurtmadan keyin qoldiriladi.")
    def __str__(self):
        return f"{self.listing.title}: {self.rating}/5"


class Favorite(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="renthub_favorites", verbose_name="Foydalanuvchi")
    listing = models.ForeignKey(Listing, on_delete=models.CASCADE, related_name="favorited_by", verbose_name="E'lon")
    created = models.DateTimeField(auto_now_add=True)
    class Meta:
        unique_together = ("user", "listing")
        ordering = ["-created"]
        verbose_name = "Sevimli"
        verbose_name_plural = "Sevimlilar"
