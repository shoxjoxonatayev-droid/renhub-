from datetime import date, timedelta

from django.core.management.base import BaseCommand
from django.contrib.auth.models import User

from rent.models import (
    Amenity, Booking, CarBrand, Category, City, Listing, ListingAttribute,
    HouseDetails, CarDetails, PaymentMethod, Photo, Region, SiteSettings,
)


def unsplash(photo_id):
    return f"https://images.unsplash.com/{photo_id}?auto=format&fit=crop&w=1600&q=70"


HOUSE_PHOTOS = (
    "photo-1512917774080-9991f1c4c750",
    "photo-1564013799919-ab600027ffc6",
    "photo-1600585154340-be6161a56a0c",
)
HOUSE_IN_PHOTOS = (
    "photo-1502672260266-1c1ef2d93688",
    "photo-1555041469-a586c61ea9bc",
    "photo-1616594039964-ae9021a400a0",
)
CAR_PHOTOS = (
    "photo-1583121274602-3e2820c69888",
    "photo-1503376780353-7e6692767b70",
    "photo-1492144534655-ae79c964c9d7",
)
CAR_IN_PHOTOS = (
    "photo-1533473359331-0135ef1b58bf",
    "photo-1485463611174-f302f6a5c1c9",
    "photo-1493238792000-8113da705763",
)


