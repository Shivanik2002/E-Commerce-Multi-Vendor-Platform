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

    # 5) B5: unapproved vendor's product cannot be ordered (400), approved -> 201
    def test_unapproved_vendor_product_cannot_be_ordered(self):
        self.vendor.is_approved = False
        self.vendor.save()

        self.client.force_authenticate(user=self.customer)
        res = self.client.post('/api/orders/', {
            'address': '123 Main Street',
            'items': [{'product_id': self.product.id, 'quantity': 1}],
        }, format='json')
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

        # Approve vendor -> now order succeeds
        self.vendor.is_approved = True
        self.vendor.save()
        res2 = self.client.post('/api/orders/', {
            'address': '123 Main Street',
            'items': [{'product_id': self.product.id, 'quantity': 1}],
        }, format='json')
        self.assertEqual(res2.status_code, status.HTTP_201_CREATED)

    # 6) B4: cancelling an order restores stock; cancelling twice doesn't double stock
    def test_cancel_order_restores_stock_once(self):
        self.client.force_authenticate(user=self.customer)
        create_res = self.client.post('/api/orders/', {
            'address': '123 Main Street',
            'items': [{'product_id': self.product.id, 'quantity': 2}],
        }, format='json')
        order_id = create_res.data['id']
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 3)

        # Cancel order as vendor -> stock returns to 5
        self.client.force_authenticate(user=self.seller)
        cancel_res = self.client.patch(
            f'/api/orders/{order_id}/update_status/',
            {'status': 'cancelled'},
            format='json',
        )
        self.assertEqual(cancel_res.status_code, status.HTTP_200_OK)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 5)

        # Cancel again -> stock must remain 5 (no double refund)
        self.client.patch(
            f'/api/orders/{order_id}/update_status/',
            {'status': 'cancelled'},
            format='json',
        )
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 5)

    # 7) B6: customer "spent" excludes cancelled orders
    def test_dashboard_spent_excludes_cancelled_orders(self):
        self.client.force_authenticate(user=self.customer)
        # Order 1 (₹80) -> will be delivered
        r1 = self.client.post('/api/orders/', {
            'address': '123 Main Street',
            'items': [{'product_id': self.product.id, 'quantity': 2}],
        }, format='json')
        # Order 2 (₹40) -> will be cancelled
        r2 = self.client.post('/api/orders/', {
            'address': '123 Main Street',
            'items': [{'product_id': self.product.id, 'quantity': 1}],
        }, format='json')

        self.client.force_authenticate(user=self.seller)
        self.client.patch(f"/api/orders/{r1.data['id']}/update_status/", {'status': 'delivered'}, format='json')
        self.client.patch(f"/api/orders/{r2.data['id']}/update_status/", {'status': 'cancelled'}, format='json')

        self.client.force_authenticate(user=self.customer)
        stats = self.client.get('/api/dashboard/stats/')
        self.assertEqual(Decimal(str(stats.data['spent'])), Decimal('80.00'))

class OrderPermissionTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.seller_a = User.objects.create_user(email='a@shop.com', username='a', password='Strongpass123', role='vendor')
        self.seller_b = User.objects.create_user(email='b@shop.com', username='b', password='Strongpass123', role='vendor')
        self.vendor_a = Vendor.objects.create(user=self.seller_a, shop_name='A', is_approved=True)
        self.vendor_b = Vendor.objects.create(user=self.seller_b, shop_name='B', is_approved=True)
        self.customer = User.objects.create_user(email='c@shop.com', username='c', password='Strongpass123', role='customer')
        self.product_a = Product.objects.create(vendor=self.vendor_a, name='A-item', description='x', price=Decimal('10.00'), stock=5)
        # an order (belongs to the customer) containing vendor A's product
        self.order = Order.objects.create(customer=self.customer, total_amount=Decimal('10.00'), address='x')
        self.order.items.create(product=self.product_a, quantity=1, price=Decimal('10.00'))

    # A3: customer cannot edit or delete their order directly
    def test_customer_cannot_patch_order_directly(self):
        self.client.force_authenticate(user=self.customer)
        res = self.client.patch(f'/api/orders/{self.order.id}/', {'status': 'delivered'}, format='json')
        self.assertEqual(res.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)

    def test_customer_cannot_delete_order(self):
        self.client.force_authenticate(user=self.customer)
        res = self.client.delete(f'/api/orders/{self.order.id}/')
        self.assertEqual(res.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)

    # A3: customer can still read and create
    def test_customer_can_still_read_order(self):
        self.client.force_authenticate(user=self.customer)
        res = self.client.get(f'/api/orders/{self.order.id}/')
        self.assertEqual(res.status_code, status.HTTP_200_OK)

    # A4: a vendor with no stake in the order is blocked
    def test_other_vendor_cannot_update_status(self):
        self.client.force_authenticate(user=self.seller_b)
        res = self.client.patch(f'/api/orders/{self.order.id}/update_status/', {'status': 'shipped'}, format='json')
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

    # A4: the vendor who owns an item can update it
    def test_owning_vendor_can_update_status(self):
        self.client.force_authenticate(user=self.seller_a)
        res = self.client.patch(f'/api/orders/{self.order.id}/update_status/', {'status': 'shipped'}, format='json')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
