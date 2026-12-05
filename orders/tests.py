from decimal import Decimal

from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse

from . import services
from .models import Cart, CartItem, Category, FoodItem, Order, OrderItem

User = get_user_model()

ADDRESS = {
    "full_name": "Asha Patil",
    "phone": "9876543210",
    "address_line": "12 MG Road, Near Bus Stand",
    "city": "Sangamner",
    "pincode": "422605",
    "notes": "",
}


class BaseCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.cat = Category.objects.create(name="Mains", sort_order=1)
        cls.cheap = FoodItem.objects.create(name="Dal", category=cls.cat, price=Decimal("120.50"))
        cls.mid = FoodItem.objects.create(name="Biryani", category=cls.cat, price=Decimal("299.00"))
        cls.gone = FoodItem.objects.create(name="Sold Out Soup", category=cls.cat, price=Decimal("99.00"), is_available=False)
        cls.alice = User.objects.create_user("alice", "alice@example.com", "S3cure-pass-1", first_name="Alice")
        cls.bob = User.objects.create_user("bob", "bob@example.com", "S3cure-pass-2", first_name="Bob")
        cls.staff = User.objects.create_user("chef", "chef@example.com", "S3cure-pass-3", is_staff=True, is_superuser=True)

    def login(self, user="alice", pw="S3cure-pass-1"):
        self.assertTrue(self.client.login(username=user, password=pw))

    def add(self, food, qty=1):
        return self.client.post(reverse("cart_add", args=[food.pk]), {"quantity": qty})


class IsolationSettingsTests(TestCase):
    def test_cookie_and_session_isolation(self):
        self.assertEqual(settings.SESSION_COOKIE_NAME, "foodcorner_session")
        self.assertEqual(settings.CSRF_COOKIE_NAME, "foodcorner_csrf")
        self.assertIsNone(settings.SESSION_COOKIE_DOMAIN)
        self.assertIsNone(settings.CSRF_COOKIE_DOMAIN)
        self.assertEqual(settings.SESSION_ENGINE, "django.contrib.sessions.backends.db")
        self.assertEqual(settings.ROOT_URLCONF, "food_config.urls")
        # The test runner swaps in an in-memory DB, so check the settings source itself.
        source = (settings.BASE_DIR / "food_config" / "settings.py").read_text()
        self.assertIn('"NAME": BASE_DIR / "db.sqlite3"', source)
        self.assertIn("django.db.backends.sqlite3", source)

    def test_secret_key_is_long_and_not_django_default(self):
        self.assertGreaterEqual(len(settings.SECRET_KEY), 50)
        self.assertFalse(settings.SECRET_KEY.startswith("django-insecure"))

    def test_session_cookie_uses_foodcorner_name(self):
        User.objects.create_user("zed", password="S3cure-pass-9")
        self.client.login(username="zed", password="S3cure-pass-9")
        self.assertIn("foodcorner_session", self.client.cookies)
        self.assertNotIn("sessionid", self.client.cookies)
        self.client.get(reverse("menu"))
        self.assertNotIn("messages", self.client.cookies)


class AuthTests(BaseCase):
    def test_register_logs_in_and_creates_user(self):
        resp = self.client.post(reverse("register"), {
            "first_name": "Ravi", "username": "ravi", "email": "ravi@example.com",
            "password1": "Tasty-Food-77", "password2": "Tasty-Food-77",
        })
        self.assertRedirects(resp, reverse("menu"))
        self.assertTrue(User.objects.filter(username="ravi").exists())
        self.assertIn("_auth_user_id", self.client.session)

    def test_register_rejects_duplicate_email(self):
        resp = self.client.post(reverse("register"), {
            "first_name": "X", "username": "x", "email": "ALICE@example.com",
            "password1": "Tasty-Food-77", "password2": "Tasty-Food-77",
        })
        self.assertEqual(resp.status_code, 200)
        self.assertFalse(User.objects.filter(username="x").exists())

    def test_login_and_logout(self):
        resp = self.client.post(reverse("login"), {"username": "alice", "password": "S3cure-pass-1"})
        self.assertRedirects(resp, reverse("home"))
        self.client.post(reverse("logout"))
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_logout_needs_post(self):
        self.login()
        self.assertEqual(self.client.get(reverse("logout")).status_code, 405)

    def test_bad_password_rejected(self):
        resp = self.client.post(reverse("login"), {"username": "alice", "password": "nope"})
        self.assertEqual(resp.status_code, 200)
        self.assertNotIn("_auth_user_id", self.client.session)


