from django.db.models import Avg
from rest_framework import serializers
from .models import Product, Category, ProductImage

class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model  = Category
        fields = '__all__'

class ProductImageSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductImage
        fields = ['id', 'image', 'is_primary']

class ProductSerializer(serializers.ModelSerializer):
    images = ProductImageSerializer(many=True, read_only=True)
    category_name = serializers.CharField(source='category.name', read_only=True)
    vendor_name   = serializers.CharField(source='vendor.shop_name', read_only=True)
    avg_rating    = serializers.SerializerMethodField()
    review_count  = serializers.SerializerMethodField()

    class Meta:
        model = Product
        fields = [
            'id', 'name', 'description', 'price', 'stock', 'is_active',
            'category', 'category_name', 'vendor', 'vendor_name',
            'images', 'avg_rating', 'review_count', 'created_at',
        ]
        read_only_fields = ['vendor', 'vendor_name', 'category_name', 'avg_rating', 'review_count', 'created_at']

    def get_avg_rating(self, obj):
        val = obj.reviews.aggregate(avg=Avg('rating'))['avg']
        return round(val, 1) if val is not None else 0

    def get_review_count(self, obj):
        return obj.reviews.count()
