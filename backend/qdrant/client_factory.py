from urllib.parse import urlparse

from qdrant_client import QdrantClient


class ClientFactory:
    """Builds a Qdrant client with Cloud URL normalization."""

    def __init__(self, url, api_key, verify_ssl=True):
        self.__url = url
        self.__api_key = api_key
        self.__verify = verify_ssl

    def create(self):
        return QdrantClient(
            url=self.__normalize_url(self.__url),
            api_key=self.__api_key,
            verify=self.__verify,
        )

    def __normalize_url(self, url):
        cleaned = url.strip().rstrip("/")
        parsed = urlparse(cleaned)
        cloud = "cloud.qdrant.io" in (parsed.hostname or "")
        has_port = parsed.port is not None
        needs_port = cloud and not has_port
        suffix = {True: ":6333", False: ""}[needs_port]
        return f"{cleaned}{suffix}"