class MenuTests(BaseCase):
    def test_menu_shows_name_category_and_inr_price(self):
        resp = self.client.get(reverse("menu"))
        self.assertContains(resp, "Biryani")
        self.assertContains(resp, "Mains")
        self.assertContains(resp, "₹299.00")

    def test_category_filter(self):
        other = Category.objects.create(name="Drinks")
        FoodItem.objects.create(name="Chai", category=other, price=Decimal("30"))
        resp = self.client.get(reverse("menu") + "?category=drinks")
        self.assertContains(resp, "Chai")
        self.assertNotContains(resp, "Biryani")

    def test_anonymous_sees_sign_in_instead_of_add(self):
        self.assertContains(self.client.get(reverse("menu")), "Sign in to order")


class MoneyTests(TestCase):
    def test_decimal_precision_no_float_error(self):
        t = services.calculate_totals([(Decimal("0.10"), 3), (Decimal("0.20"), 3)])
        self.assertEqual(t["subtotal"], Decimal("0.90"))

    def test_delivery_fee_below_threshold(self):
        t = services.calculate_totals([(Decimal("120.50"), 2)])
        self.assertEqual(t["subtotal"], Decimal("241.00"))
        self.assertEqual(t["delivery_fee"], Decimal("40.00"))
        self.assertEqual(t["total"], Decimal("281.00"))

    def test_free_delivery_at_threshold(self):
        t = services.calculate_totals([(Decimal("250.00"), 2)])
        self.assertEqual(t["delivery_fee"], Decimal("0.00"))
        self.assertEqual(t["total"], Decimal("500.00"))

    def test_empty_cart_has_no_fee(self):
        self.assertEqual(services.calculate_totals([])["total"], Decimal("0.00"))

    def test_rounding_half_up(self):
        self.assertEqual(services.money("10.005"), Decimal("10.01"))

    def test_inr_filter_indian_grouping(self):
        from .templatetags.foodcorner import inr
        self.assertEqual(inr(Decimal("1234567.5")), "₹12,34,567.50")
        self.assertEqual(inr(Decimal("90")), "₹90.00")


