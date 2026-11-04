from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError as DjangoValidationError
from django.contrib.auth.password_validation import validate_password
from django.db import transaction
from rest_framework import serializers, status
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView, exception_handler
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer, TokenRefreshSerializer
from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken, OutstandingToken
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView as SimpleJWTTokenRefreshView

from .customer_services import find_customers_by_mobile, get_or_link_customer_for_user
from .models import Customer


User = get_user_model()


def api_exception_handler(exc, context):
    response = exception_handler(exc, context)
    if response is not None:
        response.data = {
            'status': 'error',
            'errors': response.data,
        }
    return response


def get_role(user):
    if user.is_superuser:
        return 'super_admin'
    if user.is_staff:
        return 'staff'
    return 'customer'


class RegisterSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=120, trim_whitespace=True)
    mobile = serializers.CharField(max_length=20, trim_whitespace=True)
    email = serializers.EmailField(required=False, allow_blank=True)
    password = serializers.CharField(write_only=True, trim_whitespace=False)
    password_confirm = serializers.CharField(write_only=True, trim_whitespace=False)

    def validate_mobile(self, value):
        if User.objects.filter(username=value).exists() or any(
            customer.user_id for customer in find_customers_by_mobile(value)
        ):
            raise serializers.ValidationError('An account using this mobile number already exists.')
        return value

    def validate(self, attrs):
        if attrs['password'] != attrs['password_confirm']:
            raise ValidationError({'password_confirm': ['Passwords do not match.']})
        candidate = User(
            username=attrs['mobile'],
            email=attrs.get('email', ''),
            first_name=attrs['name'],
        )
        try:
            validate_password(attrs['password'], user=candidate)
        except DjangoValidationError as exc:
            raise ValidationError({'password': list(exc.messages)}) from exc
        return attrs

    @transaction.atomic
    def create(self, validated_data):
        user = User.objects.create_user(
            username=validated_data['mobile'],
            email=validated_data.get('email', ''),
            first_name=validated_data['name'],
            password=validated_data['password'],
        )
        customer = get_or_link_customer_for_user(user, validated_data['mobile'])
        if customer is None:
            customer = Customer.objects.create(
                user=user,
                name=validated_data['name'],
                mobile=validated_data['mobile'],
                email=validated_data.get('email', ''),
            )
        else:
            customer.name = validated_data['name']
            customer.email = validated_data.get('email', '')
            customer.save(update_fields=['name', 'email'])
        return user


class UserProfileSerializer(serializers.Serializer):
    id = serializers.IntegerField(read_only=True)
    name = serializers.CharField(source='first_name', max_length=120)
    mobile = serializers.CharField(source='username', read_only=True)
    email = serializers.EmailField(allow_blank=True, required=True)
    role = serializers.SerializerMethodField()

    def get_role(self, user):
        return get_role(user)

    @transaction.atomic
    def update(self, instance, validated_data):
        instance.first_name = validated_data['first_name'].strip()
        instance.email = validated_data['email']
        instance.save(update_fields=['first_name', 'email'])
        Customer.objects.filter(user=instance).update(
            name=instance.first_name,
            email=instance.email,
        )
        return instance


class ChangePasswordSerializer(serializers.Serializer):
    current_password = serializers.CharField(write_only=True, trim_whitespace=False)
    new_password = serializers.CharField(write_only=True, trim_whitespace=False)
    new_password_confirm = serializers.CharField(write_only=True, trim_whitespace=False)

    def validate(self, attrs):
        user = self.context['request'].user
        if not user.check_password(attrs['current_password']):
            raise ValidationError({'current_password': ['Current password is incorrect.']})
        if attrs['new_password'] != attrs['new_password_confirm']:
            raise ValidationError({'new_password_confirm': ['Passwords do not match.']})
        try:
            validate_password(attrs['new_password'], user=user)
        except DjangoValidationError as exc:
            raise ValidationError({'new_password': list(exc.messages)}) from exc
        return attrs


class LogoutSerializer(serializers.Serializer):
    refresh = serializers.CharField(write_only=True, trim_whitespace=False)
    token: RefreshToken | None = None

    def validate_refresh(self, value):
        try:
            token = RefreshToken(value)
        except TokenError as exc:
            raise serializers.ValidationError('Refresh token is invalid or expired.') from exc
        token_user_id = token.get('user_id')
        if str(token_user_id) != str(self.context['request'].user.pk):
            raise serializers.ValidationError('Refresh token does not belong to the authenticated user.')
        self.token = token
        return value


class LoginSerializer(TokenObtainPairSerializer):
    pass


class LoginView(TokenObtainPairView):
    serializer_class = LoginSerializer
    permission_classes = (AllowAny,)
    throttle_classes = (ScopedRateThrottle,)
    throttle_scope = 'login'

    def post(self, request, *args, **kwargs):
        response = super().post(request, *args, **kwargs)
        response.data = {'status': 'success', 'data': response.data}
        return response


class TokenRefreshView(SimpleJWTTokenRefreshView):
    serializer_class = TokenRefreshSerializer
    permission_classes = (AllowAny,)

    def post(self, request, *args, **kwargs):
        response = super().post(request, *args, **kwargs)
        response.data = {'status': 'success', 'data': response.data}
        return response


class RegisterView(APIView):
    permission_classes = (AllowAny,)

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        data = UserProfileSerializer(user).data
        return Response({'status': 'success', 'data': data}, status=status.HTTP_201_CREATED)


class ProfileView(APIView):
    permission_classes = (IsAuthenticated,)

    def get(self, request):
        data = UserProfileSerializer(request.user).data
        return Response({'status': 'success', 'data': data})

    def put(self, request):
        serializer = UserProfileSerializer(request.user, data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response({'status': 'success', 'data': UserProfileSerializer(user).data})


class LogoutView(APIView):
    permission_classes = (IsAuthenticated,)

    def post(self, request):
        serializer = LogoutSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        assert serializer.token is not None
        serializer.token.blacklist()
        return Response({'status': 'success', 'data': {'detail': 'Refresh token invalidated.'}})


class ChangePasswordView(APIView):
    permission_classes = (IsAuthenticated,)

    def post(self, request):
        serializer = ChangePasswordSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        with transaction.atomic():
            user = request.user
            user.set_password(serializer.validated_data['new_password'])
            user.save(update_fields=['password'])
            for token in OutstandingToken.objects.filter(user=user).iterator():
                BlacklistedToken.objects.get_or_create(token=token)
        return Response({
            'status': 'success',
            'data': {'detail': 'Password changed. Sign in again on other devices.'},
        })
