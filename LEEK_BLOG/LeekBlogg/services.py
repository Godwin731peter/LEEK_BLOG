from django.conf import settings
from django.core.mail import send_mail
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode
import logging

from .tokens import email_verification_token

def send_email_verification(user):
    logger = logging.getLogger(__name__)

    uid = urlsafe_base64_encode(force_bytes(user.pk))
    token = email_verification_token.make_token(user)
    link = f"{settings.SITE_URL}/verify-email?uid={uid}&token={token}"

    logger.warning("VERIFY LINK user_id=%s uid=%s token=%s", user.pk, uid, token)

    send_mail(
        subject="Verify your email",
        message=(
            f"Hi {user.email},\n\n"
            f"Welcome! Confirm your email to finish creating your account:\n{link}\n\n"
            f"This link expires in 24 hours. If you didn't sign up, ignore this email."
        ),
        from_email=None,                # uses DEFAULT_FROM_EMAIL
        recipient_list=[user.email],
        fail_silently=False,
    )