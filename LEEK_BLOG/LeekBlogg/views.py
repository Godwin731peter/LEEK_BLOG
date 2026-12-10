from django.shortcuts import render
from rest_framework import viewsets, status
from rest_framework.views import APIView
from rest_framework import generics, permissions
from rest_framework.permissions import AllowAny
from rest_framework.decorators import action
from rest_framework.response import Response
from django.http import JsonResponse
from django.contrib.auth import authenticate
from django.contrib.auth.hashers import make_password
from .services import send_email_verification
import json
from .models import User, PostContent, Likes, Comment, Profile
from .serializers import (
  RegisterSerializer,
  LoginSerializer,
  PostContentSerializer,
  LikesSerializer,
  CommentSerializer,
  ProfileSerializer,
  VerifyEmailSerializer,
  ResendEmailSerializer
)

# Create your views here.


class IsOwnerOrReadOnly(permissions.BasePermission):
    """Anyone can read; only the author/owner can edit or delete."""
 
    def has_object_permission(self, request, view, obj):
        if request.method in permissions.SAFE_METHODS:
            return True
        owner = getattr(obj, "author", None) or getattr(obj, "user", None)
        return owner == request.user



class SignUpViews(generics.CreateAPIView):
  serializer_class = RegisterSerializer
  permission_classes = [permissions.AllowAny]

  def authenticate(self, request):
    serializer_class = RegisterSerializer(data=request.data)

    if serializer_class.is_valid():
      user = serializer_class.save()

      return Response({
        'message': 'successfully signed up',
        'user': {
          'id': user.id,
          'email': user.email,
          'username': user.user_name
        }
      }, status=status.HTTP_201_CREATED)

    return Response(
      serializer_class.errors,
      status=status.HTTP_400_BAD_REQUEST
    )

class SignInViews(APIView):
  permission_classes = [permissions.AllowAny]

  def post(self, request):
    serializer = LoginSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    user = serializer.validated_data['user']
    serializer.save(user)
    return user

class VerifyEmailView(APIView):
  permission_classes = [permissions.AllowAny]

  def get(self, request):
    serializer = VerifyEmailSerializer(data=request.query_params)
    serializer.is_valid(raise_exception=True)
    serializer.save()
    return Response({"details": "Email is verified, you can now login"})

  def post(self, request):
    serializer = VerifyEmailSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    serializer.save()
    return Response({"details": "Email is verified, you can now login"})

class ResendEmailView(APIView):
  permission_classes = [permissions.AllowAny]

  def post(self, request):
    serializer = ResendEmailSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    user = User.objects.filter(email__iexact=serializer.validated_data["email"]).first()

    if user and not user.is_email_verified:
      send_email_verification(user)

    return Response({"details": "If this account is ot verified, an email link has been sent "})

class PostCreateAPIView(viewsets.ModelViewSet):
  queryset = PostContent.objects.all()
  serializer_class = PostContentSerializer
  permission_classes = [permissions.IsAuthenticatedOrReadOnly]

  @action(detail=True, methods=['post'], permission_classes=permissions.IsAuthenticated)
  def like(self, request):
    post = self.get_object()
    like, created = Likes.objects.get_or_create(author=request.user, post=post)
    if not created:
      return Response({'message': 'Already liked'}, status=status.HTTP_404_BAD_REQUEST)
    return Response({'message': 'Liked successfully'})
  
  @action(detail=True, methods=['post'], permission_classes=permissions.IsAuthenticated)
  def comment(self, request,):
    post = self.get_object()
    content = request.data.get('content')
    if not content:
      return Response({'error': 'comment content is required'}, status=400)
    Comment.objects.create(post=post, author=request.user, content=content)
    return Response({'message': 'comment added!'})

class ProfileAPIView(viewsets.ModelViewSet):
  queryset = Profile.objects.all()
  serializer_class = ProfileSerializer
  permission_classes = [permissions.IsAuthenticatedOrReadOnly, IsOwnerOrReadOnly]

class LikesViewSet(viewsets.ModelViewSet):
  queryset = Likes.objects.all()
  serializer_class = LikesSerializer
  permission_classes = [permissions.IsAuthenticatedOrReadOnly]

class CommentAPIViewSet(viewsets.ModelViewSet):
  queryset = Comment.objects.all()
  serializer_classes = CommentSerializer
  permission_classes = [permissions.IsAuthenticatedOrReadOnly]

  def get(self):
    user = self.objects.filter_by("username")
