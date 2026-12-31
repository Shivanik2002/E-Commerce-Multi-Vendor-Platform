from django.conf import settings
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.utils.html import strip_tags


def send_order_status_email(order, event_type='placed'):
    display_order_id = f"MV-{100000 + order.id}"
    order_date = order.created_at.strftime('%d %b %Y, %I:%M %p')
    payment_label = (
        "Online Payment (Paid)"
        if order.payment_method == 'online'
        else "Cash on Delivery (Pay on Delivery)"
    )

    if event_type == 'placed':
        header_title = "Order Confirmation"
        delivery_estimate = "Within 3–5 Business Days"
        subject = f"Confirmation for order #{display_order_id} placed by you"
        subtext = (
            f"Thank you for shopping with us. We'll send a confirmation once your items have been delivered. "
            f"Your order details are indicated below. If you would like to view the status of your order or "
            f"download your tax invoice, please visit Your Orders on Multi-Vendor Store."
        )
        extra_note = "Need to review your items or print a GST invoice? Click the button above anytime."
    elif event_type == 'delivered':
        header_title = "Order Delivered"
        delivery_estimate = "Delivered Successfully"
        subject = f"Delivered: Your Multi-Vendor Store order #{display_order_id}"
        subtext = (
            f"Your package for order <strong>#{display_order_id}</strong> has been delivered. "
            "Thank you for shopping with Multi-Vendor Store! Your printable tax invoice is now available in your order details."
        )
        extra_note = "Enjoying your purchase? Visit the product page from your order history to leave a verified-buyer review."
    else:
        header_title = "Order Cancelled"
        delivery_estimate = "Cancelled"
        refund_info = (
            f"A full refund of <strong>₹{order.total_amount}</strong> has been initiated to your original payment method "
            "and will reflect within 5–7 business days."
            if order.payment_method == 'online'
            else "No payment was charged since this was a Cash on Delivery order."
        )
        subject = f"Cancelled: Your Multi-Vendor Store order #{display_order_id}"
        subtext = (
            f"Your order <strong>#{display_order_id}</strong> has been cancelled as requested and reserved stock has been restored. "
            f"{refund_info}"
        )
        extra_note = "If you have any questions about this cancellation, please visit your Orders dashboard."

    items = [
        {
            'product_name': item.product.name,
            'vendor_name': item.product.vendor.shop_name,
            'quantity': item.quantity,
            'price': item.price,
            'subtotal': item.get_subtotal(),
        }
        for item in order.items.select_related('product', 'product__vendor')
    ]

    context = {
        'subject': subject,
        'header_title': header_title,
        'delivery_estimate': delivery_estimate,
        'customer_name': order.customer.username,
        'subtext': subtext,
        'display_order_id': display_order_id,
        'order_date': order_date,
        'payment_label': payment_label,
        'address': order.address,
        'items': items,
        'total_amount': order.total_amount,
        'order_url': f"{settings.FRONTEND_URL}/orders/{order.id}",
        'extra_note': extra_note,
    }

    html_body = render_to_string('emails/order_status.html', context)
    plain_text = strip_tags(html_body)

    send_mail(
        subject=subject,
        message=plain_text,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[order.customer.email],
        html_message=html_body,
        fail_silently=True,
    )
