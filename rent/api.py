import re
import hashlib
import warnings
from datetime import date, timedelta

from django.db import transaction
from django.core.cache import cache
from django.utils import timezone
from django.utils.crypto import constant_time_compare
from PIL import Image, UnidentifiedImageError
from rest_framework import generics, serializers
from rest_framework.exceptions import NotFound, PermissionDenied, Throttled
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle, ScopedRateThrottle
from rest_framework.views import APIView

from .models import Booking, Client, Listing, PaymentMethod, Photo, SiteSettings
from .notifications import send_client_notification


MAX_RECEIPT_BYTES = 5 * 1024 * 1024
RECEIPT_FORMATS = {
    "jpg": "JPEG",
    "jpeg": "JPEG",
    "png": "PNG",
    "webp": "WEBP",
}


def get_site_settings():
    return SiteSettings.objects.first() or SiteSettings()


def payment_amount(total):
    percent = get_site_settings().prepayment_percent
    if percent == 0:
        return total
    return (total * percent + 99) // 100


def booking_amount_due(booking):
    amount = booking.total if booking.payment_method == "cash" else payment_amount(booking.total)
    return max(amount - booking.paid_amount, 0)


def payment_deadline(booking):
    if booking.payment_deadline:
        return booking.payment_deadline
    return booking.created + timedelta(hours=get_site_settings().payment_deadline_hours)


def payment_kind(payment_type):
    return payment_type if payment_type in ("card", "payme", "click") else "other"


class PhotoS(serializers.ModelSerializer):
    src = serializers.CharField(read_only=True)

    class Meta:
        model = Photo
        fields = ["id", "area", "caption", "src"]


class ListingS(serializers.ModelSerializer):
    kind_label = serializers.CharField(source="get_kind_display")
    cover = serializers.SerializerMethodField()
    city_name = serializers.CharField(source="city.name", read_only=True)
    region_name = serializers.CharField(source="region.name", read_only=True)

    def get_cover(self, obj):
        photo = obj.photos.filter(area="out").first() or obj.photos.first()
        return photo.src if photo else ""

    class Meta:
        model = Listing
        fields = ["id", "kind", "kind_label", "title", "city", "city_name", "region_name", "price_per_day", "is_featured", "cover", "created"]


class DetailS(ListingS):
    photos = PhotoS(many=True)
    busy = serializers.SerializerMethodField()
    info = serializers.SerializerMethodField()

    def get_busy(self, obj):
        bookings = obj.booking_set.filter(
            status__in=("confirmed", "in_progress"),
            date_to__gte=date.today(),
        )
        return [[str(booking.date_from), str(booking.date_to)] for booking in bookings]

    def get_info(self, obj):
        attributes = [[attribute.name, attribute.value] for attribute in obj.attributes.all()]
        if attributes:
            return attributes
        return [
            [key.strip(), value.strip()]
            for key, _, value in (
                line.partition(":") for line in obj.details.splitlines() if ":" in line
            )
        ]

    class Meta(ListingS.Meta):
        fields = ListingS.Meta.fields + ["description", "photos", "busy", "info"]


class PaymentMethodS(serializers.ModelSerializer):
    class Meta:
        model = PaymentMethod
        fields = [
            "id", "type", "label", "card_number", "holder_name", "bank_name",
            "payment_link", "instructions",
        ]


