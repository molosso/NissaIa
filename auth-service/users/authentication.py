from dataclasses import dataclass

from rest_framework import authentication, exceptions

from .documents import UserDocument
from .tokens import decode_access_token


@dataclass
class MongoAuthenticatedUser:
    # Minimal authenticated principal exposed to DRF after JWT validation.
    # It mirrors the doctor identity stored in MongoDB without depending on
    # Django's relational User model.
    id: str
    username: str
    email: str
    first_name: str
    last_name: str
    specialty: str
    rpps: str | None
    clinic_name: str

    @property
    def is_authenticated(self):
        return True


class MongoJWTAuthentication(authentication.BaseAuthentication):
    def authenticate(self, request):
        # The API uses stateless JWT authentication. Every protected request is
        # resolved against MongoDB to ensure the user still exists.
        auth_header = request.headers.get("Authorization", "")
        if not auth_header.startswith("Bearer "):
            return None

        token = auth_header.split(" ", 1)[1].strip()
        try:
            payload = decode_access_token(token)
        except Exception as exc:
            raise exceptions.AuthenticationFailed("Jeton invalide ou expire.") from exc

        user = UserDocument.objects(id=payload.get("sub")).first()
        if not user:
            raise exceptions.AuthenticationFailed("Utilisateur introuvable.")

        principal = MongoAuthenticatedUser(
            id=str(user.id),
            username=user.username,
            email=user.email,
            first_name=user.first_name,
            last_name=user.last_name,
            specialty=user.specialty,
            rpps=user.rpps,
            clinic_name=user.clinic_name,
        )
        return principal, token
