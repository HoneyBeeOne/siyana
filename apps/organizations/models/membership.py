from django.conf import settings
from django.db import models


class OrganizationMembership(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        ACTIVE = "active", "Active"
        INACTIVE = "inactive", "Inactive"
        REVOKED = "revoked", "Revoked"

    class BranchAccessScope(models.TextChoices):
        ASSIGNED_BRANCHES = "assigned_branches", "Assigned branches only"
        ORGANIZATION_WIDE = "organization_wide", "All organization branches"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="organization_memberships",
    )
    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.PROTECT,
        related_name="memberships",
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
    )
    branch_access_scope = models.CharField(
        max_length=30,
        choices=BranchAccessScope.choices,
        default=BranchAccessScope.ASSIGNED_BRANCHES,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["organization__name", "user__username"]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "organization"],
                name="unique_user_organization_membership",
            ),
        ]

    def __str__(self):
        return f"{self.user} — {self.organization}"
