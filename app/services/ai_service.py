from PIL import Image
from inference_sdk import InferenceHTTPClient, InferenceConfiguration
from flask import jsonify
from app.config.config import Config
from app.helpers.image_preprocess import preprocess_image
import io
import openai
import json
import numpy as np
import base64
import numpy as np
import random
import os

SEED = 1453
os.environ["PYTHONHASHSEED"] = str(SEED)
np.random.seed(SEED)
random.seed(SEED)


class AIService:
    def __init__(self):
        self.client = InferenceHTTPClient(
            api_url=Config.ROBOFLOW_API_URL,
            api_key=Config.ROBOFLOW_API_KEY
        )

    def extract_measurements(self, image_base64, objects):
        """
        Send the detected objects and image to ChatGPT to extract measurements.
        """
        try:
            # Prepare the message for ChatGPT
            messages = [
                {
                    "role": "system",
                    "content": (
                        "You are an AI that extracts measurements from architectural plans. "
                        "You will receive bounding box coordinates for objects and an image. "
                        "Your task is to return the measurements for each object strictly in the following format:\n\n"
                        "[\n"
                        "  {\n"
                        "    \"class\": \"toilet\",\n"
                        "    \"x\": 263.5,\n"
                        "    \"y\": 377.5,\n"
                        "    \"width\": 55.0,\n"
                        "    \"height\": 37.0,\n"
                        "    \"measurements\": {\n"
                        "      \"width\": \"30 inches\",\n"
                        "      \"height\": \"60 inches\"\n"
                        "    }\n"
                        "  },\n"
                        "  ...\n"
                        "]\n\n"
                        "Measurements given above is just an example, extract the measurements from the given images."
                        "The supported object classes are: "
                        "\"door\", \"sink\", \"sink double\", \"stairs\", \"toilet\", \"tub\", \"window\". "
                        "Make sure to include all objects provided in the request. "
                        "Do not omit any objects, even if they seem unclear. "
                        "If you cannot determine the exact measurement, estimate based on the provided dimensions."
                    )
                },
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/png;base64,{image_base64}"
                            }
                        },
                        {
                            "type": "text",
                            "text": f"Objects: {json.dumps(objects, indent=2)}"
                        }
                    ]
                }
            ]

            # Call OpenAI ChatCompletion
            response = openai.ChatCompletion.create(
                model="gpt-4o",
                messages=messages,
                max_tokens=5000,
                temperature=0
            )
            ai_reply = response['choices'][0]['message']['content']

            cleaned_ai_reply = ai_reply.strip().strip("```")
            if cleaned_ai_reply.startswith("json"):
                cleaned_ai_reply = cleaned_ai_reply[4:].strip()

            try:
                measurements = json.loads(cleaned_ai_reply)
                return measurements
            except json.JSONDecodeError:
                return None

        except Exception as e:
            print(f"Error extracting measurements: {e}")
            return None


    def process_image(self, data, model_id):
        """
        Process an image using the specified Roboflow model.
        Ensures deterministic results by fixing confidence, overlap, and preprocessing.
        """
        if 'image' not in data:
            return jsonify({'error': 'No image data provided'}), 400

        try:
            # Decode image
            img_base64 = data['image']
            img_data = base64.b64decode(img_base64)
            img = Image.open(io.BytesIO(img_data))
            if img.mode != "RGB": img = img.convert("RGB")
            img.thumbnail((640, 640), Image.LANCZOS)
            img_array = np.array(img)

            confidence = 0.5
            overlap = 0.1
            page = data.get('page', 1)

            configuration = InferenceConfiguration(
                confidence_threshold=confidence,
                iou_threshold=overlap
            )
            self.client.configure(configuration)

            prediction = self.client.infer(img_array, model_id=model_id)

            if 'predictions' in prediction:
                predictions = prediction['predictions']

                # Extract objects to measure
                objects_to_measure = [pred for pred in predictions if pred['class'] in ["door", "sink", "sink double", "stairs", "toilet", "tub", "window"]]
                measurements = self.extract_measurements(img_base64, objects_to_measure)

                if measurements:
                    for pred in predictions:
                        if pred['class'] in ["door", "sink", "sink double", "stairs", "toilet", "tub", "window"]:
                            found = False
                            for measured_obj in measurements:
                                if (
                                    abs(measured_obj['x'] - pred['x']) < 5 and
                                    abs(measured_obj['y'] - pred['y']) < 5 and
                                    abs(measured_obj['width'] - pred['width']) < 5 and
                                    abs(measured_obj['height'] - pred['height']) < 5
                                ):
                                    pred['measurements'] = measured_obj.get('measurements', {"error": "Measurement missing"})
                                    found = True
                                    break
                            if not found:
                                pred['measurements'] = {"error": "Measurement not found"}

                return jsonify({
                    "analysis": predictions,
                    "page": page,
                    "width": img.width,
                    "height": img.height
                }), 200
            else:
                return jsonify({'error': 'No predictions found'}), 400

        except Exception as e:
            return jsonify({'error': str(e)}), 500

    def process_legend(self, data):
        """
        Analyze the legend using the legend reading model.
        """
        return self.process_image(data, model_id="legendreading/1")

    def process_electrical_plans(self, data):
        """
        Analyze electrical plans using the icon reading model.
        """
        return self.process_image(data, model_id="iconreading3/2")

    def process_room_plans(self, data):
        """
        Analyze room plans in the given data using the yolo  model.
        """
        return self.process_image(data, model_id=Config.ROOM_SEGMENTATION_MODEL['yolo'])

    def process_floor_plans(self, data):
        """
        Analyze floor plans using *two*  models:
        1) yourmodelmodel/39 with confidence=0.1, overlap=0.3
        2) yourmodelmodel/40 with confidence=0.2, overlap=0.3
        Combine the results and return as a single JSON response.
        """
        if 'image' not in data:
            return jsonify({'error': 'No image data provided'}), 400

        try:
            # Decode the image once
            img_base64 = data['image']
            img_data = base64.b64decode(img_base64)
            img = Image.open(io.BytesIO(img_data))
            img_array = np.array(img)

            # 1) yourmodelmodel/39 => confidence = 0.1, iou_threshold = 0.3
            configuration_1 = InferenceConfiguration(
                confidence_threshold=0.2,
                iou_threshold=0.3
            )
            self.client.configure(configuration_1)
            prediction_1 = self.client.infer(
                img_array, model_id="yourmodelmodel/39")

            # 2) yourmodelmodel/40 => confidence = 0.2, iou_threshold = 0.3
            configuration_2 = InferenceConfiguration(
                confidence_threshold=0.1,
                iou_threshold=0.3
            )
            self.client.configure(configuration_2)
            prediction_2 = self.client.infer(
                img_array, model_id="yourmodelmodel/40")

            # Combine predictions if present
            combined_predictions = []
            if 'predictions' in prediction_1:
                combined_predictions.extend(prediction_1['predictions'])
            if 'predictions' in prediction_2:
                combined_predictions.extend(prediction_2['predictions'])

            page = data.get('page', 1)
            # Extract objects for measurement
            objects_to_measure = [pred for pred in combined_predictions if pred['class'] in ["door", "sink", "sink double", "stairs", "toilet", "tub", "window"]]
            measurements = self.extract_measurements(img_base64, objects_to_measure)

            # Add measurements to predictions
            if measurements:
                for pred in combined_predictions:
                    if pred['class'] in ["door", "sink", "sink double", "stairs", "toilet", "tub", "window"]:
                        found = False
                        for measured_obj in measurements:
                            if (
                                abs(measured_obj['x'] - pred['x']) < 5 and
                                abs(measured_obj['y'] - pred['y']) < 5 and
                                abs(measured_obj['width'] - pred['width']) < 5 and
                                abs(measured_obj['height'] - pred['height']) < 5
                            ):
                                pred['measurements'] = measured_obj.get('measurements', {"error": "Measurement missing"})
                                found = True
                                break
                        if not found:
                            pred['measurements'] = {"error": "Measurement not found"}


            return jsonify({
                "analysis": combined_predictions,
                "page": page,
                "width": img.width,
                "height": img.height,
                "measurements": measurements
            }), 200

        except Exception as e:
            return jsonify({'error': str(e)}), 500

    def decide_and_process_pdf_images(self, data):
        """
        1) Retrieve the 'page' and 'base64' from the incoming data.
        2) Send the base64 image to AI to request possible classifications for that page:
           E.g.: ["floor", "electrical", "legend"] or ["none"].
        3) Parse the AI's JSON response.
        4) For each page in the AI response, call the appropriate method(s) based on the returned list of models.
        5) Collect and return all results as a single JSON response.
        """
        # Extract data from the request
        image_base64 = data.get('base64')
        confidence = data.get('confidence', 0.5)
        overlap = data.get('overlap', 0.1)

        if not image_base64:
            return jsonify({'error': 'Both "page" and "base64" must be provided in the data'}), 400

        # Build messages for ChatGPT
        messages = [
            {
                "role": "system",
                "content": (
                    "You are an AI receiving architectural plan images in Base64. "
                    "For each image, return a JSON array in the following format:\n"
                    "[\n"
                    "  {\n"
                    "    \"page\": <page_number>,\n"
                    "    \"models\": [\"floor\", \"legend\"]\n"
                    "  },\n"
                    "  ...\n"
                    "]\n\n"
                    "Possible model labels: 'floor', 'electrical', 'legend', 'none'. "
                    "A page can have multiple labels. If a page does not match any model, use 'none'. "
                    "Also, if there's an elevation plan, site plan, excavation plan, or roof plan, return 'none'."
                )
            },
            {
                "role": "user",
                "content": [
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:image/png;base64,{image_base64}"
                        }
                    }
                ]
            }
        ]

        # Call OpenAI ChatCompletion
        try:
            response = openai.ChatCompletion.create(
                model="gpt-4o",
                messages=messages,
                max_tokens=1000,
                temperature=0
            )
            ai_reply = response['choices'][0]['message']['content']
        except Exception as e:
            return jsonify({'error': str(e)}), 500

        # Clean up the AI's response to ensure valid JSON
        cleaned_ai_reply = ai_reply.strip('```').strip()
        if cleaned_ai_reply.startswith("json"):
            cleaned_ai_reply = cleaned_ai_reply[4:].strip()

        # Try to parse AI's reply as JSON
        try:
            ai_result = json.loads(cleaned_ai_reply)
        except json.JSONDecodeError:
            return jsonify({
                'error': 'Invalid JSON from AI',
                'ai_reply': ai_reply
            }), 500

        # Process each page according to the model list
        results = []
        for item in ai_result:
            # We take the page number from AI's response to avoid confusion
            page_from_ai = item.get('page')
            models = item.get('models', [])

            # If page_from_ai is not provided or invalid, fallback to 1 or data.get('page')
            if not isinstance(page_from_ai, int):
                page_from_ai = data.get('page', 1)

            page_results = []

            # If there are no valid models or an empty array
            if not isinstance(models, list) or len(models) == 0:
                page_results.append({
                    'analysis': [],
                    'page': page_from_ai,
                    'message': 'No model selected'
                })
            else:
                # For each recognized model type, call the relevant method
                for model_type in models:
                    data_to_process = {
                        'image': image_base64,
                        'page': page_from_ai,
                        'confidence': confidence,
                        'overlap': overlap
                    }
                    # For floor model, we also call room_plans
                    if model_type == 'floor':
                        floor_result = self.process_floor_plans(
                            data_to_process)
                        room_result = self.process_room_plans(data_to_process)
                        # Collect floor result
                        if isinstance(floor_result, tuple):
                            resp, status_code = floor_result
                            try:
                                result_json = resp.json
                            except:
                                result_json = {}
                            page_results.append({
                                'model': 'floor_plans',
                                'status_code': status_code,
                                'result': result_json
                            })

                        # Collect room result
                        if isinstance(room_result, tuple):
                            resp, status_code = room_result
                            try:
                                result_json = resp.json
                            except:
                                result_json = {}
                            page_results.append({
                                'model': 'room_plans',
                                'status_code': status_code,
                                'result': result_json
                            })

                    elif model_type == 'electrical':
                        result = self.process_electrical_plans(data_to_process)
                        if isinstance(result, tuple):
                            resp, status_code = result
                            try:
                                result_json = resp.json
                            except:
                                result_json = {}
                            page_results.append({
                                'model': model_type,
                                'status_code': status_code,
                                'result': result_json
                            })

                    elif model_type == 'legend':
                        result = self.process_legend(data_to_process)
                        if isinstance(result, tuple):
                            resp, status_code = result
                            try:
                                result_json = resp.json
                            except:
                                result_json = {}
                            page_results.append({
                                'model': model_type,
                                'status_code': status_code,
                                'result': result_json
                            })

                    else:
                        # 'none' or unknown model => no additional processing
                        no_process = (jsonify({
                            'analysis': [],
                            'page': page_from_ai,
                            'message': f'No processing for model: {model_type}'
                        }), 200)
                        resp, status_code = no_process
                        page_results.append({
                            'model': model_type,
                            'status_code': status_code,
                            'result': resp.json
                        })

            # Compile results per page
            results.append({
                'page': page_from_ai,
                'models': models,
                'page_results': page_results
            })

        return jsonify(results), 200