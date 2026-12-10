from django.contrib.auth import get_user_model
from django.contrib.auth.backends import ModelBackend

class EmailBackend(ModelBackend):
    def authenticate(self, request, username=None, password=None, **kwargs):
        UserModel = get_user_model()          # note the parentheses; called inside the method
        email = kwargs.get("email", username)
        if email is None or password is None:
            return None

        user = UserModel.objects.filter(email__iexact=email.strip()).first()

        if user is None:
            UserModel().set_password(password)   # burn equal hashing time
            return None

        if user.check_password(password) and self.user_can_authenticate(user):
            return user
        return None