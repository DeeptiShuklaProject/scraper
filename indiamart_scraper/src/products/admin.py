from django.contrib import admin
from django.utils.html import format_html
from .models import Product, ProductImage


class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 1
    readonly_fields = ("thumbnail",)

    def thumbnail(self, obj):
        if obj.image_url:
            return format_html('<img src="{}" width="80" height="80" style="object-fit:contain;"/>', obj.image_url)
        return "No Image"

    thumbnail.short_description = "Preview"


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("asin", "title", "price", "brand", "category", "thumbnail", "scraped_at")
    search_fields = ("asin", "title", "brand", "category")
    list_filter = ("brand", "category", "scraped_at")
    inlines = [ProductImageInline]

    def thumbnail(self, obj):
        if obj.image:
            return format_html('<img src="{}" width="80" height="80" style="object-fit:contain;"/>', obj.image)
        return "No Image"

    thumbnail.short_description = "Main Image"


@admin.register(ProductImage)
class ProductImageAdmin(admin.ModelAdmin):
    list_display = ("product", "thumbnail")

    def thumbnail(self, obj):
        if obj.image_url:
            return format_html('<img src="{}" width="80" height="80" style="object-fit:contain;"/>', obj.image_url)
        return "No Image"

    thumbnail.short_description = "Image Preview"

