from decimal import Decimal
from django.test import TestCase
from rest_framework.test import APIClient
from rest_framework import status
from users.models import User
from vendors.models import Vendor
from products.models import Product
from django.core import mail

class UserAndWishlistTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.seller = User.objects.create_user(email='s@shop.com', username='s1', password='Strongpass123', role='vendor')
        self.vendor = Vendor.objects.create(user=self.seller, shop_name='Shop', is_approved=True)
        self.customer = User.objects.create_user(email='c@shop.com', username='c1', password='Strongpass123', role='customer')
        self.product = Product.objects.create(vendor=self.vendor, name='Smart Lamp', description='x', price=Decimal('750.00'), stock=5)

    # Part C: user cannot self-register as admin
    def test_register_blocks_admin_role(self):
        res = self.client.post('/api/auth/register/', {
            'username': 'hacker',
            'email': 'hacker@shop.com',
            'password': 'Strongpass123',
            'role': 'admin',
        }, format='json')
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    # Part C: /api/users/ is admin-only
    def test_user_list_is_admin_only(self):
        admin = User.objects.create_user(email='adm@shop.com', username='adm', password='Strongpass123', role='admin')

        self.client.force_authenticate(user=self.customer)
        res_cust = self.client.get('/api/users/')
        self.assertEqual(res_cust.status_code, status.HTTP_403_FORBIDDEN)

        self.client.force_authenticate(user=admin)
        res_admin = self.client.get('/api/users/')
        self.assertEqual(res_admin.status_code, status.HTTP_200_OK)

    # D5: customer can add, list, and remove products from wishlist
    def test_wishlist_toggle_and_list(self):
        self.client.force_authenticate(user=self.customer)

        # Add to wishlist
        add_res = self.client.post('/api/auth/wishlist/', {'product_id': self.product.id}, format='json')
        self.assertEqual(add_res.status_code, status.HTTP_200_OK)
        self.assertTrue(add_res.data['wishlisted'])

        # List wishlist
        list_res = self.client.get('/api/auth/wishlist/')
        self.assertEqual(list_res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(list_res.data), 1)
        self.assertEqual(list_res.data[0]['id'], self.product.id)

        # Toggle again -> removes from wishlist
        rem_res = self.client.post('/api/auth/wishlist/', {'product_id': self.product.id}, format='json')
        self.assertFalse(rem_res.data['wishlisted'])

class PasswordResetTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(
            email='resetme@shop.com', username='resetuser',
            password='OldPassword123', role='customer',
        )

    def test_password_reset_flow(self):
        from django.contrib.auth.tokens import PasswordResetTokenGenerator
        from django.utils.http import urlsafe_base64_encode
        from django.utils.encoding import force_bytes

        req_res = self.client.post('/api/auth/password-reset/', {'email': 'resetme@shop.com'}, format='json')
        self.assertEqual(req_res.status_code, status.HTTP_200_OK)
        self.assertNotIn('dev_reset_path', req_res.data)
        unknown_res = self.client.post('/api/auth/password-reset/', {'email': 'nobody@shop.com'}, format='json')
        self.assertEqual(req_res.data, unknown_res.data)


        uid = urlsafe_base64_encode(force_bytes(self.user.pk))
        token = PasswordResetTokenGenerator().make_token(self.user)

        confirm_res = self.client.post('/api/auth/password-reset/confirm/', {
            'uid': uid,
            'token': token,
            'new_password': 'NewPassword456',
        }, format='json')
        self.assertEqual(confirm_res.status_code, status.HTTP_200_OK)

        login_res = self.client.post('/api/auth/login/', {
            'email': 'resetme@shop.com',
            'password': 'NewPassword456',
        }, format='json')
        self.assertEqual(login_res.status_code, status.HTTP_200_OK)

class PasswordResetEmailTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(
            email='reset@example.com',
            username='resetuser',
            password='oldpassword123',
            role='customer',
        )

    def test_reset_request_sends_email_for_real_user(self):
        res = self.client.post('/api/auth/password-reset/', {'email': 'reset@example.com'}, format='json')
        self.assertEqual(res.status_code, 200)
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn('/reset-password/', mail.outbox[0].body)
        self.assertEqual(mail.outbox[0].to, ['reset@example.com'])

    def test_reset_request_sends_nothing_for_unknown_email(self):
        res = self.client.post('/api/auth/password-reset/', {'email': 'nobody@example.com'}, format='json')
        self.assertEqual(res.status_code, 200)
        self.assertEqual(len(mail.outbox), 0)