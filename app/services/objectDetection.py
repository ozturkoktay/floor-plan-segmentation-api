from sympy.stats.sampling.sample_numpy import numpy
from ultralytics import YOLO
import uuid
import base64
import io
from PIL import Image
import numpy as np
from flask import jsonify


class ObjectDetectionService:
    def __init__(self, model1_path, model2_path):
        """Initialize the RoomSegmentationService with the segmentation model."""
        self.model1 = YOLO(model1_path)
        self.model2 = YOLO(model2_path)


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

    def iou(self, box1, box2):
        """
        Calculate the Intersection Over Union (IoU) of two bounding boxes.
        """
        x1 = max(box1[0], box2[0])
        y1 = max(box1[1], box2[1])
        x2 = min(box1[2], box2[2])
        y2 = min(box1[3], box2[3])

        # Intersection area
        inter_area = max(0, x2 - x1) * max(0, y2 - y1)

        # Union area
        box1_area = (box1[2] - box1[0]) * (box1[3] - box1[1])
        box2_area = (box2[2] - box2[0]) * (box2[3] - box2[1])
        union_area = box1_area + box2_area - inter_area

        if union_area == 0:
            return 0

        return inter_area / union_area

    def convert_to_original_format(self, detections):
        original_format = []
        for det in detections:
            bbox = det['bbox']  # Box coordinates
            if isinstance(bbox, np.ndarray):  # NumPy array control
                bbox = bbox.tolist()  # Transform to list
            score = det['score']  # Score
            class_id = det['class']  # Class ID
            # Create the new format
            original_format.append(bbox + [score, class_id])
        return original_format

    # The function which transforms detection to the correct format
    def convert_detections(self, detections):
        formatted_detections = []
        for det in detections:
            bbox = det[:4]  # first 4 values bbox (x_min, y_min, x_max, y_max)
            score = det[4]  # 5.value is the score
            class_id = int(det[5])  # class id = 6. value
            formatted_detections.append({
                'class': class_id,
                'bbox': bbox,
                'score': score
            })


        return formatted_detections

    def non_maximum_suppression(self, detections, iou_threshold):
        """
        Non-Maximum Suppression (NMS) algorithm

        """
        # Group the detections according to the classes.
        class_detections = {}

        # Control the structure of the detections first
        for det in detections:

            if isinstance(det, dict) and 'class' in det and 'bbox' in det and 'score' in det:
                class_id = det['class']
                if class_id not in class_detections:
                    class_detections[class_id] = []
                class_detections[class_id].append(det)
            else:
                print("Invalid detection:", det)

        # Apply NMS for each class
        final_detections = []
        for class_id, class_boxes in class_detections.items():
            # Sort the classes wrt to the highest score
            class_boxes = sorted(class_boxes, key=lambda x: x['score'], reverse=True)

            keep_boxes = []
            suppressed = [False] * len(class_boxes)

            # Calculate IOU between all boxes and eliminate the highest overlaps
            for i in range(len(class_boxes)):
                if suppressed[i]:
                    continue  # already eliminated

                box_i = class_boxes[i]
                keep_boxes.append(box_i)

                # Compare with other boxes
                for j in range(i + 1, len(class_boxes)):
                    if suppressed[j]:
                        continue  # already eliminated

                    box_j = class_boxes[j]
                    iou = self.iou(box_i['bbox'], box_j['bbox'])
                    if iou > iou_threshold:
                        suppressed[j] = True  # eliminating the box above threshold

            final_detections.extend(keep_boxes)

        return final_detections
    def run_inference(self, img_array, confidence1, overlap):
        """Run inference on the given image array using the model."""
        return self.model1.predict(source=img_array, conf=confidence1, iou=overlap)

    def run_inference2(self, img_array, confidence2, overlap):
        """Run inference on the given image array using the model."""
        return self.model2.predict(source=img_array, conf=confidence2, iou=overlap)

    def filter_detections(self, model1_detections, model2_detections, iou_threshold):
        """
        Remove detections from model2 that overlap with detections from model1 based on IoU.
        """
        filtered_detections = []
        for det2 in model2_detections:
            box2 = det2[:4]  # Get the bounding box coordinates
            overlap = False
            for det1 in model1_detections:
                box1 = det1[:4]  # Get the bounding box coordinates
                if self.iou(box1, box2) > iou_threshold:
                    overlap = True
                    break
            if not overlap:
                filtered_detections.append(det2)
        return filtered_detections


    def detect_floor_plans(self, data):
        """Process an image and perform segmentation."""
        if 'image' not in data:
            return jsonify({'error': 'No image data provided'}), 400

        try:
            img_base64 = data['image']
            confidence1 = data.get('confidence', 0.2)
            confidence2 = 0.1
            overlap = data.get('overlap', 0.1)
            target_class = data.get('class', None)

            img = self.decode_image(img_base64)
            img_array = np.array(img)

            results1 = self.run_inference(img_array, confidence1, overlap)
            results2 = self.run_inference2(img_array, confidence2, overlap)
            model1_detections = results1[0].boxes.data.cpu().numpy()
            model2_detections = results2[0].boxes.data.cpu().numpy()

            row_number = []
            for det in model1_detections:
                det[5] = int(det[5])
            for det in model2_detections:
                if (det[5] == 1):
                    det[5] = 6
                else:
                    row_index = np.where((model2_detections == det).all(axis=1))[0]
                    row_number.append(row_index)
                    det[5] = 7
            if (len(row_number) > 0):
                model2_detections = np.delete(model2_detections, numpy.array(row_number), axis=0)
            filtered_model2_detections = self.filter_detections(model1_detections, model2_detections, 0.5)
            if len(filtered_model2_detections) > 0:
                combined_detections = np.vstack([model1_detections, filtered_model2_detections])
            else:
                combined_detections = model1_detections
            combined_detections = np.vstack([model1_detections, filtered_model2_detections])
            combined_detections = self.convert_detections(combined_detections)
            combined_detections = self.non_maximum_suppression(combined_detections, iou_threshold=0.3)
            combined_detections = self.convert_to_original_format(combined_detections)

            if not combined_detections:
                return jsonify({'error': f'No predictions found for class "{target_class}"'}), 400

            return jsonify({
                "predictions": combined_detections
            }), 200

        except Exception as e:
            return jsonify({'error': str(e)}), 500