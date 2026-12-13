 # Ofis mebellari va jihozlarini buyurtma qilish va yetkazib berish portali

Bitiruv malakaviy ishining amaliy qismi: Django 5.2 LTS asosidagi to‘liq ishlaydigan veb-portal.

**Imkoniyatlar:** mahsulot katalogi (filtr, qidiruv, saralash) · savat · buyurtma rasmiylashtirish ·
yetkazib berish narxini avtomatik hisoblash (masofa, vazn, qavat/lift, yig‘ish xizmati) ·
yetkazib berish vaqt oraliqlari (slot) va sig‘im nazorati · ombor zahirasi (ortiqcha sotishdan himoya) ·
onlayn to‘lov (webhook, imzo tekshiruvi, idempotentlik) · buyurtma holatlari mashinasi ·
menejer / omborchi / kuryer panellari · hisob-faktura va dalolatnoma · REST API · hisobotlar.

## 1. Tezkor ishga tushirish (SQLite, 2 daqiqa)

```bash
python -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                 # (Windows: copy .env.example .env)
python manage.py migrate
python manage.py seed_demo           # demo mahsulotlar, ombor, vaqt oraliqlari, foydalanuvchilar
python manage.py runserver
``` 
Brauzerda: <http://127.0.0.1:8000> · Admin: <http://127.0.0.1:8000/admin/>

### Demo foydalanuvchilar (parol hammasi uchun: `Demo#Portal2026`)

| Rol | E-mail | Qayerga kiradi |
|---|---|---|
| Administrator | admin@ofis.uz | `/admin/`, barcha panellar |
| Menejer | menejer@ofis.uz | `/menejer/` (buyurtmalar, kuryer biriktirish, hisobotlar), admin (katalog, tariflar) |
| Omborchi | ombor@ofis.uz | `/ombor/` (yig‘ish, qoldiq) |
| Kuryer | kuryer@ofis.uz | `/kuryer/` (topshiriqlar, «Yetkazildi») |
| Mijoz (jismoniy) | mijoz@ofis.uz | katalog, savat, buyurtmalar |
| Mijoz (yuridik) | firma@ofis.uz | + bank o‘tkazmasi, rekvizitlar, hisob-faktura |

**Parollarni ishlab chiqarishda albatta almashtiring** (yoki demo foydalanuvchilarni o‘chiring).

## 2. To‘liq oqimni sinab ko‘rish

1. `mijoz@ofis.uz` bilan kiring → katalogdan mahsulotni savatga qo‘shing → **Buyurtmani rasmiylashtirish**.
2. Manzilni tanlang — yetkazib berish narxi o‘ng tomonda darhol hisoblanadi; vaqt oralig‘ini tanlang, «yig‘ish xizmati»ni belgilang, to‘lov usuli: *Onlayn (karta)*.
3. Sinov to‘lov sahifasida **To‘lashni tasdiqlash** → buyurtma *To‘langan*.
4. `menejer@ofis.uz` → `/menejer/` → buyurtmani **Tasdiqlash**, **kuryer biriktirish**.
5. `ombor@ofis.uz` → `/ombor/` → **Yig‘ishni boshlash** → **Kuryerga topshirish**.
6. `kuryer@ofis.uz` → `/kuryer/` → **Yetkazildi** (ombor qoldig‘i shu paytda jismonan kamayadi).
7. Mijoz buyurtma sahifasida hisob-faktura va dalolatnomani ochadi.

## 3. Docker (PostgreSQL + Redis + Nginx + Celery)

```bash
cp .env.example .env                 # SECRET_KEY, POSTGRES_PASSWORD, PAYMENT_SECRET ni o‘zgartiring
docker compose up --build -d
docker compose exec web python manage.py createsuperuser     # yoki: seed_demo
```

Sayt: <http://localhost>. `web` konteyneri ishga tushganda migratsiyani avtomatik bajaradi. TLS (HTTPS) ni
Nginx’da yoki oldingi balansirovshchikda yakunlang, so‘ng `.env` da `SECURE_SSL_REDIRECT=True` qiling.

> Eslatma: Docker fayllari yozilgan, lekin ishlab chiqish muhitida Docker bo‘lmagani uchun `docker compose up` ishga tushirib ko‘rilmagan.
> Dastur kodi esa SQLite va PostgreSQL 16 da sinovdan o‘tgan.

## 4. Testlar

```bash
pip install -r requirements-dev.txt
pytest                               # 75 ta test (SQLite)
POSTGRES_HOST=127.0.0.1 POSTGRES_USER=... POSTGRES_DB=... pytest   # PostgreSQL + parallel buyurtma testi
```

Qamrov: yetkazib berish formulasi (diplomdagi 264 000 so‘mlik misol), buyurtma yaratish va zahira, ortiqcha sotishning oldini olish
(parallel oqimlar bilan, PostgreSQL), holatlar o‘tishi, webhook imzosi va idempotentlik, API ruxsatlari, rollar bo‘yicha kirish,
CSRF, kirish urinishlarini cheklash, to‘liq xarid oqimi, admin sahifalari.

## 5. Loyiha tuzilmasi

