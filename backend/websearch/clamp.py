class QueryClamp:
    """Keeps Tavily queries within the 400-character API limit."""

    def __init__(self, max_chars=400):
        self.__max = max_chars

    def clamp(self, query):
        return query.strip()[: self.__max]
