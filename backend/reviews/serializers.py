from rest_framework import serializers
from orders.models import OrderItem
from .models import Review

class ReviewSerializer(serializers.ModelSerializer):
    customer_name = serializers.CharField(source='customer.username', read_only=True)

    class Meta:
        model = Review
        fields = ['id', 'product', 'customer', 'customer_name', 'rating', 'comment', 'created_at']
        read_only_fields = ['customer', 'customer_name', 'created_at']

    def validate(self, attrs):
        user = self.context['request'].user
        product = attrs.get('product')

        if user.role != 'customer':
            raise serializers.ValidationError('Only customers can submit product reviews.')

        purchased = OrderItem.objects.filter(
            order__customer=user,
            product=product,
        ).exclude(status='cancelled').exists()
        if not purchased:
            raise serializers.ValidationError('You can only review products you have purchased.')

        if Review.objects.filter(product=product, customer=user).exists():
            raise serializers.ValidationError('You have already reviewed this product.')

        return attrs
