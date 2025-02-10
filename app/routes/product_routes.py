from flask import Blueprint, request
from app.services.product_service import ProductService

products_blueprint = Blueprint('products', __name__)
product_service = ProductService()

@products_blueprint.route('/products', methods=['GET'])
def get_products():
    return product_service.get_all_products()

@products_blueprint.route('/products/<product_id>', methods=['GET'])
def get_product(product_id):
    return product_service.get_product(product_id)

@products_blueprint.route('/products', methods=['POST'])
def create_product():
    data = request.get_json()
    return product_service.create_product(data)

@products_blueprint.route('/products/<product_id>', methods=['DELETE'])
def delete_product(product_id):
    return product_service.delete_product(product_id)

@products_blueprint.route('/products/update', methods=['PUT'])
def update_product():
    data = request.get_json()
    return product_service.update_product(data)

@products_blueprint.route('/products/update-prices', methods=['POST'])
def update_product_prices():
    """
    Endpoint to update product prices by fetching from the external API.
    Request Body:
    {
        "product_name": "Door",
        "object_key": "door"
    }
    """
    data = request.get_json()
    product_name = data.get("product_name")
    object_key = data.get("object_key")

    if not product_name or not object_key:
        return jsonify({"error": "Missing required fields: product_name, object_key"}), 400

    return product_service.update_product_prices(product_name, object_key)

@products_blueprint.route('/products/list/<object_key>', methods=['GET'])
def get_products_by_object_key(object_key):
    """
    Endpoint to list products filtered by their object key.
    Example: /products/list/door
    """
    return product_service.get_products_by_object_key(object_key)