```
config/            sozlamalar (settings.py), urls, wsgi, celery
apps/accounts/     foydalanuvchi (e-mail bilan kirish), rollar, yuridik profil, manzillar
apps/catalog/      toifa, mahsulot, filtrlar (selectors.py), seed_demo buyrug‘i
apps/inventory/    omborlar, qoldiq/zahira, harakatlar jurnali, zahira xizmatlari (services.py)
apps/cart/         sessiya asosidagi savat
apps/delivery/     tarif, vaqt oraliqlari, yetkazib berish, narx formulasi (pricing.py)
apps/orders/       buyurtma, holatlar mashinasi (state.py), buyurtma yaratish (services.py), panellar
apps/payments/     to‘lov, webhook (imzo), sinov shlyuzi
apps/documents/    hisob-faktura, dalolatnoma (chop etiladigan HTML)
apps/api/          REST API (DRF)
tests/             pytest testlari
docker/            nginx.conf, entrypoint.sh
```

## 6. REST API (qisqacha)

Token: `POST /api/auth/token/` `{"username": "<e-mail>", "password": "..."}` → `Authorization: Token <token>`

| Metod | Manzil | Vazifasi | Kim |
|---|---|---|---|
| GET | `/api/categories/`, `/api/products/`, `/api/products/{id}/` | Katalog (`category, q, min_price, max_price, material, color, in_stock, sort`) | hamma |
| POST | `/api/delivery/quote/` | Yetkazib berish narxi | mijoz |
| GET | `/api/delivery/slots/?date=YYYY-MM-DD` | Bo‘sh vaqt oraliqlari | mijoz |
| POST | `/api/orders/` | Buyurtma yaratish | mijoz |
| GET | `/api/orders/`, `/api/orders/{id}/` | Buyurtmalar (mijoz — faqat o‘zinikini) | mijoz, xodim |
| POST | `/api/orders/{id}/confirm/` | Tasdiqlash | menejer |
| POST | `/api/orders/{id}/cancel/` | Bekor qilish | egasi, menejer |
| POST | `/api/payments/webhook/` | To‘lov bildirishnomasi (`X-Signature`: HMAC-SHA256) | to‘lov tizimi |
| GET | `/api/courier/tasks/` | Kuryer topshiriqlari | kuryer |
| PATCH | `/api/deliveries/{id}/status/` | `{"status": "delivered"}` | kuryer |
| GET | `/api/reports/sales/?from=&to=` | Sotuv hisoboti | menejer |

Buyurtma yaratish namunasi:

```json
POST /api/orders/
{"address_id": 1, "slot_id": 3, "with_assembly": true, "payment_method": "cash",
 "items": [{"product_id": 1, "qty": 2}]}
```

## 7. Real to‘lov tizimini (Payme / Click) ulash

Hozir `demo` provayder ishlaydi: sinov sahifasi imzolangan bildirishnomani o‘zi yaratadi. Real tizim uchun:

1. `apps/payments/services.py::start_payment` da `provider="click"` (yoki `payme`) bilan `Payment` yarating va foydalanuvchini
   provayderning to‘lov sahifasiga yo‘naltiring (`apps/payments/views.py::pay` o‘rniga).
2. Provayderning rasmiy hujjatiga (Click — imzo qatori; Payme — Basic-autentifikatsiya va JSON-RPC metodlari) mos
   alohida endpoint yozing va ichida `process_notification({...})` ni chaqiring — idempotentlik va summa tekshiruvi tayyor.
3. `.env` da `ENABLE_DEMO_GATEWAY=False` qiling.

## 8. Ishlab chiqarishga chiqarish ro‘yxati

- [ ] `DEBUG=False`, uzun tasodifiy `SECRET_KEY`, aniq `ALLOWED_HOSTS` va `CSRF_TRUSTED_ORIGINS`
- [ ] `PAYMENT_SECRET` ni almashtiring, `ENABLE_DEMO_GATEWAY=False`
- [ ] HTTPS yoqilgan, `SECURE_SSL_REDIRECT=True`
- [ ] Demo foydalanuvchilar o‘chirilgan yoki parollari almashtirilgan
- [ ] Ma’lumotlar bazasining kunlik zaxira nusxasi; `expire_unpaid_orders` buyrug‘i cron’da (masalan, har 10 daqiqada):
      `python manage.py expire_unpaid_orders`
- [ ] Real SMS-shlyuz: `apps/core/tasks.py::deliver_notification`
- [ ] Shaxsga doir ma’lumotlarni saqlash joyi bo‘yicha amaldagi qonun talablarini tekshiring (server O‘zbekiston hududida bo‘lishi talab etilishi mumkin)
- [ ] Sotuvchi rekvizitlari (`SELLER_*`) to‘g‘ri kiritilgan

## 9. Ma’lum cheklovlar

- Ombordan manzilgacha masofa to‘g‘ri chiziq (haversine) × 1,3 koeffitsient bilan baholanadi; manzilda koordinata bo‘lmasa, `DEFAULT_DISTANCE_KM` olinadi. Aniq marshrut uchun xarita xizmati (Yandex/Google) integratsiyasi qo‘shilishi mumkin.
- SMS faqat jurnalga yoziladi (shlyuz ulanmagan); e-mail standart holda konsolga chiqadi.
- Hisob-faktura chop etiladigan HTML ko‘rinishida (brauzerdan PDF saqlash mumkin); elektron hisob-faktura operatorlari (Didox, Faktura.uz) bilan integratsiya yo‘q.
- Interfeys bir tilda (o‘zbekcha).
