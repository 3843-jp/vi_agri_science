from django.contrib.auth import get_user_model
from rest_framework.exceptions import AuthenticationFailed
from rest_framework_simplejwt.authentication import JWTAuthentication


class ActiveEmployeeJWTAuthentication(JWTAuthentication):
    """Reject suspended employee accounts even if they already hold an access token."""

    def get_user(self, validated_token):
        user_id = validated_token.get("user_id")
        if user_id is None:
            raise AuthenticationFailed("Invalid token.")

        User = get_user_model()
        try:
            user = User.objects.get(id=user_id)
        except User.DoesNotExist:
            raise AuthenticationFailed("Invalid token.")

        if not user.is_active or not user.is_active_employee:
            raise AuthenticationFailed("Account is inactive.")
        return user
