from django.contrib.auth.hashers import check_password, make_password
from rest_framework import serializers

from .documents import UserDocument
from .tokens import create_access_token, create_refresh_token


class RegisterSerializer(serializers.Serializer):
    username = serializers.CharField(required=False, allow_blank=True)
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, min_length=8)
    first_name = serializers.CharField(required=False, allow_blank=True)
    last_name = serializers.CharField(required=False, allow_blank=True)
    specialty = serializers.CharField(required=False, allow_blank=True)
    rpps = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    clinic_name = serializers.CharField(required=False, allow_blank=True)

    def validate_username(self, value):
        if value and UserDocument.objects(username=value).first():
            raise serializers.ValidationError("Un utilisateur avec ce nom existe deja.")
        return value

    def validate_email(self, value):
        if UserDocument.objects(email=value).first():
            raise serializers.ValidationError("Un utilisateur avec cet email existe deja.")
        return value

    def create(self, validated_data):
        # If no username is provided, we derive one from the professional email
        # to keep the registration form lightweight for the frontend.
        username = validated_data.get("username") or validated_data["email"].split("@", 1)[0]
        if UserDocument.objects(username=username).first():
            raise serializers.ValidationError("Un utilisateur avec ce nom existe deja.")

        user = UserDocument(
            username=username,
            email=validated_data["email"],
            password_hash=make_password(validated_data["password"]),
            first_name=validated_data.get("first_name", ""),
            last_name=validated_data.get("last_name", ""),
            specialty=validated_data.get("specialty", ""),
            rpps=validated_data.get("rpps"),
            clinic_name=validated_data.get("clinic_name", ""),
        )
        user.save()
        return user


class ProfileUpdateSerializer(serializers.Serializer):
    username = serializers.CharField(required=False, allow_blank=False)
    email = serializers.EmailField(required=False)
    first_name = serializers.CharField(required=False, allow_blank=True)
    last_name = serializers.CharField(required=False, allow_blank=True)
    specialty = serializers.CharField(required=False, allow_blank=True)
    rpps = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    clinic_name = serializers.CharField(required=False, allow_blank=True)
    password = serializers.CharField(required=False, write_only=True, min_length=4)

    def validate(self, attrs):
        # These checks avoid duplicate usernames/emails in MongoDB because the
        # authentication flow relies on those fields being unique identifiers.
        user: UserDocument = self.context["user"]
        username = attrs.get("username")
        email = attrs.get("email")

        if username and username != user.username and UserDocument.objects(username=username).first():
            raise serializers.ValidationError({"username": "Un utilisateur avec ce nom existe deja."})
        if email and email != user.email and UserDocument.objects(email=email).first():
            raise serializers.ValidationError({"email": "Un utilisateur avec cet email existe deja."})
        return attrs

    def update(self, user: UserDocument, validated_data):
        # Password is handled separately because it must be hashed before the
        # document is saved back to MongoDB.
        for field in ("username", "email", "first_name", "last_name", "specialty", "rpps", "clinic_name"):
            if field in validated_data:
                setattr(user, field, validated_data[field])
        if validated_data.get("password"):
            user.password_hash = make_password(validated_data["password"])
        user.save()
        return user


class LoginSerializer(serializers.Serializer):
    email = serializers.CharField()
    password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        # The field is still named "email" for frontend compatibility, but the
        # actual lookup supports both email and username identifiers.
        identifier = attrs["email"].strip()
        user = UserDocument.objects(email=identifier).first() or UserDocument.objects(username=identifier).first()
        if not user or not check_password(attrs["password"], user.password_hash):
            raise serializers.ValidationError("Identifiants invalides.")
        attrs["user"] = user
        return attrs


def serialize_user(user: UserDocument):
    return {
        "id": str(user.id),
        "username": user.username,
        "email": user.email,
        "first_name": user.first_name,
        "last_name": user.last_name,
        "specialty": user.specialty,
        "rpps": user.rpps,
        "clinic_name": user.clinic_name,
        "created_at": user.created_at.isoformat() if user.created_at else None,
    }


def build_auth_payload(user: UserDocument):
    # A single helper guarantees the same JSON shape after registration and
    # login, which simplifies frontend session handling.
    return {
        "user": serialize_user(user),
        "access": create_access_token(str(user.id)),
        "refresh": create_refresh_token(str(user.id)),
    }
