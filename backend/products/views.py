from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from .models import Product, Category, ProductImage
from .serializers import ProductSerializer, CategorySerializer
from users.permissions import IsAdminOrReadOnly
from rest_framework import viewsets, permissions, status, filters



class IsVendorOrReadOnly(permissions.BasePermission):
    def has_permission(self, request, view):
        if request.method in permissions.SAFE_METHODS:
            return True
        if not (request.user.is_authenticated and request.user.role == 'vendor'):
            return False
        from vendors.models import Vendor
        return Vendor.objects.filter(user=request.user, is_approved=True).exists()

    def has_object_permission(self, request, view, obj):
        if request.method in permissions.SAFE_METHODS:
            return True
        return obj.vendor.user == request.user


class ProductViewSet(viewsets.ModelViewSet):
    serializer_class   = ProductSerializer
    permission_classes = [IsVendorOrReadOnly]
    permission_classes = [IsVendorOrReadOnly]
    filter_backends    = [filters.OrderingFilter]
    ordering_fields    = ['price', 'created_at']
    ordering           = ['-created_at']

    def get_queryset(self):
        user = self.request.user
        if user.is_authenticated and user.role == 'vendor':
            qs = Product.objects.filter(vendor__user=user)
        else:
            qs = Product.objects.filter(is_active=True, vendor__is_approved=True)
        
        search   = self.request.query_params.get('search')
        category = self.request.query_params.get('category')
        vendor   = self.request.query_params.get('vendor')
        if search:   qs = qs.filter(name__icontains=search)
        if category: qs = qs.filter(category__slug=category)
        if vendor:   qs = qs.filter(vendor__id=vendor)
        return qs

    def perform_create(self, serializer):
        from vendors.models import Vendor
        vendor, created = Vendor.objects.get_or_create(
            user=self.request.user,
            defaults={
                'shop_name': f"{self.request.user.username}'s Shop",
                'description': f"Store owned by {self.request.user.username}"
            }
        )
        product = serializer.save(vendor=vendor)

        images = self.request.FILES.getlist('images')

        for image in images:
            ProductImage.objects.create(
                product=product,
                image=image
            )

    @action(detail=True, methods=['post'], url_path='add-image')
    def add_image(self, request, pk=None):
        product = self.get_object()
        image = request.FILES.get('image')
        if not image:
            return Response({'detail': 'No image provided.'}, status=status.HTTP_400_BAD_REQUEST)
        img = ProductImage.objects.create(product=product, image=image)
        return Response({'id': img.id}, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['delete'], url_path='images/(?P<image_id>[^/.]+)')
    def delete_image(self, request, pk=None, image_id=None):
        product = self.get_object()
        try:
            img = product.images.get(id=image_id)
        except ProductImage.DoesNotExist:
            return Response({'detail': 'Image not found.'}, status=status.HTTP_404_NOT_FOUND)
        img.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=True, methods=['patch'], url_path='images/(?P<image_id>[^/.]+)/primary')
    def set_primary(self, request, pk=None, image_id=None):
        product = self.get_object()
        try:
            img = product.images.get(id=image_id)
        except ProductImage.DoesNotExist:
            return Response({'detail': 'Image not found.'}, status=status.HTTP_404_NOT_FOUND)
        product.images.update(is_primary=False)
        img.is_primary = True
        img.save()
        return Response({'id': img.id, 'is_primary': True})


class CategoryViewSet(viewsets.ModelViewSet):
    queryset           = Category.objects.all()
    serializer_class   = CategorySerializer
    permission_classes = [IsAdminOrReadOnly]
