import httpx

from config.settings import Settings

from .client_factory import ClientFactory


class ConnectionCheck:
    """CLI entry point: verify Qdrant Cloud credentials with clear diagnostics."""

    def __init__(self, settings):
        self.__settings = settings

    def run(self):
        self.__print_config_hints()
        self.__print_http_probe()
        client = ClientFactory(
            self.__settings.qdrant_url,
            self.__settings.qdrant_api_key,
            self.__settings.qdrant_verify_ssl,
        ).create()
        collections = client.get_collections()
        names = [collection.name for collection in collections.collections]
        print(f"Qdrant OK - collections: {names or '(none yet)'}")
        return True

    def __print_config_hints(self):
        key = self.__settings.qdrant_api_key.strip()
        url = self.__settings.qdrant_url.strip()
        hints = [
            (not key, "QDRANT_API_KEY is empty."),
            ("|" in key, "QDRANT_API_KEY contains '|' - paste only the key from the dashboard, not a combined value."),
            (not url, "QDRANT_URL is empty."),
            ("cloud.qdrant.io" in url and ":6333" not in url, "QDRANT_URL should end with :6333 for Qdrant Cloud."),
        ]
        messages = [message for failed, message in hints if failed]
        printed = "\n".join(f"  ! {message}" for message in messages)
        print(printed or "Config format looks OK — testing connection...")

    def __print_http_probe(self):
        url = self.__settings.qdrant_url.strip().rstrip("/")
        response = httpx.get(
            url,
            headers={"api-key": self.__settings.qdrant_api_key.strip()},
            verify=self.__settings.qdrant_verify_ssl,
            timeout=15,
        )
        outcomes = {
            200: lambda: print(f"HTTP probe: OK ({response.text[:80]}...)"),
            403: lambda: self.__print_403_help(),
        }
        handler = outcomes.get(response.status_code, lambda: print(f"HTTP probe: {response.status_code} {response.text[:120]}"))
        handler()

    def __print_403_help(self):
        print(
            "HTTP probe: 403 Forbidden — Qdrant rejected your API key.\n"
            "Fix:\n"
            "  1. Open https://cloud.qdrant.io -> your cluster -> API Keys\n"
            "  2. Create a new key (manage/write access)\n"
            "  3. Copy the full key shown once into backend/.env as QDRANT_API_KEY=\n"
            "  4. Re-run: python -m qdrant.check\n"
            "New granular keys usually start with eyJhb. Do not paste cluster URL or ID."
        )
        raise SystemExit(1)


_settings = Settings()
ConnectionCheck(_settings).run()