class Command(BaseCommand):
    def handle(self, *args, **options):
        SiteSettings.objects.update_or_create(
            pk=1,
            defaults={
                "houses_banner_url": "/static/banners/houses.webp",
                "cars_banner_url": "/static/banners/cars.webp",
                "contact_banner_url": "/static/banners/contact.webp",
                "hero_url": unsplash(HOUSE_PHOTOS[0]),
            },
        )
        if not User.objects.filter(is_superuser=True).exists():
            User.objects.create_superuser("admin", "", "admin12345")

        region_names = ("Toshkent", "Samarqand", "Buxoro", "Xorazm", "Farg'ona", "Andijon", "Qashqadaryo", "Surxondaryo")
        regions = {}
        for name in region_names:
            regions[name], _ = Region.objects.get_or_create(name=name)

        city_names = (
            ("Toshkent", ("Toshkent", "Chirchiq", "Angren")),
            ("Samarqand", ("Samarqand", "Kattaqo'rg'on")),
            ("Buxoro", ("Buxoro", "Kogon")),
            ("Xorazm", ("Urganch", "Xiva")),
            ("Farg'ona", ("Farg'ona", "Qo'qon", "Marg'ilon")),
            ("Andijon", ("Andijon", "Xonobod", "Asaka")),
            ("Qashqadaryo", ("Qarshi", "Shahrisabz")),
            ("Surxondaryo", ("Termiz", "Denov")),
        )
        cities = []
        for region_name, names in city_names:
            for name in names:
                city, _ = City.objects.get_or_create(region=regions[region_name], name=name)
                cities.append(city)

        house_category, _ = Category.objects.get_or_create(
            slug="uy",
            defaults={"name_uz": "Uy / dala hovli", "name_ru": "Дом / дача", "name_en": "House / villa", "kind": "house"},
        )
        car_category, _ = Category.objects.get_or_create(
            slug="avtomobil",
            defaults={"name_uz": "Avtomobil", "name_ru": "Автомобиль", "name_en": "Car", "kind": "car"},
        )
        category_data = (
            ("villa", "Villa", "Вилла", "Villa", "house"),
            ("kvartira", "Kvartira", "Квартира", "Apartment", "house"),
            ("dala-hovli", "Dala hovli", "Дачный дом", "Cottage", "house"),
            ("sedan", "Sedan", "Седан", "Sedan", "car"),
            ("suv", "SUV", "Внедорожник", "SUV", "car"),
            ("premium", "Premium", "Премиум", "Premium", "car"),
        )
        for slug, uz, ru, en, kind in category_data:
            Category.objects.get_or_create(
                slug=slug,
                defaults={"name_uz": uz, "name_ru": ru, "name_en": en, "kind": kind},
            )

        amenity_data = (
            ("wifi", "Wi-Fi", "Wi-Fi", "Wi-Fi", "both", "wifi"),
            ("parking", "Avtoturargoh", "Парковка", "Parking", "both", "car"),
            ("basseyn", "Basseyn", "Бассейн", "Pool", "house", "waves"),
            ("mangal", "Mangal", "Мангал", "Barbecue", "house", "flame"),
            ("konditsioner", "Konditsioner", "Кондиционер", "Air conditioning", "house", "snowflake"),
            ("gps", "GPS navigatsiya", "GPS навигация", "GPS navigation", "car", "navigation"),
        )
        for slug, uz, ru, en, kind, icon in amenity_data:
            amenity, _ = Amenity.objects.get_or_create(
                name_uz=uz,
                defaults={"name_ru": ru, "name_en": en, "kind": kind, "icon": icon},
            )

        brands = ("Chevrolet", "Kia", "Hyundai", "Toyota", "Mercedes-Benz", "BMW")
        brand_objects = {}
        for name in brands:
            brand_objects[name], _ = CarBrand.objects.get_or_create(name=name)

        PaymentMethod.objects.get_or_create(
            label="TEST - Humo (soxta rekvizit)",
            defaults={
                "type": "card",
                "card_number": "TEST-0000-0000-0001",
                "holder_name": "TEST USER",
                "bank_name": "TEST BANK",
                "instructions": "Faqat namoyish uchun. Haqiqiy to'lov qilmang.",
                "is_active": True,
            },
        )
        PaymentMethod.objects.get_or_create(
            label="TEST - Click (soxta havola)",
            defaults={
                "type": "click",
                "payment_link": "https://example.invalid/test-payment",
                "instructions": "Faqat namoyish uchun. Haqiqiy to'lov qilmang.",
                "is_active": True,
                "order": 1,
            },
        )

        existing_houses = Listing.objects.filter(kind="house").count()
        if existing_houses < 12:
            for index in range(existing_houses, 12):
                city = cities[index % len(cities)]
                listing = Listing.objects.create(
                    kind="house",
                    title=f"{house_category.name_uz} #{index + 1}",
                    city=city,
                    region=city.region,
                    category=house_category,
                    price_per_day=350000 + index * 75000,
                    description="Toza, qulay va oilaviy dam olish uchun tayyor e'lon.",
                    is_featured=index in (0, 3, 7),
                    is_active=True,
                )
                HouseDetails.objects.create(
                    listing=listing,
                    rooms=2 + (index % 4),
                    bathrooms=1 + (index % 2),
                    guests=4 + (index % 5),
                    area=70 + index * 12,
                    floor=1 + (index % 5),
                    min_nights=1,
                    max_nights=30,
                )
                ListingAttribute.objects.get_or_create(listing=listing, name="Wi-Fi", value="Bor")
                ListingAttribute.objects.get_or_create(listing=listing, name="Mangal", value="Bor")
                for photo_index in range(3):
                    Photo.objects.create(
                        listing=listing,
                        area="out",
                        url=unsplash(HOUSE_PHOTOS[(index + photo_index) % len(HOUSE_PHOTOS)]),
                        order=photo_index,
                        caption="Tashqi ko'rinish",
                    )
                    Photo.objects.create(
                        listing=listing,
                        area="in",
                        url=unsplash(HOUSE_IN_PHOTOS[(index + photo_index) % len(HOUSE_IN_PHOTOS)]),
                        room_name=("Mehmonxona", "Yotoqxona", "Oshxona")[photo_index],
                        order=photo_index,
                        caption="Ichki makon",
                    )

        existing_cars = Listing.objects.filter(kind="car").count()
        car_models = (
            ("Chevrolet", "Malibu", "automatic", "petrol"),
            ("Kia", "K5", "automatic", "petrol"),
            ("Hyundai", "Sonata", "automatic", "petrol"),
            ("Toyota", "Camry", "automatic", "petrol"),
            ("Mercedes-Benz", "E-Class", "automatic", "diesel"),
            ("BMW", "X5", "automatic", "petrol"),
        )
        if existing_cars < 12:
            for index in range(existing_cars, 12):
                city = cities[index % len(cities)]
                brand, model, transmission, fuel = car_models[index % len(car_models)]
                listing = Listing.objects.create(
                    kind="car",
                    title=f"{brand} {model}",
                    city=city,
                    region=city.region,
                    category=car_category,
                    price_per_day=450000 + index * 100000,
                    description="Texnik jihatdan tayyor, toza va tezkor ijara avtomobili.",
                    is_featured=index in (0, 4, 8),
                    is_active=True,
                )
                CarDetails.objects.create(
                    listing=listing,
                    brand=brand_objects[brand],
                    model=model,
                    year=2020 + (index % 5),
                    transmission=transmission,
                    fuel=fuel,
                    seats=5 if index % 3 else 7,
                    doors=5,
                    deposit=500000,
                    daily_distance_limit=300,
                    min_age=21,
                )
                ListingAttribute.objects.get_or_create(listing=listing, name="Haydovchi", value="Haydovchisiz")
                ListingAttribute.objects.get_or_create(listing=listing, name="Depozit", value="500 000 so'm")
                for photo_index in range(3):
                    Photo.objects.create(
                        listing=listing,
                        area="out",
                        url=unsplash(CAR_PHOTOS[(index + photo_index) % len(CAR_PHOTOS)]),
                        order=photo_index,
                        caption="Tashqi ko'rinish",
                    )
                    Photo.objects.create(
                        listing=listing,
                        area="in",
                        url=unsplash(CAR_IN_PHOTOS[(index + photo_index) % len(CAR_IN_PHOTOS)]),
                        room_name="Salon",
                        order=photo_index,
                        caption="Ichki makon",
                    )

        if not Booking.objects.exists():
            booking_samples = (
                ("new", "cash", "unpaid", "Demo mijoz", "house"),
                ("confirmed", "card", "paid", "Test mijoz", "car"),
                ("new", "click", "awaiting_confirmation", "Chek tekshiruvi", "house"),
            )
            for index, (status, payment_method, payment_status, name, kind) in enumerate(booking_samples):
                listing = Listing.objects.filter(kind=kind).first()
                if listing is None:
                    continue
                start = date.today() + timedelta(days=14 + index * 3)
                total = listing.price_per_day * 2
                Booking.objects.create(
                    listing=listing,
                    name=name,
                    phone=f"+998 90 000 00 {index + 1:02d}",
                    date_from=start,
                    date_to=start + timedelta(days=2),
                    status=status,
                    payment_method=payment_method,
                    payment_status=payment_status,
                    paid_amount=total if payment_status == "paid" else 0,
                    total=total,
                    note="Demo buyurtma",
                )

        self.stdout.write(self.style.SUCCESS("RentHub demo ma'lumotlari tayyorlandi."))
