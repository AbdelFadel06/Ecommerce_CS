from rest_framework import serializers
from django.contrib.auth import get_user_model
from rest_framework.validators import UniqueValidator
from django.contrib.auth.password_validation import validate_password
from users.models import Favorite
from product.models import Product

User = get_user_model()

class UserSerializer(serializers.ModelSerializer):
  class Meta:
    model= User
    fields = ('id', 'username', 'email', 'first_name', 'last_name', 'phone')


class LoginSerializer(serializers.Serializer):
    username = serializers.CharField(required=True)
    password = serializers.CharField(required=True, write_only=True)

class RegisterSerializer(serializers.ModelSerializer):
  email = serializers.EmailField(required=True, validators= [UniqueValidator(queryset=User.objects.all())])
  password = serializers.CharField(required=True, write_only = True, validators=[validate_password])
  password2 = serializers.CharField(required= True, write_only = True)
  phone =  serializers.CharField(required=False, allow_blank = True)
  class Meta:
    model = User
    fields = ['username', 'email', 'password', 'password2', 'first_name', 'last_name', 'phone']

  def validate(self, attrs):
    if attrs['password'] != attrs['password2']:
      raise serializers.ValidationError({'password':'Les deux passwords ne correspondent pas.'})
    return attrs

  def create(self, validated_data):
    password = validated_data.pop('password')
    validated_data.pop('password2')
    phone = validated_data.pop('phone')

    user = User.objects.create_user(password=password, **validated_data)
    if phone:
      user.phone = phone
      user.save()
    return user




class FavoriteSerializer(serializers.ModelSerializer):
    product = serializers.PrimaryKeyRelatedField(queryset=Product.objects.all())

    class Meta:
        model = Favorite
        fields = ['id', 'product', 'created_at']


class FavoriteDetailSerializer(serializers.ModelSerializer):
    product = serializers.SerializerMethodField()

    class Meta:
        model = Favorite
        fields = ['id', 'product', 'created_at']

    def get_product(self, obj):
        return {
            "id": obj.product.id,
            "name": obj.product.name,
            "price": obj.product.price,
            "compare_price": obj.product.compare_price,
            "images": [{"image": i.image, "alt_text": i.alt_text} for i in obj.product.images.all()]
        }
