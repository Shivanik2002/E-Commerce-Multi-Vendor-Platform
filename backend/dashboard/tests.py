from decimal import Decimal
from django.test import TestCase
from rest_framework.test import APIClient
from rest_framework import status

from users.models import User
from vendors.models import Vendor
from products.models import Product
from orders.models import Order

class DashboardStatsTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.admin = User.objects.create_user(email='admin@shop.com', username='admin', password='Strongpass123', role='admin')
        self.seller_a = User.objects.create_user(email='a@shop.com', username='a', password='Strongpass123', role='vendor')
        self.seller_b = User.objects.create_user(email='b@shop.com', username='b', password='Strongpass123', role='vendor')
        self.vendor_a = Vendor.objects.create(user=self.seller_a, shop_name='Shop A', is_approved=True)
        self.vendor_b = Vendor.objects.create(user=self.seller_b, shop_name='Shop B', is_approved=True)
        self.customer = User.objects.create_user(email='c@shop.com', username='c', password='Strongpass123', role='customer')

        self.prod_a = Product.objects.create(vendor=self.vendor_a, name='Item A', description='x', price=Decimal('100.00'), stock=10)
        self.prod_b = Product.objects.create(vendor=self.vendor_b, name='Item B', description='x', price=Decimal('250.00'), stock=10)

        # Multi-vendor order: A delivered (2 * 100 = 200), B pending (1 * 250 = 250)
        order = Order.objects.create(customer=self.customer, total_amount=Decimal('450.00'), address='Ujjain')
        order.items.create(product=self.prod_a, quantity=2, price=Decimal('100.00'), status='delivered')
        order.items.create(product=self.prod_b, quantity=1, price=Decimal('250.00'), status='pending')

    def test_vendor_revenue_counts_only_own_delivered_items(self):
        self.client.force_authenticate(user=self.seller_a)
        res_a = self.client.get('/api/dashboard/stats/')
        self.assertEqual(res_a.status_code, status.HTTP_200_OK)
        self.assertEqual(Decimal(str(res_a.data['revenue'])), Decimal('200.00'))

        self.client.force_authenticate(user=self.seller_b)
        res_b = self.client.get('/api/dashboard/stats/')
        self.assertEqual(Decimal(str(res_b.data['revenue'])), Decimal('0.00'))

    def test_admin_and_customer_stats_math(self):
        self.client.force_authenticate(user=self.admin)
        admin_res = self.client.get('/api/dashboard/stats/')
        self.assertEqual(admin_res.status_code, status.HTTP_200_OK)
        self.assertEqual(Decimal(str(admin_res.data['revenue'])), Decimal('200.00'))
        self.assertEqual(admin_res.data['orders'], 1)

        self.client.force_authenticate(user=self.customer)
        cust_res = self.client.get('/api/dashboard/stats/')
        self.assertEqual(Decimal(str(cust_res.data['spent'])), Decimal('450.00'))
