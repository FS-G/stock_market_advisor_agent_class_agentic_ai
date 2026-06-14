class Preflight:
    """Validates Qdrant settings before ingest or API startup."""

    def __init__(self, url, api_key, client):
        self.__url = url
        self.__api_key = api_key
        self.__client = client

    def verify(self):
        issue = self.__issue()
        actions = {True: self.__fail, False: self.__ping}
        return actions[issue is not None](issue)

    def __issue(self):
        checks = [
            (not self.__url.strip(), "QDRANT_URL is empty."),
            (not self.__api_key.strip(), "QDRANT_API_KEY is empty."),
        ]
        hits = [message for failed, message in checks if failed]
        return hits[0] if hits else None

    def __fail(self, message):
        hint = (
            f"{message}\n"
            "Qdrant Cloud expects:\n"
            "  QDRANT_URL=https://<cluster>.cloud.qdrant.io:6333\n"
            "  QDRANT_API_KEY=<key from Cluster → API Keys → Create>\n"
            "Use the full API key exactly as shown once at creation. "
            "Regenerate the key if unsure."
        )
        raise ValueError(hint)

    def __ping(self, _):
        self.__client.get_collections()
        return True
