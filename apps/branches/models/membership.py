from django.core.exceptions import ValidationError
from django.db import models


class OrganizationMembershipBranch(models.Model):
    membership = models.ForeignKey(
        "organizations.OrganizationMembership",
        on_delete=models.CASCADE,
        related_name="branch_assignments",
    )
    branch = models.ForeignKey(
        "branches.Branch",
        on_delete=models.PROTECT,
        related_name="membership_assignments",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["membership", "branch"],
                name="unique_membership_branch",
            ),
        ]

    def clean(self):
        super().clean()
        if (
            self.membership_id
            and self.branch_id
            and self.membership.organization_id != self.branch.organization_id
        ):
            raise ValidationError(
                {"branch": "The branch must belong to the membership's organization."}
            )

    def __str__(self):
        return f"{self.membership}: {self.branch}"
