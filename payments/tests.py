from decimal import Decimal
from unittest.mock import MagicMock, patch

import razorpay
from django.contrib.auth.models import User
from django.test import TestCase, override_settings
from django.urls import reverse

from cart.models import CartModel
from orders.models import AddressModel, OrderItem, OrderModel
from product.models import Category, Product

from .models import Order


@override_settings(RAZORPAY_KEY_ID='rzp_test_key', RAZORPAY_KEY_SECRET='rzp_test_secret')
class PaymentFlowTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='alice', email='alice@example.com', password='secret')
        self.category = Category.objects.create(cname='Electronics')
        self.p1 = Product.objects.create(
            category=self.category,
            pname='Headphones',
            pdesc='Wireless',
            price=Decimal('150.00'),
            stock=10,
        )
        self.p2 = Product.objects.create(
            category=self.category,
            pname='Mouse',
            pdesc='Optical',
            price=Decimal('50.00'),
            stock=5,
        )
        self.address = AddressModel.objects.create(
            user=self.user,
            fullname='Alice',
            mobile='9999999999',
            address_line='123 Main St',
            city='Bengaluru',
            state='KA',
            pincode=560001,
            is_default=True,
        )
        CartModel.objects.create(user=self.user, product=self.p1, quantity=2, total_price=Decimal('300.00'))
        CartModel.objects.create(user=self.user, product=self.p2, quantity=1, total_price=Decimal('50.00'))

    def test_unauthenticated_redirects_to_project_login(self):
        resp = self.client.post(reverse('payments:create_payment'))
        self.assertEqual(resp.status_code, 302)
        self.assertIn('/authen/login_/', resp.url)

    @override_settings(RAZORPAY_KEY_ID='', RAZORPAY_KEY_SECRET='')
    def test_missing_keys_redirects_gracefully(self):
        self.client.force_login(self.user)
        resp = self.client.post(reverse('payments:create_payment'), {'address': self.address.id})
        self.assertRedirects(resp, reverse('check_out'))
        self.assertEqual(Order.objects.count(), 0)

    def test_missing_address_redirects_to_checkout(self):
        self.client.force_login(self.user)
        resp = self.client.post(reverse('payments:create_payment'))
        self.assertRedirects(resp, reverse('check_out'))

    @patch('payments.views.get_razorpay_client')
    def test_create_and_verify_payment_success(self, mock_client_fn):
        mock_client = MagicMock()
        mock_client.order.create.return_value = {'id': 'order_rzp_123'}
        mock_client_fn.return_value = mock_client

        self.client.force_login(self.user)
        resp = self.client.post(reverse('payments:create_payment'), {'address': self.address.id})
        self.assertEqual(resp.status_code, 200)

        call_data = mock_client.order.create.call_args.kwargs['data']
        self.assertEqual(call_data['amount'], 35000)
        self.assertLessEqual(len(call_data['receipt']), 40)

        payment_order = Order.objects.get(razorpay_order_id='order_rzp_123')
        self.assertEqual(payment_order.amount_paise, 35000)
        self.assertEqual(payment_order.address, self.address)

        verify_resp = self.client.post(
            reverse('payments:verify_payment', args=[payment_order.id]),
            {
                'razorpay_order_id': 'order_rzp_123',
                'razorpay_payment_id': 'pay_rzp_456',
                'razorpay_signature': 'valid_sig',
            },
        )
        self.assertEqual(verify_resp.status_code, 200)
        self.assertTrue(verify_resp.context['success'])

        payment_order.refresh_from_db()
        self.assertEqual(payment_order.status, 'PAID')
        self.assertEqual(payment_order.razorpay_payment_id, 'pay_rzp_456')
        self.assertIsNotNone(payment_order.shop_order)
        self.assertEqual(payment_order.shop_order.status, 'Confirmed')
        self.assertEqual(payment_order.shop_order.total_amount, Decimal('350.00'))
        self.assertEqual(OrderItem.objects.filter(order=payment_order.shop_order).count(), 2)

        self.p1.refresh_from_db()
        self.p2.refresh_from_db()
        self.assertEqual(self.p1.stock, 8)
        self.assertEqual(self.p2.stock, 4)
        self.assertEqual(CartModel.objects.filter(user=self.user).count(), 0)

        # Re-verifying an already PAID order is idempotent
        repeat_resp = self.client.post(
            reverse('payments:verify_payment', args=[payment_order.id]),
            {
                'razorpay_order_id': 'order_rzp_123',
                'razorpay_payment_id': 'pay_rzp_456',
                'razorpay_signature': 'valid_sig',
            },
        )
        self.assertEqual(repeat_resp.status_code, 200)
        self.assertEqual(OrderModel.objects.count(), 1)
        self.p1.refresh_from_db()
        self.assertEqual(self.p1.stock, 8)

    @patch('payments.views.get_razorpay_client')
    def test_verify_payment_failure_marks_failed_and_keeps_cart(self, mock_client_fn):
        mock_client = MagicMock()
        mock_client.utility.verify_payment_signature.side_effect = razorpay.errors.SignatureVerificationError('bad sig')
        mock_client_fn.return_value = mock_client

        payment_order = Order.objects.create(
            user=self.user,
            address=self.address,
            amount_paise=35000,
            razorpay_order_id='order_rzp_fail',
        )
        self.client.force_login(self.user)
        resp = self.client.post(
            reverse('payments:verify_payment', args=[payment_order.id]),
            {
                'razorpay_order_id': 'order_rzp_fail',
                'razorpay_payment_id': 'pay_bad',
                'razorpay_signature': 'bad_sig',
            },
        )
        self.assertEqual(resp.status_code, 200)
        self.assertFalse(resp.context['success'])

        payment_order.refresh_from_db()
        self.assertEqual(payment_order.status, 'FAILED')
        self.assertEqual(OrderModel.objects.count(), 0)
        self.assertEqual(CartModel.objects.filter(user=self.user).count(), 2)

    def test_cod_place_order_processes_all_cart_items_and_stock(self):
        self.client.force_login(self.user)
        resp = self.client.post(reverse('place_order'), {'address': self.address.id})
        self.assertEqual(resp.status_code, 302)
        self.assertEqual(OrderModel.objects.count(), 1)
        order = OrderModel.objects.first()
        self.assertEqual(OrderItem.objects.filter(order=order).count(), 2)
        self.p1.refresh_from_db()
        self.p2.refresh_from_db()
        self.assertEqual(self.p1.stock, 8)
        self.assertEqual(self.p2.stock, 4)
        self.assertEqual(CartModel.objects.filter(user=self.user).count(), 0)
