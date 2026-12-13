import logging

from django.conf import settings
from django.core.mail import send_mail

try:
    from celery import shared_task
except ImportError:  # pragma: no cover
    def shared_task(fn):
        fn.delay = fn
        return fn

log = logging.getLogger("notifications")


@shared_task
def deliver_notification(email, phone, subject, message):
    """E-mail va SMS xabarnomani yuboradi (SMS-shlyuz o'rniga hozircha jurnalga yoziladi)."""
    if email:
        send_mail(subject, message, settings.DEFAULT_FROM_EMAIL, [email], fail_silently=True)
    if phone:
        log.info("SMS -> %s: %s", phone, message)   # SMS-shlyuz integratsiyasi shu yerda