class BookingS(serializers.ModelSerializer):
    payment_method_id = serializers.PrimaryKeyRelatedField(
        queryset=PaymentMethod.objects.filter(is_active=True),
        required=False,
        allow_null=True,
        write_only=True,
    )
    payment_method = serializers.ChoiceField(
        choices=Booking.PAYMENT_METHODS,
        default="cash",
    )
    payment_details = serializers.SerializerMethodField()
    amount_due = serializers.SerializerMethodField()
    deadline_at = serializers.SerializerMethodField()

    class Meta:
        model = Booking
        fields = [
            "listing", "name", "phone", "email", "date_from", "date_to", "note",
            "payment_method", "payment_method_id", "total", "number", "access_token",
            "payment_status", "status", "payment_deadline", "deadline_at",
            "amount_due", "payment_details",
        ]
        read_only_fields = [
            "total", "number", "access_token", "payment_status", "status",
            "payment_deadline", "deadline_at", "amount_due", "payment_details",
        ]

    def validate(self, attrs):
        if attrs["date_from"] < date.today():
            raise serializers.ValidationError({"date_from": "O'tgan sanani tanlab bo'lmaydi."})
        if attrs["date_to"] <= attrs["date_from"]:
            raise serializers.ValidationError({"date_to": "Tugash sanasi boshlanishdan keyin bo'lsin."})
        if not attrs["listing"].is_active:
            raise serializers.ValidationError({"listing": "Bu e'lon mavjud emas."})

        method = attrs.get("payment_method", "cash")
        selected_method = attrs.get("payment_method_id")
        if method == "cash" and selected_method:
            raise serializers.ValidationError({"payment_method_id": "Naqd to'lovda to'lov usulini tanlamang."})
        if method != "cash" and selected_method is None:
            raise serializers.ValidationError({"payment_method_id": "Faol to'lov usulini tanlang."})
        if selected_method and payment_kind(selected_method.type) != method:
            raise serializers.ValidationError({"payment_method_id": "To'lov usuli tanlangan turga mos emas."})
        return attrs

    def create(self, validated_data):
        selected_method = validated_data.pop("payment_method_id", None)
        with transaction.atomic():
            booking = Booking(**validated_data)
            booking.payment_account = selected_method
            if booking.conflicts():
                raise serializers.ValidationError("Bu sanalar band. Boshqa sanani tanlang.")
            booking.total = (booking.date_to - booking.date_from).days * booking.listing.price_per_day
            booking.save()
            if booking.payment_method != "cash":
                booking.payment_deadline = timezone.now() + timedelta(
                    hours=get_site_settings().payment_deadline_hours
                )
                booking.save(update_fields=["payment_deadline"])
            return booking

    def get_payment_details(self, booking):
        if not booking.payment_account_id:
            return None
        return PaymentMethodS(booking.payment_account).data

    def get_amount_due(self, booking):
        return booking_amount_due(booking)

    def get_deadline_at(self, booking):
        return payment_deadline(booking).isoformat() if booking.payment_method != "cash" else None


class BookingStatusS(serializers.ModelSerializer):
    status_label = serializers.CharField(source="get_status_display")
    payment_status_label = serializers.CharField(source="get_payment_status_display")
    payment_method_label = serializers.CharField(source="get_payment_method_display")
    amount_due = serializers.SerializerMethodField()
    deadline_at = serializers.SerializerMethodField()
    payment_details = serializers.SerializerMethodField()

    class Meta:
        model = Booking
        fields = [
            "number", "status", "status_label", "payment_status", "payment_status_label",
            "payment_method", "payment_method_label", "date_from", "date_to", "total",
            "paid_amount", "amount_due", "deadline_at", "payment_details",
        ]

    def get_amount_due(self, booking):
        return booking_amount_due(booking)

    def get_deadline_at(self, booking):
        return payment_deadline(booking).isoformat() if booking.payment_method != "cash" else None

    def get_payment_details(self, booking):
        if not booking.payment_account_id:
            return None
        return PaymentMethodS(booking.payment_account).data


class OrderThrottleMixin:
    throttle_classes = [AnonRateThrottle, ScopedRateThrottle]
    throttle_scope = "orders"


class PhotoReceiptThrottleMixin(OrderThrottleMixin):
    throttle_scope = "receipts"


class PaymentMethods(APIView):
    def get(self, request):
        methods = PaymentMethod.objects.filter(is_active=True)
        return Response(PaymentMethodS(methods, many=True).data)


class BookingCreate(generics.CreateAPIView):
    serializer_class = BookingS


