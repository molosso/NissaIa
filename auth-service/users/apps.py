import logging
import os

from django.apps import AppConfig
from django.contrib.auth.hashers import make_password

logger = logging.getLogger(__name__)


class UsersConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "users"

    def ready(self):
        if os.getenv("AUTH_SEED_ENABLED", "true").lower() != "true":
            return

        from .documents import UserDocument

        username = os.getenv("AUTH_SEED_USERNAME", "melissa").strip()
        email = os.getenv("AUTH_SEED_EMAIL", "melissa@gyncyclecare.local").strip()
        password = os.getenv("AUTH_SEED_PASSWORD", "2004")

        if not username or not email or not password:
            return

        existing = UserDocument.objects(username=username).first() or UserDocument.objects(email=email).first()
        if existing:
            return

        UserDocument(
            username=username,
            email=email,
            password_hash=make_password(password),
            first_name="Melissa",
            last_name="Bouls",
            specialty="Gynecologie",
            clinic_name="GynCycleCare Clinic",
        ).save()
        logger.info("default_auth_user_seeded username=%s", username)
