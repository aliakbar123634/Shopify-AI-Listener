from urllib.parse import urlparse

from django.shortcuts import render

# Create your views here.
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from .services import scrape_and_save
from .models import Product


class ScrapeProductView(APIView):

    def post(self, request):
        url = request.data.get('url', '').strip()

        if not url:
            return Response(
                {'error': 'url field required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        def is_valid_aliexpress_url(url):
            try:
                domain = urlparse(url).netloc.lower()
                return any(d in domain for d in [
            'aliexpress.com',
            'aliexpress.us',
            'a.aliexpress.com',
            'm.aliexpress.com'
        ])
            except:
                return False
        if not is_valid_aliexpress_url(url):
            return Response(
                {'error': 'Invalid AliExpress URL'},
                status=status.HTTP_400_BAD_REQUEST
            )
        try:
            product = scrape_and_save(url)
            return Response({
                'success': True,
                'product_id': product.id,
                'title': product.raw_title,
                'price': str(product.price),
                'status': product.status,
                'images_count': product.images.count(),
                'variants_count': product.variants.count(),
                'source_url': product.source_url,
            })

        except Exception as e:
            # Return more debug info
            return Response(
                {
                    'error': str(e),
                    'success': False,
                    'hint': 'Check server console for detailed logs'
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class ProductListView(APIView):

    def get(self, request):
        products = Product.objects.all().order_by('-created_at')[:20]
        data = [{
            'id': p.id,
            'title': p.raw_title,
            'status': p.status,
            'price': str(p.price),
            'images': p.images.count(),
            'variants': p.variants.count(),
            'url': p.source_url,
        } for p in products]
        return Response(data)
