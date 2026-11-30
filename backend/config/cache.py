from django.core.exceptions import ImproperlyConfigured


def validate_shared_auth_cache(required, redis_url):
    if required and not redis_url.strip():
        raise ImproperlyConfigured(
            "REDIS_URL must be configured when REQUIRE_SHARED_AUTH_CACHE is enabled."
        )
