from flask import Blueprint, request
from app.services.pdf_service import PdfService

pdfs_blueprint = Blueprint('pdfs', __name__)
pdf_service = PdfService()

@pdfs_blueprint.route('/pdfs', methods=['GET'])
def get_pdfs():
    return pdf_service.get_all_pdfs()

@pdfs_blueprint.route('/pdfs/<pdf_id>', methods=['GET'])
def get_pdf(pdf_id):
    return pdf_service.get_pdf(pdf_id)

@pdfs_blueprint.route('/pdfs/base64/<pdf_id>', methods=['GET'])
def get_pdf_base64(pdf_id):
    return pdf_service.get_pdf_base64(pdf_id)

@pdfs_blueprint.route('/pdfs', methods=['POST'])
def upload_pdf():
    file = request.files.get('file')
    return pdf_service.upload_pdf(file)

@pdfs_blueprint.route('/pdfs/<pdf_id>', methods=['DELETE'])
def delete_pdf(pdf_id):
    return pdf_service.delete_pdf(pdf_id)

@pdfs_blueprint.route('/pdfs/update', methods=['PUT'])
def update_pdf():
    data = request.get_json()
    return pdf_service.update_pdf(data)
