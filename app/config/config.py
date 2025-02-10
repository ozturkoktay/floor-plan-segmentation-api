import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    MAIL_SERVER = 'smtp.gmail.com'
    MAIL_PORT = 587
    MAIL_USE_TLS = True
    MAIL_USE_SSL = False
    MAIL_USERNAME = os.getenv('MAIL_USERNAME')
    MAIL_PASSWORD = os.getenv('MAIL_PASSWORD')
    FIREBASE_CREDENTIALS = os.getenv('FIREBASE_CREDENTIALS', 'cred.json')  # Default path
    STORAGE_BUCKET = os.getenv('STORAGE_BUCKET', 'plainit-5acc9.firebasestorage.app')
    MAX_CONTENT_LENGTH = 500 * 1024 * 1024  # 500 MB
    OPENAI_API_KEY = os.getenv('OPENAI_API_KEY')
    ROBOFLOW_API_URL = "https://detect.roboflow.com"
    ROBOFLOW_API_KEY = os.getenv('ROBOFLOW_API_KEY')
    SERPAPI_KEY = os.getenv('SERPAPI_KEY')
    ROOM_SEGMENTATION_MODEL = {
        'unet': '../weights/example_unet_weights',
        'yolo': 'yourmodelsegmantation-2/2'
    }