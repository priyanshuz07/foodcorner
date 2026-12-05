from django.conf import settings


def cart_summary(request):
    """Cart item count for the header badge (the signed-in user's own cart only),
    plus the delivery rules shown in the page copy."""
    count = 0
    user = getattr(request, "user", None)
    if user is not None and user.is_authenticated:
        from .models import CartItem

        count = sum(CartItem.objects.filter(cart__user=user).values_list("quantity", flat=True))
    return {
        "cart_count": count,
        "free_delivery_threshold": settings.FREE_DELIVERY_THRESHOLD,
        "delivery_fee_amount": settings.DELIVERY_FEE,
    }
