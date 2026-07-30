import os
import smtplib
from email.message import EmailMessage

from dotenv import load_dotenv

load_dotenv()

GMAIL_ADDRESS = os.getenv("GMAIL_ADDRESS")
GMAIL_APP_PASSWORD = os.getenv("GMAIL_APP_PASSWORD")
OWNER_EMAIL = os.getenv("OWNER_EMAIL")

if not GMAIL_ADDRESS:
    raise ValueError("GMAIL_ADDRESS is missing from the .env file.")

if not GMAIL_APP_PASSWORD:
    raise ValueError("GMAIL_APP_PASSWORD is missing from the .env file.")

if not OWNER_EMAIL:
    raise ValueError("OWNER_EMAIL is missing from the .env file.")


def send_email(body: str) -> None:
    """Email the meeting action board to the configured owner address."""

    msg = EmailMessage()
    msg["From"] = GMAIL_ADDRESS
    msg["To"] = OWNER_EMAIL
    msg["Subject"] = "Meeting Action Board"
    msg.set_content(body)

    # Gmail app passwords are often copy-pasted with non-breaking spaces.
    cleaned_app_password = GMAIL_APP_PASSWORD.replace("\xa0", " ")

    print(f"[mailer] Sending action board email to {OWNER_EMAIL}...")

    try:
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as smtp:
            smtp.login(GMAIL_ADDRESS, cleaned_app_password)
            smtp.send_message(msg)
    except smtplib.SMTPException as error:
        print(f"[mailer] Failed to send email: {error}")
        return

    print(f"[mailer] Email sent to {OWNER_EMAIL}")
