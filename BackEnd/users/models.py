from django.db import models
from django.contrib.auth.models import AbstractUser
from django.conf import settings
from product.models import Product

class User(AbstractUser):
  phone = models.CharField(max_length=15, blank=True, null=True)

  def __str__(self):
    return self.username


class Favorite(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="favorites")
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("user", "product")

    def __str__(self):
        return f"{self.user} likes {self.product.name}"
