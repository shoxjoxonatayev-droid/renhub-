import os
from pathlib import Path
from django.core.exceptions import ImproperlyConfigured
from django.templatetags.static import static
from django.urls import reverse_lazy
from dotenv import load_dotenv
import dj_database_url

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
RENDER_HOSTNAME = os.getenv("RENDER_EXTERNAL_HOSTNAME", "").strip()
if RENDER_HOSTNAME:
    if RENDER_HOSTNAME not in ALLOWED_HOSTS:
        ALLOWED_HOSTS.append(RENDER_HOSTNAME)
    render_origin = f"https://{RENDER_HOSTNAME}"
    if render_origin not in CSRF_TRUSTED_ORIGINS:
        CSRF_TRUSTED_ORIGINS.append(render_origin)
SECURE_SSL_REDIRECT = os.getenv("SECURE_SSL_REDIRECT", "1" if not DEBUG else "0").lower() in ("1", "true", "yes", "on")
SESSION_COOKIE_SECURE = not DEBUG
CSRF_COOKIE_SECURE = not DEBUG
SECURE_HSTS_SECONDS = int(os.getenv("SECURE_HSTS_SECONDS", "31536000" if not DEBUG else "0"))
SECURE_HSTS_INCLUDE_SUBDOMAINS = not DEBUG
SECURE_HSTS_PRELOAD = not DEBUG
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "same-origin"
INSTALLED_APPS = ["unfold", "unfold.contrib.filters", "unfold.contrib.forms", "unfold.contrib.inlines",
    "django.contrib.admin", "django.contrib.auth", "django.contrib.contenttypes",
    "django.contrib.sessions", "django.contrib.messages", "django.contrib.staticfiles", "rest_framework", "rent.apps.RentConfig"]
MIDDLEWARE = ["django.middleware.security.SecurityMiddleware", "whitenoise.middleware.WhiteNoiseMiddleware", "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware", "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware", "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware"]
ROOT_URLCONF = "config.urls"
TEMPLATES = [{"BACKEND": "django.template.backends.django.DjangoTemplates", "DIRS": [B / "templates"], "APP_DIRS": True,
    "OPTIONS": {"context_processors": ["django.template.context_processors.request",
    "django.contrib.auth.context_processors.auth", "django.contrib.messages.context_processors.messages"]}}]
DATABASE_URL = os.getenv("DATABASE_URL", "").strip()
if DATABASE_URL:
    DATABASES = {"default": dj_database_url.parse(
        DATABASE_URL,
        conn_max_age=600,
        conn_health_checks=True,
        ssl_require=not DEBUG,
    )}
else:
    DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": B / "db.sqlite3"}}
LANGUAGE_CODE = "uz"; TIME_ZONE = "Asia/Tashkent"; USE_TZ = True
STATIC_URL = "/static/"; STATIC_ROOT = B / "staticfiles"
STATICFILES_STORAGE = "whitenoise.storage.CompressedManifestStaticFilesStorage"
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"},
}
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
    "SITE_SUBHEADER": "Admin",
    "SITE_URL": None,
    "SHOW_VIEW_ON_SITE": False,
    "SHOW_HISTORY": True,
    "SHOW_BACK_BUTTON": True,
    "BORDER_RADIUS": "12px",
    "DASHBOARD_CALLBACK": "rent.admin.dashboard_callback",
    "COLORS": {
        "base": {
            "50": "#F7F8FA",
            "100": "#EEF1F5",
            "200": "#E4E7EC",
            "300": "#D1D5DB",
            "400": "#9CA3AF",
            "500": "#6B7280",
            "600": "#4B5563",
            "700": "#374151",
            "800": "#1F2937",
            "900": "#11151C",
            "950": "#0B0E13",
        },
        "primary": {
            "50": "#EFF6FF",
            "100": "#DBEAFE",
            "200": "#BFDBFE",
            "300": "#93C5FD",
            "400": "#60A5FA",
            "500": "#4C8DF6",
            "600": "#2563EB",
            "700": "#1D4ED8",
            "800": "#1E40AF",
            "900": "#151922",
            "950": "#0B0F18",
        },
        "font": {
            "subtle-light": "#6B7280",
            "subtle-dark": "#9CA3AF",
            "default-light": "#374151",
            "default-dark": "#E5E7EB",
            "important-light": "#11151C",
            "important-dark": "#F9FAFB",
        },
    },
    "STYLES": [
        lambda request: static("admin/css/renthub-admin.css"),
    ],
    "SCRIPTS": [
        lambda request: static("vendor/chart/chart.js"),
        lambda request: static("admin/js/renthub-admin.js"),
    ],
    "SIDEBAR": {
        "show_search": True,
        "show_all_applications": False,
        "rail": False,
        "navigation": [
            {
                "title": "Boshqaruv",
                "items": [
                    {
                        "title": "Dashboard",
                        "icon": "dashboard",
                        "link": reverse_lazy("admin:index"),
                    },
                ],
            },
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
                "title": "Katalog",
                "items": [
                    {
                        "title": "Uylar",
                        "icon": "villa",
                        "link": reverse_lazy("admin:rent_house_changelist"),
                    },
                    {
                        "title": "Avtomobillar",
                        "icon": "directions_car",
                        "link": reverse_lazy("admin:rent_car_changelist"),
                    },
                    {
                        "title": "Kategoriyalar",
                        "icon": "category",
                        "link": reverse_lazy("admin:rent_category_changelist"),
                    },
                    {
                        "title": "Qulayliklar",
                        "icon": "tune",
                        "link": reverse_lazy("admin:rent_amenity_changelist"),
                    },
                    {
                        "title": "Viloyatlar",
                        "icon": "location_on",
                        "link": reverse_lazy("admin:rent_region_changelist"),
                    },
                    {
                        "title": "Shaharlar",
                        "icon": "apartment",
                        "link": reverse_lazy("admin:rent_city_changelist"),
                    },
                ],
            },
            {
                "title": "Sayt",
                "items": [
                    {
                        "title": "To'lov usullari",
                        "icon": "payments",
                        "link": reverse_lazy("admin:rent_paymentmethod_changelist"),
                    },
                    {
                        "title": "Sayt sozlamalari",
                        "icon": "settings",
                        "link": reverse_lazy("admin:rent_sitesettings_changelist"),
                    },
                    {
                        "title": "Sharhlar",
                        "icon": "rate_review",
                        "link": reverse_lazy("admin:rent_review_changelist"),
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
