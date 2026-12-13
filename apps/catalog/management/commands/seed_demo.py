from datetime import time, timedelta
from decimal import Decimal

from django.contrib.auth.models import Group, Permission
from django.core.management.base import BaseCommand
from django.utils import timezone

from apps.accounts.models import Address, CompanyProfile, User
from apps.catalog.models import Category, Product
from apps.delivery.models import DeliverySlot, Tariff
from apps.inventory.models import StockItem, Warehouse

PASSWORD = "Demo#Portal2026"

CATEGORIES = {
    "Stollar": ["Rahbar stollari", "Kompyuter stollari", "Konferens stollari"],
    "Kreslolar": ["Ofis kreslolari", "Rahbar kreslolari"],
    "Shkaf va tokchalar": [],
    "Qabulxona mebellari": [],
    "Ofis jihozlari": [],
}

# (sku, nomi, toifa, narx, e, ch, b, vazn, material, rang, yig'ish, qoldiq, tavsif)
PRODUCTS = [
    ("ST-R-180", "Rahbar stoli «Prestij» 180", "Rahbar stollari", 4200000, 180, 90, 76, 68, "Eman shponi", "Jigarrang", True, 12, "Keng ish yuzasi, kabel kanali va 3 ta tortmali tumba bilan."),
    ("ST-R-160", "Rahbar stoli «Klassik» 160", "Rahbar stollari", 3300000, 160, 80, 75, 55, "LDSP", "Yong'oq", True, 15, "Rahbar uchun klassik uslubdagi ish stoli."),
    ("ST-K-140", "Kompyuter stoli «Ofis» 140", "Kompyuter stollari", 1250000, 140, 70, 75, 32, "LDSP", "Oq", True, 40, "Klaviatura tokchasi va tizim bloki uchun joy."),
    ("ST-K-120", "Kompyuter stoli «Mini» 120", "Kompyuter stollari", 890000, 120, 60, 75, 24, "LDSP", "Kulrang", True, 55, "Ixcham stol, kichik ofislar uchun."),
    ("ST-C-300", "Konferens stoli «Forum» 300", "Konferens stollari", 6900000, 300, 120, 76, 120, "MDF shpon", "Qora", True, 5, "12 kishilik majlislar stoli."),
    ("KR-O-101", "Ofis kreslosi «Komfort»", "Ofis kreslolari", 780000, 62, 62, 110, 14, "To'r mato", "Qora", True, 80, "Belni qo'llab-quvvatlovchi, balandligi sozlanadigan kreslo."),
    ("KR-O-102", "Ofis kreslosi «Start»", "Ofis kreslolari", 450000, 58, 58, 100, 11, "Mato", "Kulrang", True, 120, "Byudjet variant, xodimlar uchun."),
    ("KR-R-201", "Rahbar kreslosi «Direktor»", "Rahbar kreslolari", 2650000, 70, 72, 125, 22, "Eko-teri", "Qora", True, 10, "Yuqori suyanchiqli, ergonomik rahbar kreslosi."),
    ("SH-K-001", "Hujjatlar shkafi «Arxiv»", "Shkaf va tokchalar", 1650000, 90, 40, 190, 70, "LDSP", "Oq", True, 20, "Yopiq tokchali, qulfli hujjatlar shkafi."),
    ("SH-M-002", "Metall shkaf «Seyf-hujjat»", "Shkaf va tokchalar", 2400000, 80, 38, 180, 52, "Po'lat", "Kulrang", False, 8, "Qulfli metall arxiv shkafi, yig'ilgan holda."),
    ("SH-T-003", "Ochiq tokcha «Kitob»", "Shkaf va tokchalar", 720000, 80, 30, 160, 28, "LDSP", "Yong'oq", True, 30, "5 qatorli ochiq tokcha."),
    ("QB-D-001", "Qabulxona divani «Mehmon» 3 o'rinli", "Qabulxona mebellari", 3800000, 190, 85, 80, 48, "Eko-teri", "Qora", False, 6, "Kutish zali uchun uch o'rinli divan."),
    ("QB-S-002", "Qabulxona stoli «Resepshn»", "Qabulxona mebellari", 4600000, 160, 70, 110, 85, "MDF", "Oq", True, 4, "Resepshn uchun balandlashtirilgan stol."),
    ("JH-Y-001", "Stol lampasi «Led-Pro»", "Ofis jihozlari", 185000, 20, 20, 45, 1.2, "Plastik/metall", "Qora", False, 200, "Yorqinligi sozlanadigan LED lampa."),
    ("JH-P-002", "Monitor tayanchi ikkilik", "Ofis jihozlari", 320000, 60, 25, 45, 3.5, "Alyuminiy", "Kumush", False, 60, "Ikkita monitor uchun tayanch."),
    ("JH-D-003", "Marker doskasi 120×90", "Ofis jihozlari", 540000, 120, 3, 90, 9, "Alyuminiy ramka", "Oq", False, 25, "Magnitli marker doskasi."),
]


