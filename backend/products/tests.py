from decimal import Decimal
from django.test import TestCase
from rest_framework.test import APIClient
from rest_framework import status

from users.models import User
from vendors.models import Vendor
from .models import Product


class ProductCatalogTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.seller = User.objects.create_user(
            email='seller@test.com', username='seller1',
            password='Strongpass123', role='vendor',
        )
        self.vendor = Vendor.objects.create(
            user=self.seller, shop_name='Test Shop', is_approved=False,
        )
        self.product = Product.objects.create(
            vendor=self.vendor, name='Keyboard',
            description='Mechanical keyboard', price=Decimal('100.00'), stock=10,
        )

    # B5: unapproved vendor product hidden from public catalog until approved
    def test_unapproved_vendor_hidden_from_catalog(self):
        res = self.client.get('/api/products/')
        results = res.data if isinstance(res.data, list) else res.data.get('results', [])
        self.assertEqual(len(results), 0)

        self.vendor.is_approved = True
        self.vendor.save()

        res2 = self.client.get('/api/products/')
        results2 = res2.data if isinstance(res2.data, list) else res2.data.get('results', [])
        self.assertEqual(len(results2), 1)

    # B8: GET includes is_active and vendor can PATCH it to False
    def test_vendor_can_toggle_is_active(self):
        self.vendor.is_approved = True
        self.vendor.save()

        res = self.client.get(f'/api/products/{self.product.id}/')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertTrue(res.data['is_active'])

        self.client.force_authenticate(user=self.seller)
        patch_res = self.client.patch(
            f'/api/products/{self.product.id}/',
            {'is_active': False},
            format='json',
        )
        self.assertEqual(patch_res.status_code, status.HTTP_200_OK)
        self.assertFalse(patch_res.data['is_active'])

    # D1: ordering by price ascending and descending
    def test_product_ordering_by_price(self):
        self.vendor.is_approved = True
        self.vendor.save()
        Product.objects.create(
            vendor=self.vendor, name='Mouse',
            description='Wireless mouse', price=Decimal('25.00'), stock=5,
        )

        res_asc = self.client.get('/api/products/?ordering=price')
        items_asc = res_asc.data.get('results', res_asc.data)
        self.assertEqual([p['name'] for p in items_asc], ['Mouse', 'Keyboard'])

        res_desc = self.client.get('/api/products/?ordering=-price')
        items_desc = res_desc.data.get('results', res_desc.data)
        self.assertEqual([p['name'] for p in items_desc], ['Keyboard', 'Mouse'])
