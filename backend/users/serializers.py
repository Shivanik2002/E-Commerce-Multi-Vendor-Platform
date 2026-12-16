from rest_framework import serializers
from .models import User

class RegisterSerializer(serializers.ModelSerializer):
    password    = serializers.CharField(write_only=True, min_length=6)
    shop_name   = serializers.CharField(write_only=True, required=False, allow_blank=True)
    description = serializers.CharField(write_only=True, required=False, allow_blank=True)

    class Meta:
        model  = User
        fields = ['id', 'username', 'email', 'password', 'role', 'phone', 'shop_name', 'description']

    def validate_role(self, value):
        allowed = ['customer', 'vendor']
        if value not in allowed:
            raise serializers.ValidationError(
                "You can only register as 'customer' or 'vendor'."
            )
        return value

    def validate(self, attrs):
        if attrs.get('role') == 'vendor' and not (attrs.get('shop_name') or '').strip():
            raise serializers.ValidationError({'shop_name': 'Shop name is required for vendors.'})
        return attrs

    def create(self, validated_data):
        shop_name   = (validated_data.pop('shop_name', '') or '').strip()
        description = (validated_data.pop('description', '') or '').strip()

        user = User.objects.create_user(
            email    = validated_data['email'],
            username = validated_data['username'],
            password = validated_data['password'],
            role     = validated_data.get('role', 'customer'),
        )
        if user.role == 'vendor':
            from vendors.models import Vendor
            Vendor.objects.get_or_create(
                user=user,
                defaults={
                    'shop_name': shop_name or f"{user.username}'s Shop",
                    'description': description or f"Store owned by {user.username}",
                }
            )
        return user

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model  = User
        fields = ['id', 'username', 'email', 'role', 'phone', 'address']
        read_only_fields = ['role']
