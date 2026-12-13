from decimal import Decimal

from django import template

register = template.Library()

STATUS_BADGES = {
    "new": "secondary", "paid": "info", "confirmed": "primary", "packing": "warning",
    "shipping": "warning", "delivered": "success", "cancelled": "danger", "returned": "dark",
}


@register.filter
def som(value):
    """12345678 -> '12 345 678 so'm'."""
    try:
        value = Decimal(value)
    except Exception:
        return value
    return f"{int(value.quantize(Decimal('1'))):,}".replace(",", " ") + " so‘m"


@register.filter
def status_badge(status):
    return STATUS_BADGES.get(status, "secondary")


@register.simple_tag(takes_context=True)
def qs_replace(context, **kwargs):
    """Joriy GET parametrlarini saqlab, ayrimlarini almashtiradi (sahifalash, saralash uchun)."""
    params = context["request"].GET.copy()
    for key, value in kwargs.items():
        if value in (None, ""):
            params.pop(key, None)
        else:
            params[key] = value
    return params.urlencode()


@register.filter
def bs(field):
    """Forma maydonini Bootstrap klassi bilan chizadi."""
    widget = field.field.widget
    kind = getattr(widget, "input_type", "")
    if kind == "checkbox":
        css = "form-check-input"
    elif widget.__class__.__name__ in ("Select", "SelectMultiple"):
        css = "form-select"
    else:
        css = "form-control"
    if field.errors:
        css += " is-invalid"
    return field.as_widget(attrs={**widget.attrs, "class": css})
