import csv
import json
from datetime import timedelta

from django.contrib import admin
from django.core.cache import cache
from django.db import models
from django.http import HttpResponse
from django.utils.html import format_html
from django.utils import timezone
from django.urls import reverse
from unfold.admin import ModelAdmin, TabularInline
from unfold.decorators import action, display

from .models import (
    Amenity, Booking, Car, CarBrand, CarDetails, Category, City, Client,
    House, HouseDetails, Listing, ListingAttribute, NewBooking,
    PaymentMethod, Photo, Region, Review, SeasonalPrice, SiteSettings,
)

admin.site.site_header = "RentHub boshqaruv paneli"
admin.site.site_title = "RentHub"
admin.site.index_title = "Hamma ishni shu yerdan boshqaring"
admin.site.index_template = "admin/index.html"


class RentHubAdminMixin:
    list_fullwidth = True
    list_disable_select_all = False
    list_filter_submit = True
    list_horizontal_scrollbar_top = True
    list_per_page = 25
    change_form_show_cancel_button = True
    change_form_before_template = "rent_admin/change_summary.html"
    list_before_template = "rent_admin/list_summary.html"
    compressed_fields = True

    def changelist_view(self, request, extra_context=None):
        extra_context = extra_context or {}
        extra_context.setdefault("renthub_summary", self._get_changelist_summary(request))
        return super().changelist_view(request, extra_context=extra_context)

    def _get_changelist_summary(self, request):
        queryset = self.get_queryset(request)
        total = queryset.count()
        field_names = {field.name for field in queryset.model._meta.get_fields()}
        active = queryset.filter(is_active=True).count() if "is_active" in field_names else None
        unseen = queryset.filter(is_seen=False).count() if "is_seen" in field_names else None
        if unseen is not None:
            return f"{total} ta yozuv · {unseen} tasi e'tibor talab qiladi"
        if active is not None:
            return f"{total} ta yozuv · {active} tasi faol"
        return f"{total} ta yozuv"


def unseen_client_count(request):
    return Client.objects.filter(is_seen=False).count()


class PhotoInline(TabularInline):
    model = Photo
    extra = 6
    fields = ("area", "room_name", "image", "url", "caption", "order", "preview")
    readonly_fields = ("preview",)

    @display(description="Ko'rinish")
    def preview(self, obj):
        if not obj.pk:
            return "-"
        src = obj.thumbnail.url if obj.thumbnail else obj.src
        return format_html('<img src="{}" style="height:56px;border-radius:8px;object-fit:cover">', src) if src else "-"


class ListingAttributeInline(TabularInline):
    model = ListingAttribute
    extra = 2
    fields = ("name", "value", "icon")


class HouseDetailsInline(TabularInline):
    model = HouseDetails
    extra = 1
    max_num = 1


class CarDetailsInline(TabularInline):
    model = CarDetails
    extra = 1
    max_num = 1


class SeasonalPriceInline(TabularInline):
    model = SeasonalPrice
    extra = 1
    fields = ("date_from", "date_to", "price_per_day")


@admin.register(Region)
class RegionAdmin(RentHubAdminMixin, ModelAdmin):
    list_display = ("name", "is_active")
    list_filter = ("is_active",)
    search_fields = ("name",)


@admin.register(City)
class CityAdmin(RentHubAdminMixin, ModelAdmin):
    list_display = ("name", "region", "is_active")
    list_filter = ("region", "is_active")
    search_fields = ("name", "region__name")
    autocomplete_fields = ("region",)


@admin.register(Category)
class CategoryAdmin(RentHubAdminMixin, ModelAdmin):
    list_display = ("name_uz", "kind", "slug", "is_active")
    list_filter = ("kind", "is_active")
    search_fields = ("name_uz", "name_ru", "name_en", "slug")
    prepopulated_fields = {"slug": ("name_uz",)}


@admin.register(Amenity)
class AmenityAdmin(RentHubAdminMixin, ModelAdmin):
    list_display = ("name_uz", "kind", "icon")
    list_filter = ("kind",)
    search_fields = ("name_uz", "name_ru", "name_en")


@admin.register(CarBrand)
class CarBrandAdmin(RentHubAdminMixin, ModelAdmin):
    list_display = ("name", "logo_preview")
    search_fields = ("name",)

    @display(description="Logo")
    def logo_preview(self, obj):
        return format_html('<img src="{}" style="height:36px">', obj.logo.url) if obj.logo else "-"


