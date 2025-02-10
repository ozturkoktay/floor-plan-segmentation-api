import openai
from flask import jsonify
from app.config.config import Config

class ChatService:
    def __init__(self):
        # We are getting the openai key from the config
        openai.api_key = Config.OPENAI_API_KEY

    def analyze_floor_plans(self, data):
        """
        Analyze architectural floor plans and return the AI-generated response.
        """
        try:
            base64_images = data.get('pdfBase64Images', [])
            analysis_data = data.get('analysisData', [])
            user_messages = data.get('messages', [])

            if not base64_images or not analysis_data or not isinstance(user_messages, list):
                return {'error': 'Invalid request data'}, 400

            messages = [
                {"role": "system", "content": "You are a helpful assistant analyzing architectural floor plans. First, analyze the provided analysis data. Afterward, if applicable, review the floor plan images and provide additional insights based on them."}
            ]

            # Add analytics data as a message
            for page_analysis in analysis_data:
                page = page_analysis.get('page')
                width = page_analysis.get('width')
                height = page_analysis.get('height')
                data_items = page_analysis.get('data', [])

                analysis_text = f"Page {page}: (Width: {width}, Height: {height})\n"
                for item in data_items:
                    analysis_text += f"- {item['class']} (Confidence: {item['confidence']}, X: {item['x']}, Y: {item['y']}, Width: {item['width']}, Height: {item['height']})\n"

                messages.append({"role": "user", "content": f"Analysis for page {page}:\n{analysis_text}"})

            # Insert Base64 images into messages as text
            for idx, base64_image in enumerate(base64_images):
                messages.append({
                    "role": "user",
                    "content": [{
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:image/png;base64,{base64_image}"
                        }
                    }]
                })

            for user_message in user_messages:
                if isinstance(user_message, str):
                    messages.append({"role": "user", "content": user_message})
                else:
                    messages.append({"role": "user", "content": str(user_message)})

            # Call OpenAI API
            response = openai.ChatCompletion.create(
                model="gpt-4o",
                messages=messages,
                max_tokens=2000,
                temperature=0
            )

            # Extract the analysis result from OpenAI's response
            analysis_result = response['choices'][0]['message']['content']

            return {"analysis": analysis_result}, 200

        except Exception as e:
            return {'error': str(e)}, 500
