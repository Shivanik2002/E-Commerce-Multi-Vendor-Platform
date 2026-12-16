from django.test import TestCase
from rest_framework.test import APIClient
from rest_framework import status

from users.models import User
from products.models import Category
from .models import Vendor


class VendorOnboardingTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.admin = User.objects.create_user(
            email='admin@shop.com', username='admin1',
            password='Strongpass123', role='admin',
        )
        self.category = Category.objects.create(name='Electronics', slug='electronics')

    # 1) Registering as vendor without shop_name fails (400)
    def test_vendor_registration_requires_shop_name(self):
        res = self.client.post('/api/auth/register/', {
            'username': 'newvendor',
            'email': 'newv@shop.com',
            'password': 'Strongpass123',
            'role': 'vendor',
        }, format='json')
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('shop_name', res.data)

    # 2) Registering as vendor with shop_name creates unapproved Vendor with custom name
    def test_vendor_registration_saves_custom_shop_name_and_unapproved(self):
        res = self.client.post('/api/auth/register/', {
            'username': 'techseller',
            'email': 'tech@shop.com',
            'password': 'Strongpass123',
            'role': 'vendor',
            'shop_name': 'Tech World Store',
            'description': 'Best gadgets',
        }, format='json')
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)

        vendor = Vendor.objects.get(user__email='tech@shop.com')
        self.assertEqual(vendor.shop_name, 'Tech World Store')
        self.assertFalse(vendor.is_approved)

    # 3) Unapproved vendor cannot create products (403); /auth/me shows is_approved=False
    def test_unapproved_vendor_cannot_create_product_until_approved(self):
        self.client.post('/api/auth/register/', {
            'username': 'gatevendor',
            'email': 'gate@shop.com',
            'password': 'Strongpass123',
            'role': 'vendor',
            'shop_name': 'Gate Store',
        }, format='json')
        seller = User.objects.get(email='gate@shop.com')
        vendor = Vendor.objects.get(user=seller)

        self.client.force_authenticate(user=seller)
        me_res = self.client.get('/api/auth/me/')
        self.assertFalse(me_res.data['is_approved'])

        prod_res = self.client.post('/api/products/', {
            'name': 'Blocked Phone',
            'description': 'Should fail',
            'price': '999.00',
            'stock': 5,
            'category': self.category.id,
        }, format='json')
        self.assertEqual(prod_res.status_code, status.HTTP_403_FORBIDDEN)

        # 4) Admin approves vendor -> now /auth/me has is_approved=True and product creation works (201)
        self.client.force_authenticate(user=self.admin)
        app_res = self.client.patch(f'/api/vendors/{vendor.id}/approve/')
        self.assertEqual(app_res.status_code, status.HTTP_200_OK)

        self.client.force_authenticate(user=seller)
        me_res2 = self.client.get('/api/auth/me/')
        self.assertTrue(me_res2.data['is_approved'])

        prod_res2 = self.client.post('/api/products/', {
            'name': 'Approved Phone',
            'description': 'Now allowed',
            'price': '999.00',
            'stock': 5,
            'category': self.category.id,
        }, format='json')
        self.assertEqual(prod_res2.status_code, status.HTTP_201_CREATED)
