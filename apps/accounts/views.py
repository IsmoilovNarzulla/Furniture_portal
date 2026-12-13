from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView
from django.core.cache import cache
from django.shortcuts import get_object_or_404, redirect, render

from .forms import AddressForm, CompanyForm, LoginForm, RegisterForm
from .models import Address, CompanyProfile

MAX_ATTEMPTS = 5
LOCK_SECONDS = 15 * 60


class RateLimitedLoginView(LoginView):
    """Kirish urinishlarini cheklaydi (brute-force dan himoya): 15 daqiqada 5 ta xato."""
    form_class = LoginForm
    template_name = "accounts/login.html"

    def _key(self, request):
        email = (request.POST.get("username") or "").strip().lower()
        ip = request.META.get("REMOTE_ADDR", "")
        return f"login-fail:{email}:{ip}"

    def post(self, request, *args, **kwargs):
        if cache.get(self._key(request), 0) >= MAX_ATTEMPTS:
            messages.error(request, "Juda ko'p muvaffaqiyatsiz urinish. 15 daqiqadan so'ng qayta urinib ko'ring.")
            return self.render_to_response(self.get_context_data(form=self.get_form()), status=429)
        return super().post(request, *args, **kwargs)

    def form_invalid(self, form):
        key = self._key(self.request)
        cache.set(key, cache.get(key, 0) + 1, LOCK_SECONDS)
        return super().form_invalid(form)

    def form_valid(self, form):
        cache.delete(self._key(self.request))
        return super().form_valid(form)


def register(request):
    form = RegisterForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user, backend="django.contrib.auth.backends.ModelBackend")
        messages.success(request, "Ro'yxatdan muvaffaqiyatli o'tdingiz.")
        return redirect("catalog:home")
    return render(request, "accounts/register.html", {"form": form})


@login_required
def profile(request):
    company = getattr(request.user, "company", None)
    cform = CompanyForm(request.POST or None, instance=company) if request.user.is_company else None
    if request.method == "POST" and cform is not None and cform.is_valid():
        obj = cform.save(commit=False)
        obj.user = request.user
        obj.save()
        messages.success(request, "Rekvizitlar saqlandi.")
        return redirect("accounts:profile")
    return render(request, "accounts/profile.html", {"cform": cform, "addresses": request.user.addresses.all()})


@login_required
def address_edit(request, pk=None):
    instance = get_object_or_404(Address, pk=pk, user=request.user) if pk else None
    form = AddressForm(request.POST or None, instance=instance)
    if request.method == "POST" and form.is_valid():
        addr = form.save(commit=False)
        addr.user = request.user
        addr.save()
        messages.success(request, "Manzil saqlandi.")
        return redirect(request.GET.get("next") or "accounts:profile")
    return render(request, "accounts/address_form.html", {"form": form})


@login_required
def address_delete(request, pk):
    addr = get_object_or_404(Address, pk=pk, user=request.user)
    if request.method == "POST":
        try:
            addr.delete()
            messages.success(request, "Manzil o'chirildi.")
        except Exception:
            messages.error(request, "Bu manzil buyurtmalarda ishlatilgan, o'chirib bo'lmaydi.")
    return redirect("accounts:profile")
