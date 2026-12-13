"""Faqat Docker image yig'ishda collectstatic uchun (maxfiy kalitlarsiz)."""
import os

os.environ.setdefault("DEBUG", "False")
os.environ.setdefault("SECRET_KEY", "build-only-key")
os.environ.setdefault("SECURE_SSL_REDIRECT", "False")
from .settings import *  # noqa: E402,F401,F403
