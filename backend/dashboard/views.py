from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import permissions
from django.db.models import Sum, F, DecimalField, ExpressionWrapper
from users.models import User
from products.models import Product
from orders.models import Order, OrderItem

class DashboardStatsView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        user = request.user
        if user.role == 'vendor':
            from vendors.models import Vendor
            vendor, created = Vendor.objects.get_or_create(
                user=user,
                defaults={
                    'shop_name': f"{user.username}'s Shop",
                    'description': f"Store owned by {user.username}"
                }
            )
            products = Product.objects.filter(vendor=vendor)
            orders   = Order.objects.filter(items__product__vendor=vendor).distinct()
            revenue  = OrderItem.objects.filter(
                product__vendor=vendor,
                status='delivered',
            ).aggregate(
                t=Sum(ExpressionWrapper(F('quantity') * F('price'), output_field=DecimalField()))
            )['t'] or 0

            return Response({
                'products': products.count(),
                'orders':   orders.count(),
                'revenue':  revenue,
                'pending':  orders.filter(status='pending').count(),
            })

        if user.role == 'admin':
            revenue = OrderItem.objects.filter(status='delivered').aggregate(
                t=Sum(ExpressionWrapper(F('quantity') * F('price'), output_field=DecimalField()))
            )['t'] or 0
            return Response({
                'users':          User.objects.count(),
                'vendors':        User.objects.filter(role='vendor').count(),
                'customers':      User.objects.filter(role='customer').count(),
                'products':       Product.objects.count(),
                'orders':         Order.objects.count(),
                'revenue':        revenue,
                'pending_orders': Order.objects.filter(status='pending').count(),
            })

        # customer
        orders = Order.objects.filter(customer=user)
        return Response({
            'orders':    orders.count(),
            'pending':   orders.filter(status='pending').count(),
            'delivered': orders.filter(status='delivered').count(),
            'spent':     OrderItem.objects.filter(order__customer=user).exclude(status='cancelled').aggregate(
                t=Sum(ExpressionWrapper(F('quantity') * F('price'), output_field=DecimalField()))
            )['t'] or 0,
        })
