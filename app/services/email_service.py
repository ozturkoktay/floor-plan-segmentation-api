from flask_mail import Message
from app import mail

class EmailService:
    def send_email(self, subject, body, recipients=None):
        """
        Send an email with the specified subject and body.
        """
        try:
            if recipients is None:
                recipients = ['info@info.tech']
            
            msg = Message(subject, recipients=recipients)
            msg.body = body
            mail.send(msg)
        except Exception as e:
            print(f"Failed to send email: {e}")
