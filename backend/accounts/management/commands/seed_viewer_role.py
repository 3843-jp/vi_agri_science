from django.core.management.base import BaseCommand, CommandError
from django.db import DatabaseError, transaction

from accounts.models import Permission, Role
from accounts.permissions_catalog import DEFAULT_ROLE_PERMISSIONS, PERMISSION_CATALOG


VIEWER_ROLE_NAME = "Viewer"
VIEWER_PERMISSION_CODES = (
    "VIEW_CUSTOMER",
    "VIEW_PRODUCT",
    "VIEW_SALE",
    "VIEW_PAYMENT",
    "VIEW_EXPENSE",
    "VIEW_INVENTORY",
    "VIEW_REPORT",
    "VIEW_SUPPLIER",
    "VIEW_PURCHASE",
)


class Command(BaseCommand):
    help = "Create the least-privileged Viewer role if it does not exist."

    def handle(self, *args, **options):
        permission_descriptions = self._get_permission_descriptions()
        created_permission_codes = []
        try:
            with transaction.atomic():
                role, created = Role.objects.get_or_create(
                    name=VIEWER_ROLE_NAME,
                    defaults={
                        "description": "System role: Viewer",
                        "is_system_role": True,
                    },
                )
                permissions = []
                for codename in VIEWER_PERMISSION_CODES:
                    permission, permission_created = Permission.objects.get_or_create(
                        codename=codename,
                        defaults={"description": permission_descriptions[codename]},
                    )
                    if permission_created:
                        created_permission_codes.append(codename)
                    permissions.append(permission)

                if created:
                    role.permissions.set(permissions)
        except DatabaseError as exc:
            raise CommandError(
                "Could not create the Viewer role; the transaction was rolled back."
            ) from exc

        if created:
            self.stdout.write(
                self.style.SUCCESS(
                    "Created the Viewer role with exactly nine read-only permissions."
                )
            )
        else:
            self.stdout.write(
                self.style.WARNING(
                    "Viewer role already exists; preserved its properties and permissions."
                )
            )
        if created_permission_codes:
            self.stdout.write(
                "Created missing permission entries: "
                + ", ".join(created_permission_codes)
            )

    @staticmethod
    def _get_permission_descriptions():
        catalog_codes = [codename for codename, _ in PERMISSION_CATALOG]
        if len(catalog_codes) != len(set(catalog_codes)):
            raise CommandError("The permission catalog contains duplicate codenames.")

        configured_viewer_codes = DEFAULT_ROLE_PERMISSIONS.get(VIEWER_ROLE_NAME)
        if (
            configured_viewer_codes is None
            or len(configured_viewer_codes) != len(VIEWER_PERMISSION_CODES)
            or set(configured_viewer_codes) != set(VIEWER_PERMISSION_CODES)
        ):
            raise CommandError(
                "The Viewer permission mapping does not match the approved read-only permissions."
            )

        descriptions = dict(PERMISSION_CATALOG)
        missing_codes = set(VIEWER_PERMISSION_CODES) - descriptions.keys()
        if missing_codes:
            raise CommandError(
                "The permission catalog is missing required Viewer entries: "
                + ", ".join(sorted(missing_codes))
            )
        return descriptions
