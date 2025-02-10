from flask import Flask, request, jsonify
from flask_cors import CORS
from flask_mail import Mail
from flasgger import Swagger
from google.cloud import storage
from app.config.config import Config
import firebase_admin
from firebase_admin import credentials, firestore, auth

mail = Mail()
db = None
bucket = None

def create_app():
    app = Flask(__name__)

    app.config.from_object(Config)

    # Initialize extensions
    mail.init_app(app)
    CORS(app, supports_credentials=True, resources={
        r"/*": {
            "origins": "*",
            "methods": ["GET", "POST", "PUT", "DELETE", "OPTIONS"],
            "allow_headers": ["Authorization", "Content-Type"],
        }
    })
    Swagger(app, template_file='api.yaml')

    # Firebase setup
    global db, bucket
    cred = credentials.Certificate(Config.FIREBASE_CREDENTIALS)
    if not firebase_admin._apps:  # Prevent re-initialization
        firebase_admin.initialize_app(cred)
    db = firestore.client()
    storage_client = storage.Client.from_service_account_json(Config.FIREBASE_CREDENTIALS)
    bucket = storage_client.bucket(Config.STORAGE_BUCKET)

    # Register blueprints
    from app.routes.pdfs import pdfs_blueprint
    from app.routes.analyze import analyze_blueprint
    from app.routes.feedback import feedback_blueprint
    from app.routes.llm_routes import llm_blueprint
    from app.routes.product_routes import products_blueprint

    app.register_blueprint(pdfs_blueprint)
    app.register_blueprint(analyze_blueprint)
    app.register_blueprint(feedback_blueprint)
    app.register_blueprint(llm_blueprint)
    app.register_blueprint(products_blueprint)

    # Apply global token verification middleware
    @app.before_request
    def global_auth_middleware():
        """
        Middleware to verify Firebase JWT tokens for all requests globally,
        except for endpoints explicitly excluded (e.g., static files or OPTIONS requests).
        """
        # Exclude specific endpoints or OPTIONS requests that don't require authentication
        excluded_endpoints = ['static', 'swagger_ui', 'swagger', 'favicon']
        if request.method == 'OPTIONS' or (request.endpoint and any(endpoint in request.endpoint for endpoint in excluded_endpoints)):
            return  # Skip token verification for OPTIONS requests or excluded endpoints

        # Check for Authorization header
        auth_header = request.headers.get('Authorization')
        if not auth_header:
            return jsonify({'error': 'Authorization token is missing'}), 401

        try:
            # Extract and verify the Bearer token
            token = auth_header.split(" ")[1]
            decoded_token = auth.verify_id_token(token)
            # Attach decoded token to the request for use in routes
            request.decoded_token = decoded_token
        except Exception as e:
            return jsonify({'error': f'Invalid token: {str(e)}'}), 401

    return app
