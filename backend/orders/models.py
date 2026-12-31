from django.db import models
from users.models import User
from products.models import Product

class Order(models.Model):
    STATUS = (('pending','Pending'),('shipped','Shipped'),('delivered','Delivered'),('cancelled','Cancelled'))
    customer     = models.ForeignKey(User, on_delete=models.CASCADE, related_name='orders')
    total_amount = models.DecimalField(max_digits=10, decimal_places=2)
    status       = models.CharField(max_length=20, choices=STATUS, default='pending')
    address      = models.TextField()
    PAYMENT_METHODS = (('cod', 'Cash on Delivery'), ('online', 'Online Payment'))
    PAYMENT_STATUS  = (('pending', 'Pending'), ('paid', 'Paid'))
    payment_method  = models.CharField(max_length=20, choices=PAYMENT_METHODS, default='cod')
    payment_status  = models.CharField(max_length=20, choices=PAYMENT_STATUS, default='pending')
    razorpay_order_id   = models.CharField(max_length=64, blank=True, default='')
    razorpay_payment_id = models.CharField(max_length=64, blank=True, default='')
    razorpay_signature  = models.CharField(max_length=128, blank=True, default='')
    created_at   = models.DateTimeField(auto_now_add=True)

    def recalc_status(self):
        statuses = list(self.items.values_list('status', flat=True))
        if statuses and all(s == 'cancelled' for s in statuses):
            self.status = 'cancelled'
        elif statuses and all(s == 'delivered' for s in statuses):
            self.status = 'delivered'
        elif any(s in ('shipped', 'delivered') for s in statuses):
            self.status = 'shipped'
        else:
            self.status = 'pending'
        self.save(update_fields=['status'])

    def __str__(self): return f"Order #{self.id} by {self.customer.email}"

class OrderItem(models.Model):
    order    = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items')
    product  = models.ForeignKey(Product, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField(default=1)
    price    = models.DecimalField(max_digits=10, decimal_places=2)
    status   = models.CharField(max_length=20, choices=Order.STATUS, default='pending')

    def get_subtotal(self):
        return self.quantity * self.price