class ListingBaseAdmin(RentHubAdminMixin, ModelAdmin):
    list_display = ("thumb", "title", "city", "category", "price_per_day", "is_featured", "is_active")
    list_editable = ("is_featured", "is_active")
    list_filter = ("is_active", "is_featured", "region", "city", "category")
    search_fields = ("title", "description", "city__name", "region__name")
    autocomplete_fields = ("region", "city", "category")
    filter_horizontal = ("amenities",)
    inlines = [ListingAttributeInline, PhotoInline, SeasonalPriceInline]

    fieldsets = (
        ("Asosiy ma'lumot", {"fields": ("title", "category", "region", "city", "price_per_day", "description")}),
        ("Joylashuv va media", {"fields": ("panorama_360", "is_featured", "is_active")}),
        ("Qulayliklar", {"fields": ("amenities",)}),
    )

    @display(description="Rasm")
    def thumb(self, obj):
        photo = obj.photos.first()
        if photo:
            src = photo.thumbnail.url if photo.thumbnail else photo.src
            if src:
                return format_html('<img src="{}" style="height:44px;border-radius:8px">', src)
        return "-"


@admin.register(House)
class HouseAdmin(ListingBaseAdmin):
    list_filter = ("is_active", "is_featured", "region", "city", "category")
    inlines = [HouseDetailsInline, ListingAttributeInline, PhotoInline, SeasonalPriceInline]
    def get_queryset(self, request):
        return super().get_queryset(request).filter(kind="house")
    def save_model(self, request, obj, form, change):
        obj.kind = "house"
        super().save_model(request, obj, form, change)
    def get_fieldsets(self, request, obj=None):
        return (("Uy e'loni", {"fields": ("title", "category", "region", "city", "price_per_day", "description", "panorama_360", "amenities", "is_featured", "is_active")}),)


@admin.register(Car)
class CarAdmin(ListingBaseAdmin):
    list_filter = ("is_active", "is_featured", "region", "city", "category")
    inlines = [CarDetailsInline, ListingAttributeInline, PhotoInline, SeasonalPriceInline]
    def get_queryset(self, request):
        return super().get_queryset(request).filter(kind="car")
    def save_model(self, request, obj, form, change):
        obj.kind = "car"
        super().save_model(request, obj, form, change)
    def get_fieldsets(self, request, obj=None):
        return (("Avtomobil e'loni", {"fields": ("title", "category", "region", "city", "price_per_day", "description", "panorama_360", "amenities", "is_featured", "is_active")}),)


@admin.register(Listing)
class ListingAdmin(ListingBaseAdmin):
    def has_add_permission(self, request):
        return False
    def has_change_permission(self, request, obj=None):
        return obj is not None
    def get_queryset(self, request):
        return super().get_queryset(request)


