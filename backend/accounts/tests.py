"""
Section 28/29 of the Phase 9 spec: this is where "no automated test
suite" starts getting fixed. Tests hit the actual DRF API endpoints
directly (never through a mocked permission check) — the same rule the
rest of this project follows: the backend is the real security boundary,
so that's what gets tested.
"""
import smtplib
from unittest.mock import patch

from rest_framework.test import APIClient, APITestCase
from rest_framework import status
from django.test import override_settings
from django.core import mail
from django.contrib.auth.tokens import default_token_generator
from django.core.management import call_command
from django.core.management.base import CommandError
from django.core.cache import cache
from django.db import DatabaseError
from django.test import TestCase
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode
from .models import User, Role, Permission


def make_role(name, codenames, is_system_role=True):
    role = Role.objects.create(name=name, is_system_role=is_system_role)
    perms = []
    for code in codenames:
        perm, _ = Permission.objects.get_or_create(codename=code)
        perms.append(perm)
    role.permissions.set(perms)
    return role


TEST_CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        "LOCATION": "vi-agri-science-test-auth-throttles",
    }
}


class ThrottleIsolatedAPITestCase(APITestCase):
    def setUp(self):
        super().setUp()
        cache.clear()


@override_settings(CACHES=TEST_CACHES)
class AuthenticationTests(ThrottleIsolatedAPITestCase):
    def setUp(self):
        super().setUp()
        self.role = make_role("TestRole", ["VIEW_CUSTOMER"])
        self.user = User.objects.create_user(username="bob", password="StrongPass123!", role=self.role)

    def test_login_success(self):
        res = self.client.post("/api/auth/login/", {"username": "bob", "password": "StrongPass123!"})
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertIn("access", res.data)
        self.assertNotIn("refresh", res.data)
        self.assertIn("via_refresh", res.cookies)
        self.assertTrue(res.cookies["via_refresh"]["httponly"])
        self.assertEqual(res.data["user"]["username"], "bob")

    def test_login_wrong_password(self):
        res = self.client.post("/api/auth/login/", {"username": "bob", "password": "WrongPassword"})
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_inactive_user_cannot_login(self):
        """Section 20/29: a deactivated user must never be able to authenticate."""
        self.user.is_active = False
        self.user.save()
        res = self.client.post("/api/auth/login/", {"username": "bob", "password": "StrongPass123!"})
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_inactive_employee_cannot_login(self):
        self.user.is_active_employee = False
        self.user.save()
        res = self.client.post("/api/auth/login/", {"username": "bob", "password": "StrongPass123!"})
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_inactive_employee_refresh_is_rejected(self):
        login = self.client.post("/api/auth/login/", {"username": "bob", "password": "StrongPass123!"})
        self.assertEqual(login.status_code, status.HTTP_200_OK)
        self.user.is_active_employee = False
        self.user.save()
        refresh = self.client.post("/api/auth/refresh/")
        self.assertEqual(refresh.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_refresh_token_rotation_blacklists_old_token(self):
        """Regression test for a real bug found during the Phase 9 audit:
        BLACKLIST_AFTER_ROTATION was set but rest_framework_simplejwt.token_blacklist
        wasn't installed, so rotated refresh tokens never actually got
        invalidated. Fixed; this test guards against it silently breaking again."""
        login = self.client.post("/api/auth/login/", {"username": "bob", "password": "StrongPass123!"})
        old_refresh = login.cookies["via_refresh"].value

        first = self.client.post("/api/auth/refresh/")
        self.assertEqual(first.status_code, status.HTTP_200_OK, first.data)
        self.assertNotIn("refresh", first.data)

        self.client.cookies["via_refresh"] = old_refresh
        reuse = self.client.post("/api/auth/refresh/")
        self.assertEqual(reuse.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_secure_refresh_cookie_follows_configuration(self):
        with override_settings(JWT_REFRESH_COOKIE_SECURE=True):
            res = self.client.post("/api/auth/login/", {"username": "bob", "password": "StrongPass123!"})
        self.assertTrue(res.cookies["via_refresh"]["secure"])

    def test_logout_blacklists_refresh_token(self):
        login = self.client.post("/api/auth/login/", {"username": "bob", "password": "StrongPass123!"})
        refresh = login.cookies["via_refresh"].value
        logout = self.client.post("/api/auth/logout/")
        self.assertEqual(logout.status_code, status.HTTP_200_OK)
        self.client.cookies["via_refresh"] = refresh
        reuse = self.client.post("/api/auth/refresh/")
        self.assertEqual(reuse.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_login_requires_csrf_token(self):
        client = APIClient(enforce_csrf_checks=True)
        client.get("/api/auth/csrf/")
        blocked = client.post("/api/auth/login/", {"username": "bob", "password": "StrongPass123!"})
        self.assertEqual(blocked.status_code, status.HTTP_403_FORBIDDEN)
        csrf = client.cookies["csrftoken"].value
        allowed = client.post(
            "/api/auth/login/",
            {"username": "bob", "password": "StrongPass123!"},
            HTTP_X_CSRFTOKEN=csrf,
        )
        self.assertEqual(allowed.status_code, status.HTTP_200_OK)

    def test_public_registration_assigns_viewer_and_returns_jwt(self):
        viewer = Role.objects.create(name="Viewer", is_system_role=True)
        res = self.client.post("/api/auth/register/", {
            "first_name": "New",
            "last_name": "User",
            "username": "newuser",
            "email": "NewUser@example.com",
            "phone": "9876543210",
            "password": "AnotherStrongPass123!",
            "confirm_password": "AnotherStrongPass123!",
            "role": "Owner/Admin",
            "is_superuser": True,
        })
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        user = User.objects.get(username="newuser")
        self.assertEqual(user.role, viewer)
        self.assertFalse(user.is_superuser)
        self.assertFalse(user.is_staff)
        self.assertIn("access", res.data)
        self.assertNotIn("refresh", res.data)
        self.assertIn("via_refresh", res.cookies)

    def test_public_registration_rejects_duplicate_email_case_insensitively(self):
        Role.objects.create(name="Viewer", is_system_role=True)
        self.user.email = "taken@example.com"
        self.user.save()
        res = self.client.post("/api/auth/register/", {
            "first_name": "New",
            "last_name": "User",
            "username": "newuser",
            "email": "TAKEN@example.com",
            "phone": "9876543210",
            "password": "AnotherStrongPass123!",
            "confirm_password": "AnotherStrongPass123!",
        })
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    @override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend", FRONTEND_URL="https://app.example.com")
    def test_password_reset_request_is_generic_and_sends_link(self):
        self.user.email = "bob@example.com"
        self.user.save()
        unknown = self.client.post("/api/auth/password-reset/", {"email": "nobody@example.com"})
        known = self.client.post("/api/auth/password-reset/", {"email": "BOB@example.com"})
        self.assertEqual(unknown.status_code, status.HTTP_200_OK)
        self.assertEqual(known.status_code, status.HTTP_200_OK)
        self.assertEqual(unknown.data["detail"], known.data["detail"])
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("https://app.example.com/reset-password/", mail.outbox[0].body)

    @override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
    @patch("accounts.views.send_mail", side_effect=smtplib.SMTPException("SMTP credentials must not be logged"))
    def test_password_reset_email_failure_keeps_generic_response_and_logs_type(self, send_mail_mock):
        self.user.email = "bob@example.com"
        self.user.save()
        with self.assertLogs("accounts.views", level="ERROR") as captured:
            response = self.client.post("/api/auth/password-reset/", {"email": "bob@example.com"})

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            response.data["detail"],
            "If an account exists for that email, a password reset link has been sent.",
        )
        self.assertIn("SMTPException", captured.output[0])
        self.assertNotIn("SMTP credentials", captured.output[0])
        self.assertFalse(send_mail_mock.call_args.kwargs["fail_silently"])

    def test_password_reset_confirm_rejects_reuse_and_updates_password(self):
        uid = urlsafe_base64_encode(force_bytes(self.user.pk))
        token = default_token_generator.make_token(self.user)
        res = self.client.post("/api/auth/password-reset/confirm/", {
            "uid": uid,
            "token": token,
            "password": "ACompletelyNewPass123!",
            "confirm_password": "ACompletelyNewPass123!",
        })
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("ACompletelyNewPass123!"))
        reuse = self.client.post("/api/auth/password-reset/confirm/", {
            "uid": uid,
            "token": token,
            "password": "AnotherCompletelyNewPass123!",
            "confirm_password": "AnotherCompletelyNewPass123!",
        })
        self.assertEqual(reuse.status_code, status.HTTP_400_BAD_REQUEST)

    def test_seed_permissions_preserves_existing_role_permissions(self):
        viewer = Role.objects.create(name="Viewer", is_system_role=True)
        custom_permission = Permission.objects.create(codename="CUSTOM_REVIEW_ONLY")
        viewer.permissions.set([custom_permission])

        call_command("seed_permissions")

        viewer.refresh_from_db()
        self.assertEqual(
            list(viewer.permissions.values_list("codename", flat=True)),
            ["CUSTOM_REVIEW_ONLY"],
        )


@override_settings(CACHES=TEST_CACHES)
class PermissionEnforcementTests(ThrottleIsolatedAPITestCase):
    """Section 29: verify these through the API directly, not through React."""

    def setUp(self):
        super().setUp()
        self.admin_role = make_role("Owner/Admin", ["MANAGE_USERS", "MANAGE_ROLES", "MANAGE_SETTINGS", "VIEW_AUDIT_LOG"])
        self.staff_role = make_role("Staff", ["VIEW_CUSTOMER"])
        self.admin = User.objects.create_user(username="admin1", password="StrongPass123!", role=self.admin_role)
        self.staff = User.objects.create_user(username="staff1", password="StrongPass123!", role=self.staff_role)

    def _login(self, username, password="StrongPass123!"):
        res = self.client.post("/api/auth/login/", {"username": username, "password": password})
        return res.data["access"]

    def test_staff_cannot_access_user_management(self):
        token = self._login("staff1")
        res = self.client.get("/api/users/", HTTP_AUTHORIZATION=f"Bearer {token}")
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

    def test_staff_cannot_access_roles(self):
        token = self._login("staff1")
        res = self.client.get("/api/roles/", HTTP_AUTHORIZATION=f"Bearer {token}")
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

    def test_staff_cannot_view_audit_logs(self):
        token = self._login("staff1")
        res = self.client.get("/api/audit-logs/", HTTP_AUTHORIZATION=f"Bearer {token}")
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

    def test_staff_cannot_update_business_settings(self):
        token = self._login("staff1")
        res = self.client.patch("/api/settings/business/", {"name": "Hacked"}, HTTP_AUTHORIZATION=f"Bearer {token}")
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

    def test_admin_can_access_user_management(self):
        token = self._login("admin1")
        res = self.client.get("/api/users/", HTTP_AUTHORIZATION=f"Bearer {token}")
        self.assertEqual(res.status_code, status.HTTP_200_OK)

    def test_unauthenticated_request_rejected(self):
        res = self.client.get("/api/users/")
        self.assertIn(res.status_code, (status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN))


@override_settings(CACHES=TEST_CACHES)
class UserManagementTests(ThrottleIsolatedAPITestCase):
    def setUp(self):
        super().setUp()
        self.admin_role = make_role("Owner/Admin", ["MANAGE_USERS", "MANAGE_ROLES", "VIEW_AUDIT_LOG"])
        self.staff_role = make_role("Staff", ["VIEW_CUSTOMER"])
        self.admin = User.objects.create_user(username="admin1", password="StrongPass123!", role=self.admin_role)
        login = self.client.post("/api/auth/login/", {"username": "admin1", "password": "StrongPass123!"})
        self.token = login.data["access"]

    def _auth(self):
        return {"HTTP_AUTHORIZATION": f"Bearer {self.token}"}

    def test_create_user(self):
        res = self.client.post("/api/users/", {
            "username": "newstaff", "password": "AnotherStrongPass1",
            "email": "newstaff@example.com", "role": self.staff_role.id,
        }, **self._auth())
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertTrue(User.objects.filter(username="newstaff").exists())

    def test_user_deactivation_soft_deletes(self):
        target = User.objects.create_user(username="target", password="x", role=self.staff_role)
        res = self.client.delete(f"/api/users/{target.id}/", **self._auth())
        self.assertEqual(res.status_code, status.HTTP_204_NO_CONTENT)
        target.refresh_from_db()
        self.assertFalse(target.is_active)
        self.assertTrue(User.objects.filter(id=target.id).exists())  # never hard-deleted

    def test_cannot_deactivate_last_admin(self):
        """Section 19: the system must never be left with zero MANAGE_USERS holders."""
        res = self.client.delete(f"/api/users/{self.admin.id}/", **self._auth())
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.admin.refresh_from_db()
        self.assertTrue(self.admin.is_active)

    def test_deactivation_allowed_when_another_admin_exists(self):
        second_admin = User.objects.create_user(username="admin2", password="x", role=self.admin_role)
        res = self.client.delete(f"/api/users/{self.admin.id}/", **self._auth())
        self.assertEqual(res.status_code, status.HTTP_204_NO_CONTENT)

    def test_cannot_demote_last_admin(self):
        res = self.client.patch(
            f"/api/users/{self.admin.id}/",
            {"role": self.staff_role.id},
            format="json",
            **self._auth(),
        )
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.admin.refresh_from_db()
        self.assertEqual(self.admin.role_id, self.admin_role.id)

    def test_system_role_flag_cannot_be_changed(self):
        res = self.client.patch(
            f"/api/roles/{self.admin_role.id}/",
            {"is_system_role": False},
            format="json",
            **self._auth(),
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.admin_role.refresh_from_db()
        self.assertTrue(self.admin_role.is_system_role)

    def test_reactivate_user(self):
        target = User.objects.create_user(username="target", password="x", role=self.staff_role, is_active=False, is_active_employee=False)
        res = self.client.post(f"/api/users/{target.id}/reactivate/", **self._auth())
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        target.refresh_from_db()
        self.assertTrue(target.is_active)

    def test_user_actions_are_audited(self):
        res = self.client.post("/api/users/", {
            "username": "audited_user", "password": "AnotherStrongPass1", "role": self.staff_role.id,
        }, **self._auth())
        new_user_id = res.data["id"]
        audit_res = self.client.get(f"/api/audit-logs/?entity_type=User&action=CREATE_USER", **self._auth())
        matching = [r for r in audit_res.data["results"] if r["entity_id"] == str(new_user_id)]
        self.assertTrue(len(matching) >= 1)
        self.assertEqual(matching[0]["username"], "admin1")


@override_settings(CACHES=TEST_CACHES)
class DataIntegrityOnDeactivationTests(ThrottleIsolatedAPITestCase):
    """Section 26/30: deactivating a user must never remove or orphan
    their historical records."""

    def setUp(self):
        super().setUp()
        self.admin_role = make_role("Owner/Admin", ["MANAGE_USERS", "VIEW_CUSTOMER", "ADD_CUSTOMER"])
        self.admin = User.objects.create_user(username="admin1", password="StrongPass123!", role=self.admin_role)
        login = self.client.post("/api/auth/login/", {"username": "admin1", "password": "StrongPass123!"})
        self.token = login.data["access"]

    def test_deactivating_user_preserves_audit_attribution(self):
        from audit.models import AuditLog
        # admin1 creates a customer, generating an audit entry attributed to them
        self.client.post("/api/customers/", {"name": "Test Co", "phone": "9000000000"}, HTTP_AUTHORIZATION=f"Bearer {self.token}")

        # Deactivate admin1 via a second admin so the safety check doesn't block it
        second_admin = User.objects.create_user(username="admin2", password="x", role=self.admin_role)
        login2 = self.client.post("/api/auth/login/", {"username": "admin2", "password": "x"})
        token2 = login2.data["access"]
        self.client.delete(f"/api/users/{self.admin.id}/", HTTP_AUTHORIZATION=f"Bearer {token2}")

        # The audit entry must still reference the now-deactivated user
        log = AuditLog.objects.filter(action="CREATE_CUSTOMER").first()
        self.assertIsNotNone(log)
        self.assertEqual(log.user_id, self.admin.id)


class SeedViewerRoleCommandTests(TestCase):
    viewer_permission_codes = {
        "VIEW_CUSTOMER",
        "VIEW_PRODUCT",
        "VIEW_SALE",
        "VIEW_PAYMENT",
        "VIEW_EXPENSE",
        "VIEW_INVENTORY",
        "VIEW_REPORT",
        "VIEW_SUPPLIER",
        "VIEW_PURCHASE",
    }

    def test_creates_viewer_role_with_system_role_properties(self):
        call_command("seed_viewer_role")

        viewer = Role.objects.get(name="Viewer")
        self.assertTrue(viewer.is_system_role)
        self.assertEqual(viewer.description, "System role: Viewer")

    def test_assigns_exactly_the_nine_read_only_permissions(self):
        call_command("seed_viewer_role")

        viewer = Role.objects.get(name="Viewer")
        assigned_codes = set(viewer.permissions.values_list("codename", flat=True))
        self.assertEqual(assigned_codes, self.viewer_permission_codes)
        self.assertEqual(viewer.permissions.count(), 9)

    def test_creates_only_missing_viewer_permission_catalog_entries(self):
        Permission.objects.create(
            codename="VIEW_CUSTOMER",
            description="Keep this existing description",
        )
        Permission.objects.create(codename="UNRELATED_PERMISSION")

        call_command("seed_viewer_role")

        viewer = Role.objects.get(name="Viewer")
        self.assertEqual(
            set(viewer.permissions.values_list("codename", flat=True)),
            self.viewer_permission_codes,
        )
        self.assertEqual(
            Permission.objects.get(codename="VIEW_CUSTOMER").description,
            "Keep this existing description",
        )
        self.assertTrue(Permission.objects.filter(codename="UNRELATED_PERMISSION").exists())
        self.assertEqual(
            Permission.objects.filter(codename__in=self.viewer_permission_codes).count(),
            9,
        )

    def test_second_run_does_not_create_duplicates_or_change_permissions(self):
        call_command("seed_viewer_role")
        viewer = Role.objects.get(name="Viewer")
        permissions_before = set(viewer.permissions.values_list("codename", flat=True))

        call_command("seed_viewer_role")

        self.assertEqual(Role.objects.filter(name="Viewer").count(), 1)
        self.assertEqual(
            Permission.objects.filter(codename__in=self.viewer_permission_codes).count(),
            9,
        )
        self.assertEqual(
            set(viewer.permissions.values_list("codename", flat=True)),
            permissions_before,
        )

    def test_existing_viewer_properties_and_permissions_are_preserved(self):
        custom_permission = Permission.objects.create(codename="CUSTOM_VIEW_ONLY")
        viewer = Role.objects.create(
            name="Viewer",
            description="Existing description",
            is_system_role=False,
        )
        viewer.permissions.add(custom_permission)

        call_command("seed_viewer_role")

        viewer.refresh_from_db()
        self.assertEqual(viewer.description, "Existing description")
        self.assertFalse(viewer.is_system_role)
        self.assertEqual(
            list(viewer.permissions.values_list("codename", flat=True)),
            ["CUSTOM_VIEW_ONLY"],
        )
        self.assertEqual(
            Permission.objects.filter(codename__in=self.viewer_permission_codes).count(),
            9,
        )

    def test_existing_users_and_unrelated_roles_are_unchanged(self):
        unrelated_permission = Permission.objects.create(codename="UNRELATED_PERMISSION")
        unrelated_role = Role.objects.create(name="Existing Custom Role")
        unrelated_role.permissions.add(unrelated_permission)
        user = User.objects.create_user(
            username="existing-user",
            password="StrongPass123!",
            role=unrelated_role,
        )

        call_command("seed_viewer_role")

        self.assertEqual(Role.objects.count(), 2)
        self.assertEqual(Permission.objects.count(), 10)
        self.assertEqual(User.objects.count(), 1)
        user.refresh_from_db()
        unrelated_role.refresh_from_db()
        self.assertEqual(user.role_id, unrelated_role.id)
        self.assertEqual(
            list(unrelated_role.permissions.values_list("codename", flat=True)),
            ["UNRELATED_PERMISSION"],
        )

    def test_database_error_rolls_back_role_and_permission_creation(self):
        with patch(
            "accounts.management.commands.seed_viewer_role.Permission.objects.get_or_create",
            side_effect=DatabaseError("simulated database failure"),
        ):
            with self.assertRaisesMessage(CommandError, "transaction was rolled back"):
                call_command("seed_viewer_role")

        self.assertFalse(Role.objects.filter(name="Viewer").exists())
        self.assertEqual(Permission.objects.count(), 0)

    def test_unexpected_viewer_permission_mapping_fails_without_writes(self):
        with patch(
            "accounts.management.commands.seed_viewer_role.DEFAULT_ROLE_PERMISSIONS",
            {"Viewer": ["MANAGE_USERS"]},
        ):
            with self.assertRaisesMessage(
                CommandError,
                "does not match the approved read-only permissions",
            ):
                call_command("seed_viewer_role")

        self.assertFalse(Role.objects.filter(name="Viewer").exists())
        self.assertEqual(Permission.objects.count(), 0)
