from flask import Blueprint, jsonify, request
from app.services.ai_service import AIService
from app.services.chat_service import ChatService
from app.services.segment_service import RoomSegmentationService
from app.config.config import Config

analyze_blueprint = Blueprint('analyze', __name__)
ai_service = AIService()
chat_service = ChatService()
room_segmentation_service = RoomSegmentationService(Config.ROOM_SEGMENTATION_MODEL['unet'])

@analyze_blueprint.route('/analyze-legend-roboflow', methods=['POST'])
def analyze_legend_roboflow():
    data = request.get_json()
    return ai_service.process_legend(data)

@analyze_blueprint.route('/analyze-floor-plans-roboflow', methods=['POST'])
def analyze_floor_plans_roboflow():
    data = request.get_json()
    return ai_service.process_floor_plans(data)


@analyze_blueprint.route('/decide-and-process-pdf_images', methods=['POST'])
def decide_and_process_pdf_images():
    data = request.get_json()
    return ai_service.decide_and_process_pdf_images(data)

@analyze_blueprint.route('/analyze-electrical-plans-roboflow', methods=['POST'])
def analyze_electrical_plans_roboflow():
    data = request.get_json()
    return ai_service.process_electrical_plans(data)

@analyze_blueprint.route('/segment-rooms-roboflow', methods=['POST'])
def analyze_room_plans():
    data = request.get_json()
    return ai_service.process_room_plans(data)

@analyze_blueprint.route('/segment-rooms-unet', methods=['POST'])
def unet_analyze_room_plans():
    data = request.get_json()
    response, status = room_segmentation_service.process_room_plans(data)
    return jsonify(response), status

@analyze_blueprint.route('/analyze-floor-plans', methods=['POST'])
def analyze_floor_plans():
    data = request.get_json()
    response, status = chat_service.analyze_floor_plans(data)
    return jsonify(response), status