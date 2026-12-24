from django.db import models


class Customer(models.Model):
    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.PROTECT,
        related_name="customers",
    )
    display_name = models.CharField(max_length=200)
    phone_number = models.CharField(max_length=40)
    email = models.EmailField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["display_name", "pk"]
        indexes = [
            models.Index(
                fields=["organization", "phone_number"],
                name="customer_org_phone_idx",
            ),
        ]

    def __str__(self):
        return self.display_name
