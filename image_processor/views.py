from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from .services import process_product_images
from scraper.models import Product


class ProcessImagesView(APIView):

    def post(self, request):
        product_id = request.data.get('product_id')

        if not product_id:
            return Response(
                {'error': 'product_id required'},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            product = Product.objects.get(id=product_id)
        except Product.DoesNotExist:
            return Response(
                {'error': f'Product {product_id} nahi mila'},
                status=status.HTTP_404_NOT_FOUND
            )

        if product.status == 'pending':
            return Response(
                {'error': 'Pehle product scrape karo — /api/scrape/ use karo'},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            product = process_product_images(product_id)

            images = product.images.all().order_by('order')
            image_data = [{
                'id': img.id,
                'order': img.order,
                'original_url': img.original_url,
                'cleaned_url': img.cleaned_url,
                'background_removed': bool(img.cleaned_url),
                'is_primary': img.is_primary,
            } for img in images]

            return Response({
                'success': True,
                'product_id': product.id,
                'product_title': product.raw_title,
                'status': product.status,
                'total_images': len(image_data),
                'processed': sum(1 for i in image_data if i['background_removed']),
                'images': image_data,
            })

        except Exception as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class ProductImagesView(APIView):
    """Ek product ki sab images dekho"""

    def get(self, request, product_id):
        try:
            product = Product.objects.get(id=product_id)
        except Product.DoesNotExist:
            return Response({'error': 'Product nahi mila'}, status=404)

        images = product.images.all().order_by('order')
        data = [{
            'id': img.id,
            'order': img.order,
            'original_url': img.original_url,
            'cleaned_url': img.cleaned_url,
            'background_removed': bool(img.cleaned_url),
            'is_primary': img.is_primary,
        } for img in images]

        return Response({
            'product_id': product.id,
            'product_title': product.raw_title,
            'status': product.status,
            'total_images': len(data),
            'images': data,
        })