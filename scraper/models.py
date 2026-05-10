
from django.db import models

class Product(models.Model):
    SOURCE_CHOICES = [
        ('aliexpress', 'AliExpress'),
        ('manual', 'Manual'),
    ]
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('scraped', 'Scraped'),
        ('image_done', 'Image Done'),
        ('ai_done', 'AI Done'),
        ('pushed', 'Pushed to Shopify'),
        ('failed', 'Failed'),
    ]

    source = models.CharField(max_length=20, choices=SOURCE_CHOICES, default='aliexpress')
    source_url = models.URLField(unique=True)
    source_id = models.CharField(max_length=100, blank=True)

    raw_title = models.CharField(max_length=500, blank=True)
    raw_description = models.TextField(blank=True)
    price = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    currency = models.CharField(max_length=5, default='USD')

    ai_title = models.CharField(max_length=500, blank=True)
    ai_description = models.TextField(blank=True)
    seo_meta_title = models.CharField(max_length=70, blank=True)
    seo_meta_desc = models.CharField(max_length=160, blank=True)
    seo_tags = models.JSONField(default=list)

    shopify_product_id = models.CharField(max_length=100, blank=True)
    shopify_pushed = models.BooleanField(default=False)

    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    error_log = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.raw_title or self.source_url


class ProductVariant(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='variants')
    name = models.CharField(max_length=200)
    sku = models.CharField(max_length=100, blank=True)
    price = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    stock = models.IntegerField(default=0)
    attributes = models.JSONField(default=dict)  # {"color": "Red", "size": "XL"}

    def __str__(self):
        return f"{self.product.raw_title} — {self.name}"


class ProductImage(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='images')
    original_url = models.URLField()
    cleaned_url = models.URLField(blank=True)
    is_primary = models.BooleanField(default=False)
    order = models.IntegerField(default=0)

    def __str__(self):
        return f"Image {self.order} — {self.product.raw_title}"