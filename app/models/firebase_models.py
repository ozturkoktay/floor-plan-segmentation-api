from firebase_admin import firestore
import uuid
import datetime


class PdfModel:
    def __init__(self):
        self.collection = firestore.client().collection('pdfs')

    def get_all(self):
        return [pdf.to_dict() for pdf in self.collection.stream()]

    def get_by_id(self, pdf_id):
        pdf_doc = self.collection.document(pdf_id).get()
        return pdf_doc.to_dict() if pdf_doc.exists else None

    def create(self, pdf_id, data):
        self.collection.document(pdf_id).set(data)

    def delete(self, pdf_id):
        self.collection.document(pdf_id).delete()

    def update(self, data):
        pdf_id = data.get('id')
        if not pdf_id:
            return {'error': 'PDF ID not provided'}, 400

        self.collection.document(pdf_id).update(data)
        return {'message': 'PDF updated successfully'}, 200 
    

class ProductModel:
    def __init__(self):
        self.collection = firestore.client().collection('products')

    def get_all(self):
        """Retrieve all products from Firestore."""
        return [product.to_dict() for product in self.collection.stream()]

    def get_by_id(self, product_id):
        """Retrieve a single product by its ID."""
        product_doc = self.collection.document(product_id).get()
        return product_doc.to_dict() if product_doc.exists else None

    def create(self, product_id, data):
        """Create a new product entry in Firestore."""
        self.collection.document(product_id).set(data)

    def delete(self, product_id):
        """Delete a product by its ID."""
        self.collection.document(product_id).delete()

    def update(self, data):
        """Update an existing product in Firestore."""
        product_id = data.get('id')
        if not product_id:
            return {'error': 'Product ID not provided'}, 400

        self.collection.document(product_id).update(data)
        return {'message': 'Product updated successfully'}, 200
    
    
class ContactUsModel:
    def __init__(self):
        self.collection = firestore.client().collection('contact_us')

    def save_feedback(self, data):
        feedback_id = str(uuid.uuid4())
        self.collection.document(feedback_id).set({
            'id': feedback_id,
            'name': data['name'],
            'email': data['email'],
            'feedback': data['feedback'],
            'created_at': datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        })
        return feedback_id
