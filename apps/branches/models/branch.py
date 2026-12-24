from django.db import models


class Branch(models.Model):
    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.PROTECT,
        related_name="branches",
    )
    name = models.CharField(max_length=150)
    code = models.SlugField(max_length=50)
    address = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["organization__name", "name"]
        constraints = [
            models.UniqueConstraint(
                fields=["organization", "code"],
                name="unique_organization_branch_code",
            ),
        ]

    def __str__(self):
        return f"{self.organization}: {self.name}"
