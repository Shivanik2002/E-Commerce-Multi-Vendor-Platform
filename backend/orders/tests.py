from decimal import Decimal
from django.test import TestCase
from rest_framework.test import APIClient
from rest_framework import status
from users.models import User
from vendors.models import Vendor
from products.models import Product
from .models import Order
from django.core import mail
from unittest.mock import patch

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

class PerVendorStatusTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.seller_a = User.objects.create_user(email='a@shop.com', username='a', password='Strongpass123', role='vendor')
        self.seller_b = User.objects.create_user(email='b@shop.com', username='b', password='Strongpass123', role='vendor')
        self.vendor_a = Vendor.objects.create(user=self.seller_a, shop_name='A', is_approved=True)
        self.vendor_b = Vendor.objects.create(user=self.seller_b, shop_name='B', is_approved=True)
        self.customer = User.objects.create_user(email='c@shop.com', username='c', password='Strongpass123', role='customer')
        self.pa = Product.objects.create(vendor=self.vendor_a, name='A-item', description='x', price=Decimal('10.00'), stock=5)
        self.pb = Product.objects.create(vendor=self.vendor_b, name='B-item', description='x', price=Decimal('20.00'), stock=5)
        # one multi-vendor order with both items
        self.order = Order.objects.create(customer=self.customer, total_amount=Decimal('30.00'), address='x')
        self.item_a = self.order.items.create(product=self.pa, quantity=1, price=Decimal('10.00'))
        self.item_b = self.order.items.create(product=self.pb, quantity=1, price=Decimal('20.00'))

    def test_vendor_only_updates_own_item(self):
        self.client.force_authenticate(user=self.seller_a)
        res = self.client.patch(f'/api/orders/{self.order.id}/update_status/', {'status': 'shipped'}, format='json')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.item_a.refresh_from_db(); self.item_b.refresh_from_db()
        self.assertEqual(self.item_a.status, 'shipped')   # A's item moved
        self.assertEqual(self.item_b.status, 'pending')   # B's item untouched

    def test_cancel_restores_only_that_vendors_stock(self):
        self.client.force_authenticate(user=self.seller_a)
        self.client.patch(f'/api/orders/{self.order.id}/update_status/', {'status': 'cancelled'}, format='json')
        self.pa.refresh_from_db(); self.pb.refresh_from_db()
        self.assertEqual(self.pa.stock, 6)   # A's stock restored (5 + 1)
        self.assertEqual(self.pb.stock, 5)   # B's stock unchanged

    def test_order_summary_is_derived(self):
        # A delivered, B pending -> overall should be 'shipped' (in progress)
        self.item_a.status = 'delivered'; self.item_a.save()
        self.order.recalc_status(); self.order.refresh_from_db()
        self.assertEqual(self.order.status, 'shipped')

class OrderInvoiceTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.seller = User.objects.create_user(
            email='inv_seller@shop.com', username='invseller',
            password='Strongpass123', role='vendor',
        )
        self.vendor = Vendor.objects.create(
            user=self.seller, shop_name='Invoice Shop', is_approved=True,
        )
        self.customer = User.objects.create_user(
            email='inv_cust@shop.com', username='invcust',
            password='Strongpass123', role='customer',
        )
        self.other_customer = User.objects.create_user(
            email='other_cust@shop.com', username='othercust',
            password='Strongpass123', role='customer',
        )
        self.product = Product.objects.create(
            vendor=self.vendor, name='Laptop Stand',
            description='Aluminum stand', price=Decimal('1200.00'), stock=10,
        )
        self.order = Order.objects.create(
            customer=self.customer, total_amount=Decimal('1200.00'), address='10 Free Ganj, Ujjain',
        )
        self.order.items.create(product=self.product, quantity=1, price=Decimal('1200.00'))

    # D3: customer can download HTML invoice for their own order
    def test_customer_can_get_own_order_invoice(self):
        self.client.force_authenticate(user=self.customer)
        res = self.client.get(f'/api/orders/{self.order.id}/invoice/')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        html = res.content.decode()
        self.assertIn(f'Order #{self.order.id}', html)
        self.assertIn('Laptop Stand', html)

    # D3: another customer cannot view someone else's invoice
    def test_other_customer_cannot_view_invoice(self):
        self.client.force_authenticate(user=self.other_customer)
        res = self.client.get(f'/api/orders/{self.order.id}/invoice/')
        self.assertEqual(res.status_code, status.HTTP_404_NOT_FOUND)

    # Security: invoice escapes HTML against stored XSS
    def test_invoice_escapes_html_against_xss(self):
        self.product.name = '<script>alert("xss")</script>'
        self.product.save()
        self.order.address = '<b>Malicious Address</b>'
        self.order.save()

        self.client.force_authenticate(user=self.customer)
        res = self.client.get(f'/api/orders/{self.order.id}/invoice/')
        html = res.content.decode()
        self.assertNotIn('<script>alert("xss")</script>', html)
        self.assertIn('&lt;script&gt;alert(&quot;xss&quot;)&lt;/script&gt;', html)
        self.assertNotIn('<b>Malicious Address</b>', html)

class OrderPaymentTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.seller = User.objects.create_user(email='pay_s@shop.com', username='pays', password='Strongpass123', role='vendor')
        self.vendor = Vendor.objects.create(user=self.seller, shop_name='Pay Shop', is_approved=True)
        self.customer = User.objects.create_user(email='pay_c@shop.com', username='payc', password='Strongpass123', role='customer')
        self.product = Product.objects.create(vendor=self.vendor, name='Charger', description='x', price=Decimal('300.00'), stock=5)

    def test_checkout_records_cod_and_online_payment_methods(self):
        self.client.force_authenticate(user=self.customer)
        r_cod = self.client.post('/api/orders/', {
            'address': 'Ujjain',
            'items': [{'product_id': self.product.id, 'quantity': 1}],
        }, format='json')
        self.assertEqual(r_cod.status_code, status.HTTP_201_CREATED)
        self.assertEqual(r_cod.data['payment_method'], 'cod')
        self.assertEqual(r_cod.data['payment_status'], 'pending')

        r_online = self.client.post('/api/orders/', {
            'address': 'Ujjain',
            'payment_method': 'online',
            'items': [{'product_id': self.product.id, 'quantity': 1}],
        }, format='json')
        self.assertEqual(r_online.status_code, status.HTTP_201_CREATED)
        self.assertEqual(r_online.data['payment_method'], 'online')
        self.assertEqual(r_online.data['payment_status'], 'pending')
class OrderEmailNotificationTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.customer = User.objects.create_user(
            email='buyer@example.com', username='buyer1', password='pass1234', role='customer'
        )
        vendor_user = User.objects.create_user(
            email='seller@example.com', username='seller1', password='pass1234', role='vendor'
        )
        self.vendor = Vendor.objects.create(user=vendor_user, shop_name='Tech Mart', is_approved=True)
        self.product = Product.objects.create(
            vendor=self.vendor, name='Wireless Mouse', description='x', price=Decimal('500.00'), stock=3
        )

    def test_order_placed_and_delivered_send_emails_after_commit(self):
        self.client.force_authenticate(user=self.customer)
        with self.captureOnCommitCallbacks(execute=True):
            res = self.client.post('/api/orders/', {
                'address': '12 Freeganj, Ujjain',
                'items': [{'product_id': self.product.id, 'quantity': 1}],
            }, format='json')
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn('Confirmation for order #MV-', mail.outbox[0].subject)

        order_id = res.data['id']
        self.client.force_authenticate(user=self.vendor.user)
        with self.captureOnCommitCallbacks(execute=True):
            res_del = self.client.patch(f'/api/orders/{order_id}/update_status/', {'status': 'delivered'}, format='json')
        self.assertEqual(res_del.status_code, status.HTTP_200_OK)
        self.assertEqual(len(mail.outbox), 2)
        self.assertIn('Delivered:', mail.outbox[1].subject)

    def test_failed_order_does_not_send_email(self):
        self.client.force_authenticate(user=self.customer)
        with self.captureOnCommitCallbacks(execute=True):
            res = self.client.post('/api/orders/', {
                'address': '12 Freeganj, Ujjain',
                'items': [{'product_id': self.product.id, 'quantity': 10}],
            }, format='json')
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(len(mail.outbox), 0)

class RazorpayPaymentTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.customer = User.objects.create_user(
            email='rzp_buyer@example.com', username='rzpbuyer', password='pass1234', role='customer'
        )
        vendor_user = User.objects.create_user(
            email='rzp_seller@example.com', username='rzpseller', password='pass1234', role='vendor'
        )
        self.vendor = Vendor.objects.create(user=vendor_user, shop_name='RZP Store', is_approved=True)
        self.product = Product.objects.create(
            vendor=self.vendor, name='Smart Band', description='x', price=Decimal('399.00'), stock=5
        )
        self.order = Order.objects.create(
            customer=self.customer,
            total_amount=Decimal('399.00'),
            address='Ujjain',
            payment_method='online',
            payment_status='pending',
        )
        self.order.items.create(product=self.product, quantity=1, price=Decimal('399.00'))
        self.client.force_authenticate(user=self.customer)

    @patch('orders.views.razorpay.Client')
    def test_create_payment_returns_order_and_saves_id(self, MockClient):
        MockClient.return_value.order.create.return_value = {
            'id': 'order_TEST123',
            'amount': 39900,
            'currency': 'INR',
        }
        res = self.client.post(f'/api/orders/{self.order.id}/create_payment/')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data['razorpay_order_id'], 'order_TEST123')
        self.order.refresh_from_db()
        self.assertEqual(self.order.razorpay_order_id, 'order_TEST123')

    @patch('orders.views.razorpay.Client')
    def test_verify_payment_marks_paid_on_valid_signature(self, MockClient):
        self.order.razorpay_order_id = 'order_TEST123'
        self.order.save()
        MockClient.return_value.utility.verify_payment_signature.return_value = True
        res = self.client.post(f'/api/orders/{self.order.id}/verify_payment/', {
            'razorpay_order_id': 'order_TEST123',
            'razorpay_payment_id': 'pay_TEST',
            'razorpay_signature': 'sig_TEST',
        }, format='json')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.order.refresh_from_db()
        self.assertEqual(self.order.payment_status, 'paid')

    @patch('orders.views.razorpay.Client')
    def test_verify_payment_rejects_bad_signature(self, MockClient):
        import razorpay
        self.order.razorpay_order_id = 'order_TEST123'
        self.order.save()
        MockClient.return_value.utility.verify_payment_signature.side_effect = (
            razorpay.errors.SignatureVerificationError('bad')
        )
        res = self.client.post(f'/api/orders/{self.order.id}/verify_payment/', {
            'razorpay_order_id': 'order_TEST123',
            'razorpay_payment_id': 'pay_TEST',
            'razorpay_signature': 'wrong',
        }, format='json')
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.order.refresh_from_db()
        self.assertEqual(self.order.payment_status, 'pending')
