from rest_framework import viewsets, mixins, permissions, status
from rest_framework.response import Response
from rest_framework.decorators import action
from django.shortcuts import get_object_or_404
from django.db import transaction
from products.models import Product
from .models import Order
from .serializers import OrderSerializer, OrderCreateSerializer, OrderStatusSerializer

class OrderViewSet(mixins.ListModelMixin,
                   mixins.RetrieveModelMixin,
                   mixins.CreateModelMixin,
                   viewsets.GenericViewSet):
    serializer_class = OrderSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user

        if user.role == 'admin':
            return Order.objects.all().order_by('-created_at')

        if user.role == 'vendor':
            from vendors.models import Vendor
            vendor, created = Vendor.objects.get_or_create(
                user=user,
                defaults={
                    'shop_name': f"{user.username}'s Shop",
                    'description': f"Store owned by {user.username}"
                }
            )

            return Order.objects.filter(
                items__product__vendor=vendor
            ).distinct().order_by('-created_at')

        return Order.objects.filter(
            customer=user
        ).order_by('-created_at')

    def create(self, request):
        serializer = OrderCreateSerializer(
            data=request.data,
            context={'request': request}
        )

        if serializer.is_valid():
            order = serializer.save()
            return Response(
                OrderSerializer(order).data,
                status=status.HTTP_201_CREATED
            )

        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )

    @action(detail=True, methods=['patch'])
    def update_status(self, request, pk=None):
        user = request.user
        if user.role not in ['admin', 'vendor']:
            return Response(
                {'detail': 'Permission denied'},
                status=status.HTTP_403_FORBIDDEN
            )

        order = get_object_or_404(Order, pk=pk)

        # A4: a vendor may only update an order that contains at least one of their products
        if user.role == 'vendor':
            owns_item = order.items.filter(product__vendor__user=user).exists()
            if not owns_item:
                return Response(
                    {'detail': 'This order contains none of your products.'},
                    status=status.HTTP_403_FORBIDDEN,
                )

        serializer = OrderStatusSerializer(
            order,
            data=request.data,
            partial=True
        )
        serializer.is_valid(raise_exception=True)
        new_status = serializer.validated_data.get('status')

        with transaction.atomic():
            if new_status == 'cancelled' and order.status != 'cancelled':
                for item in order.items.select_related('product'):
                    product = Product.objects.select_for_update().get(id=item.product_id)
                    product.stock += item.quantity
                    product.save()
            serializer.save()

        return Response(serializer.data)
