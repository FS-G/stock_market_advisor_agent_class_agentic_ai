from google import genai
from google.genai import types


class Embedder:
    """Wraps Gemini embeddings (768-dim) for documents and queries."""

    def __init__(self, api_key, model, dimensions=768):
        self.__client = genai.Client(api_key=api_key)
        self.__model = model
        self.__dimensions = dimensions

    def embed(self, texts, task_type="RETRIEVAL_DOCUMENT"):
        response = self.__client.models.embed_content(
            model=self.__model,
            contents=texts,
            config=types.EmbedContentConfig(
                task_type=task_type, output_dimensionality=self.__dimensions
            ),
        )
        return [embedding.values for embedding in response.embeddings]
