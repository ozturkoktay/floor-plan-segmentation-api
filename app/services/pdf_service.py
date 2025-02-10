import uuid
import datetime
import json
from flask import jsonify, request
from werkzeug.utils import secure_filename
from app.models.firebase_models import PdfModel
from app import bucket
import base64
from pdf2image import convert_from_bytes
import io

class PdfService:
    def __init__(self):
        self.pdf_model = PdfModel()

    def get_all_pdfs(self):
        """
        Retrieve paginated PDFs for the authenticated user.
        """
        user_id = request.decoded_token.get('user_id')  # Extract user_id from the token
        if not user_id:
            return jsonify({'error': 'Unauthorized'}), 401

        # Get page number from the query parameters, default to page 1
        try:
            page = int(request.args.get('page', 1))
            if page < 1:
                raise ValueError("Page number must be positive")
        except ValueError:
            return jsonify({'error': 'Invalid page number'}), 400

        # Set number of PDFs per page
        pdfs_per_page = 12

        # Fetch all PDFs and filter by user_id
        pdfs = self.pdf_model.get_all()
        user_pdfs = [pdf for pdf in pdfs if pdf.get('user_id') == user_id]

        # Calculate start and end indices for pagination
        start = (page - 1) * pdfs_per_page
        end = start + pdfs_per_page

        # Paginate PDFs
        paginated_pdfs = user_pdfs[start:end]

        # Include new fields in the response
        for pdf in paginated_pdfs:
            pdf.update({
                'name': pdf.get('name', ''),
                'size': pdf.get('size', ''),
                'lastEdited': pdf.get('last_updated_at', ''),
                'createdDate': pdf.get('created_at', ''),
                'totalCost': pdf.get('total_cost', ''),
                'objectList': pdf.get('objectList', []),
                'pageCount': pdf.get('page_count', ''),
                'imageUrl': pdf.get('image_url', ''),
            })

        # Add metadata for pagination
        response = {
            'pdfs': paginated_pdfs,
            'currentPage': page,
            'totalPages': (len(user_pdfs) + pdfs_per_page - 1) // pdfs_per_page,
            'totalItems': len(user_pdfs)
        }

        return jsonify(response), 200

    def get_pdf(self, pdf_id):
        """
        Retrieve a single PDF by its ID.
        """
        user_id = request.decoded_token.get('user_id')  # Extract user_id from the token
        pdf_data = self.pdf_model.get_by_id(pdf_id)

        if not pdf_data or pdf_data.get('user_id') != user_id:
            return jsonify({'error': 'PDF not found or unauthorized'}), 404

        return jsonify(pdf_data), 200

    def get_pdf_base64(self, pdf_id):
        """
        Retrieve a PDF's Base64-encoded content.
        """
        user_id = request.decoded_token.get('user_id')  # Extract user_id from the token
        pdf_data = self.pdf_model.get_by_id(pdf_id)

        if not pdf_data or pdf_data.get('user_id') != user_id:
            return jsonify({'error': 'PDF not found or unauthorized'}), 404

        pdf_path = pdf_data.get('path')
        blob = bucket.blob(pdf_path)
        try:
            pdf_bytes = blob.download_as_bytes()
            pdf_base64 = base64.b64encode(pdf_bytes).decode('utf-8')
            return jsonify({'base64': pdf_base64}), 200
        except Exception as e:
            return jsonify({'error': str(e)}), 500

    def upload_pdf(self, file):
        """
        Upload a new PDF, generate a preview image, and save metadata.
        """
        if not file:
            return jsonify({'error': 'No file part'}), 400
        if not file.filename:
            return jsonify({'error': 'No selected file'}), 400

        user_id = request.decoded_token.get('user_id')  # Extract user ID from the token
        if not user_id:
            return jsonify({'error': 'Unauthorized'}), 401

        filename = secure_filename(file.filename)  # Sanitize the filename
        pdf_id = str(uuid.uuid4())  # Generate a unique ID
        timestamp = datetime.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")

        # Define the PDF storage path
        pdf_path = f"pdfs/{timestamp}/{filename}"
        blob = bucket.blob(pdf_path)
        blob.upload_from_file(file)  # Upload the PDF file

        # Generate a preview image for the first page of the PDF
        try:
            file.seek(0)  # Reset the file pointer
            pdf_bytes = file.read()
            images = convert_from_bytes(pdf_bytes, first_page=1, last_page=1)  # Convert the first page to an image
            preview_image = images[0]

            # Save the preview image to a buffer
            buffer = io.BytesIO()
            preview_image.save(buffer, format="PNG")
            buffer.seek(0)

            # Define the preview image path
            preview_path = f"pdfs/{timestamp}/preview_{filename.split('.')[0]}.png"
            preview_blob = bucket.blob(preview_path)
            preview_blob.upload_from_file(buffer, content_type="image/png")

            # Generate the public URL for the preview image
            preview_url = f"https://storage.googleapis.com/{bucket.name}/{preview_path}"
        except Exception as e:
            return jsonify({'error': f'Failed to generate preview image: {str(e)}'}), 500

        # Calculate PDF size in MB
        file.seek(0)
        size_mb = len(file.read()) / (1024 * 1024)

        # Construct the PDF data
        pdf_data = {
            'id': pdf_id,
            'user_id': user_id,
            'path': pdf_path,
            'filename': filename,
            'created_at': timestamp,
            'last_updated_at': timestamp,
            'ai_response': [],
            'ai_rooms': [],
            'images': [],
            'name': request.form.get('name', filename),  # Default to filename if no name provided
            'size': f"{size_mb:.2f} MB",
            'total_cost': request.form.get('totalCost', ''),
            'objectList': request.form.get('objectList', []),
            'page_count': request.form.get('pageCount', ''),
            'image_url': preview_url  # Use the generated preview URL
        }

        # Save the PDF metadata to the database
        self.pdf_model.create(pdf_id, pdf_data)
        return jsonify(pdf_data), 201

    def delete_pdf(self, pdf_id):
        """
        Delete a PDF by its ID.
        """
        user_id = request.decoded_token.get('user_id')  # Extract user_id from the token
        pdf_data = self.pdf_model.get_by_id(pdf_id)

        if not pdf_data or pdf_data.get('user_id') != user_id:
            return jsonify({'error': 'PDF not found or unauthorized'}), 404

        blob = bucket.blob(pdf_data['path'])
        blob.delete()
        self.pdf_model.delete(pdf_id)
        return jsonify({'message': 'PDF deleted'}), 200

    def update_pdf(self, data):
        """
        Update an existing PDF's data.
        """
        user_id = request.decoded_token.get('user_id')  # Extract user_id from the token
        pdf_id = data.get('id')
        if not pdf_id:
            return jsonify({'error': 'PDF not found'}), 404
        pdf_data = self.pdf_model.get_by_id(pdf_id)

        if not pdf_data or pdf_data.get('user_id') != user_id:
            return jsonify({'error': 'PDF not found or unauthorized'}), 404

        pdf_data.update({
            'name': data.get('name', pdf_data.get('name', '')),
            'size': data.get('size', pdf_data.get('size', '')),
            'ai_rooms': data.get('ai_rooms', pdf_data.get('ai_rooms', [])),
            'total_cost': data.get('totalCost', pdf_data.get('total_cost', '')),
            'objectList': data.get('objectList', pdf_data.get('objectList', [])),
            'page_count': data.get('pageCount', pdf_data.get('page_count', '')),
            'image_url': data.get('imageUrl', pdf_data.get('image_url', '')),
            'last_updated_at': datetime.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        })

        page_number = data.get('page_number')
        polygon_points = json.dumps(data.get('polygon_points')) or []
        polygon_groups = json.dumps(data.get('polygon_groups')) or []

        drawings = pdf_data.get('drawings', {})
        if page_number:
            if str(page_number) not in drawings:
                drawings[str(page_number)] = {'polygons': [], 'polygonGroups': []}

            if polygon_points:
                drawings[str(page_number)]['polygons'].append(polygon_points)
            if polygon_groups:
                drawings[str(page_number)]['polygonGroups'].append(polygon_groups)

        # Update drawings in the PDF data
        pdf_data['drawings'] = drawings


        self.pdf_model.update(pdf_data)
        return jsonify(pdf_data), 200