class BookingAdminBase(RentHubAdminMixin, ModelAdmin):
    list_display = ("number", "name", "phone", "listing_preview", "date_from", "date_to", "total",
                    "payment_method", "payment_status_badge", "status_badge", "created")
    list_filter = (
        "status",
        "payment_status",
        "payment_method",
        "listing__kind",
        ("date_from", admin.DateFieldListFilter),
        ("date_to", admin.DateFieldListFilter),
    )
    search_fields = ("number", "name", "phone")
    date_hierarchy = "date_from"
    readonly_fields = ("number", "access_token", "created", "listing_preview", "receipt_preview")
    actions = ["confirm", "cancel", "mark_paid", "complete", "export_csv"]
    fieldsets = (
        ("Buyurtma", {"fields": ("number", "access_token", "listing", "listing_preview", "name", "phone", "email")}),
        ("Ijara sanalari", {"fields": ("date_from", "date_to", "status", "is_seen")}),
        ("To'lov", {"fields": ("total", "payment_method", "payment_account", "payment_status", "paid_amount", "payment_deadline", "receipt", "receipt_preview")}),
        ("Izohlar", {"fields": ("note", "admin_note")}),
        ("Vaqt", {"fields": ("created",)}),
    )

    @display(description="E'lon")
    def listing_preview(self, obj):
        photo = obj.listing.photos.first()
        if not photo:
            return obj.listing.title
        src = photo.thumbnail.url if photo.thumbnail else photo.src
        if not src:
            return obj.listing.title
        return format_html(
            '<span style="display:flex;align-items:center;gap:8px"><img src="{}" style="height:40px;width:56px;object-fit:cover;border-radius:6px">{} </span>',
            src,
            obj.listing.title,
        )

    @display(description="Chek")
    def receipt_preview(self, obj):
        if not obj.receipt:
            return "-"
        return format_html('<a href="{}" target="_blank"><img src="{}" style="max-height:180px;max-width:280px"></a>', obj.receipt.url, obj.receipt.url)

    @display(description="To'lov holati")
    def payment_status_badge(self, obj):
        tone = {
            "paid": "green",
            "awaiting_confirmation": "yellow",
            "refunded": "gray",
        }.get(obj.payment_status, "red")
        label = "Tasdiqlang" if obj.payment_status == "awaiting_confirmation" else obj.get_payment_status_display()
        return format_html('<span class="renthub-badge renthub-badge--{}">{}</span>', tone, label)

    @display(description="Buyurtma holati")
    def status_badge(self, obj):
        tone = {
            "new": "blue",
            "confirmed": "green",
            "in_progress": "yellow",
            "completed": "gray",
            "cancelled": "red",
        }.get(obj.status, "gray")
        return format_html('<span class="renthub-badge renthub-badge--{}">{}</span>', tone, obj.get_status_display())

    @action(description="Tanlanganlarni tasdiqlash")
    def confirm(self, request, queryset):
        count = 0
        for booking in queryset:
            if not booking.conflicts():
                booking.status = "confirmed"
                booking.save(update_fields=["status"])
                count += 1
        self.message_user(request, f"{count} ta buyurtma tasdiqlandi (sanasi kesishganlari o'tkazib yuborildi).")

    @action(description="Tanlanganlarni bekor qilish")
    def cancel(self, request, queryset):
        queryset.update(status="cancelled")

    @action(description="To'lov qabul qilindi")
    def mark_paid(self, request, queryset):
        updated = 0
        for booking in queryset:
            booking.payment_status = "paid"
            if not booking.paid_amount:
                booking.paid_amount = booking.total
            booking.save(update_fields=["payment_status", "paid_amount"])
            updated += 1
        self.message_user(request, f"{updated} ta buyurtmada to'lov qabul qilindi.")

    @action(description="Yakunlangan deb belgilash")
    def complete(self, request, queryset):
        updated = queryset.exclude(status="cancelled").update(status="completed")
        self.message_user(request, f"{updated} ta buyurtma yakunlandi.")

    @action(description="CSV eksport")
    def export_csv(self, request, queryset):
        response = HttpResponse(content_type="text/csv; charset=utf-8")
        response["Content-Disposition"] = 'attachment; filename="renthub-orders.csv"'
        response.write("\ufeff")
        writer = csv.writer(response)
        writer.writerow(["Buyurtma", "Mijoz", "Telefon", "E'lon", "Boshlanish", "Tugash", "Jami", "To'lov usuli", "To'lov holati", "Holat"])
        for booking in queryset.select_related("listing"):
            writer.writerow([
                booking.number, booking.name, booking.phone, booking.listing.title,
                booking.date_from, booking.date_to, booking.total,
                booking.get_payment_method_display(), booking.get_payment_status_display(),
                booking.get_status_display(),
            ])
        return response


def unseen_booking_count(request):
    return Booking.objects.filter(is_seen=False).count()


