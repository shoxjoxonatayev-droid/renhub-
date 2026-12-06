import os
from pathlib import Path
from django.core.exceptions import ImproperlyConfigured
from django.urls import reverse_lazy
from dotenv import load_dotenv

B = Path(__file__).resolve().parent.parent
load_dotenv(B / ".env")

DEBUG = os.getenv("DEBUG", "1").strip().lower() in ("1", "true", "yes", "on")
SECRET_KEY = os.getenv("SECRET_KEY", "dev-key-change-me" if DEBUG else "")
if not SECRET_KEY:
    raise ImproperlyConfigured("SECRET_KEY must be configured when DEBUG=0.")
admin_url_value = os.getenv("ADMIN_URL", "admin/").strip().strip("/")
if not admin_url_value or any(part in (".", "..") for part in admin_url_value.split("/")):
    raise ImproperlyConfigured("ADMIN_URL must be a non-empty relative path.")
ADMIN_URL = admin_url_value + "/"
ALLOWED_HOSTS = [host.strip() for host in os.getenv(
    "ALLOWED_HOSTS", "*" if DEBUG else "localhost,127.0.0.1"
).split(",") if host.strip()]
if not DEBUG and (not ALLOWED_HOSTS or "*" in ALLOWED_HOSTS):
    raise ImproperlyConfigured("Set explicit ALLOWED_HOSTS values when DEBUG=0.")
CSRF_TRUSTED_ORIGINS = [origin.strip() for origin in os.getenv("CSRF_TRUSTED_ORIGINS", "").split(",") if origin.strip()]
SECURE_SSL_REDIRECT = os.getenv("SECURE_SSL_REDIRECT", "1" if not DEBUG else "0").lower() in ("1", "true", "yes", "on")
SESSION_COOKIE_SECURE = not DEBUG
CSRF_COOKIE_SECURE = not DEBUG
SECURE_HSTS_SECONDS = int(os.getenv("SECURE_HSTS_SECONDS", "31536000" if not DEBUG else "0"))
SECURE_HSTS_INCLUDE_SUBDOMAINS = not DEBUG
SECURE_HSTS_PRELOAD = not DEBUG
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "same-origin"
INSTALLED_APPS = ["unfold", "django.contrib.admin", "django.contrib.auth", "django.contrib.contenttypes",
    "django.contrib.sessions", "django.contrib.messages", "django.contrib.staticfiles", "rest_framework", "rent.apps.RentConfig"]
MIDDLEWARE = ["django.middleware.security.SecurityMiddleware", "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware", "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware", "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware"]
ROOT_URLCONF = "config.urls"
TEMPLATES = [{"BACKEND": "django.template.backends.django.DjangoTemplates", "DIRS": [B / "templates"], "APP_DIRS": True,
    "OPTIONS": {"context_processors": ["django.template.context_processors.request",
    "django.contrib.auth.context_processors.auth", "django.contrib.messages.context_processors.messages"]}}]
DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": B / "db.sqlite3"}}
LANGUAGE_CODE = "uz"; TIME_ZONE = "Asia/Tashkent"; USE_TZ = True
STATIC_URL = "/static/"; STATIC_ROOT = B / "staticfiles"
STATICFILES_DIRS = [B / "static"]
MEDIA_URL = "/media/"; MEDIA_ROOT = B / "media"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
REST_FRAMEWORK = {"DEFAULT_AUTHENTICATION_CLASSES": [],
    "DEFAULT_THROTTLE_CLASSES": ["rest_framework.throttling.AnonRateThrottle"],
    "DEFAULT_THROTTLE_RATES": {
        "anon": "300/min",
        "orders": "30/min",
        "order_lookup": "10/min",
        "receipts": "10/hour",
    }}
UNFOLD = {
    "SITE_TITLE": "RentHub boshqaruv paneli",
    "SITE_HEADER": "RentHub",
    "DASHBOARD_CALLBACK": "rent.admin.dashboard_callback",
    "SIDEBAR": {
        "show_search": True,
        "show_all_applications": True,
        "navigation": [
            {
                "title": "Buyurtmalar",
                "items": [
                    {
                        "title": "Yangi buyurtmalar",
                        "icon": "notifications",
                        "link": reverse_lazy("admin:rent_newbooking_changelist"),
                        "badge": "rent.admin.unseen_booking_count",
                    },
                    {
                        "title": "Barcha buyurtmalar",
                        "icon": "receipt_long",
                        "link": reverse_lazy("admin:rent_booking_changelist"),
                    },
                ],
            },
            {
                "title": "To'lov sozlamalari",
                "items": [
                    {
                        "title": "To'lov usullari",
                        "icon": "payments",
                        "link": reverse_lazy("admin:rent_paymentmethod_changelist"),
                    },
                ],
            },
            {
                "title": "Mijozlar",
                "items": [
                    {
                        "title": "Mijozlar",
                        "icon": "support_agent",
                        "link": reverse_lazy("admin:rent_client_changelist"),
                        "badge": "rent.admin.unseen_client_count",
                    },
                ],
            },
        ],
    },
}
