from django import forms
from django.utils import timezone

from apps.delivery.models import DeliverySlot

from .models import Order


class CheckoutForm(forms.Form):
    address = forms.ModelChoiceField(queryset=None, label="Yetkazib berish manzili", empty_label=None)
    slot = forms.ModelChoiceField(queryset=None, label="Yetkazib berish vaqti", empty_label=None)
    with_assembly = forms.BooleanField(label="Mebelni yig‘ib berish xizmati", required=False)
    payment_method = forms.ChoiceField(label="To‘lov usuli", choices=Order.Payment.choices, initial=Order.Payment.CARD)
    comment = forms.CharField(label="Izoh", required=False, max_length=300, widget=forms.Textarea(attrs={"rows": 2}))

    def __init__(self, user, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["address"].queryset = user.addresses.all()
        today = timezone.localdate()
        slots = [s for s in DeliverySlot.objects.filter(date__gte=today)[:60] if s.free > 0]
        self.fields["slot"].queryset = DeliverySlot.objects.filter(pk__in=[s.pk for s in slots])
        if not user.is_company:   # bank o'tkazmasi faqat yuridik shaxslar uchun
            self.fields["payment_method"].choices = [c for c in Order.Payment.choices if c[0] != Order.Payment.TRANSFER]
        self.fields["slot"].label_from_instance = lambda s: f"{s.date:%d.%m.%Y}, {s.start_time:%H:%M}–{s.end_time:%H:%M} (bo‘sh: {s.free})"
        for f in self.fields.values():
            f.widget.attrs.setdefault("class", "form-select" if isinstance(f, forms.ModelChoiceField) or isinstance(f, forms.ChoiceField) else "form-control")
        self.fields["with_assembly"].widget.attrs["class"] = "form-check-input"


class AssignCourierForm(forms.Form):
    courier = forms.ModelChoiceField(queryset=None, label="Kuryer", empty_label="— tanlang —")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        from apps.accounts.models import User
        self.fields["courier"].queryset = User.objects.filter(role="courier", is_active=True)
        self.fields["courier"].widget.attrs["class"] = "form-select form-select-sm"
