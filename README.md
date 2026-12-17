# RentHub (uy va avto ijara)
```
python -m venv venv
# Windows PowerShell:
venv\Scripts\Activate.ps1
pip install -r requirements.txt
python manage.py migrate
python manage.py seed          # demo ma'lumot + admin (admin / admin12345)
python manage.py runserver
```
- `.env.example` faylidan `.env` nusxa oling va maxfiy sozlamalarni kiriting. `ADMIN_URL` admin yo'lini belgilaydi (default: `admin/`).
- Sayt: http://127.0.0.1:8000/  | Admin panel: http://127.0.0.1:8000/admin/
- Admin'da: uylar/avtomobillar, yangi va barcha buyurtmalar, to'lov usullari va sayt sozlamalari boshqariladi. Qabul qiluvchi karta ma'lumotlarini "To'lov usullari"dan kiriting.
- Buyurtma oqimi: mijoz sana va kontaktlarini kiritadi, naqd yoki faol onlayn usulni tanlaydi; karta to'lovi uchun qabul qiluvchi rekvizitlari, summa va muddat ko'rsatiladi, chek yuborilgach holat admin tasdig'ini kutadi.
- Aloqa va ijara buyurtmasi qoralamalari, shuningdek oxirgi buyurtma qidiruvi brauzerning `localStorage` xotirasida saqlanadi; aloqa yoki buyurtma muvaffaqiyatli yuborilgach tegishli qoralama o'chiriladi.
- To'lov API: `GET /api/payment-methods/`, `POST /api/bookings/`, `GET /api/orders/<number>/?token=<access_token>`, `POST /api/orders/<number>/receipt/?token=<access_token>` (multipart, `receipt` maydoni), hamda raqam+telefon orqali status uchun `POST /api/orders/lookup/`.
- Tekshiruv: `python manage.py test rent` (to'lov oqimi, rasm validatsiyasi, token va sana to'qnashuvi testlari).
- Telegram xabarlari uchun `.env` ichida `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`, `PUBLIC_BASE_URL` ni sozlang.
- To'lov muddati o'tgan buyurtmalarni bekor qilish: `python manage.py expire_orders`. Windows Task Scheduler yoki cron'da soatiga bir marta ishga tushiring. Linux cron misoli: `0 * * * * cd /path/to/renthub && /path/to/venv/bin/python manage.py expire_orders`.
- Demo to'lov rekvizitlari "TEST" deb belgilanadi va soxta; haqiqiy to'lov uchun adminkadan haqiqiy rekvizitlarni kiriting.
- Demo rasmlar Unsplash havolalari; o'zingizniki bilan almashtiring (admin'da rasm yuklang).
- Admin'da "Sayt sozlamalari" bo'limidan hero va kelajak sahifa banner rasmlarini (`ImageField`) yoki ularning URL zaxiralarini yuklang/almashtiring. Rasmlar uchun tavsiya: WebP, har biri 200 KB gacha.
- Production: `DEBUG=0`, kuchli `SECRET_KEY`, aniq `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS`, HTTPS va `SECURE_SSL_REDIRECT=1` sozlang. Demo admin paroli `admin12345` — productionda albatta o'zgartiring. Gunicorn + nginx ishlating.


## GitHub va internetga joylash

**Muhim:** GitHub kodni saqlaydi, lekin Django serverini ishga tushirmaydi. Saytni internetda ishlatish uchun backend hosting kerak. Ushbu loyihaga Render konfiguratsiyasi qo'shildi (`render.yaml`, `build.sh`, `Procfile`).

1. Ushbu papkadagi yangilangan fayllarni GitHub repozitoriyingizga yuklang.
2. Render'da **New + → Blueprint** ni tanlang va shu GitHub repozitoriyni ulang.
3. Render `render.yaml` orqali `renthub` web service va PostgreSQL bazasini yaratadi.
4. Deploy tugagach, Render bergan `https://...onrender.com` manzilini oching.
5. Admin uchun Render Shell'da quyidagini bajaring:
   `python manage.py createsuperuser`
6. Sayt ishlagach admin manzili: `https://SIZNING-DOMEN.onrender.com/admin/`

Agar hosting Render emas, Vercel yoki boshqa platforma bo'lsa, shu platformaning sozlamalari alohida kerak bo'ladi. GitHub Pages Django backend'ni ishga tushira olmaydi.

### 404 xatosini tekshirish

Brauzer DevTools → **Network** bo'limida 404 qaytargan so'rovning to'liq URL'ini ko'ring. Ushbu loyiha API yo'llari `/api/settings/`, `/api/listings/`, `/api/payment-methods/` va boshqalar; ular Django serverida ishlaydi. Faqat GitHub repozitoriyiga yuklash bu API'larni ishga tushirmaydi.

### Production eslatmasi

Render free xizmatida fayl tizimi doimiy saqlanmasligi mumkin. Admin orqali yuklangan rasmlar va cheklarni deploylar orasida saqlash uchun persistent disk yoki S3-compatible storage sozlang. Maxfiy `.env` fayl, `db.sqlite3` va mijoz cheklarini GitHub'ga yuklamang.
