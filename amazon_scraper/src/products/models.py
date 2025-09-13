from django.db import models

class Product(models.Model):
    asin = models.CharField(max_length=50, unique=True, null=True, blank=True)
    title = models.TextField(null=True, blank=True)
    price = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    price_text = models.CharField(max_length=64, null=True, blank=True)
    rating = models.FloatField(null=True, blank=True)
    reviews = models.IntegerField(null=True, blank=True)
    url = models.URLField(max_length=500)
    image = models.URLField(max_length=500, null=True, blank=True)
    availability = models.CharField(max_length=128, null=True, blank=True)
    brand = models.CharField(max_length=128, null=True, blank=True)
    category = models.CharField(max_length=128, null=True, blank=True)
    description = models.TextField(null=True, blank=True)
    source = models.CharField(max_length=50, null=True, blank=True)  
    scraped_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.title or self.asin}"





class ProductImage(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="gallery")
    image_url = models.URLField(max_length=2000, null=True, blank=True)


    def __str__(self):
        return f"{self.product.title} - {self.image_url}"
