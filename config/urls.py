from django.contrib import admin
from django.urls import path
from django.views.generic import TemplateView
from django.conf import settings
from django.conf.urls.static import static
from django.http import HttpResponse
from rent import api


def robots_txt(request):
    return HttpResponse(
        f"User-agent: *\nDisallow: /{settings.ADMIN_URL}\n",
        content_type="text/plain",
    )


urlpatterns = [
    path(settings.ADMIN_URL, admin.site.urls),
    path("robots.txt", robots_txt, name="robots"),
    path("uylar/", TemplateView.as_view(
        template_name="index.html",
        extra_context={"catalog_kind": "house"},
    ), name="houses"),
    path("mashinalar/", TemplateView.as_view(
        template_name="index.html",
        extra_context={"catalog_kind": "car"},
    ), name="cars"),
    path("buyurtma-holati/", TemplateView.as_view(
        template_name="order_status.html",
    ), name="order-status"),
    path("aloqa/", TemplateView.as_view(
        template_name="contact.html",
    ), name="contact"),
    path("api/listings/", api.ListingList.as_view()),
    path("api/listings/<int:pk>/", api.ListingDetail.as_view()),
    path("api/bookings/", api.BookingCreate.as_view(), name="booking-create"),
    path("api/payment-methods/", api.PaymentMethods.as_view(), name="payment-methods"),
    path("api/clients/", api.ClientCreate.as_view(), name="client-create"),
    path("api/orders/lookup/", api.OrderLookup.as_view(), name="order-lookup"),
    path("api/orders/<str:number>/", api.OrderDetail.as_view(), name="order-detail"),
    path("api/orders/<str:number>/receipt/", api.OrderReceipt.as_view(), name="order-receipt"),
    path("api/settings/", api.SettingsView.as_view()),
    path("", TemplateView.as_view(template_name="index.html")),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
