# products/views.py
from django.views.generic import ListView
from .models import Product

class ProductListView(ListView):
    model = Product
    template_name = 'products/product_list.html'  # create this template if you want a frontend
    context_object_name = 'products'
    paginate_by = 20
    ordering = ['-scraped_at']


