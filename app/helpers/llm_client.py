from jinja2 import Template
import openai
from app.config.config import Config

class LLMClient:
    def __init__(self):
        self.api_key = Config.OPENAI_API_KEY
        openai.api_key = self.api_key

    def build_payload(self, template_str, context):
        """
        Build the payload for the LLM using a Jinja2 template and the provided context.
        """
        template = Template(template_str)
        prompt = template.render(context)
        return self.parse_prompt_to_messages(prompt)

    def parse_prompt_to_messages(self, prompt):
        """
        Parse a prompt into structured system/user messages.
        """
        messages = []
        tokens = prompt.split('$')
        for token in tokens:
            if token.startswith("SYSTEM:"):
                messages.append({'role': 'system', 'content': token[len("SYSTEM:"):].strip()})
            elif token.startswith("USER:"):
                messages.append({'role': 'user', 'content': token[len("USER:"):].strip()})
        return messages

    def get_response(self, model, messages, max_tokens=2000, temperature=0):
        """
        Get a response from the LLM.
        """
        response = openai.ChatCompletion.create(
            model=model,
            messages=messages,
            max_tokens=max_tokens,
            temperature=temperature
        )
        return response['choices'][0]['message']['content'].strip()