class CartTests(BaseCase):
    def test_cart_requires_login(self):
        resp = self.client.get(reverse("cart"))
        self.assertRedirects(resp, f"{reverse('login')}?next={reverse('cart')}")

    def test_add_increments_and_calculates_total(self):
        self.login()
        self.add(self.cheap)
        self.add(self.cheap, 2)
        self.add(self.mid)
        cart = Cart.objects.get(user=self.alice)
        self.assertEqual(CartItem.objects.get(cart=cart, food=self.cheap).quantity, 3)
        totals = services.cart_totals(cart)
        self.assertEqual(totals["subtotal"], Decimal("660.50"))  # 361.50 + 299.00
        self.assertEqual(totals["delivery_fee"], Decimal("0.00"))
        self.assertEqual(totals["total"], Decimal("660.50"))
        self.assertContains(self.client.get(reverse("cart")), "₹660.50")

    def test_add_ajax_returns_json_count(self):
        self.login()
        resp = self.client.post(reverse("cart_add", args=[self.mid.pk]), {"quantity": 2}, headers={"X-Requested-With": "XMLHttpRequest"})
        self.assertEqual(resp.json(), {"ok": True, "message": "Biryani added to your cart.", "count": 2})

    def test_cannot_add_unavailable_item(self):
        self.login()
        resp = self.add(self.gone)
        self.assertEqual(resp.status_code, 302)
        self.assertFalse(CartItem.objects.exists())

    def test_quantity_is_capped(self):
        self.login()
        self.add(self.cheap, 9999)
        self.assertEqual(CartItem.objects.get().quantity, settings.MAX_QUANTITY_PER_ITEM)

    def test_garbage_quantity_defaults_to_one(self):
        self.login()
        self.add(self.cheap, "abc")
        self.assertEqual(CartItem.objects.get().quantity, 1)

    def test_update_quantity_and_zero_removes(self):
        self.login()
        self.add(self.mid)
        item = CartItem.objects.get()
        self.client.post(reverse("cart_update", args=[item.pk]), {"quantity": 4})
        item.refresh_from_db()
        self.assertEqual(item.quantity, 4)
        self.client.post(reverse("cart_update", args=[item.pk]), {"quantity": 0})
        self.assertFalse(CartItem.objects.exists())

    def test_remove_item(self):
        self.login()
        self.add(self.mid)
        item = CartItem.objects.get()
        self.client.post(reverse("cart_remove", args=[item.pk]))
        self.assertFalse(CartItem.objects.exists())

    def test_cart_changes_need_post(self):
        self.login()
        self.add(self.mid)
        item = CartItem.objects.get()
        self.assertEqual(self.client.get(reverse("cart_remove", args=[item.pk])).status_code, 405)
        self.assertEqual(self.client.get(reverse("cart_add", args=[self.mid.pk])).status_code, 405)

    def test_carts_are_private_between_users(self):
        self.login()
        self.add(self.mid)
        item = CartItem.objects.get()
        self.client.logout()
        self.login("bob", "S3cure-pass-2")
        self.assertNotContains(self.client.get(reverse("cart")), "Biryani")
        self.assertEqual(self.client.post(reverse("cart_update", args=[item.pk]), {"quantity": 9}).status_code, 404)
        self.assertEqual(self.client.post(reverse("cart_remove", args=[item.pk])).status_code, 404)
        item.refresh_from_db()
        self.assertEqual(item.quantity, 1)

    def test_next_redirect_is_not_open(self):
        self.login()
        resp = self.client.post(reverse("cart_add", args=[self.mid.pk]), {"next": "https://evil.example/"})
        self.assertRedirects(resp, reverse("menu"))


class CheckoutTests(BaseCase):
    def test_checkout_requires_login(self):
        self.assertEqual(self.client.get(reverse("checkout")).status_code, 302)

    def test_empty_cart_redirects_to_menu(self):
        self.login()
        self.assertRedirects(self.client.get(reverse("checkout")), reverse("menu"))

    def test_place_cod_order_snapshots_items_and_clears_cart(self):
        self.login()
        self.add(self.cheap, 2)   # 241.00
        resp = self.client.post(reverse("checkout"), ADDRESS)
        order = Order.objects.get()
        self.assertRedirects(resp, reverse("order_detail", args=[order.pk]))
        self.assertEqual(order.user, self.alice)
        self.assertEqual(order.payment_method, "cod")
        self.assertEqual(order.status, Order.Status.PLACED)
        self.assertEqual(order.subtotal, Decimal("241.00"))
        self.assertEqual(order.delivery_fee, Decimal("40.00"))
        self.assertEqual(order.total, Decimal("281.00"))
        line = order.items.get()
        self.assertEqual((line.name, line.unit_price, line.quantity, line.line_total), ("Dal", Decimal("120.50"), 2, Decimal("241.00")))
        self.assertFalse(CartItem.objects.exists())

    def test_client_cannot_tamper_with_prices(self):
        self.login()
        self.add(self.mid)
        data = dict(ADDRESS, total="1.00", subtotal="1.00", delivery_fee="0", price="1", status="delivered")
        self.client.post(reverse("checkout"), data)
        order = Order.objects.get()
        self.assertEqual(order.total, Decimal("339.00"))  # 299 + 40 delivery
        self.assertEqual(order.status, Order.Status.PLACED)

    def test_price_change_after_order_does_not_alter_history(self):
        self.login()
        self.add(self.mid)
        self.client.post(reverse("checkout"), ADDRESS)
        self.mid.price = Decimal("999.00")
        self.mid.save()
        order = Order.objects.get()
        self.assertEqual(order.items.get().unit_price, Decimal("299.00"))

    def test_invalid_address_creates_no_order_and_keeps_cart(self):
        self.login()
        self.add(self.mid)
        resp = self.client.post(reverse("checkout"), dict(ADDRESS, phone="12345", pincode="abc"))
        self.assertEqual(resp.status_code, 200)
        self.assertFalse(Order.objects.exists())
        self.assertTrue(CartItem.objects.exists())

    def test_item_sold_out_before_checkout_is_removed_and_blocks_order(self):
        self.login()
        self.add(self.mid)
        FoodItem.objects.filter(pk=self.mid.pk).update(is_available=False)
        resp = self.client.post(reverse("checkout"), ADDRESS)
        self.assertRedirects(resp, reverse("cart"))
        self.assertFalse(Order.objects.exists())
        self.assertFalse(CartItem.objects.exists())

    def test_double_submit_does_not_create_second_order(self):
        self.login()
        self.add(self.mid)
        self.client.post(reverse("checkout"), ADDRESS)
        self.client.post(reverse("checkout"), ADDRESS)
        self.assertEqual(Order.objects.count(), 1)


