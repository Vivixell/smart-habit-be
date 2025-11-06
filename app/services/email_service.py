# app/services/email_service.py
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from app.core.config import settings


def send_contact_email(to_email: str, name: str, email: str, subject: str, message: str):
    """Send contact form as email"""

    msg = MIMEMultipart()
    msg["From"] = settings.SMTP_FROM
    msg["To"] = to_email
    msg["Subject"] = f"New Contact Form Submission: {subject}"

    body = f"""
    You have a new contact form submission:

    Name: {name}
    Email: {email}
    Subject: {subject}

    Message:
    {message}
    """
    msg.attach(MIMEText(body, "plain"))

    with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT) as server:
        server.starttls()
        server.login(settings.SMTP_USER, settings.SMTP_PASS)
        server.sendmail(settings.SMTP_USER, to_email, msg.as_string())

def send_password_reset_email(to_email: str, reset_token: str):
    """Send forgot-password email"""

    msg = MIMEMultipart()
    msg["From"] = settings.CONTACT_RECEIVER_EMAIL
    msg["To"] = to_email
    msg["Subject"] = "Password Reset Request"

    body = f"""
    You requested a password reset.

    Use the following token to reset your password:
    {reset_token}

    If you did not request this, you can ignore this email.
    """
    msg.attach(MIMEText(body, "plain"))

    with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT) as server:
        server.starttls()
        server.login(settings.SMTP_USER, settings.SMTP_PASS)
        server.sendmail(settings.SMTP_FROM, to_email, msg.as_string())

