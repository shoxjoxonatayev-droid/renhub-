import csv

from django.contrib import admin
from django.db import models
from django.http import HttpResponse
from django.utils.html import format_html
from django.utils import timezone
from unfold.admin import ModelAdmin, TabularInline

from .models import (
    Amenity, Booking, Car, CarBrand, CarDetails, Category, City, Client,
    Favorite, House, HouseDetails, Listing, ListingAttribute, NewBooking,
    PaymentMethod, Photo, Region, Review, SeasonalPrice, SiteSettings,
)

admin.site.site_header = "RentHub boshqaruv paneli"
admin.site.site_title = "RentHub"
admin.site.index_title = "Hamma ishni shu yerdan boshqaring"
admin.site.index_template = "rent_admin/index.html"


def unseen_client_count(request):
    return Client.objects.filter(is_seen=False).count()


class PhotoInline(TabularInline):
    model = Photo
    extra = 6
    fields = ("area", "room_name", "image", "url", "caption", "order", "preview")
    readonly_fields = ("preview",)

    @admin.display(description="Ko'rinish")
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
class RegionAdmin(ModelAdmin):
    list_display = ("name", "is_active")
    list_filter = ("is_active",)
    search_fields = ("name",)


@admin.register(City)
class CityAdmin(ModelAdmin):
    list_display = ("name", "region", "is_active")
    list_filter = ("region", "is_active")
    search_fields = ("name", "region__name")
    autocomplete_fields = ("region",)


@admin.register(Category)
class CategoryAdmin(ModelAdmin):
    list_display = ("name_uz", "kind", "slug", "is_active")
    list_filter = ("kind", "is_active")
    search_fields = ("name_uz", "name_ru", "name_en", "slug")
    prepopulated_fields = {"slug": ("name_uz",)}


@admin.register(Amenity)
class AmenityAdmin(ModelAdmin):
    list_display = ("name_uz", "kind", "icon")
    list_filter = ("kind",)
    search_fields = ("name_uz", "name_ru", "name_en")


@admin.register(CarBrand)
class CarBrandAdmin(ModelAdmin):
    list_display = ("name", "logo_preview")
    search_fields = ("name",)

    @admin.display(description="Logo")
    def logo_preview(self, obj):
        return format_html('<img src="{}" style="height:36px">', obj.logo.url) if obj.logo else "-"


class ListingBaseAdmin(ModelAdmin):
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

    @admin.display(description="Rasm")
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


class BookingAdminBase(ModelAdmin):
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

    @admin.display(description="E'lon")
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

    @admin.display(description="Chek")
    def receipt_preview(self, obj):
        if not obj.receipt:
            return "-"
        return format_html('<a href="{}" target="_blank"><img src="{}" style="max-height:180px;max-width:280px"></a>', obj.receipt.url, obj.receipt.url)

    @admin.display(description="To'lov holati")
    def payment_status_badge(self, obj):
        colors = {"paid": "#15803d", "awaiting_confirmation": "#b45309", "refunded": "#6b7280"}
        color = colors.get(obj.payment_status, "#b91c1c")
        return format_html('<span style="color:white;background:{};padding:3px 8px;border-radius:99px">{}</span>', color, obj.get_payment_status_display())

    @admin.display(description="Buyurtma holati")
    def status_badge(self, obj):
        colors = {"new": "#2563eb", "confirmed": "#15803d", "in_progress": "#b45309", "completed": "#475569", "cancelled": "#b91c1c"}
        color = colors.get(obj.status, "#475569")
        return format_html('<span style="color:white;background:{};padding:3px 8px;border-radius:99px">{}</span>', color, obj.get_status_display())

    @admin.action(description="Tanlanganlarni tasdiqlash")
    def confirm(self, request, queryset):
        count = 0
        for booking in queryset:
            if not booking.conflicts():
                booking.status = "confirmed"
                booking.save(update_fields=["status"])
                count += 1
        self.message_user(request, f"{count} ta buyurtma tasdiqlandi (sanasi kesishganlari o'tkazib yuborildi).")

    @admin.action(description="Tanlanganlarni bekor qilish")
    def cancel(self, request, queryset):
        queryset.update(status="cancelled")

    @admin.action(description="To'lov qabul qilindi")
    def mark_paid(self, request, queryset):
        updated = 0
        for booking in queryset:
            booking.payment_status = "paid"
            if not booking.paid_amount:
                booking.paid_amount = booking.total
            booking.save(update_fields=["payment_status", "paid_amount"])
            updated += 1
        self.message_user(request, f"{updated} ta buyurtmada to'lov qabul qilindi.")

    @admin.action(description="Yakunlangan deb belgilash")
    def complete(self, request, queryset):
        updated = queryset.exclude(status="cancelled").update(status="completed")
        self.message_user(request, f"{updated} ta buyurtma yakunlandi.")

    @admin.action(description="CSV eksport")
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
    context["booking_dashboard"] = {
        "new_today": Booking.objects.filter(status="new", created__date=today).count(),
        "waiting_payment": Booking.objects.filter(payment_status__in=("unpaid", "awaiting_confirmation")).count(),
        "monthly_revenue": Booking.objects.filter(
            payment_status="paid",
            created__date__gte=month_start,
            created__date__lte=today,
        ).aggregate(total=models.Sum("paid_amount"))["total"] or 0,
    }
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
class PaymentMethodAdmin(ModelAdmin):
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
class ReviewAdmin(ModelAdmin):
    list_display = ("listing", "user", "rating", "created")
    list_filter = ("rating",)
    search_fields = ("listing__title", "comment", "user__username")


@admin.register(Favorite)
class FavoriteAdmin(ModelAdmin):
    list_display = ("user", "listing", "created")


@admin.register(Client)
class ClientAdmin(ModelAdmin):
    list_display = ("name", "phone", "interest", "status_badge", "created")
    list_filter = ("status", "interest", ("created", admin.DateFieldListFilter))
    search_fields = ("name", "phone")
    date_hierarchy = "created"
    readonly_fields = ("name", "phone", "email", "interest", "message", "created")
    fields = ("name", "phone", "email", "interest", "message", "status", "admin_note", "created")
    actions = ("mark_contacted", "mark_closed", "export_clients")

    @admin.display(description="Holat")
    def status_badge(self, obj):
        colors = {"new": "#dc2626", "contacted": "#d97706", "closed": "#059669"}
        return format_html(
            '<span style="color:white;background:{};padding:3px 8px;border-radius:99px">{}</span>',
            colors[obj.status],
            obj.get_status_display(),
        )

    def get_readonly_fields(self, request, obj=None):
        if obj:
            return ("name", "phone", "email", "interest", "message", "created")
        return ("created",)

    def change_view(self, request, object_id, form_url="", extra_context=None):
        response = super().change_view(request, object_id, form_url, extra_context)
        if request.method == "GET":
            Client.objects.filter(pk=object_id, is_seen=False).update(is_seen=True)
        return response

    @admin.action(description="Bog'lanildi")
    def mark_contacted(self, request, queryset):
        queryset.update(status="contacted")

    @admin.action(description="Yopildi")
    def mark_closed(self, request, queryset):
        queryset.update(status="closed")

    @admin.action(description="CSV eksport")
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
class SettingsAdmin(ModelAdmin):
    def has_add_permission(self, request):
        return not SiteSettings.objects.exists()
    def has_delete_permission(self, request, obj=None):
        return False
