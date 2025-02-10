from app.helpers.llm_client import LLMClient

class LLMService:
    def __init__(self):
        self.llm_client = LLMClient()

    def legend_extraction(self, base64_images):
        """
        Extract descriptions from architectural floor plan legends.
        """
        responses = []
        for idx, base64_image in enumerate(base64_images):
            template_str = """
            $SYSTEM: You are an assistant and expert that extracts descriptions from architectural floor plan legends as a list.

            $SYSTEM: In floor plans, the icon and descriptions are in different columns, so you will receive images with even-numbered columns (e.g., 2, 4, 6 or more).

            $SYSTEM: Some legends will include icons with text in them; ignore anything extracted from icons and only focus on descriptions of the icons.

            $USER: Extract the descriptions from this floor plan legend image:
            See attached image.
            Return the descriptions as a JSON list:
            ```json
            {["<Description 1>", "<Description 2>", "<Description 3>", ...]}
            """
            messages = self.llm_client.build_payload(template_str, {})
            # Attach the base64 image as an image_url
            messages.append({
                "role": "user",
                "content": [
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:image/png;base64,{base64_image}"
                        }
                    }
                ]
            })
            response = self.llm_client.get_response(model="gpt-4o", messages=messages)
            responses.append(response)
        return responses

    def legend_mapper(self, descriptions, image_categories):
        """
        Map descriptions extracted from architectural floor plan legends to icon categories.
        """
        template_str = """
        $SYSTEM: You are an assistant and expert that maps descriptions extracted from an architectural floor plan legend to icon categories detected by an object detection model.

        $USER: Given the following descriptions and icon categories:
        Descriptions: {{ descriptions }}
        Icon Category names: {{ image_categories }}
        Map as many descriptions to the most appropriate icon category and return the result as a JSON:
        ```json
        {
            "<description 1>": "<icon category 1>",
            "<description 2>": {["<icon category 2>", "<icon category 3>"]},
            "<description 3>": "<icon category 4>"
        }
        """
        context = {'descriptions': descriptions, 'image_categories': image_categories}
        messages = self.llm_client.build_payload(template_str, context)
        return self.llm_client.get_response(model="gpt-4o", messages=messages)

    def plan_context(self, base64_images):
        """
        Summarize floor plan pages.
        """
        summaries = {}
        for idx, base64_image in enumerate(base64_images):
            template_str = """
            $SYSTEM: You are an assistant and expert that summarizes floor plan pages to support user queries.

            $USER: Summarize the following floor plan page (Page {{ page_number }}):
            See attached image.
            Provide the summary as a JSON object:
            ```json
            {
                "<page number>": "<summary>"
            }
            """
            context = {'page_number': idx + 1}
            messages = self.llm_client.build_payload(template_str, context)
            # Attach the base64 image as an image_url
            messages.append({
                "role": "user",
                "content": [
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:image/png;base64,{base64_image}"
                        }
                    }
                ]
            })
            response = self.llm_client.get_response(model="gpt-4o", messages=messages)
            summaries[f"Page {idx + 1}"] = response
        return summaries

    def conversation(self, page_analysis, user_messages, document_summary):
        """
        Generate a response to the user based on the document summary, page analysis, and user messages.
        """
        template_str = """
        $SYSTEM: You are an assistant that helps users (estimators, architects, and engineers) understand floor plans.

        $USER: Based on the document summary, page analysis, and user messages provided, generate a response to the user.
        Document Summary:
        {{ document_summary }}
        Page Analysis:
        {{ page_analysis }}
        User Messages:
        {{ user_messages }}
        """
        context = {
            'document_summary': document_summary,
            'page_analysis': page_analysis,
            'user_messages': user_messages
        }
        messages = self.llm_client.build_payload(template_str, context)
        return self.llm_client.get_response(model="gpt-4o", messages=messages)
