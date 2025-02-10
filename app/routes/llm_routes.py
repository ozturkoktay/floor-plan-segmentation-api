from flask import Blueprint, request, jsonify
from app.services.llm_service import LLMService

llm_blueprint = Blueprint('llm', __name__)
llm_service = LLMService()

@llm_blueprint.route('/analyzellm', methods=['POST'])
def analyze_floor_plans():
    try:
        data = request.get_json()
        model_type = data.get('model_type')

        if not model_type:
            return jsonify({'error': 'model_type is required'}), 400

        if model_type == 'legend_extraction':
            base64_images = data.get('base64_images')
            if not base64_images:
                return jsonify({'error': 'base64_images is required for legend_extraction'}), 400
            response = llm_service.legend_extraction(base64_images)
            return jsonify(response), 200

        elif model_type == 'legend_mapper':
            descriptions = data.get('descriptions')
            image_categories = data.get('image_categories')
            if not descriptions or not image_categories:
                return jsonify({'error': 'descriptions and image_categories are required for legend_mapper'}), 400
            response = llm_service.legend_mapper(descriptions, image_categories)
            return jsonify(response), 200

        elif model_type == 'plan_context':
            base64_images = data.get('base64_images')
            if not base64_images:
                return jsonify({'error': 'base64_images is required for plan_context'}), 400
            response = llm_service.plan_context(base64_images)
            return jsonify(response), 200

        elif model_type == 'conversation':
            page_analysis = data.get('page_analysis')
            user_messages = data.get('user_messages')
            document_summary = data.get('document_summary')
            if not page_analysis or not user_messages or not document_summary:
                return jsonify({'error': 'page_analysis, user_messages, and document_summary are required for conversation'}), 400
            response = llm_service.conversation(page_analysis, user_messages, document_summary)
            return jsonify(response), 200

        else:
            return jsonify({'error': 'Invalid model_type'}), 400

    except Exception as e:
        return jsonify({'error': str(e)}), 500
