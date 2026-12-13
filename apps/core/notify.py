from django.conf import settings

from .tasks import deliver_notification


def notify(user, subject, message):
    """Foydalanuvchiga xabarnoma yuboradi. USE_CELERY yoqilgan bo'lsa — fon vazifasi sifatida."""
    if user is None:
        return
    args = (user.email, user.phone, subject, message)
    if settings.USE_CELERY:
        deliver_notification.delay(*args)
    else:
        deliver_notification(*args)
