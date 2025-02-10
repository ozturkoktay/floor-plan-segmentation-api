from app.models.firebase_models import ContactUsModel
from app.services.email_service import EmailService

class ContactService:
    def __init__(self):
        self.model = ContactUsModel()
        self.email_service = EmailService()

    def save_feedback(self, data):
        """
        Save user feedback to the database and send an email notification.
        """
        name = data.get('name')
        email = data.get('email')
        feedback = data.get('feedBack')

        if not name or not email or not feedback:
            return {'error': 'Missing required fields'}, 400

        feedback_id = self.model.save_feedback({
            'name': name,
            'email': email,
            'feedback': feedback
        })

        # Send feedback notification email
        email_body = f"""
        New Feedback Received:
        Name: {name}
        Email: {email}
        Feedback: {feedback}
        """
        self.email_service.send_email(
            subject='New Feedback',
            body=email_body
        )

        return {'message': 'Feedback saved successfully', 'id': feedback_id}, 201
