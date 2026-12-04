import smtplib
from email.message import EmailMessage

import App.core.config as config


def configured() -> bool:
    return bool(config.SMTP_HOST and config.SMTP_FROM)


def send_email(to_email: str, subject: str, body: str) -> bool:
    if not configured():
        return False
    try:
        message = EmailMessage()
        message["Subject"] = subject
        message["From"] = config.SMTP_FROM
        message["To"] = to_email
        message.set_content(body)
        with smtplib.SMTP(config.SMTP_HOST, config.SMTP_PORT, timeout=10) as smtp:
            smtp.starttls()
            if config.SMTP_USERNAME:
                smtp.login(config.SMTP_USERNAME, config.SMTP_PASSWORD)
            smtp.send_message(message)
        return True
    except (smtplib.SMTPException, OSError, TimeoutError):
        return False
