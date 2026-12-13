try:  # Celery ixtiyoriy: o'rnatilmagan bo'lsa ham loyiha ishlaydi
    from .celery import app as celery_app  # noqa: F401
    __all__ = ("celery_app",)
except ImportError:  # pragma: no cover
    pass
