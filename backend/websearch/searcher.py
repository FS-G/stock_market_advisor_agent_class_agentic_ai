from tavily import TavilyClient

from .clamp import QueryClamp


class WebSearcher:
    """Live web search via Tavily for 2025-26 pricing and policy updates."""

    def __init__(self, api_key, max_results=5, max_query_chars=400):
        self.__client = TavilyClient(api_key=api_key)
        self.__max = max_results
        self.__clamp = QueryClamp(max_query_chars)

    def search(self, query):
        safe = self.__clamp.clamp(query)
        response = self.__client.search(query=safe, max_results=self.__max)
        return [self.__format(result) for result in response.get("results", [])]

    def __format(self, result):
        return {
            "title": result.get("title", ""),
            "url": result.get("url", ""),
            "content": result.get("content", ""),
        }
