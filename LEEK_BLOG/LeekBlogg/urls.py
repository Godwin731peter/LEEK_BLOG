from django.urls import path, include
from rest_framework.routers import DefaultRouter 
from . import views
from .views import SignUpViews, SignInViews, VerifyEmailView, ResendEmailView

router = DefaultRouter()
router.register(r'posts', views.PostCreateAPIView)
router.register(r'profiles', views.ProfileAPIView)
router.register(r'likes', views.LikesViewSet)
router.register(r'comments', views.CommentAPIViewSet)

urlpatterns = [
    path('signup/', views.SignUpViews.as_view(), name='signup'),
    path('login/', views.SignInViews.as_view(), name='login'),
    path('verify-email', views.VerifyEmailView.as_view(), name='verify-email'),
    path('resend-verify-email', views.ResendEmailView.as_view(), name='resend-verify-email'),
    path('', include(router.urls)),
]