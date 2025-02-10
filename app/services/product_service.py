import uuid
import datetime
import os
from flask import jsonify, request
from app.models.firebase_models import ProductModel
from serpapi.google_search import GoogleSearch  # External API integration


class ProductService:
    def __init__(self):
        self.product_model = ProductModel()

    def get_all_products(self):
        """
        Retrieve all products, ensuring each product contains 'object_key'.
        """
        products = self.product_model.get_all()

        for product in products:
            product.setdefault("object_key", "unknown")
            
        return jsonify(products), 200

    def get_product(self, product_id):
        """
        Retrieve a product by ID.
        """
        product_data = self.product_model.get_by_id(product_id)
        if not product_data:
            return jsonify({'error': 'Product not found'}), 404

        product_data.setdefault("object_key", "unknown")
        return jsonify(product_data), 200

    def create_product(self, data):
        """
        Create a new product.
        """
        product_id = str(uuid.uuid4())
        timestamp = datetime.datetime.utcnow().isoformat()

        product_data = {
            'id': product_id,
            'title': data.get('title', ''),
            'price': data.get('price', ''),
            'link': data.get('link', ''),
            'object_key': data.get('object_key', 'unknown'),
            'created_at': timestamp,
            'last_updated_at': timestamp
        }

        self.product_model.create(product_id, product_data)
        return jsonify({'message': 'Product created successfully', 'product': product_data}), 201

    def update_product(self, data):
        """
        Update an existing product.
        """
        product_id = data.get('id')
        if not product_id:
            return jsonify({'error': 'Product ID is required'}), 400

        product_data = self.product_model.get_by_id(product_id)
        if not product_data:
            return jsonify({'error': 'Product not found'}), 404

        product_data.update({
            'title': data.get('title', product_data.get('title')),
            'price': data.get('price', product_data.get('price')),
            'link': data.get('link', product_data.get('link')),
            'object_key': data.get('object_key', product_data.get('object_key', 'unknown')),  # Ensure object key is present
            'last_updated_at': datetime.datetime.utcnow().isoformat()
        })

        self.product_model.update(product_data)
        return jsonify({'message': 'Product updated successfully', 'product': product_data}), 200

    def fetch_product_data(self, product_name):
        """
        Fetch product data from the external API.
        """
        params = {
            "engine": "home_depot",
            "q": product_name,
            "api_key": os.getenv('SERPAPI_KEY')
        }

        search = GoogleSearch(params)
        results = search.get_dict()
        return results.get("products", [])

    def update_product_prices(self, product_name, object_key):
        """
        Pull product prices from the external API and update Firestore.
        If a product exists, update its price if changed; otherwise, add it.
        """
        products = self.fetch_product_data(product_name)
        updated_products = []

        for product in products:
            product_id = product.get("product_id", str(uuid.uuid4()))
            title = str(product.get("title", "")).strip()
            price = str(product.get("price", "")).strip()
            link = str(product.get("link", "")).strip()

            if not all([title, price, link]): 
                continue

            timestamp = datetime.datetime.utcnow().isoformat()
            existing_product = self.product_model.get_by_id(product_id)

            if existing_product:
                if existing_product["price"] != price:
                    existing_product.update({"price": price, "last_updated_at": timestamp})
                    self.product_model.update(existing_product)
                    updated_products.append(existing_product)
            else:
                new_product = {
                    "id": product_id,
                    "title": title,
                    "price": price,
                    "link": link,
                    "object_key": object_key, 
                    "created_at": timestamp,
                    "last_updated_at": timestamp
                }
                self.product_model.create(product_id, new_product)
                updated_products.append(new_product)

        return jsonify({"message": "Product prices updated", "updated_products": updated_products}), 200

    def get_products_by_object_key(self, object_key):
        """
        Retrieve all products filtered by their object key (e.g., "door", "window").
        """
        products = self.product_model.get_all()
        filtered_products = [p for p in products if p.get("object_key", "unknown") == object_key]

        return jsonify({"products": filtered_products}), 200

    def delete_product(self, product_id):
        """
        Delete a product by ID.
        """
        product_data = self.product_model.get_by_id(product_id)
        if not product_data:
            return jsonify({'error': 'Product not found'}), 404

        self.product_model.delete(product_id)
        return jsonify({'message': 'Product deleted successfully'}), 200
