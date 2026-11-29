from datetime import timedelta

from django.core.management.base import BaseCommand
from django.db.models import Q
from django.utils import timezone

from rent.models import Booking, SiteSettings


class Command(BaseCommand):
    help = "Bekor qilingan va muddati o'tgan karta orqali to'lanmagan buyurtmalarni bekor qiladi."

    def handle(self, *args, **options):
        site_settings = SiteSettings.objects.first()
        deadline_hours = site_settings.payment_deadline_hours if site_settings else 24
        now = timezone.now()
        fallback_deadline = now - timedelta(hours=deadline_hours)
        expired = Booking.objects.filter(
            status="new",
            payment_method__in=("card", "payme", "click"),
            payment_status="unpaid",
        ).filter(
            Q(payment_deadline__lte=now)
            | Q(payment_deadline__isnull=True, created__lte=fallback_deadline)
        )
        count = expired.update(status="cancelled")
        self.stdout.write(self.style.SUCCESS(f"{count} ta muddati o'tgan buyurtma bekor qilindi."))
