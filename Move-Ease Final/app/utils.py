from flask_mail import Message
from app import mail
from flask import current_app

def send_email(subject, recipients, body):
    """
    Send an email using Flask-Mail.
    """
    try:
        msg = Message(subject, recipients=recipients)
        msg.body = body
        # msg.html = html_body # Optional: Add HTML support
        mail.send(msg)
        return True
    except Exception as e:
        # Log the error safely
        print(f"Failed to send email: {e}")
        return False