class OrderPrivacyTests(BaseCase):
    def setUp(self):
        self.order = Order.objects.create(
            user=self.alice, subtotal=Decimal("299.00"), delivery_fee=Decimal("40.00"), total=Decimal("339.00"),
            **{k: v for k, v in ADDRESS.items()},
        )
        OrderItem.objects.create(order=self.order, food=self.mid, name="Biryani", unit_price=Decimal("299.00"), quantity=1, line_total=Decimal("299.00"))

    def test_owner_sees_order_in_history_and_detail(self):
        self.login()
        self.assertContains(self.client.get(reverse("order_history")), self.order.number)
        self.assertContains(self.client.get(self.order.get_absolute_url()), "Biryani")

    def test_other_customer_cannot_see_history_or_detail(self):
        self.login("bob", "S3cure-pass-2")
        self.assertNotContains(self.client.get(reverse("order_history")), self.order.number)
        self.assertEqual(self.client.get(self.order.get_absolute_url()).status_code, 404)

    def test_anonymous_redirected(self):
        self.assertEqual(self.client.get(reverse("order_history")).status_code, 302)
        self.assertEqual(self.client.get(self.order.get_absolute_url()).status_code, 302)


class AdminPermissionTests(BaseCase):
    def test_customer_cannot_open_admin(self):
        self.login()
        for url in ("/admin/", "/admin/orders/order/", "/admin/orders/fooditem/add/"):
            resp = self.client.get(url)
            self.assertEqual(resp.status_code, 302, url)
            self.assertIn("/admin/login/", resp["Location"])

    def test_admin_can_add_food_item_and_update_order_status(self):
        self.login("chef", "S3cure-pass-3")
        self.assertEqual(self.client.get("/admin/orders/fooditem/").status_code, 200)
        self.assertEqual(self.client.get("/admin/orders/fooditem/add/").status_code, 200)
        order = Order.objects.create(user=self.alice, subtotal=Decimal("299.00"), delivery_fee=Decimal("40.00"), total=Decimal("339.00"), **ADDRESS)
        resp = self.client.post("/admin/orders/order/", {"action": "mark_delivered", "_selected_action": [order.pk]})
        self.assertEqual(resp.status_code, 302)
        order.refresh_from_db()
        self.assertEqual(order.status, Order.Status.DELIVERED)

    def test_admin_change_form_cannot_alter_totals(self):
        self.login("chef", "S3cure-pass-3")
        order = Order.objects.create(user=self.alice, subtotal=Decimal("299.00"), delivery_fee=Decimal("40.00"), total=Decimal("339.00"), **ADDRESS)
        self.client.post(f"/admin/orders/order/{order.pk}/change/", {
            "status": "confirmed", "total": "1.00",
            "items-TOTAL_FORMS": "0", "items-INITIAL_FORMS": "0", "items-MIN_NUM_FORMS": "0", "items-MAX_NUM_FORMS": "1000",
        })
        order.refresh_from_db()
        self.assertEqual(order.status, Order.Status.CONFIRMED)
        self.assertEqual(order.total, Decimal("339.00"))
