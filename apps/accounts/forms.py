from django import forms
from django.contrib.auth import password_validation
from django.contrib.auth.forms import AuthenticationForm

from .models import Address, CompanyProfile, User


class RegisterForm(forms.ModelForm):
    password1 = forms.CharField(label="Parol", widget=forms.PasswordInput, strip=False)
    password2 = forms.CharField(label="Parolni takrorlang", widget=forms.PasswordInput, strip=False)
    consent = forms.BooleanField(label="Shaxsga doir ma'lumotlarimni qayta ishlashga roziman")
    company_name = forms.CharField(label="Tashkilot nomi", required=False)
    stir = forms.CharField(label="STIR (INN)", required=False, max_length=20)

    class Meta:
        model = User
        fields = ["full_name", "email", "phone", "is_company"]

    def clean_email(self):
        email = User.objects.normalize_email(self.cleaned_data["email"]).lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("Bu e-mail bilan foydalanuvchi allaqachon ro'yxatdan o'tgan.")
        return email

    def clean(self):
        data = super().clean()
        if data.get("password1") and data["password1"] != data.get("password2"):
            self.add_error("password2", "Parollar mos kelmadi.")
        elif data.get("password1"):
            password_validation.validate_password(data["password1"], User(email=data.get("email", ""), full_name=data.get("full_name", "")))
        if data.get("is_company") and not (data.get("company_name") and data.get("stir")):
            raise forms.ValidationError("Yuridik shaxs uchun tashkilot nomi va STIR majburiy.")
        return data

    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data["password1"])
        user.role = User.Role.CUSTOMER
        if commit:
            user.save()
            if user.is_company:
                CompanyProfile.objects.create(user=user, name=self.cleaned_data["company_name"], stir=self.cleaned_data["stir"])
        return user


class LoginForm(AuthenticationForm):
    username = forms.EmailField(label="E-mail")


class AddressForm(forms.ModelForm):
    class Meta:
        model = Address
        fields = ["label", "region", "city", "street", "floor", "has_lift", "lat", "lon"]
        widgets = {"lat": forms.NumberInput(attrs={"step": "any"}), "lon": forms.NumberInput(attrs={"step": "any"})}


class CompanyForm(forms.ModelForm):
    class Meta:
        model = CompanyProfile
        fields = ["name", "stir", "bank_details"]