class OrderLookupS(serializers.Serializer):
    number = serializers.CharField(max_length=20)
    phone = serializers.CharField(max_length=30)


def normalized_phone(phone):
    return re.sub(r"\D", "", phone)


class OrderLookup(OrderThrottleMixin, APIView):
    throttle_scope = "order_lookup"

    def post(self, request):
        serializer = OrderLookupS(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            booking = Booking.objects.select_related("payment_account").get(
                number=serializer.validated_data["number"].strip().upper()
            )
        except Booking.DoesNotExist as error:
            raise NotFound("Buyurtma topilmadi.") from error
        if normalized_phone(booking.phone) != normalized_phone(serializer.validated_data["phone"]):
            raise NotFound("Buyurtma topilmadi.")
        return Response(BookingStatusS(booking).data)


def get_tokenized_order(number, request):
    try:
        booking = Booking.objects.select_related("payment_account").get(number=number)
    except Booking.DoesNotExist as error:
        raise NotFound("Buyurtma topilmadi.") from error
    token = request.query_params.get("token", "")
    if not token or not constant_time_compare(token, booking.access_token):
        raise NotFound("Buyurtma topilmadi.")
    return booking


class OrderDetail(OrderThrottleMixin, APIView):
    def get(self, request, number):
        booking = get_tokenized_order(number, request)
        return Response(BookingStatusS(booking).data)


class OrderReceipt(PhotoReceiptThrottleMixin, APIView):
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request, number):
        booking = get_tokenized_order(number, request)
        if booking.status in ("cancelled", "completed"):
            raise serializers.ValidationError("Bu buyurtma uchun chek yuklab bo'lmaydi.")
        if booking.payment_status in ("paid", "refunded"):
            raise serializers.ValidationError("Bu buyurtma uchun qo'shimcha chek kerak emas.")

        uploaded = request.FILES.get("receipt")
        if uploaded is None:
            raise serializers.ValidationError({"receipt": "Chek rasmini tanlang."})
        if uploaded.size > MAX_RECEIPT_BYTES:
            raise serializers.ValidationError({"receipt": "Rasm hajmi 5 MB dan oshmasligi kerak."})
        extension = uploaded.name.rsplit(".", 1)[-1].lower() if "." in uploaded.name else ""
        expected_format = RECEIPT_FORMATS.get(extension)
        if not expected_format:
            raise serializers.ValidationError({"receipt": "Faqat JPG, PNG yoki WebP rasm yuklang."})

        try:
            with warnings.catch_warnings():
                warnings.simplefilter("error", Image.DecompressionBombWarning)
                uploaded.seek(0)
                image = Image.open(uploaded)
                actual_format = image.format
                width, height = image.size
                if width * height > 25_000_000:
                    raise ValueError("Image dimensions exceed the allowed limit.")
                image.verify()
                uploaded.seek(0)
                with Image.open(uploaded) as decoded_image:
                    decoded_image.load()
        except (
            Image.DecompressionBombError,
            Image.DecompressionBombWarning,
            OSError,
            UnidentifiedImageError,
            ValueError,
        ) as error:
            raise serializers.ValidationError({"receipt": "Yuklangan fayl yaroqli rasm emas."}) from error
        finally:
            uploaded.seek(0)

        if actual_format != expected_format:
            raise serializers.ValidationError({"receipt": "Fayl kengaytmasi va rasm formati mos emas."})

        booking.receipt = uploaded
        booking.payment_status = "awaiting_confirmation"
        booking.save(update_fields=["receipt", "payment_status"])
        return Response({"detail": "Chek yuborildi va tasdiqlanishi kutilmoqda.", "payment_status": booking.payment_status})


class ListingList(generics.ListAPIView):
    serializer_class = ListingS

    def get_queryset(self):
        queryset = Listing.objects.filter(is_active=True)
        kind = self.request.query_params.get("kind")
        return queryset.filter(kind=kind) if kind else queryset


class ListingDetail(generics.RetrieveAPIView):
    serializer_class = DetailS
    queryset = Listing.objects.filter(is_active=True)


