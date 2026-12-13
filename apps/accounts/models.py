from decimal import Decimal

from django.conf import settings
from django.contrib.auth.base_user import BaseUserManager
from django.contrib.auth.models import AbstractUser
from django.db import models


class UserManager(BaseUserManager):
    use_in_migrations = True

    def _create(self, email, password, **extra):
        if not email:
            raise ValueError("E-mail majburiy")
        user = self.model(email=self.normalize_email(email), **extra)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_user(self, email, password=None, **extra):
        extra.setdefault("is_staff", False)
        extra.setdefault("is_superuser", False)
        return self._create(email, password, **extra)

    def create_superuser(self, email, password=None, **extra):
        extra.setdefault("is_staff", True)
        extra.setdefault("is_superuser", True)
        extra.setdefault("role", User.Role.ADMIN)
        return self._create(email, password, **extra)


class User(AbstractUser):
    class Role(models.TextChoices):
        CUSTOMER = "customer", "Mijoz"
        MANAGER = "manager", "Menejer"
        WAREHOUSE = "warehouse", "Omborchi"
        COURIER = "courier", "Kuryer"
        ADMIN = "admin", "Administrator"

    username = None
    email = models.EmailField("E-mail", unique=True)
    full_name = models.CharField("F.I.Sh.", max_length=150)
    phone = models.CharField("Telefon", max_length=20, blank=True)
    role = models.CharField("Rol", max_length=20, choices=Role.choices, default=Role.CUSTOMER)
    is_company = models.BooleanField("Yuridik shaxs", default=False)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["full_name"]
    objects = UserManager()

    class Meta:
        verbose_name = "Foydalanuvchi"
        verbose_name_plural = "Foydalanuvchilar"

    def __str__(self):
        return f"{self.full_name or self.email}"

    @property
    def is_manager(self):
        return self.role in (self.Role.MANAGER, self.Role.ADMIN)

    @property
    def is_warehouse(self):
        return self.role in (self.Role.WAREHOUSE, self.Role.ADMIN)

    @property
    def is_courier(self):
        return self.role in (self.Role.COURIER, self.Role.ADMIN)


class CompanyProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="company")
    name = models.CharField("Tashkilot nomi", max_length=200)
    stir = models.CharField("STIR (INN)", max_length=20)
    bank_details = models.TextField("Bank rekvizitlari", blank=True)

    class Meta:
        verbose_name = "Yuridik shaxs profili"
        verbose_name_plural = "Yuridik shaxs profillari"

    def __str__(self):
        return self.name


class Address(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="addresses")
    label = models.CharField("Nomi", max_length=60, default="Ofis")
    region = models.CharField("Viloyat", max_length=80, default="Farg'ona viloyati")
    city = models.CharField("Shahar/tuman", max_length=80)
    street = models.CharField("Ko'cha, uy, xonadon/ofis", max_length=200)
    floor = models.PositiveSmallIntegerField("Qavat", default=1)
    has_lift = models.BooleanField("Lift mavjud", default=False)
    lat = models.DecimalField("Kenglik", max_digits=9, decimal_places=6, null=True, blank=True)
    lon = models.DecimalField("Uzunlik", max_digits=9, decimal_places=6, null=True, blank=True)

    class Meta:
        verbose_name = "Manzil"
        verbose_name_plural = "Manzillar"

    def __str__(self):
        return f"{self.label}: {self.city}, {self.street}"

    def distance_km_from(self, warehouse):
        """Ombordan manzilgacha taxminiy yo'l masofasi (km)."""
        from apps.core.geo import haversine_km
        if warehouse and warehouse.lat is not None and self.lat is not None and self.lon is not None:
            return (haversine_km(warehouse.lat, warehouse.lon, self.lat, self.lon) * settings.ROAD_FACTOR).quantize(Decimal("0.1"))
        return settings.DEFAULT_DISTANCE_KM
