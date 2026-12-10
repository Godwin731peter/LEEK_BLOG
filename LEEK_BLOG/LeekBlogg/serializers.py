from rest_framework import serializers
from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth import authenticate
from django.contrib.auth.hashers import make_password
from django.db import transaction, IntegrityError
from django.contrib.auth.password_validation import validate_password
from .models import User, PostContent, Comment, Likes, Profile
from .services import send_email_verification
from django.utils.encoding import force_str
from django.utils.http import urlsafe_base64_decode
from django.core.exceptions import ValidationError as DjangoValidationError
from .tokens import email_verification_token

class ProfileSerializer(serializers.ModelSerializer):
  class Meta:
    model = Profile
    fields = ['user', 'bio', 'profile_picture']

class UserSerializer(serializers.ModelSerializer):
  profile_details = ProfileSerializer(read_only=True)
  # password = serializers.CharField(write_only=True, min_length=8)

  class Meta:
    model = User
    fields = ['email', 'age', 'gender', 'phone_number', 'is_verified', 'profile_details']

  # def validate(self, data):
  #   email = data.get('email')
  #   username = data.get('username')

  #   if User.objects.filter(email=email, username=username).exists():
  #     raise serializers.ValidationError("A user with the exact email and username exist")
  #   return data

  def create_user(self, validated_data):
    user = User.objects.create_user(
      username=validated_data["username"],
      email=validated_data["email"],
      password=validated_data["password"],
      age=validated_data.get("age"),
      gender=validated_data.get("gender"),
      phone_number=validated_data.get("phone_number")
    )
    return user

class RegisterSerializer(serializers.ModelSerializer):
  password = serializers.CharField(write_only=True, style={"input_type": "password"})
  password_confirm = serializers.CharField(write_only=True, style={"input_type": "password_confirm"})

  class Meta:
    model = User
    fields = ['email', 'password', 'password_confirm']

  def validate_email(self, value):
    value = value.lower()
    if User.objects.filter(email__iexact=value).exists():
      raise serializers.ValidationError("A user with this email already exist")
    return value

  def validate(self, attrs):
    if attrs["password"] != attrs["password_confirm"]:
      raise serializers.ValidationError({"message": "passwords do not match"})

    candidate = User(email=attrs["email"])
    try:
      validate_password(attrs["password"], user=candidate)
    except Exception as exc:
      raise serializers.ValidationError({"password": list(exc.messages)})
    return attrs

  @transaction.atomic
  def create(self, validated_data):
    validated_data.pop("password_confirm")
    try:
      user = User.objects.create_user(**validated_data)
      Profile.objects.create(user=user)
      transaction.on_commit(lambda: send_email_verification(user))
    except IntegrityError:
      raise serializers.ValidationError("Email or username is in use")
    return user

class LoginSerializer(serializers.Serializer):
  identifier = serializers.CharField(write_only=True)
  password = serializers.CharField(write_only=True)

  def validate(self, data):
    identifier = data["identifier"].strip()
    lookup = {"email__iexact": identifier,} if "@" in identifier else {"username__iexact": identifier}
    invalid_msg = "Invalid credentials"

    user_obj = User.objects.filter(**lookup).first()

    if user_obj is None:
      raise serializers.ValidationError("self.invalid_msg")
    
    user = authenticate(request=self.context.get("request"), username=user_obj.email.lower(), password=data["password"])

    if user is None:
      make_password(data["password"])
      raise serializers.ValidationError("invalid_msg")
    
    if not user.is_email_verified:
      raise serializers.ValidationError(
        {"details": "Please verify your email before login",
        "code": "email_not_verified"}
      )

    def create_tokens(self, user):
      refresh = RefreshToken.for_user(user)
      return {"refresh": str(refresh), "access": str(refresh.access_token)}
    
    data['user'] = user
    return data

class LikesSerializer(serializers.ModelSerializer):
  class Meta:
    model = Likes
    fields = ['author', 'post', 'liked_at']

class VerifyEmailSerializer(serializers.Serializer):
  uid = serializers.CharField()
  token = serializers.CharField()

  msg = "This verification link is invalid or expired"

  def validate(self, attrs):
    try:
      pk = force_str(urlsafe_base64_decode(attrs["uid"]))
      user = User.objects.get(pk=pk)
    except (TypeError, ValueError, OverflowError, User.DoesNotExist, DjangoValidationError):
      raise serializers.ValidationError(self.msg)

    if not email_verification_token.check_token(user, attrs["token"]):
      raise serializers.ValidationError(self.msg)

    attrs["user"] = user
    return attrs

  def save(self, **kwargs):
    user = self.validated_data["user"]
    user.is_email_verified = True
    user.save(update_fields=["is_email_verified"])
    return user

class ResendEmailSerializer(serializers.Serializer):
  email = serializers.CharField()

class CommentSerializer(serializers.ModelSerializer):
  likes = LikesSerializer(many=True, read_only=True)

  class Meta:
    model = Comment
    fields = ['id', 'author', 'content', 'commented_at', 'likes']
  
  def to_representation(self, instance):
        data = super().to_representation(instance)
        data['comment_count'] = instance.post.comment_set.count()  # Assuming PostContent has a reverse relation to comments
        return data

class PostContentSerializer(serializers.ModelSerializer):
  comments = CommentSerializer(many=True, read_only=True)

  class Meta:
    model = PostContent
    fields = ['author', 'post', 'content', 'date_created', 'comments']