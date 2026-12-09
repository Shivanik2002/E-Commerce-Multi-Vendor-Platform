from decimal import Decimal
from django.test import TestCase
from rest_framework.test import APIClient
from rest_framework import status

from users.models import User
from vendors.models import Vendor
from products.models import Product
from .models import Order


class OrderCreateTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.seller = User.objects.create_user(
            email='seller@test.com', username='seller1',
            password='Strongpass123', role='vendor',
        )
        self.vendor = Vendor.objects.create(
            user=self.seller, shop_name='Test Shop', is_approved=True,
        )
        self.customer = User.objects.create_user(
            email='cust@test.com', username='cust1',
            password='Strongpass123', role='customer',
        )
        self.product = Product.objects.create(
            vendor=self.vendor, name='Mouse',
            description='A wireless mouse', price=Decimal('40.00'), stock=5,
        )

    # 1) Happy path: server computes the total, stock drops
    def test_order_success(self):
        self.client.force_authenticate(user=self.customer)
        res = self.client.post('/api/orders/', {
            'address': '123 Main Street',
            'items': [{'product_id': self.product.id, 'quantity': 2}],
            'total_amount': 1,          # bogus value — the server must ignore it
        }, format='json')
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Decimal(res.data['total_amount']), Decimal('80.00'))
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 3)

    # 2) B1 + B2: too much quantity -> 400, stock unchanged, nothing saved
    def test_order_fails_when_not_enough_stock(self):
        self.client.force_authenticate(user=self.customer)
        res = self.client.post('/api/orders/', {
            'address': '123 Main Street',
            'items': [{'product_id': self.product.id, 'quantity': 99}],
        }, format='json')
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 5)        # untouched
        self.assertEqual(Order.objects.count(), 0)     # rolled back (proves atomic)

    # 3) B3: invalid product_id -> 400, not 500
    def test_invalid_product_id_returns_400(self):
        self.client.force_authenticate(user=self.customer)
        res = self.client.post('/api/orders/', {
            'address': '123 Main Street',
            'items': [{'product_id': 999999, 'quantity': 1}],
        }, format='json')
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(Order.objects.count(), 0)

    # Bonus) anonymous user cannot create an order
    def test_anonymous_cannot_order(self):
        res = self.client.post('/api/orders/', {
            'address': '123 Main Street',
            'items': [{'product_id': self.product.id, 'quantity': 1}],
        }, format='json')
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)
