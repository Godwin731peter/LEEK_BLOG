from django.db import models
from django.db.models import Q
from django.conf import settings
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.contrib.auth.hashers import make_password, check_password
from django.utils import timezone
from django.db.models.functions import Lower

# Create your models here.
class Roles(models.Model):
  ADMIN = "admin"
  ANALYST = "analyst"
  VIEWER = "viewer"
  ROLE_CHOICES = [
    (ADMIN, "Admin"),
    (ANALYST, "Analyst"),
    (VIEWER, "Viewer"),
  ]
  name = models.CharField(
    max_length=20,
    choices=ROLE_CHOICES,
    unique=True
  )

class UserManager(BaseUserManager):
  use_in_migrations = True

  def get_by_natural_key(self, email):
    return self.get(email__iexact=email.strip())

  def create_user(self, email, password=None, **extra_fields):
    if not email:
      raise ValueError("The Email field must be set")

    if "role" not in extra_fields and "role_id" not in extra_fields:
      extra_fields["role"], _ = Roles.objects.get_or_create(name="VIEWER")

    email = self.normalize_email(email).lower()
    extra_fields.setdefault("is_staff", False)
    extra_fields.setdefault("is_superuser", False)

    user = self.model(email=email, **extra_fields)
    user.set_password(password)
    user.save(using=self._db)
    return user


  def create_superuser(self, email, password=None, **extra_fields):
    extra_fields.setdefault("is_staff", True)
    extra_fields.setdefault("is_superuser", True)
    extra_fields.setdefault("is_email_verified", True)

    if extra_fields["is_staff"] is not True:
      raise ValueError("superuser must have is_staff=True")
    if extra_fields["is_superuser"] is not True:
      raise ValueError("superuser must have is_superuser=True")

    if "role" not in extra_fields and "role_id" not in extra_fields:
      extra_fields["role"], _ = Roles.objects.get_or_create(name="ADMIN")

    return self.create_user(email, password, **extra_fields)

class User(AbstractBaseUser, PermissionsMixin):
  email = models.EmailField(unique=True)
  age = models.PositiveSmallIntegerField(null=True, blank=True)
  phone_number = models.CharField(max_length=20)
  gender = models.TextField()
  is_email_verified = models.BooleanField(default=False)
  is_active = models.BooleanField(default=True)
  is_staff = models.BooleanField(default=False)
  date_joined = models.DateTimeField(default=timezone.now)
  role = models.ForeignKey(
      Roles,
      on_delete=models.SET_NULL,
      null=True,
      blank=True,
      related_name="users",
  )

  USERNAME_FIELD = 'email'
  REQUIRED_FIELDS = []

  objects = UserManager()

  class Meta:
    indexes = [models.Index(Lower('email'), name='lower_indx')]
    constraints = [
      models.UniqueConstraint(
        Lower('email'),
        name='unique_pending_user'
      )
    ]

class PostContent(models.Model):
  author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='posts', default=1)
  content = models.TextField()
  date_created = models.DateTimeField(default=timezone.now)
  likes = models.ManyToManyField(User, related_name='liked_posts', blank=True)

class Profile(models.Model):
  user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='profile_details')
  bio =models.TextField(blank=True)
  profile_picture = models.ImageField(upload_to='profile_pictures', blank=True)

  def __str__(self):
    return f'{self.user.username} Profile'

class Likes(models.Model):
  author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='like')
  post = models.ForeignKey(PostContent, on_delete=models.CASCADE, related_name='liked')
  liked_at = models.DateTimeField(auto_now_add=True)

class Comment(models.Model):
  author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='commented_on_post')
  post = models.ForeignKey(PostContent, related_name='comment_on_post', on_delete=models.CASCADE)
  content = models.TextField()
  commented_at = models.DateTimeField(auto_now_add=True)


