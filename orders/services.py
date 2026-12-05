"""Server-side money maths. All amounts are Decimal in INR; nothing here ever
trusts a price or total sent by the browser."""
from decimal import ROUND_HALF_UP, Decimal

from django.conf import settings
from django.db import transaction

from .models import Cart, CartItem, Order, OrderItem

TWOPLACES = Decimal("0.01")
ZERO = Decimal("0.00")


def money(value) -> Decimal:
    return Decimal(value).quantize(TWOPLACES, rounding=ROUND_HALF_UP)


def delivery_fee_for(subtotal: Decimal) -> Decimal:
    if subtotal <= ZERO or subtotal >= settings.FREE_DELIVERY_THRESHOLD:
        return ZERO
    return money(settings.DELIVERY_FEE)


def calculate_totals(lines) -> dict:
    """lines: iterable of (unit_price, quantity). Returns Decimal totals."""
    subtotal = money(sum((Decimal(price) * int(qty) for price, qty in lines), ZERO))
    fee = delivery_fee_for(subtotal)
    return {"subtotal": subtotal, "delivery_fee": fee, "total": money(subtotal + fee)}


def get_cart(user) -> Cart:
    cart, _ = Cart.objects.get_or_create(user=user)
    return cart


def cart_lines(cart):
    return list(cart.items.select_related("food", "food__category"))


def cart_totals(cart) -> dict:
    return calculate_totals((i.food.price, i.quantity) for i in cart_lines(cart))


class CheckoutError(Exception):
    pass


def _remove_unavailable(cart):
    gone = list(cart.items.filter(food__is_available=False).select_related("food"))
    if gone:
        names = ", ".join(i.food.name for i in gone)
        cart.items.filter(pk__in=[i.pk for i in gone]).delete()
        raise CheckoutError(f"Removed from your cart because it is no longer available: {names}.")


def place_order(user, address: dict) -> Order:
    """Turn the user's cart into a Cash on Delivery order.

    Prices are re-read from the database inside the transaction, so the browser
    never decides what anything costs.
    """
    cart = get_cart(user)
    # Done outside the transaction so the clean-up is kept even though we stop.
    if not cart.items.exists():
        raise CheckoutError("Your cart is empty.")
    _remove_unavailable(cart)

    with transaction.atomic():
        lines = cart_lines(cart)
        if not lines or any(not l.food.is_available for l in lines):
            raise CheckoutError("Your cart changed while ordering. Please review it and try again.")
        totals = calculate_totals((l.food.price, l.quantity) for l in lines)
        order = Order.objects.create(user=user, **address, **totals)
        OrderItem.objects.bulk_create(
            [
                OrderItem(
                    order=order,
                    food=l.food,
                    name=l.food.name,
                    unit_price=money(l.food.price),
                    quantity=l.quantity,
                    line_total=money(l.food.price * l.quantity),
                )
                for l in lines
            ]
        )
        cart.items.all().delete()
    return order
