from django.core.exceptions import ValidationError
from django.db import models


class OrganizationPermission(models.Model):
    """A platform-defined permission that organization roles may receive."""

    code = models.CharField(max_length=100, unique=True)
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)

    class Meta:
        ordering = ["code"]

    def __str__(self):
        return self.code


class OrganizationRole(models.Model):
    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.PROTECT,
        related_name="roles",
    )
    name = models.CharField(max_length=100)
    code = models.SlugField(max_length=100)
    description = models.TextField(blank=True)
    permissions = models.ManyToManyField(
        OrganizationPermission,
        through="OrganizationRolePermission",
        related_name="roles",
        blank=True,
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["organization__name", "name"]
        constraints = [
            models.UniqueConstraint(
                fields=["organization", "code"],
                name="unique_organization_role_code",
            ),
        ]

    def __str__(self):
        return f"{self.organization}: {self.name}"


class OrganizationRolePermission(models.Model):
    role = models.ForeignKey(
        OrganizationRole,
        on_delete=models.CASCADE,
        related_name="permission_assignments",
    )
    permission = models.ForeignKey(
        OrganizationPermission,
        on_delete=models.PROTECT,
        related_name="role_assignments",
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["role", "permission"],
                name="unique_role_permission",
            ),
        ]

    def __str__(self):
        return f"{self.role}: {self.permission}"


class OrganizationMembershipRole(models.Model):
    membership = models.ForeignKey(
        "organizations.OrganizationMembership",
        on_delete=models.CASCADE,
        related_name="role_assignments",
    )
    role = models.ForeignKey(
        OrganizationRole,
        on_delete=models.PROTECT,
        related_name="membership_assignments",
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["membership", "role"],
                name="unique_membership_role",
            ),
        ]

    def clean(self):
        super().clean()
        if (
            self.membership_id
            and self.role_id
            and self.membership.organization_id != self.role.organization_id
        ):
            raise ValidationError(
                {"role": "The role must belong to the membership's organization."}
            )

    def __str__(self):
        return f"{self.membership}: {self.role}"