class Command(BaseCommand):
    help = "Demo ma'lumotlar: toifalar, mahsulotlar, ombor, vaqt oraliqlari va rollar bo'yicha foydalanuvchilar."

    def handle(self, *args, **opts):
        wh, _ = Warehouse.objects.get_or_create(name="Asosiy ombor", defaults={"address": "Farg'ona sh., Sanoat zonasi", "lat": Decimal("40.384200"), "lon": Decimal("71.784300")})
        cats = {}
        for parent_name, children in CATEGORIES.items():
            parent, _ = Category.objects.get_or_create(slug=self._slug(parent_name), defaults={"name": parent_name})
            cats[parent_name] = parent
            for ch in children:
                c, _ = Category.objects.get_or_create(slug=self._slug(ch), defaults={"name": ch, "parent": parent})
                cats[ch] = c
        for sku, name, cat, price, w, d, h, kg, mat, color, asm, qty, desc in PRODUCTS:
            p, _ = Product.objects.get_or_create(sku=sku, defaults=dict(
                name=name, category=cats[cat], price=Decimal(price), width_cm=w, depth_cm=d, height_cm=h, weight_kg=Decimal(str(kg)),
                material=mat, color=color, assembly_required=asm, description=desc))
            StockItem.objects.get_or_create(product=p, warehouse=wh, defaults={"quantity": qty})

        Tariff.objects.get_or_create(pk=1)
        today = timezone.localdate()
        for i in range(1, 15):
            for start, end in ((9, 12), (12, 15), (15, 18)):
                DeliverySlot.objects.get_or_create(date=today + timedelta(days=i), start_time=time(start), defaults={"end_time": time(end), "capacity": 4})

        users = [
            ("admin@ofis.uz", "Administrator", "admin", True, True),
            ("menejer@ofis.uz", "Menejer Aziz", "manager", True, False),
            ("ombor@ofis.uz", "Omborchi Bobur", "warehouse", True, False),
            ("kuryer@ofis.uz", "Kuryer Jasur", "courier", False, False),
            ("mijoz@ofis.uz", "Mijoz Dilnoza", "customer", False, False),
            ("firma@ofis.uz", "Firma vakili Sardor", "customer", False, False),
        ]
        created = {}
        for email, name, role, staff, superuser in users:
            u = User.objects.filter(email=email).first()
            if not u:
                u = User(email=email, full_name=name, role=role, is_staff=staff, is_superuser=superuser, phone="+998901234567")
                u.set_password(PASSWORD)
                u.save()
            created[email] = u
        firma = created["firma@ofis.uz"]
        if not firma.is_company:
            firma.is_company = True
            firma.save(update_fields=["is_company"])
        CompanyProfile.objects.get_or_create(user=firma, defaults={"name": "\"TEXNO-SERVIS\" MCHJ", "stir": "301234567", "bank_details": "h/r 2020 8000 1234 5678 9012, MFO 00014"})
        for email in ("mijoz@ofis.uz", "firma@ofis.uz"):
            Address.objects.get_or_create(user=created[email], label="Ofis", defaults=dict(city="Farg'ona sh.", street="Mustaqillik ko'chasi 12, 305-xona", floor=3, has_lift=False, lat=Decimal("40.400000"), lon=Decimal("71.800000")))

        # rol guruhlari (admin paneldan foydalanish huquqlari)
        self._group("Menejer", ["catalog", "inventory", "delivery"], created["menejer@ofis.uz"])
        self._group("Omborchi", ["inventory"], created["ombor@ofis.uz"], codenames_like=("stockitem", "stockmovement", "warehouse"))

        self.stdout.write(self.style.SUCCESS("Demo ma'lumotlar tayyor."))
        self.stdout.write(f"\nKirish ma'lumotlari (parol hammasi uchun: {PASSWORD}):")
        for email, name, role, *_ in users:
            self.stdout.write(f"  {role:10s} {email}")

    @staticmethod
    def _slug(text):
        from django.utils.text import slugify
        return slugify(text.replace("'", "").replace("‘", ""))

    @staticmethod
    def _group(name, apps, user, codenames_like=None):
        group, _ = Group.objects.get_or_create(name=name)
        perms = Permission.objects.filter(content_type__app_label__in=apps)
        if codenames_like:
            perms = [p for p in perms if any(c in p.codename for c in codenames_like)]
        group.permissions.set(perms)
        user.groups.add(group)
