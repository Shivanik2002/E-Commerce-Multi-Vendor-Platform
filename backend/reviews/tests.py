from decimal import Decimal
from django.test import TestCase
from rest_framework.test import APIClient
from rest_framework import status

from users.models import User
from vendors.models import Vendor
from products.models import Product
from orders.models import Order

class ProductReviewTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.seller = User.objects.create_user(email='s@shop.com', username='s1', password='Strongpass123', role='vendor')
        self.vendor = Vendor.objects.create(user=self.seller, shop_name='Shop', is_approved=True)
        self.buyer = User.objects.create_user(email='buyer@shop.com', username='buyer1', password='Strongpass123', role='customer')
        self.non_buyer = User.objects.create_user(email='nobuy@shop.com', username='nobuy1', password='Strongpass123', role='customer')
        self.product = Product.objects.create(vendor=self.vendor, name='Headphones', description='x', price=Decimal('500.00'), stock=10)

        order = Order.objects.create(customer=self.buyer, total_amount=Decimal('500.00'), address='Ujjain')
        order.items.create(product=self.product, quantity=1, price=Decimal('500.00'), status='delivered')

    # 1) Customer who did NOT buy the product cannot review it (400)
    def test_non_buyer_cannot_review_product(self):
        self.client.force_authenticate(user=self.non_buyer)
        res = self.client.post('/api/reviews/', {'product': self.product.id, 'rating': 5, 'comment': 'Fake'}, format='json')
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    # 2) Verified buyer can review once (201), average updates, duplicate review blocked (400)
    def test_verified_buyer_can_review_once_and_average_updates(self):
        self.client.force_authenticate(user=self.buyer)
        res = self.client.post('/api/reviews/', {'product': self.product.id, 'rating': 4, 'comment': 'Great sound!'}, format='json')
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)

        prod_res = self.client.get(f'/api/products/{self.product.id}/')
        self.assertEqual(prod_res.data['avg_rating'], 4.0)
        self.assertEqual(prod_res.data['review_count'], 1)

        dup_res = self.client.post('/api/reviews/', {'product': self.product.id, 'rating': 5, 'comment': 'Again'}, format='json')
        self.assertEqual(dup_res.status_code, status.HTTP_400_BAD_REQUEST)
