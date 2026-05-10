from django.urls import path
from .views import ProcessImagesView, ProductImagesView

urlpatterns = [
    path('process/', ProcessImagesView.as_view(), name='process_images'),
    path('<int:product_id>/', ProductImagesView.as_view(), name='product_images'),
]