def normalize_client_phone(value):
    digits = re.sub(r"\D", "", str(value or ""))
    if digits.startswith("998") and len(digits) == 12:
        return "+" + digits
    if len(digits) == 9:
        return "+998" + digits
    raise serializers.ValidationError("Telefon raqamini to'g'ri kiriting.")


class ClientWriteSerializer(serializers.ModelSerializer):
    phone = serializers.CharField(max_length=30)
    honeypot = serializers.CharField(write_only=True, required=False, allow_blank=True)

    class Meta:
        model = Client
        fields = ["name", "phone", "email", "interest", "message", "honeypot"]

    def validate_name(self, value):
        value = value.strip()
        if len(value) < 2:
            raise serializers.ValidationError("Ism kamida 2 belgidan iborat bo'lishi kerak.")
        return value

    def validate_phone(self, value):
        return normalize_client_phone(value)

    def validate_message(self, value):
        value = value.strip()
        if len(value) < 3:
            raise serializers.ValidationError("Xabar kamida 3 belgidan iborat bo'lishi kerak.")
        if len(value) > 1000:
            raise serializers.ValidationError("Xabar 1000 belgidan oshmasligi kerak.")
        return value


class ClientWriteThrottle(AnonRateThrottle):
    rate = "5/hour"


class ClientCreate(APIView):
    throttle_classes = [ClientWriteThrottle]

    def throttled(self, request, wait):
        if wait is not None:
            wait_minutes = max(1, (int(wait) + 59) // 60)
            detail = f"Bir soatlik yuborish limitiga yetdingiz. Iltimos, taxminan {wait_minutes} daqiqadan keyin qayta urinib ko'ring."
        else:
            detail = "Yuborish limitiga yetdingiz. Iltimos, keyinroq qayta urinib ko'ring."
        raise Throttled(detail=detail, wait=wait)

    def post(self, request):
        serializer = ClientWriteSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=400)

        if serializer.validated_data.get("honeypot"):
            return Response({"detail": "Xabaringiz qabul qilindi."}, status=201)

        phone = serializer.validated_data["phone"]
        message = serializer.validated_data["message"]
        duplicate_key = f"client:duplicate:{phone}:{hashlib.sha256(message.encode('utf-8')).hexdigest()}"
        if cache.get(duplicate_key):
            return Response({"detail": "Bu xabar yaqinda yuborilgan."}, status=429)

        ip = request.META.get("HTTP_X_FORWARDED_FOR", "").split(",")[0].strip() or request.META.get("REMOTE_ADDR", "unknown")
        day_key = f"client:day:{ip}"
        day_count = cache.get(day_key, 0)
        if day_count >= 20:
            return Response({"detail": "Bugungi xabarlar limiti tugadi."}, status=429)

        client = Client.objects.create(
            name=serializer.validated_data["name"],
            phone=phone,
            email=serializer.validated_data.get("email", ""),
            interest=serializer.validated_data["interest"],
            message=message,
        )
        cache.set(duplicate_key, True, timeout=600)
        cache.set(day_key, day_count + 1, timeout=86400)

        try:
            send_client_notification(client)
        except Exception:
            pass
        return Response({"detail": "Rahmat, tez orada bog'lanamiz."}, status=201)


class SettingsView(APIView):
    def get(self, request):
        site_settings = get_site_settings()
        return Response({
            "name": site_settings.site_name,
            "title": site_settings.hero_title,
            "subtitle": site_settings.hero_subtitle,
            "hero": site_settings.hero,
            "phone": site_settings.phone,
            "telegram": site_settings.telegram,
            "instagram": site_settings.instagram,
            "address": site_settings.address,
            "work_hours": site_settings.work_hours,
            "page_background": site_settings.page_background_src,
            "houses_banner": site_settings.houses_banner_src,
            "cars_banner": site_settings.cars_banner_src,
            "contact_banner": site_settings.contact_banner_src,
        })