def dashboard_callback(request, context):
    today = timezone.localdate()
    month_start = today.replace(day=1)
    booking_fingerprint = Booking.objects.aggregate(
        total=models.Count("id"),
        latest=models.Max("created"),
        new_count=models.Count("id", filter=models.Q(status="new")),
        waiting_count=models.Count(
            "id",
            filter=models.Q(payment_status__in=("unpaid", "awaiting_confirmation")),
        ),
    )
    client_count = Client.objects.filter(status="new").count()
    listing_count = Listing.objects.count()
    latest = booking_fingerprint["latest"]
    latest_key = latest.strftime("%Y%m%d%H%M%S%f") if latest else "0"
    cache_key = (
        "renthub:admin-dashboard:v2:"
        f"{today}:{booking_fingerprint['total']}:{latest_key}:"
        f"{booking_fingerprint['new_count']}:{booking_fingerprint['waiting_count']}:"
        f"{client_count}:{listing_count}"
    )
    cached = cache.get(cache_key)
    if cached is not None:
        context.update(cached)
        return context

    ninety_days_start = today - timedelta(days=90)
    active_statuses = ("confirmed", "in_progress", "completed")

    waiting_payment = Booking.objects.filter(
        payment_status__in=("unpaid", "awaiting_confirmation")
    ).count()
    unconfirmed = Booking.objects.filter(status="new").count()
    moderation_pending = Listing.objects.filter(is_active=False).count()
    unanswered_clients = Client.objects.filter(status="new").count()

    monthly_paid = (
        Booking.objects.filter(
            payment_status="paid",
            created__date__gte=month_start,
            created__date__lte=today,
        ).aggregate(total=models.Sum("paid_amount"))["total"]
        or 0
    )
    new_today = Booking.objects.filter(status="new", created__date=today).count()

    listings = list(
        Listing.objects.select_related("city", "region").filter(is_active=True).values(
            "id", "title", "kind", "price_per_day", "city__name", "region__name"
        )
    )
    listing_ids = [listing["id"] for listing in listings]

    recent_bookings = list(
        Booking.objects.filter(
            listing_id__in=listing_ids,
            status__in=active_statuses,
            date_to__gte=ninety_days_start,
            date_from__lte=today,
        ).values("listing_id", "date_from", "date_to", "total", "paid_amount")
    )

    booked_nights = {}
    listing_revenue = {}
    for booking in recent_bookings:
        listing_id = booking["listing_id"]
        start = max(booking["date_from"], ninety_days_start)
        end = min(booking["date_to"], today)
        nights = max((end - start).days, 0)
        booked_nights[listing_id] = booked_nights.get(listing_id, 0) + nights
        listing_revenue[listing_id] = listing_revenue.get(listing_id, 0) + (
            booking["paid_amount"] or booking["total"] or 0
        )

    chart_points = []
    for listing in listings:
        listing_id = listing["id"]
        occupancy = min(
            round(booked_nights.get(listing_id, 0) / 90 * 100, 1),
            100,
        )
        revenue = listing_revenue.get(listing_id, 0)
        chart_points.append({
            "name": listing["title"],
            "x": listing["price_per_day"],
            "y": occupancy,
            "r": max(round((revenue or 1) / 100000), 4),
            "kind": listing["kind"],
            "revenue": revenue,
        })

    month_rows = list(
        Booking.objects.filter(created__date__gte=month_start, created__date__lte=today)
        .values("listing_id")
        .annotate(
            revenue=models.Sum("paid_amount", filter=models.Q(payment_status="paid")),
            total_count=models.Count("id"),
            cancelled_count=models.Count("id", filter=models.Q(status="cancelled")),
        )
    )
    month_map = {row["listing_id"]: row for row in month_rows}

    monthly_listings = list(
        Listing.objects.filter(id__in=[row["listing_id"] for row in month_rows])
        .select_related("city", "region")
        .values("id", "title", "kind", "city__name", "region__name", "is_active")
    )
    durations = {}
    duration_rows = Booking.objects.filter(
        listing_id__in=[listing["id"] for listing in monthly_listings],
        created__date__gte=month_start,
        created__date__lte=today,
    ).values("listing_id", "date_from", "date_to")
    for booking in duration_rows:
        durations.setdefault(booking["listing_id"], []).append(
            max((booking["date_to"] - booking["date_from"]).days, 0)
        )

    table_rows = []
    for listing in monthly_listings:
        listing_id = listing["id"]
        month = month_map[listing_id]
        duration_values = durations.get(listing_id, [])
        average_duration = (
            round(sum(duration_values) / len(duration_values), 1)
            if duration_values
            else 0
        )
        booked = booked_nights.get(listing_id, 0)
        occupancy = min(round(booked / 90 * 100, 1), 100)
        cancel_percentage = (
            round(month["cancelled_count"] / month["total_count"] * 100, 1)
            if month["total_count"]
            else 0
        )
        table_rows.append({
            "id": listing_id,
            "name": listing["title"],
            "kind": "Uy" if listing["kind"] == "house" else "Avtomobil",
            "place": listing["city__name"] or listing["region__name"] or "Joy ko'rsatilmagan",
            "revenue": month["revenue"] or 0,
            "occupancy": occupancy,
            "average_duration": average_duration,
            "cancel_percentage": cancel_percentage,
            "status": "Faol" if listing["is_active"] else "Arxiv",
        })
    table_rows.sort(key=lambda row: row["revenue"], reverse=True)

    dashboard = {
        "booking_dashboard": {
            "new_today": new_today,
            "waiting_payment": waiting_payment,
            "monthly_revenue": monthly_paid,
        },
        "dashboard_attention": [
            {
                "icon": "payments",
                "tone": "yellow",
                "title": "To'lov kutilmoqda",
                "count": waiting_payment,
                "reason": "Tasdiqlash yoki to'lovni tekshirish kerak",
                "url": reverse("admin:rent_booking_changelist") + "?payment_status__in=unpaid,awaiting_confirmation",
            },
            {
                "icon": "notifications",
                "tone": "blue",
                "title": "Tasdiqlanmagan yangi buyurtmalar",
                "count": unconfirmed,
                "reason": "Bandlikni tasdiqlash kerak",
                "url": reverse("admin:rent_newbooking_changelist"),
            },
            {
                "icon": "gavel",
                "tone": "red",
                "title": "Moderatsiya kutayotgan e'lonlar",
                "count": moderation_pending,
                "reason": "Nofaol yoki tekshiruv kutayotgan e'lonlar",
                "url": reverse("admin:rent_listing_changelist") + "?is_active__exact=0",
            },
            {
                "icon": "forum",
                "tone": "green",
                "title": "Javobsiz mijoz xabarlari",
                "count": unanswered_clients,
                "reason": "Mijoz bilan bog'lanish kerak",
                "url": reverse("admin:rent_client_changelist") + "?status__exact=new",
            },
        ],
        "dashboard_chart": chart_points,
        "dashboard_chart_json": json.dumps(chart_points, ensure_ascii=False),
        "dashboard_table": table_rows,
        "dashboard_period": f"{month_start.strftime('%d.%m')} — {today.strftime('%d.%m.%Y')}",
    }
    cache.set(cache_key, dashboard, 60)
    context.update(dashboard)
    return context


