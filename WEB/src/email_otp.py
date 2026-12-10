"""Send short-lived authentication codes through a configured SMTP relay."""
from email.message import EmailMessage
import os
import secrets
import smtplib
import ssl


def send_code(recipient):
    host = os.environ.get("ENERGY_SMTP_HOST")
    sender = os.environ.get("ENERGY_SMTP_USER")
    password = os.environ.get("ENERGY_SMTP_PASSWORD")
    if not all((host, sender, password)):
        raise RuntimeError("Máy chủ chưa được cấu hình gửi email.")
    code = f"{secrets.randbelow(1_000_000):06d}"
    message = EmailMessage()
    message["Subject"] = "Mã xác thực AI Energy Guardian"
    message["From"] = sender
    message["To"] = recipient
    message.set_content(f"Mã xác thực của bạn: {code}. Mã hết hạn sau 5 phút.")
    with smtplib.SMTP_SSL(host, 465, timeout=8, context=ssl.create_default_context()) as smtp:
        smtp.login(sender, password)
        smtp.send_message(message)
    return code
