from google import genai
from google.genai import types


class Gemini:
    """Entry point to a configurable Gemini model variant (one instance per agent)."""

    def __init__(self, api_key, model):
        self.__client = genai.Client(api_key=api_key)
        self.__model = model

    def generate(self, prompt, as_json=False):
        mime = {True: "application/json", False: "text/plain"}
        response = self.__client.models.generate_content(
            model=self.__model,
            contents=prompt,
            config=types.GenerateContentConfig(response_mime_type=mime[as_json]),
        )
        return response.text