@admin.register(Booking)
class AllBookingAdmin(BookingAdminBase):
    pass


@admin.register(NewBooking)
class NewBookingAdmin(BookingAdminBase):
    def change_view(self, request, object_id, form_url="", extra_context=None):
        response = super().change_view(request, object_id, form_url, extra_context)
        if request.method == "GET":
            Booking.objects.filter(pk=object_id, is_seen=False).update(is_seen=True)
        return response


@admin.register(PaymentMethod)
class PaymentMethodAdmin(RentHubAdminMixin, ModelAdmin):
    list_display = ("label", "type", "bank_name", "is_active", "order")
    list_filter = ("type", "is_active")
    search_fields = ("label", "bank_name", "holder_name", "card_number")
    list_editable = ("is_active", "order")
    fieldsets = (
        ("To'lov usuli", {"fields": ("type", "label", "is_active", "order")}),
        ("Qabul qiluvchi rekvizitlari", {"fields": ("card_number", "holder_name", "bank_name")}),
        ("Onlayn to'lov", {"fields": ("payment_link", "instructions")}),
    )


@admin.register(Review)
class ReviewAdmin(RentHubAdminMixin, ModelAdmin):
    list_display = ("listing", "user", "rating", "created")
    list_filter = ("rating",)
    search_fields = ("listing__title", "comment", "user__username")


@admin.register(Client)
class ClientAdmin(RentHubAdminMixin, ModelAdmin):
    list_display = ("name", "phone", "interest", "status_badge", "created")
    list_filter = ("status", "interest", ("created", admin.DateFieldListFilter))
    search_fields = ("name", "phone")
    date_hierarchy = "created"
    readonly_fields = ("name", "phone", "email", "interest", "message", "created")
    fields = ("name", "phone", "email", "interest", "message", "status", "admin_note", "created")
    actions = ("mark_contacted", "mark_closed", "export_clients")

    @display(description="Holat")
    def status_badge(self, obj):
        tone = {"new": "red", "contacted": "yellow", "closed": "green"}[obj.status]
        return format_html('<span class="renthub-badge renthub-badge--{}">{}</span>', tone, obj.get_status_display())

    def get_readonly_fields(self, request, obj=None):
        if obj:
            return ("name", "phone", "email", "interest", "message", "created")
        return ("created",)

    def change_view(self, request, object_id, form_url="", extra_context=None):
        response = super().change_view(request, object_id, form_url, extra_context)
        if request.method == "GET":
            Client.objects.filter(pk=object_id, is_seen=False).update(is_seen=True)
        return response

    @action(description="Bog'lanildi")
    def mark_contacted(self, request, queryset):
        queryset.update(status="contacted")

    @action(description="Yopildi")
    def mark_closed(self, request, queryset):
        queryset.update(status="closed")

    @action(description="CSV eksport")
    def export_clients(self, request, queryset):
        response = HttpResponse(content_type="text/csv")
        response["Content-Disposition"] = "attachment; filename=mijozlar.csv"
        writer = csv.writer(response)
        writer.writerow(["Ism", "Telefon", "Email", "Qiziqish", "Xabar", "Holat", "Sana"])
        for client in queryset:
            writer.writerow([
                client.name, client.phone, client.email, client.get_interest_display(),
                client.message, client.get_status_display(), client.created,
            ])
        return response


@admin.register(SiteSettings)
class SettingsAdmin(RentHubAdminMixin, ModelAdmin):
    def has_add_permission(self, request):
        return not SiteSettings.objects.exists()
    def has_delete_permission(self, request, obj=None):
        return False
