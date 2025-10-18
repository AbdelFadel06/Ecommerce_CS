from django.db import models
from django.conf import settings
# Create your models here.


class Category (models.Model):
  name = models.CharField(max_length=50)
  description = models.TextField(null=True, blank=True)

  def __str__ (self):
    return self.name


class Product(models.Model):
  name = models.CharField(max_length=50)
  description = models.TextField()
  price = models.DecimalField(max_digits=10, decimal_places=2)
  compare_price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
  categories = models.ManyToManyField(Category, related_name='products')
  featured = models.BooleanField(default=False)
  in_stock = models.BooleanField(default=True)
  created_at = models.DateTimeField(auto_now_add=True)
  updated_at = models.DateTimeField(auto_now=True)

  @property
  def has_discount(self):
    return self.compare_price and self.compare_price> self.price

  @property
  def discount_percentage(self):
    if self.has_discount:
      return int(((self.compare_price - self.price)/ self.compare_price)*100)
    return 0


class ProductImage(models.Model):
  product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='images')
  image = models.ImageField(upload_to='products/', blank=True, null=True)
  is_default = models.BooleanField(default=False)
  alt_text = models.CharField(max_length=50, null=True, blank=True)

  class Meta:
    ordering = ['-is_default', 'id']


class ProductAttribute(models.Model):
  name = models.CharField(max_length=50)
  description = models.TextField()

class ProductAttributeValue(models.Model):
  product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='attributes')
  attribute = models.ForeignKey(ProductAttribute, on_delete=models.CASCADE)
  value = models.CharField(max_length=50)

  class Meta:
    unique_together = [ 'product', 'attribute']

class Inventory(models.Model):
  product = models.OneToOneField(Product, on_delete=models.CASCADE, related_name='inventory')
  quantity = models.IntegerField(default=0)
  low_stock = models.IntegerField(default=5)

  @property
  def is_low_stock(self):
    return self.quantity <= self.low_stock


class InventoryHistory(models.Model):
  inventory= models.ForeignKey(Inventory, on_delete=models.CASCADE, related_name='history')
  quantity = models.IntegerField()
  reason = models.CharField(max_length=200)
  created_at = models.DateTimeField(auto_now_add=True)




