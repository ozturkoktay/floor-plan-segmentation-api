from flask import Blueprint, request, jsonify
from app.services.contact_service import ContactService

feedback_blueprint = Blueprint('feedback', __name__)
contact_service = ContactService()

@feedback_blueprint.route('/contact-us', methods=['POST'])
def save_contact_us():
    if request.is_json:
        return contact_service.save_feedback(request.get_json())
    else:
        return jsonify({"error": "Unsupported Media Type"}), 415
