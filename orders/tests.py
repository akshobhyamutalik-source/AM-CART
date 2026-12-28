from decimal import Decimal

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from product.models import Category, Product

from .models import AddressModel, OrderItem, OrderModel


class OrderTemplateTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='bob',
            first_name='Bob',
            last_name='Smith',
            email='bob@example.com',
            password='secret',
        )
        self.category = Category.objects.create(cname='Books')
        self.product = Product.objects.create(
            category=self.category,
            pname='Django Guide',
            pdesc='Comprehensive guide',
            price=Decimal('499.00'),
            stock=5,
        )
        self.address = AddressModel.objects.create(
            user=self.user,
            fullname='Bob Smith',
            mobile='9876543210',
            address_line='42 Baker St',
            city='Pune',
            state='MH',
            pincode=411001,
            is_default=True,
        )
        self.order = OrderModel.objects.create(
            user=self.user,
            address=self.address,
            total_amount=Decimal('499.00'),
            status='Confirmed',
        )
        OrderItem.objects.create(
            order=self.order,
            product=self.product,
            price=Decimal('499.00'),
            quantity=1,
        )

    def test_order_history_renders_with_styled_layout_and_items(self):
        self.client.force_login(self.user)
        resp = self.client.get(reverse('order_histroy'))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'order_history.css')
        self.assertContains(resp, f'Order #{self.order.id}')
        self.assertContains(resp, 'Django Guide')
        self.assertContains(resp, 'Pune')
        self.assertContains(resp, 'filter-pill')

    def test_order_detail_and_checkout_render(self):
        self.client.force_login(self.user)
        detail_resp = self.client.get(reverse('order_detail', args=[self.order.id]))
        self.assertEqual(detail_resp.status_code, 200)
        self.assertContains(detail_resp, 'order_detail.css')

        checkout_resp = self.client.get(reverse('check_out'))
        self.assertEqual(checkout_resp.status_code, 200)
        self.assertContains(checkout_resp, 'check_out.css')
        self.assertContains(checkout_resp, 'theme.css')
