from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from .documents import UserDocument
from .serializers import LoginSerializer, ProfileUpdateSerializer, RegisterSerializer, build_auth_payload, serialize_user
from .tokens import create_access_token, create_refresh_token, decode_refresh_token


class RegisterView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        # Registration validates uniqueness in MongoDB before creating the
        # doctor account and immediately returns JWT tokens for the new session.
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response(build_auth_payload(user), status=status.HTTP_201_CREATED)


class LoginView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        # Login accepts either email or username to stay compatible with the
        # existing frontend while supporting seeded demo accounts like melissa.
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return Response(build_auth_payload(serializer.validated_data["user"]))


class ProfileView(APIView):
    def get(self, request):
        # request.user is created by the custom JWT authentication backend and
        # only carries identity fields. We still reload the Mongo document so
        # the API returns the latest persisted profile values.
        user = UserDocument.objects(id=request.user.id).first()
        if not user:
            return Response({"detail": "Utilisateur introuvable."}, status=status.HTTP_404_NOT_FOUND)
        return Response(serialize_user(user))

    def put(self, request):
        # Profile updates go through a serializer so uniqueness checks and
        # password hashing remain centralized in one place.
        user = UserDocument.objects(id=request.user.id).first()
        if not user:
            return Response({"detail": "Utilisateur introuvable."}, status=status.HTTP_404_NOT_FOUND)

        serializer = ProfileUpdateSerializer(data=request.data, context={"user": user})
        serializer.is_valid(raise_exception=True)
        updated_user = serializer.update(user, serializer.validated_data)
        return Response(serialize_user(updated_user))

    def delete(self, request):
        # Account deletion only removes the auth document here. The gateway is
        # responsible for calling data-service cleanup before this endpoint.
        user = UserDocument.objects(id=request.user.id).first()
        if not user:
            return Response({"detail": "Utilisateur introuvable."}, status=status.HTTP_404_NOT_FOUND)
        user.delete()
        return Response({"message": "Profil medecin supprime avec succes."}, status=status.HTTP_200_OK)


class RefreshView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        # Refresh exchanges a valid refresh token for a new access/refresh pair
        # without forcing the user to log in again.
        refresh_token = request.data.get("refresh")
        try:
            payload = decode_refresh_token(refresh_token)
        except Exception:
            return Response({"detail": "Jeton de rafraichissement invalide."}, status=status.HTTP_401_UNAUTHORIZED)
        user = UserDocument.objects(id=payload.get("sub")).first()
        if not user:
            return Response({"detail": "Utilisateur introuvable."}, status=status.HTTP_404_NOT_FOUND)

        return Response(
            {
                "access": create_access_token(str(user.id)),
                "refresh": create_refresh_token(str(user.id)),
            }
        )
