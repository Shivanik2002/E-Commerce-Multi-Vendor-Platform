from rest_framework import viewsets, mixins, permissions, status
from rest_framework.response import Response
from rest_framework.decorators import action
from django.shortcuts import get_object_or_404
from django.db import transaction
from products.models import Product
from .models import Order
from .serializers import OrderSerializer, OrderCreateSerializer
from django.http import HttpResponse
from django.utils.html import escape
from .emails import send_order_status_email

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
            transaction.on_commit(lambda: send_order_status_email(order, 'placed'))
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

        new_status = request.data.get('status')
        if new_status not in dict(Order.STATUS):
            return Response(
                {'detail': 'Invalid status.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # A4 + B7: admin updates all items; vendor updates only their own items
        if user.role == 'admin':
            items = order.items.all()
        else:
            items = order.items.filter(product__vendor__user=user)
            if not items.exists():
                return Response(
                    {'detail': 'This order contains none of your products.'},
                    status=status.HTTP_403_FORBIDDEN,
                )

        with transaction.atomic():
            for item in items.select_related('product'):
                if new_status == 'cancelled' and item.status != 'cancelled':
                    product = Product.objects.select_for_update().get(id=item.product_id)
                    product.stock += item.quantity
                    product.save()
                item.status = new_status
                item.save(update_fields=['status'])

            order.recalc_status()

            if new_status in ['delivered', 'cancelled']:
                transaction.on_commit(lambda: send_order_status_email(order, new_status))


        return Response(OrderSerializer(order).data)

    @action(detail=True, methods=['get'])
    def invoice(self, request, pk=None):
        order = get_object_or_404(self.get_queryset(), pk=pk)
        rows = ''.join(
            f"<tr><td>{escape(item.product.name)}</td><td>{escape(item.status)}</td>"
            f"<td>{item.quantity}</td><td>₹{item.price}</td><td>₹{item.get_subtotal()}</td></tr>"
            for item in order.items.select_related('product')
        )
        html = f"""<!doctype html>
<html><head><meta charset="utf-8"><title>Invoice #{order.id}</title>
<style>
  body {{ font-family: Arial, sans-serif; padding: 32px; color: #111; }}
  table {{ width: 100%; border-collapse: collapse; margin-top: 20px; }}
  th, td {{ border: 1px solid #ddd; padding: 10px; text-align: left; }}
  th {{ background: #f4f4f4; }}
</style></head>
<body onload="window.print()">
  <h1>Tax Invoice — Order #{order.id}</h1>
  <p><strong>Customer:</strong> {escape(order.customer.email)}</p>
  <p><strong>Date:</strong> {order.created_at.strftime('%Y-%m-%d %H:%M')}</p>
  <p><strong>Delivery Address:</strong> {escape(order.address)}</p>
  <p><strong>Overall Status:</strong> {escape(order.status.upper())}</p>
  <table>
    <thead><tr><th>Product</th><th>Item Status</th><th>Qty</th><th>Unit Price</th><th>Subtotal</th></tr></thead>
    <tbody>{rows}</tbody>
  </table>
  <h2 style="text-align:right; margin-top:20px;">Grand Total: ₹{order.total_amount}</h2>
</body></html>"""
        return HttpResponse(html, content_type='text/html')


