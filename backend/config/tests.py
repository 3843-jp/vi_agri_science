from django.test import SimpleTestCase

from .cache import validate_shared_auth_cache
from .database import resolve_postgres_sslmode


class PostgresSSLModeTests(SimpleTestCase):
    def test_production_defaults_to_required_tls(self):
        self.assertEqual(resolve_postgres_sslmode(debug=False), "require")

    def test_debug_defaults_to_local_development_mode(self):
        self.assertEqual(resolve_postgres_sslmode(debug=True), "prefer")

    def test_explicit_supabase_sslmode_is_preserved(self):
        self.assertEqual(
            resolve_postgres_sslmode(debug=False, configured_mode="verify-full"),
            "verify-full",
        )

    def test_invalid_sslmode_is_rejected(self):
        with self.assertRaises(ValueError):
            resolve_postgres_sslmode(debug=False, configured_mode="invalid")

    def test_required_shared_cache_rejects_missing_redis_url(self):
        from django.core.exceptions import ImproperlyConfigured

        with self.assertRaises(ImproperlyConfigured):
            validate_shared_auth_cache(required=True, redis_url="")

    def test_required_shared_cache_accepts_redis_url(self):
        validate_shared_auth_cache(required=True, redis_url="redis://staging")

    def test_shared_cache_can_remain_optional_for_local_development(self):
        validate_shared_auth_cache(required=False, redis_url="")
