from rest_framework import generics, permissions
from rest_framework.views import APIView
from rest_framework.response import Response
from .models import User
from .serializers import RegisterSerializer, UserSerializer
from .permissions import IsAdmin
from django.contrib.auth.tokens import PasswordResetTokenGenerator
from django.utils.http import urlsafe_base64_encode, urlsafe_base64_decode
from django.utils.encoding import force_bytes, force_str
from django.conf import settings
from django.core.mail import send_mail


class RegisterView(generics.CreateAPIView):
    queryset         = User.objects.all()
    serializer_class = RegisterSerializer
    permission_classes = [permissions.AllowAny]

class MeView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        data = UserSerializer(request.user).data
        if request.user.role == 'vendor':
            from vendors.models import Vendor
            vendor, created = Vendor.objects.get_or_create(user=request.user)
            data['shop_name'] = vendor.shop_name
            data['description'] = vendor.description
            data['is_approved'] = vendor.is_approved
        return Response(data)

    def patch(self, request):
        user = request.user
        serializer = UserSerializer(user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()

        if user.role == 'vendor':
            from vendors.models import Vendor
            vendor, created = Vendor.objects.get_or_create(user=user)
            if 'shop_name' in request.data:
                vendor.shop_name = request.data['shop_name']
            if 'description' in request.data:
                vendor.description = request.data['description']
            vendor.save()

        data = UserSerializer(user).data
        if user.role == 'vendor':
            data['shop_name'] = vendor.shop_name
            data['description'] = vendor.description
            data['is_approved'] = vendor.is_approved
        return Response(data)


class UserListView(generics.ListAPIView):
    queryset = User.objects.all().order_by('-id')
    serializer_class = UserSerializer
    permission_classes = [IsAdmin]

class WishlistView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        from products.serializers import ProductSerializer
        products = request.user.wishlist.filter(is_active=True, vendor__is_approved=True)
        return Response(ProductSerializer(products, many=True).data)

    def post(self, request):
        from products.models import Product
        from django.shortcuts import get_object_or_404
        product = get_object_or_404(Product, pk=request.data.get('product_id'))
        if request.user.wishlist.filter(id=product.id).exists():
            request.user.wishlist.remove(product)
            return Response({'wishlisted': False, 'product_id': product.id})
        request.user.wishlist.add(product)
        return Response({'wishlisted': True, 'product_id': product.id})

token_generator = PasswordResetTokenGenerator()

class PasswordResetRequestView(APIView):
    permission_classes = [permissions.AllowAny]
    GENERIC_MESSAGE = 'If an account with that email exists, a reset link has been sent.'

    def post(self, request):
        email = (request.data.get('email') or '').strip().lower()
        user = User.objects.filter(email__iexact=email).first()
        if user:
            uid = urlsafe_base64_encode(force_bytes(user.pk))
            token = token_generator.make_token(user)
            reset_link = f"{settings.FRONTEND_URL}/reset-password/{uid}/{token}"
            send_mail(
                subject='Reset your password',
                message=(
                    'We received a request to reset your password.\n\n'
                    f'Click the link below to choose a new one:\n{reset_link}\n\n'
                    "If you didn't request this, you can safely ignore this email."
                ),
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[user.email],
                fail_silently=False,
            )
        return Response({'detail': self.GENERIC_MESSAGE})


class PasswordResetConfirmView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        uid = request.data.get('uid', '')
        token = request.data.get('token', '')
        new_password = request.data.get('new_password', '')

        if len(new_password) < 8:
            return Response({'detail': 'Password must be at least 8 characters.'}, status=400)

        try:
            user_id = force_str(urlsafe_base64_decode(uid))
            user = User.objects.get(pk=user_id)
        except Exception:
            return Response({'detail': 'Invalid reset link.'}, status=400)

        if not token_generator.check_token(user, token):
            return Response({'detail': 'Reset token is invalid or has expired.'}, status=400)

        user.set_password(new_password)
        user.save()
        return Response({'detail': 'Password has been reset successfully.'})
