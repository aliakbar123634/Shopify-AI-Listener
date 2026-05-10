from django.urls import path
from .views import ScrapeProductView, ProductListView

urlpatterns = [
    path('scrape/', ScrapeProductView.as_view(), name='scrape'),
    path('products/', ProductListView.as_view(), name='products'),
]