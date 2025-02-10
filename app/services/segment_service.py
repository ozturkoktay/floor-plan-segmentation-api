import uuid
import base64
import io
from PIL import Image
import numpy as np
from flask import jsonify


class RoomSegmentationService:
    def __init__(self, model):
        """Initialize the RoomSegmentationService with the segmentation model."""
        self.model = model

    @staticmethod
    def decode_image(img_base64):
        """Decode a base64-encoded image."""
        try:
            img_data = base64.b64decode(img_base64)
            return Image.open(io.BytesIO(img_data))
        except Exception as e:
            raise ValueError(f"Error decoding image: {str(e)}")

    @staticmethod
    def format_prediction(box, confidence, class_name, class_id, mask=None):
        """Format a single prediction into the desired output structure."""
        x, y, width, height = box
        prediction = {
            "x": float(x),
            "y": float(y),
            "width": float(width),
            "height": float(height),
            "confidence": float(confidence),
            "class": class_name,
            "class_id": int(class_id),
            "detection_id": str(uuid.uuid4())
        }
        if mask is not None:
            prediction["mask"] = mask.tolist()
        return prediction

    def run_inference(self, img_array, confidence, overlap):
        """Run inference on the given image array using the model."""
        return self.model.predict(source=img_array, conf=confidence, iou=overlap)

    def filter_predictions(self, results, target_class):
        """Filter predictions by target class if specified."""
        predictions = []
        masks = results[0].masks.data.cpu().numpy()
        classes = results[0].names
        boxes = results[0].boxes.xywh.cpu().numpy()
        confidences = results[0].boxes.conf.cpu().numpy()

        for i, (box, conf, mask) in enumerate(zip(boxes, confidences, masks)):
            class_name = classes[int(results[0].boxes.cls[i])]
            if target_class and class_name != target_class:
                continue
            prediction = self.format_prediction(
                box, conf, class_name, results[0].boxes.cls[i], mask
            )
            predictions.append(prediction)

        return predictions

    def process_room_plans(self, data):
        """Process an image and perform segmentation."""
        if 'image' not in data:
            return jsonify({'error': 'No image data provided'}), 400

        try:
            img_base64 = data['image']
            confidence = data.get('confidence', 0.5)
            overlap = data.get('overlap', 0.1)
            target_class = data.get('class', None)

            img = self.decode_image(img_base64)
            img_array = np.array(img)

            results = self.run_inference(img_array, confidence, overlap)
            predictions = self.filter_predictions(results, target_class)

            if not predictions:
                return jsonify({'error': f'No predictions found for class "{target_class}"'}), 400

            return jsonify({
                "predictions": predictions
            }), 200

        except Exception as e:
            return jsonify({'error': str(e)}), 500
