from django.db import transaction
from rest_framework import serializers
from .models import Order, OrderItem
from products.models import Product

class OrderItemSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source='product.name', read_only=True)
    subtotal     = serializers.SerializerMethodField()

    class Meta:
        model  = OrderItem
        fields = ['id','product','product_name','quantity','price','subtotal','status']
        
    def get_subtotal(self, obj):
        return obj.get_subtotal()

class OrderItemCreateSerializer(serializers.Serializer):
    product_id = serializers.IntegerField()
    quantity   = serializers.IntegerField(min_value=1)

class OrderCreateSerializer(serializers.Serializer):
    items          = OrderItemCreateSerializer(many=True)
    address        = serializers.CharField()
    payment_method = serializers.ChoiceField(choices=['cod', 'online'], default='cod', required=False)

    def validate_items(self, value):
        if not value:
            raise serializers.ValidationError("Order must contain at least one item.")
        return value

    def create(self, validated_data):
        customer       = self.context['request'].user
        items_data     = validated_data.pop('items')
        payment_method = validated_data.get('payment_method', 'cod')
        payment_status = 'paid' if payment_method == 'online' else 'pending'

        with transaction.atomic():                                   # B2: all-or-nothing
            order = Order.objects.create(
                customer=customer,
                total_amount=0,
                address=validated_data['address'],
                payment_method=payment_method,
                payment_status=payment_status,
            )
            total = 0
            for item in items_data:
                product_id = item['product_id']
                quantity   = item['quantity']

                # B3: invalid / inactive product -> clean 400, not a 500
                try:
                    product = Product.objects.select_for_update().get(
                        id=product_id, is_active=True, vendor__is_approved=True
                    )
                except Product.DoesNotExist:
                    raise serializers.ValidationError(
                        {"items": f"Invalid or inactive product_id: {product_id}"}
                    )

                # B1: stock check BEFORE changing anything
                if product.stock < quantity:
                    raise serializers.ValidationError(
                        {"items": f"Not enough stock for '{product.name}'. "
                                  f"Available: {product.stock}, requested: {quantity}."}
                    )

                OrderItem.objects.create(
                    order=order, product=product,
                    quantity=quantity, price=product.price,
                )
                product.stock -= quantity
                product.save()
                total += product.price * quantity

            order.total_amount = total                               # total computed server-side
            order.save()

        return order

class OrderSerializer(serializers.ModelSerializer):
    items            = OrderItemSerializer(many=True, read_only=True)
    customer_email   = serializers.CharField(source='customer.email', read_only=True)

    class Meta:
        model  = Order
        fields = [
            'id', 'customer', 'customer_email', 'total_amount', 'status',
            'payment_method', 'payment_status', 'address', 'created_at', 'items',
        ]


class OrderStatusSerializer(serializers.ModelSerializer):
    class Meta:
        model = Order
        fields = ['status']
